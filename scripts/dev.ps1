Write-Host "Starting COMPETEX Sri Lanka (API :8000 + Web :3000)..." -ForegroundColor Cyan

$root = Split-Path -Parent $PSScriptRoot
$apiDir = Join-Path $root "apps\api"
$webDir = Join-Path $root "apps\web"
$pythonExe = Join-Path $apiDir ".venv\Scripts\python.exe"

if (-not (Test-Path $pythonExe)) {
    Write-Error "Backend virtual environment not found at $pythonExe. Run: python -m venv apps\api\.venv && apps\api\.venv\Scripts\pip install -r apps\api\requirements.txt"
    exit 1
}

$apiProc = Start-Process -FilePath $pythonExe -ArgumentList "-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory $apiDir -PassThru
Write-Host " -> FastAPI running at http://localhost:8000 (Swagger: http://localhost:8000/docs)" -ForegroundColor Green

try {
    Set-Location $webDir
    Write-Host " -> Next.js starting at http://localhost:3000" -ForegroundColor Green
    & npm.cmd run dev
}
finally {
    if ($apiProc -and -not $apiProc.HasExited) {
        Write-Host "Stopping FastAPI backend..." -ForegroundColor Yellow
        Stop-Process -Id $apiProc.Id -Force -ErrorAction SilentlyContinue
    }
}
