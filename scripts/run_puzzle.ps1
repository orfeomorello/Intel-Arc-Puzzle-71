param(
    [Parameter(Mandatory = $true)][string]$Name,
    [ValidateSet("random-blocks", "start", "end", "outward", "inward")]
    [string]$Mode = "random-blocks",
    [int]$Device = 0,
    [int]$Blocks = 256,
    [int]$Threads = 256,
    [int]$Points = 16,
    [switch]$Reset
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$hunt = Join-Path $root "tools\hunt.py"
if (-not (Test-Path $hunt)) { throw "Missing $hunt" }

$pyArgs = @(
    $hunt,
    "--name", $Name,
    "--mode", $Mode,
    "--device", $Device,
    "--blocks", $Blocks,
    "--threads", $Threads,
    "--points", $Points
)
if ($Reset) { $pyArgs += "--reset" }

Write-Host "Intel Arc Puzzle 71  mode=$Mode  name=$Name  device=$Device"
& python @pyArgs
exit $LASTEXITCODE
