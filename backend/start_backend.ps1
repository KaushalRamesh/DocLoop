$ErrorActionPreference = "Stop"

Set-Location -Path $PSScriptRoot

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
  Write-Host "Creating backend virtual environment..."
  python -m venv .venv
}

# Install the lightweight runtime set needed for boot + /health.
# CrewAI is intentionally excluded here because it requires extra native build tooling on some setups.
.\.venv\Scripts\python.exe -c "import fastapi,slowapi,uvicorn" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Installing backend runtime dependencies..."
  .\.venv\Scripts\python.exe -m pip install --upgrade pip
  .\.venv\Scripts\python.exe -m pip install `
    "fastapi==0.111.0" `
    "uvicorn[standard]==0.29.0" `
    "pydantic==2.7.1" `
    "slowapi==0.1.9" `
    "bleach==6.1.0" `
    "python-jose[cryptography]==3.3.0" `
    "requests==2.31.0" `
    "python-dotenv==1.0.1" `
    "httpx==0.27.0"
}

Write-Host "Starting backend on http://127.0.0.1:8000 ..."
.\.venv\Scripts\python.exe -m uvicorn api:app --reload --host 127.0.0.1 --port 8000
