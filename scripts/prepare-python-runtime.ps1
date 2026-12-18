$ErrorActionPreference = 'Stop'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$runtimeRoot = Join-Path $projectRoot 'runtime\python'
$pythonZip = Join-Path $env:TEMP 'jarvis-python-3.11.9-embed-amd64.zip'
$getPip = Join-Path $env:TEMP 'jarvis-get-pip.py'
$pythonUrl = 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip'
$getPipUrl = 'https://bootstrap.pypa.io/get-pip.py'

if (Test-Path $runtimeRoot) {
    $resolvedRuntimeRoot = [System.IO.Path]::GetFullPath($runtimeRoot)
    $expectedPrefix = [System.IO.Path]::GetFullPath((Join-Path $projectRoot 'runtime')) + [System.IO.Path]::DirectorySeparatorChar
    if (-not $resolvedRuntimeRoot.StartsWith($expectedPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to replace runtime outside the project: $resolvedRuntimeRoot"
    }
    Remove-Item -LiteralPath $resolvedRuntimeRoot -Recurse -Force
}

New-Item -ItemType Directory -Path $runtimeRoot -Force | Out-Null
Write-Host 'Downloading the official Python 3.11.9 embeddable runtime...'
Invoke-WebRequest -Uri $pythonUrl -OutFile $pythonZip
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory($pythonZip, $runtimeRoot)

$pythonExe = Join-Path $runtimeRoot 'python.exe'
$pthFile = Join-Path $runtimeRoot 'python311._pth'
if (-not (Test-Path $pythonExe) -or -not (Test-Path $pthFile)) {
    throw 'The downloaded Python embeddable package is missing expected files.'
}

New-Item -ItemType Directory -Path (Join-Path $runtimeRoot 'Lib\site-packages') -Force | Out-Null
$pthLines = @(Get-Content -LiteralPath $pthFile | Where-Object { $_ -ne '#import site' -and $_ -ne 'Lib\site-packages' })
$pthLines += 'Lib\site-packages'
$pthLines += 'import site'
Set-Content -LiteralPath $pthFile -Value $pthLines -Encoding ascii

Write-Host 'Installing pip and the application backend requirements...'
Invoke-WebRequest -Uri $getPipUrl -OutFile $getPip
& $pythonExe $getPip --disable-pip-version-check --no-warn-script-location
if ($LASTEXITCODE -ne 0) { throw "get-pip.py failed with exit code $LASTEXITCODE" }

& $pythonExe -m pip install --disable-pip-version-check --no-warn-script-location -r (Join-Path $projectRoot 'backend\requirements.txt')
if ($LASTEXITCODE -ne 0) { throw "Installing backend requirements failed with exit code $LASTEXITCODE" }

Push-Location $projectRoot
try {
    & $pythonExe -c 'import fastapi, uvicorn, cv2, mediapipe, groq, google.genai, keyring, pyaudio, pycaw; print("Embedded backend runtime is ready.")'
    if ($LASTEXITCODE -ne 0) { throw "Embedded backend import check failed with exit code $LASTEXITCODE" }
}
finally {
    Pop-Location
}
