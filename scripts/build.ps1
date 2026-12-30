[CmdletBinding()]
param()

# PyInstaller reports progress on stderr; check its exit code explicitly
# instead of relying on ErrorActionPreference for native commands.
$ErrorActionPreference = "Continue"
$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPython)) {
    throw "No virtual environment found. Run .\scripts\setup.ps1 first."
}

Push-Location -LiteralPath $projectRoot
try {
    & $venvPython -m PyInstaller --noconfirm --clean "packaging\philippine_governance_simulator.spec"
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller build failed."
    }
}
finally {
    Pop-Location
}

$executable = Join-Path $projectRoot "dist\Philippine Governance Simulator.exe"
if (-not (Test-Path -LiteralPath $executable)) {
    throw "PyInstaller reported success, but no executable was found at $executable."
}

Write-Host "Built: $executable"
