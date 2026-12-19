# Build all Python modules and run safe, content-free validation before packaging.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$python = if (Test-Path '.venv/Scripts/python.exe') { '.venv/Scripts/python.exe' } else { 'python' }
& $python -m compileall -q src
if ($LASTEXITCODE -ne 0) { throw 'Python syntax validation failed.' }
& $python -m json.tool settings/driver-san-francisco.json | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Settings JSON is invalid.' }
Write-Host 'Syntax and JSON validation passed.'
