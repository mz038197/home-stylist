$ErrorActionPreference = "Stop"

Write-Host "[1/3] 啟動基礎設施 (docker compose)..." -ForegroundColor Cyan
docker compose -f infra/docker-compose.yml up -d

Write-Host "[2/3] 啟動 API (http://localhost:8000)..." -ForegroundColor Cyan
$apiCmd = 'Set-Location "' + (Resolve-Path "apps/api").Path + '"; if (Test-Path .venv\\Scripts\\activate) { . .venv\\Scripts\\activate } ; pip install -e ".[dev]"; uvicorn app.main:app --reload --port 8000'
Start-Process powershell -ArgumentList "-NoExit", "-Command", $apiCmd | Out-Null

Write-Host "[3/3] 啟動 Web (http://localhost:3000)..." -ForegroundColor Cyan
$webCmd = 'Set-Location "' + (Resolve-Path "apps/web").Path + '"; npm install; npm run dev'
Start-Process powershell -ArgumentList "-NoExit", "-Command", $webCmd | Out-Null

Write-Host "完成：已在新視窗啟動 API 與 Web。" -ForegroundColor Green
