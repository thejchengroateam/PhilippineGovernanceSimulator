[CmdletBinding()]
param()

# Do not use ErrorActionPreference = Stop here: normal game logs are written
# to stderr, and Windows PowerShell would treat them as fatal errors.
$ErrorActionPreference = "Continue"
$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPython)) {
    throw "No virtual environment found. Run .\scripts\setup.ps1 first."
}

& $venvPython -m philippine_governance_simulator @args
exit $LASTEXITCODE
