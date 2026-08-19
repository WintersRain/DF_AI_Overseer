$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$candidates = @()
if ($env:COPPERMIND_HOME) {
    $candidates += $env:COPPERMIND_HOME
}
$candidates += (Join-Path (Split-Path -Parent $projectRoot) 'coppermind')

$coppermindRoot = $null
foreach ($candidate in $candidates) {
    $resolved = [IO.Path]::GetFullPath($candidate)
    if (Test-Path -LiteralPath (Join-Path $resolved 'src\server.py')) {
        $coppermindRoot = $resolved
        break
    }
}

if (-not $coppermindRoot) {
    throw 'Coppermind was not found. Clone it beside this repository or set COPPERMIND_HOME.'
}

& py -m uv run --directory $coppermindRoot python src/server.py
exit $LASTEXITCODE
