[CmdletBinding()]
param(
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$ToolDir = $PSScriptRoot
$Root = Split-Path -Parent $ToolDir
$BackupRoot = Join-Path $ToolDir 'backups'
$OriginalDir = Join-Path $Root '原版PPTC备份'
$Title = Join-Path $Root 'app\portable\mods\contents\0100770008dd8000'
$Native = Join-Path $Title 'zz-native-dynamic-v1'
$Exefs = Join-Path $Native 'exefs'
$IpsName = 'FB08F1D20FD1204FE7070672777F869B00000000000000000000000000000000.ips'
$IpsPath = Join-Path $Exefs $IpsName
$SubPath = Join-Path $Exefs 'subsdk1'
$RcPath = Join-Path $Root 'host\release-candidate.json'
$PfPath = Join-Path $Root 'package-files.json'

# 从 hashes.json 读取当前原版/兼容版哈希（由 regenerate_compat.py 自动维护）
$HashesPath = Join-Path $ToolDir 'hashes.json'
if (-not (Test-Path -LiteralPath $HashesPath -PathType Leaf)) {
    throw "找不到哈希清单: $HashesPath。请先运行一键重新生成或恢复完整的 PPTC_Compat 目录。"
}
$H = Get-Content -LiteralPath $HashesPath -Raw -Encoding UTF8 | ConvertFrom-Json
$Orig = @{}
foreach ($p in $H.original.PSObject.Properties) { $Orig[$p.Name] = $p.Value.sha256 }
$Compat = @{}
foreach ($p in $H.compat.PSObject.Properties) { $Compat[$p.Name] = $p.Value.sha256 }
# 短别名，便于脚本内引用。
foreach ($m in @($Orig, $Compat)) {
    $m['ips'] = $m['main.ips']
    $m['rc'] = $m['release-candidate.json']
    $m['pf'] = $m['package-files.json']
}

function Get-Sha256 {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return '' }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Assert-Hash {
    param([string]$Path, [string]$Expected, [string]$Label)
    $actual = Get-Sha256 $Path
    if ($actual -ne $Expected) {
        throw "$Label 校验失败。`n  文件: $Path`n  期望: $Expected`n  实际: $actual"
    }
}

function Copy-Verified {
    param([string]$Source, [string]$Dest, [string]$Expected, [string]$Label)
    Assert-Hash $Source $Expected "备份 $Label"
    $dir = Split-Path -Parent $Dest
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    Copy-Item -LiteralPath $Source -Destination $Dest -Force
    Assert-Hash $Dest $Expected "还原后的 $Label"
}

Write-Host '=== MHGU-Overhaul 一键还原原版 PPTC 文件 ===' -ForegroundColor Cyan

$running = @(Get-Process -Name 'Ryujinx.Ava' -ErrorAction SilentlyContinue)
if ($running.Count -gt 0) {
    throw '检测到 Ryujinx 正在运行。请先完全退出游戏（包括可能残留的启动器窗口），再运行本脚本。'
}

# 先校验 原版PPTC备份 里的四个文件
Assert-Hash (Join-Path $OriginalDir 'subsdk1') $Orig.subsdk1 '原版备份 subsdk1'
Assert-Hash (Join-Path $OriginalDir 'main.ips') $Orig.ips '原版备份 main.ips'
Assert-Hash (Join-Path $OriginalDir 'release-candidate.json') $Orig.rc '原版备份 release-candidate.json'
Assert-Hash (Join-Path $OriginalDir 'package-files.json') $Orig.pf '原版备份 package-files.json'

$current = @{
    subsdk1 = (Get-Sha256 $SubPath)
    ips     = (Get-Sha256 $IpsPath)
    rc      = (Get-Sha256 $RcPath)
    pf      = (Get-Sha256 $PfPath)
}
$isOriginal = ($current.subsdk1 -eq $Orig.subsdk1) -and ($current.ips -eq $Orig.ips) -and ($current.rc -eq $Orig.rc) -and ($current.pf -eq $Orig.pf)
$isCompat = ($current.subsdk1 -eq $Compat.subsdk1) -and ($current.ips -eq $Compat.ips) -and ($current.rc -eq $Compat.rc) -and ($current.pf -eq $Compat.pf)

if ($isOriginal) {
    Write-Host '当前已经是原版 Overhaul 文件（4 个文件校验通过），无需还原。' -ForegroundColor Green
    exit 0
}
if (-not $isCompat -and -not $Force) {
    Write-Host '当前 4 个文件既不匹配原版，也不匹配本工具生成的兼容版。' -ForegroundColor Yellow
    Write-Host '这通常意味着 Overhaul 已经更新；直接还原成旧原版会覆盖更新。' -ForegroundColor Yellow
    throw '当前 Overhaul 版本不匹配，已中止。如确认要强制还原，请用 -Force 运行。'
}
if ($Force -and -not $isCompat) {
    Write-Host '[警告] 使用 -Force：当前文件与记录不符，仍将覆盖为原版备份。' -ForegroundColor Yellow
}

$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$BackupDir = Join-Path $BackupRoot ("restore_$stamp")
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
Copy-Item -LiteralPath $SubPath -Destination (Join-Path $BackupDir 'subsdk1') -Force -ErrorAction SilentlyContinue
Copy-Item -LiteralPath $IpsPath -Destination (Join-Path $BackupDir 'main.ips') -Force -ErrorAction SilentlyContinue
Copy-Item -LiteralPath $RcPath -Destination (Join-Path $BackupDir 'release-candidate.json') -Force -ErrorAction SilentlyContinue
Copy-Item -LiteralPath $PfPath -Destination (Join-Path $BackupDir 'package-files.json') -Force -ErrorAction SilentlyContinue
Write-Host "已备份当前文件到: $BackupDir"

# 先写 subsdk1 再写 IPS，避免出现 IPS 指向旧/缺失 subsdk1 的中间状态
Copy-Verified (Join-Path $OriginalDir 'subsdk1') $SubPath $Orig.subsdk1 'subsdk1'
Copy-Verified (Join-Path $OriginalDir 'main.ips') $IpsPath $Orig.ips 'main IPS'
Copy-Verified (Join-Path $OriginalDir 'release-candidate.json') $RcPath $Orig.rc 'host\release-candidate.json'
Copy-Verified (Join-Path $OriginalDir 'package-files.json') $PfPath $Orig.pf 'package-files.json'

Write-Host ''
Write-Host '完成：原版 Overhaul 的 4 个 PPTC 相关文件已还原。' -ForegroundColor Green
Write-Host '说明：本脚本只还原这 4 个 Overhaul 文件；mhgu_damage_hud.nro、free_transmog.nro 及 cheat 未被改动。'
Write-Host '现在可以运行 启动游戏.cmd（PPTC 会按原版 exefs/IPS 重建或使用对应缓存）。'
