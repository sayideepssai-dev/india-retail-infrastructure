#requires -Version 5.1
# Validate project datasets; pass optional paths and flags such as --strict or --json.
Set-Location -Path (Split-Path -Parent $PSScriptRoot)

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error 'Python 3.10+ is required. Install it from https://www.python.org/downloads/ and add it to PATH.'
    exit 1
}

& python -m india_retail_infrastructure validate @args
$code = if ($null -eq $LASTEXITCODE) { 1 } else { [int]$LASTEXITCODE }
exit $code
