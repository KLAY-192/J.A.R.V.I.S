$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Project virtual environment is missing. Follow docs/STATUS.md to create it first.' }
$env:PYTHONPATH = @($PSScriptRoot, $env:PYTHONPATH) -join ';'
& $python -c "import fastapi, uvicorn, psutil, groq, google.genai, win32cred"
if ($LASTEXITCODE -ne 0) { throw 'Project Python environment is missing backend dependencies.' }
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Run PowerShell as Administrator to configure the restricted firewall rule.'
}
$ruleName = 'JARVIS-Backend-8000-Private'
Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8000 -RemoteAddress @('LocalSubnet', '100.64.0.0/10') -Profile Any | Out-Null
Write-Host ''
Write-Host 'JARVIS backend access is restricted to LAN and Tailscale ranges.' -ForegroundColor Cyan
Write-Host 'Never create a public router port-forward for TCP 8000.'
Write-Host 'PC LAN IPv4 addresses:'
Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } | Select-Object -ExpandProperty IPAddress -Unique | ForEach-Object { Write-Host ("  http://{0}:8000" -f $_) }
Write-Host ''
Write-Host 'One-time mobile pairing code (expires in five minutes):' -ForegroundColor Yellow
& $python -m backend.pairing_code
if ($LASTEXITCODE -ne 0) { throw 'Could not generate pairing code. Check Windows Credential Manager and keyring.' }
Write-Host 'Starting JARVIS API on port 8000. Keep this window open.' -ForegroundColor Green
& $python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
exit $LASTEXITCODE
