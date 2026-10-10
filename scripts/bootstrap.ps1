param([string]$Extras = "all")
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $ProjectRoot
try {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Python 3.10+ is required" }
    $ProjectPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
    & $ProjectPython -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }
    $InstallTarget = if ($Extras) { ".[${Extras}]" } else { "." }
    & $ProjectPython -m pip install -e $InstallTarget
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed" }
    & $ProjectPython -m tools.cli init
    if ($LASTEXITCODE -ne 0) { throw "Initialization failed" }
    & $ProjectPython -m tools.cli demo
    if ($LASTEXITCODE -ne 0) { throw "Offline demo failed" }
    Write-Host 'Installed. Fill your own .env; run .venv\Scripts\lit-scout.exe doctor --online.'
} finally {
    Pop-Location
}
