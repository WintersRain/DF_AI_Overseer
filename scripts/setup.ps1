$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot

if (-not (Test-Path -LiteralPath 'config.toml')) {
    Copy-Item -LiteralPath 'config.example.toml' -Destination 'config.toml'
}

py -m pip install -e .
py -m pytest
py -m dfai doctor
