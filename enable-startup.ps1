$ErrorActionPreference = 'Stop'
$app = Join-Path $env:LOCALAPPDATA 'Programs\JARVIS Blue Edition\JARVIS Blue Edition.exe'
if (-not (Test-Path $app)) { throw 'Install JARVIS first using JARVIS-Blue-Edition-Setup.exe.' }
Start-Process -FilePath $app -ArgumentList '--enable-autostart'
Write-Host 'JARVIS will start when you sign in to Windows.'
