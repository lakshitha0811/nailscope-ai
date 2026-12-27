$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting NailScope AI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$backendProc = Start-Process -FilePath "$Root\backend\.venv\Scripts\python.exe" `
  -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
  -WorkingDirectory "$Root\backend" `
  -PassThru

Write-Host "Starting NailScope AI Frontend on http://127.0.0.1:5173 ..." -ForegroundColor Green
try {
  Push-Location "$Root\frontend"
  npm run dev -- --host 127.0.0.1 --port 5173
} finally {
  Pop-Location
  if ($backendProc -and -not $backendProc.HasExited) {
    Stop-Process -Id $backendProc.Id -Force
  }
}
