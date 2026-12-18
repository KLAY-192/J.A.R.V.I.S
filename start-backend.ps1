$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Project virtual environment is missing. Run the setup section in docs/STATUS.md first.' }
$env:PYTHONPATH = @($PSScriptRoot, $env:PYTHONPATH) -join ';'
& $python -c "import fastapi, uvicorn, psutil, groq, google.genai, win32cred"
if ($LASTEXITCODE -ne 0) { throw 'Project Python environment is missing backend dependencies.' }
& $python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
