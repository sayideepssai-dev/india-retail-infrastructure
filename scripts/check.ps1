#requires -Version 5.1
# Run the full local verification suite: tests, schema check and data validation.
$ErrorActionPreference = 'Continue'
Set-Location -Path (Split-Path -Parent $PSScriptRoot)

$commands = @(
    @('python', '-m', 'pytest'),
    @('python', '-m', 'india_retail_infrastructure', 'check-schemas'),
    @('python', '-m', 'india_retail_infrastructure', 'validate')
)

foreach ($cmd in $commands) {
    if (-not (Get-Command $cmd[0] -ErrorAction SilentlyContinue)) {
        Write-Error "Required command '$($cmd[0])' was not found on PATH."
        exit 1
    }
    $arguments = @($cmd[1..($cmd.Length - 1)])
    Write-Host "Running: $($cmd[0]) $($arguments -join ' ')"
    & $cmd[0] @arguments
    if ($LASTEXITCODE -ne 0) {
        $code = if ($null -eq $LASTEXITCODE) { 1 } else { [int]$LASTEXITCODE }
        Write-Error "Command failed with exit code $code"
        exit $code
    }
}

Write-Host 'All checks passed.'
