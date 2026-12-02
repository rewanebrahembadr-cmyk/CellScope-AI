# CellScope AI · Windows local preview

The preview runs the landing page, research workspace and 3D molecule
viewer on your computer. It needs no database credentials or trained model.

1. Install 64-bit [Python 3.12](https://www.python.org/downloads/windows/) and
   [Node.js 20 or later](https://nodejs.org/). Keep the Python launcher
   enabled and open a new PowerShell window after installation.
2. Download and extract the ZIP. In File Explorer, open the extracted
   platform/preview folder. Type powershell in the File Explorer address bar
   and press Enter.
3. Run setup once. Keep the terminal open until setup succeeds.

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1
   ```

4. Launch the preview. This opens your default browser once the web app
   reaches its local API.

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\Launch.ps1
   ```

The website listens on http://127.0.0.1:3000 and the API on port 8100. If
your browser does not open automatically, enter the website address. Keep
the launch window open, and press Ctrl+C to stop the servers. If a port is
occupied, close the application using that port and retry. The preview
writes startup logs under platform/preview/.preview.

On the landing page, open the research workspace, then select **Open
demonstration compound → Inspect structure**. The demo record is synthetic.
Its geometry is computed by RDKit from ethanol SMILES. The three existing
reconstruction metrics retain their team-reported provenance. No predictions,
evidence records or persistent notes are provided in preview mode.
