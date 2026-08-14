$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot

Write-Host 'Starting a LIVE recorded autonomy run. Ctrl+C or create runs\<active-run>\STOP to stop.'
py -m dfai run --live
