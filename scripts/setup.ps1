[CmdletBinding()]
param()

# Native tools such as pip write progress to stderr. PowerShell can surface
# that as a terminating error when ErrorActionPreference is Stop, so native
# exit codes are checked explicitly below.
$ErrorActionPreference = "Continue"
$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $venvPython)) {
    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($null -eq $python) {
        throw "Python 3.11 or newer was not found on PATH."
    }

    Write-Host "Creating virtual environment in $projectRoot\.venv ..."
    & $python.Source -m venv (Join-Path $projectRoot ".venv")
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to create the virtual environment."
    }
}

& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw "Failed to upgrade pip."
}

Push-Location -LiteralPath $projectRoot
try {
    & $venvPython -m pip install -e ".[dev]"
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install project dependencies."
    }
}
finally {
    Pop-Location
}

Write-Host "Environment ready. Start the game with .\scripts\run.ps1"
