#requires -Version 5.1
# Install Project 700 in editable mode with development dependencies.
$ErrorActionPreference = 'Stop'
Set-Location -Path (Split-Path -Parent $PSScriptRoot)

Write-Host 'Checking Python...'
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Error 'Python 3.10+ is required. Install it from https://www.python.org/downloads/ and add it to PATH.'
    exit 1
}

Write-Host 'Installing india-retail-infrastructure in editable mode with dev dependencies...'
python -m pip install -e ".[dev]"
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host 'Installation complete. Run .\scripts\check.ps1 to verify the project.'
