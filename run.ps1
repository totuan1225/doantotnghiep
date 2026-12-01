# Startup script for PickleIQ
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "        Starting PickleIQ System         " -ForegroundColor Yellow
Write-Host "=========================================" -ForegroundColor Cyan

$ROOT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path

# 1. Start Backend FastAPI
Write-Host "[1/2] Starting Backend API on http://localhost:8420..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ROOT_DIR\backend'; & '.\.venv\Scripts\python.exe' -m uvicorn app.main:app --host 0.0.0.0 --port 8420 --reload"

# Wait 2 seconds for backend to initialize
Start-Sleep -Seconds 2

# 2. Start Frontend React Vite
Write-Host "[2/2] Starting Frontend Web App on http://localhost:5173..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$ROOT_DIR\frontend'; npm run dev"

Write-Host "`nAll servers started successfully!" -ForegroundColor Cyan
Write-Host "Frontend:    http://localhost:5173" -ForegroundColor White
Write-Host "Backend API: http://localhost:8420" -ForegroundColor White
Write-Host "Swagger Doc: http://localhost:8420/docs" -ForegroundColor White
