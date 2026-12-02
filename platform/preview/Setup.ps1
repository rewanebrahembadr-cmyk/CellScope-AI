# Run from Windows PowerShell after extracting the preview ZIP.
$ErrorActionPreference = "Stop"
$platform = Split-Path -Parent $PSScriptRoot
$web = Join-Path $platform "web"
$state = Join-Path $PSScriptRoot ".preview"
$venv = Join-Path $state "venv"
$ready = Join-Path $state "ready"

function Run-Checked {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Program exited with code $LASTEXITCODE."
    }
}

try {
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    $node = Get-Command node.exe -ErrorAction SilentlyContinue
    if (-not $npm -or -not $node) {
        throw "Install Node.js 20 LTS or later from https://nodejs.org/ and open a new PowerShell window."
    }
    $nodeVersion = & $node.Source -p "process.versions.node.split('.')[0]"
    if ($LASTEXITCODE -ne 0 -or [int]$nodeVersion -lt 20) {
        throw "Node.js 20 or later is required."
    }
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    $fallback = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        $python = $launcher.Source
        $prefix = @("-3.12")
    } elseif ($fallback) {
        $python = $fallback.Source
        $prefix = @()
    } else {
        throw "Install 64-bit Python 3.12 from https://www.python.org/downloads/windows/ and open a new PowerShell window."
    }
    Run-Checked $python ($prefix + @("-c", "import sys; assert sys.version_info[:2] == (3, 12) and sys.maxsize > 2**32, 'Use 64-bit Python 3.12'"))
    New-Item -ItemType Directory -Path $state -Force | Out-Null
    if (Test-Path $ready) { Remove-Item $ready -Force }
    Run-Checked $python ($prefix + @("-m", "venv", $venv))
    $environmentPython = Join-Path $venv "Scripts/python.exe"
    $requirements = Join-Path $platform "api/requirements.txt"
    Run-Checked $environmentPython @("-m", "pip", "install", "-r", $requirements)

    Push-Location $web
    try {
        $env:CELLSCOPE_API_ORIGIN = "http://127.0.0.1:8100"
        $env:NEXT_TELEMETRY_DISABLED = "1"
        Run-Checked $npm.Source @("ci", "--no-audit", "--no-fund")
        Run-Checked $npm.Source @("run", "build")
        $standalone = Join-Path $web ".next/standalone"
        if (-not (Test-Path (Join-Path $standalone "server.js"))) {
            throw "The frontend build did not produce its standalone server."
        }
        $assets = Join-Path $standalone ".next"
        New-Item -ItemType Directory -Path $assets -Force | Out-Null
        Copy-Item -Path (Join-Path $web ".next/static") -Destination $assets -Recurse -Force
        if (Test-Path (Join-Path $web "public")) {
            Copy-Item -Path (Join-Path $web "public") -Destination $standalone -Recurse -Force
        }
    } finally {
        Pop-Location
    }
    Set-Content -Path $ready -Value "CellScope Windows preview is ready." -Encoding ascii
    Write-Host "Setup complete. Run Launch.ps1 to open the website."
} catch {
    Write-Error $_ -ErrorAction Continue
    exit 1
}
