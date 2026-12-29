[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Pkg,
    [Parameter(Mandatory = $true)] [string] $Rap,
    [Parameter(Mandatory = $true)] [string] $Firmware,
    [string] $Work = 'C:\PS3toPS5\work',
    [string] $Python = 'py',
    [string] $FpkgTool,
    [string[]] $FpkgArguments,
    [switch] $Send,
    [string] $Settings = "$PSScriptRoot\..\settings\driver-san-francisco.json"
)

$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path "$PSScriptRoot\..").Path
$Main = Join-Path $Root 'src\main.py'

function Require-File([string] $Path, [string] $Label) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "$Label introuvable : $Path"
    }
}

Require-File $Pkg 'PKG PS3'
Require-File $Rap 'RAP'
Require-File $Firmware 'PS3UPDAT.PUP'
Require-File $Main 'src/main.py'
New-Item -ItemType Directory -Force -Path $Work | Out-Null

$effectiveSettings = Join-Path $Work 'settings-effective.json'
$cfg = Get-Content -LiteralPath $Settings -Raw | ConvertFrom-Json
$cfg.ps5.firmware.pup_local = (Resolve-Path -LiteralPath $Firmware).Path.Replace('\', '/')
$cfg | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $effectiveSettings -Encoding UTF8

Write-Host '== 1/3 Préparation du titre PS5 =='
& $Python $Main --settings $effectiveSettings --pkg $Pkg --rap $Rap --work $Work --ps5-title-only
if ($LASTEXITCODE -ne 0) { throw "La préparation PS5 a échoué (code $LASTEXITCODE)." }

$title = Join-Path $Work 'PS5-title'
if (-not (Test-Path -LiteralPath $title -PathType Container)) {
    $title = $Work
}

if ([string]::IsNullOrWhiteSpace($FpkgTool)) {
    Write-Warning 'Aucun outil FPKG fourni. La préparation PS5 est terminée ; création du FPKG non exécutée.'
    Write-Host "Dossier préparé : $title"
    exit 0
}

Require-File $FpkgTool 'Outil de création FPKG'
if ([string]::IsNullOrWhiteSpace($FpkgArguments)) {
    throw 'FpkgArguments est obligatoire avec FpkgTool. Utilisez {TITLE} et {OUTPUT} comme variables.'
}

$output = Join-Path $Work 'Driver-San-Francisco-NPEB00632.fpkg'
$args = @($FpkgArguments | ForEach-Object { $_.Replace('{TITLE}', $title).Replace('{OUTPUT}', $output) })
Write-Host '== 2/3 Création du FPKG avec l’outil local fourni =='
Write-Host "Outil : $FpkgTool"
Write-Host "Sortie : $output"
& $FpkgTool $args
if ($LASTEXITCODE -ne 0) { throw "La création FPKG a échoué (code $LASTEXITCODE)." }
Require-File $output 'FPKG produit'

if ($Send) {
    Write-Host '== 3/3 Envoi via PS5Upload =='
    & $Python $Main --settings $effectiveSettings --pkg $Pkg --rap $Rap --work $Work --send --fpkg $output
    if ($LASTEXITCODE -ne 0) { throw "L’envoi PS5Upload a échoué (code $LASTEXITCODE)." }
} else {
    Write-Host '== 3/3 Envoi non demandé =='
    Write-Host "FPKG prêt : $output"
}

Write-Host 'Terminé.'
