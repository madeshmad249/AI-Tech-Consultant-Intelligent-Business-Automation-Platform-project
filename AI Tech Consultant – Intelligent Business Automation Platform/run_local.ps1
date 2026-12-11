$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Setting up Python venv if missing..."
if (-not (Test-Path (Join-Path $Root ".venv\Scripts\python.exe"))) {
    python -m venv (Join-Path $Root ".venv")
    & (Join-Path $Root ".venv\Scripts\python.exe") -m pip install -r (Join-Path $Root "task1-knowledge-brain\requirements.txt") -r (Join-Path $Root "task3-meeting-to-scope\requirements.txt")
}

if (-not (Test-Path (Join-Path $Root "task2-inbox-agent\node_modules"))) {
    Push-Location (Join-Path $Root "task2-inbox-agent")
    npm install
    Pop-Location
}

$Py = Join-Path $Root ".venv\Scripts\python.exe"

Write-Host "Starting Task 1 Knowledge Brain on http://127.0.0.1:8001 ..."
Start-Process -FilePath $Py -ArgumentList "-m uvicorn main:app --host 127.0.0.1 --port 8001" -WorkingDirectory (Join-Path $Root "task1-knowledge-brain") -NoNewWindow

Write-Host "Starting Task 3 Meeting to Scope on http://127.0.0.1:8003 ..."
Start-Process -FilePath $Py -ArgumentList "-m uvicorn main:app --host 127.0.0.1 --port 8003" -WorkingDirectory (Join-Path $Root "task3-meeting-to-scope") -NoNewWindow

Write-Host "Starting Task 2 Inbox Agent & Frontend on http://localhost:3000 ..."
Push-Location (Join-Path $Root "task2-inbox-agent")
$env:TASK1_URL = "http://127.0.0.1:8001"
$env:TASK3_URL = "http://127.0.0.1:8003"
npm run dev
Pop-Location
