$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Project virtual environment is missing. Run the setup section in docs/STATUS.md first.' }
$env:PYTHONPATH = @($PSScriptRoot, $env:PYTHONPATH) -join ';'
$tokenBytes = New-Object byte[] 48
[System.Security.Cryptography.RandomNumberGenerator]::Fill($tokenBytes)
$env:JARVIS_DEVICE_TOKEN = [Convert]::ToBase64String($tokenBytes).TrimEnd('=').Replace('+','-').Replace('/','_')
& $python -c "import fastapi, uvicorn, psutil, groq, google.genai, win32cred"
if ($LASTEXITCODE -ne 0) { throw 'Project Python environment is missing backend dependencies.' }
Write-Host 'JARVIS backend is paired for this run. Keep this terminal open.'
& $python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
