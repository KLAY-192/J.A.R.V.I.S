$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path 'node_modules\electron\dist\electron.exe')) {
    throw 'Electron is not installed. Run npm install from the project folder, then try again.'
}
npm run app
