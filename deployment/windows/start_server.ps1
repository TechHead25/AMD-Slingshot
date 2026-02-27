Param(
    [string]$Host = "0.0.0.0",
    [int]$Port = 8000,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    throw "Python venv not found at $venvPython"
}

Set-Location $projectRoot

$args = @("-m", "uvicorn", "cloud_server.app.main:app", "--host", $Host, "--port", "$Port")
if ($Reload) {
    $args += "--reload"
}

& $venvPython @args
