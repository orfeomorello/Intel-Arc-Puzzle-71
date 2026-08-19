# Build OpenCL clBitCrack for Intel Arc (no CUDA).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$slnDir = Join-Path $root "third_party\BitCrack\"
$msbuild = "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\MSBuild\Current\Bin\MSBuild.exe"
if (-not (Test-Path $msbuild)) {
    throw "MSBuild not found: $msbuild"
}
& $msbuild (Join-Path $slnDir "BitCrack.sln") `
    /m /t:clKeyFinder `
    /p:Configuration=Release `
    /p:Platform=x64 `
    /p:PlatformToolset=v143 `
    /p:WindowsTargetPlatformVersion=10.0 `
    /p:SolutionDir=$slnDir `
    /v:minimal
if ($LASTEXITCODE -ne 0) { throw "build failed: $LASTEXITCODE" }
New-Item -ItemType Directory -Force -Path (Join-Path $root "bin") | Out-Null
Copy-Item (Join-Path $slnDir "x64\Release\clBitCrack.exe") (Join-Path $root "bin\clBitCrack.exe") -Force
Write-Host "OK $($root)\bin\clBitCrack.exe"
