$ErrorActionPreference = "Stop"

Write-Host "[1/2] API tests..." -ForegroundColor Cyan
Set-Location "apps/api"
pytest -v

Write-Host "[2/2] Web lint..." -ForegroundColor Cyan
Set-Location "../web"
npm run lint

Write-Host "全部檢查完成。" -ForegroundColor Green
