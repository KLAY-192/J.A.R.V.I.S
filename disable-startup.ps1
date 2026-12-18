$ErrorActionPreference = 'Stop'
$app = Join-Path $env:LOCALAPPDATA 'Programs\JARVIS Blue Edition\JARVIS Blue Edition.exe'
if (-not (Test-Path $app)) { throw 'Installed JARVIS executable was not found.' }
Start-Process -FilePath $app -ArgumentList '--disable-autostart'
Write-Host 'JARVIS automatic startup is disabled.'
