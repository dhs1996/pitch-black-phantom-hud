#requires -Version 5.1
<#
    One-shot build script.
    Usage: powershell -ExecutionPolicy Bypass -File .\build.ps1 [-Version 1.0.0]
    Output: dist\HUD.exe, dist\pitch-black-phantom-hud-v<version>-win-x64.zip, dist\SHA256SUMS.txt
#>
param(
    [string]$Version = "1.0.0"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Dist = Join-Path $Root "dist"
$Src = Join-Path $Root "src"
$Tools = Join-Path $Root "tools"

Write-Host "[1/5] checking toolchain"
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
if (-not $py) { throw "Python 3 not found in PATH" }

$csc = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $csc)) { $csc = Join-Path $env:WINDIR "Microsoft.NET\Framework\v4.0.30319\csc.exe" }
if (-not (Test-Path $csc)) { throw ".NET Framework 4 csc.exe not found" }

New-Item -ItemType Directory -Force -Path $Dist | Out-Null

Write-Host "[2/5] packing data/payload_v2.json"
& $py.Source (Join-Path $Src "prep_v2_payload.py")
if ($LASTEXITCODE -ne 0) { throw "prep_v2_payload.py failed" }

Write-Host "[3/5] generating src/HUD2.cs"
& $py.Source (Join-Path $Src "gen_v2.py")
if ($LASTEXITCODE -ne 0) { throw "gen_v2.py failed" }

Write-Host "[4/5] compiling HUD.exe"
$outExe = Join-Path $Dist "HUD.exe"
& $csc /nologo /target:winexe /out:"$outExe" /r:System.Windows.Forms.dll /r:System.Drawing.dll (Join-Path $Src "HUD2.cs")
if ($LASTEXITCODE -ne 0) { throw "compilation failed" }

Write-Host "[5/5] assembling release package"
$stage = Join-Path $Dist "stage"
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Force -Path $stage | Out-Null

Copy-Item $outExe $stage
Copy-Item (Join-Path $Root "README.md") $stage
Copy-Item (Join-Path $Root "LICENSE") $stage
Copy-Item (Join-Path $Root "CHANGELOG.md") $stage
Copy-Item (Join-Path $Tools "launcher.bat") (Join-Path $stage "Start HUD.bat")

$shots = Get-ChildItem (Join-Path $Root "docs") -Filter "screenshot-*.png" -ErrorAction SilentlyContinue
if ($shots) {
    $shotDir = Join-Path $stage "docs"
    New-Item -ItemType Directory -Force -Path $shotDir | Out-Null
    $shots | Copy-Item -Destination $shotDir
}

$zip = Join-Path $Dist ("pitch-black-phantom-hud-v{0}-win-x64.zip" -f $Version)
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path (Join-Path $stage "*") -DestinationPath $zip

$exeHash = (Get-FileHash $outExe -Algorithm SHA256).Hash.ToLower()
$zipHash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
@(
    "$exeHash  HUD.exe",
    "$zipHash  pitch-black-phantom-hud-v$Version-win-x64.zip"
) | Set-Content (Join-Path $Dist "SHA256SUMS.txt") -Encoding ascii

Remove-Item $stage -Recurse -Force

Write-Host ""
Write-Host "done:"
Get-ChildItem $Dist -File | Select-Object Name, @{n = "Size"; e = { "{0:N0} KB" -f ($_.Length / 1KB) } } | Format-Table -AutoSize
