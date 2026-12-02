# Keep this PowerShell window open. Press Ctrl+C to stop both servers.
$ErrorActionPreference = "Stop"
$platform = Split-Path -Parent $PSScriptRoot
$state = Join-Path $PSScriptRoot ".preview"
$python = Join-Path $state "venv/Scripts/python.exe"
$standalone = Join-Path $platform "web/.next/standalone"
$webUrl = "http://127.0.0.1:3000"
$apiUrl = "http://127.0.0.1:8100"
$api = $null
$web = $null

function Assert-PortFree {
    param([int]$PortNumber)
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $PortNumber)
    try { $listener.Start() }
    catch { throw "Port $PortNumber is already in use. Stop the other application, then retry." }
    finally { $listener.Stop() }
}

function Wait-Service {
    param([string]$Url, [System.Diagnostics.Process]$Process, [string]$LogFile)
    for ($attempt = 0; $attempt -lt 45; $attempt++) {
        if ($Process.HasExited) { throw "Preview service stopped. See $LogFile." }
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 2
            if ($response.StatusCode -eq 200) { return $response }
        } catch {
            Start-Sleep -Seconds 1
        }
    }
    throw "Preview service did not respond. See $LogFile."
}

try {
    $node = Get-Command node.exe -ErrorAction SilentlyContinue
    if (-not $node -or -not (Test-Path (Join-Path $state "ready")) -or -not (Test-Path $python) -or
        -not (Test-Path (Join-Path $standalone "server.js"))) {
        throw "Run Setup.ps1 first."
    }
    Assert-PortFree 8100
    Assert-PortFree 3000
    $env:CELLSCOPE_PREVIEW_MODE = "1"
    $env:DATABASE_URL = ""
    $env:CELLSCOPE_RESEARCH_TOKEN = ""
    $env:CELLSCOPE_API_ORIGIN = $apiUrl
    $env:NEXT_TELEMETRY_DISABLED = "1"
    $env:HOSTNAME = "127.0.0.1"
    $env:PORT = "3000"
    $apiLog = Join-Path $state "api-error.log"
    $webLog = Join-Path $state "web-error.log"
    $api = Start-Process -FilePath $python -ArgumentList @("-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8100") `
        -WorkingDirectory (Join-Path $platform "api") -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $state "api.log") -RedirectStandardError $apiLog
    $null = Wait-Service "$apiUrl/health" $api $apiLog
    $web = Start-Process -FilePath $node.Source -ArgumentList @("server.js") -WorkingDirectory $standalone `
        -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $state "web.log") -RedirectStandardError $webLog
    $response = Wait-Service "$webUrl/api/cellscope/v1/research/catalog" $web $webLog
    if (-not ($response.Content | ConvertFrom-Json).preview_mode) {
        throw "The browser proxy did not reach the preview API."
    }
    Write-Host "CellScope preview is ready at $webUrl. Press Ctrl+C here to stop."
    try { Start-Process $webUrl }
    catch { Write-Warning "Open $webUrl in your browser." }
    while (-not $api.HasExited -and -not $web.HasExited) { Start-Sleep -Seconds 1 }
    throw "A preview service stopped. See the logs in $state."
} catch {
    Write-Error $_ -ErrorAction Continue
    exit 1
} finally {
    foreach ($process in @($web, $api)) {
        if ($process -and -not $process.HasExited) { Stop-Process -Id $process.Id -ErrorAction SilentlyContinue }
    }
}
