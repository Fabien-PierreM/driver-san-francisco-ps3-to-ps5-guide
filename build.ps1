# Compile l'EXE autonome avec PyInstaller (mêmes principes que le build.ps1 officiel GPL).
param(
    [string]$Python = "python.exe",
    [string]$Output = "./dist"
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

& $Python -m pip install --quiet --target build-tools PyInstaller==6.22.2 PyYAML==6.0.4 Pillow==12.3.0 pycryptodome==3.23.0
$env:PYTHONPATH = (Resolve-Path build-tools).Path

New-Item -ItemType Directory -Force dist | Out-Null
& $Python -B -m PyInstaller --noconfirm --onefile --name driver-ps5-auto-builder `
    --paths src --add-data "settings;settings" --add-data "keys;keys" `
    src/main.py 2>&1 | Tee-Object -FilePath build.log
if ($LASTEXITCODE -ne 0) { throw "PyInstaller a échoué (voir build.log)." }
Write-Host "EXE prêt : $Output/driver-ps5-auto-builder.exe"
