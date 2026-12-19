[CmdletBinding()]
param(
    [switch]$NoCheat,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$ToolDir = $PSScriptRoot
$Root = Split-Path -Parent $ToolDir
$Payload = Join-Path $ToolDir 'compat_payload'
$BackupRoot = Join-Path $ToolDir 'backups'
$Title = Join-Path $Root 'app\portable\mods\contents\0100770008dd8000'
$Native = Join-Path $Title 'zz-native-dynamic-v1'
$Exefs = Join-Path $Native 'exefs'
$Plugins = Join-Path $Native 'romfs\nativeNX\plugins'
$Cheats = Join-Path $Title 'cheats'
$IpsName = 'FB08F1D20FD1204FE7070672777F869B00000000000000000000000000000000.ips'
$IpsPath = Join-Path $Exefs $IpsName
$SubPath = Join-Path $Exefs 'subsdk1'
$RcPath = Join-Path $Root 'host\release-candidate.json'
$PfPath = Join-Path $Root 'package-files.json'
$CheatName = '道具箱 按住L=装备箱 按住R=随从装备箱 不按=原版道具箱 v2'
# Free-Transmog 必须排在 mhgu_runtime_probe.nro 之后加载：
# runtime_probe 的 MHGU_ITEM_A 会先安装 0x3e0db8(character) / 0x8776fc(read_request) /
# 0x8778cc(read_worker) 等挂点；若 Free-Transmog 先加载并先挂钩 0x3e0db8，
# MHGU_ITEM_A 的 prewrite 检查会失败并退出，导致道具箱相关 Overhaul 功能失效。
$FtInstallName = 'zz_free_transmog.nro'
$FtLegacyNames = @('free_transmog.nro', 'free_transmog.nro.off', 'zz_free_transmog.nro.off')

# 从 hashes.json 读取当前原版/兼容版/插件哈希（由 regenerate_compat.py 自动维护）
$HashesPath = Join-Path $ToolDir 'hashes.json'
if (-not (Test-Path -LiteralPath $HashesPath -PathType Leaf)) {
    throw "找不到哈希清单: $HashesPath。请先运行一键重新生成或恢复完整的 PPTC_Compat 目录。"
}
$H = Get-Content -LiteralPath $HashesPath -Raw -Encoding UTF8 | ConvertFrom-Json
$Orig = @{}
foreach ($p in $H.original.PSObject.Properties) { $Orig[$p.Name] = $p.Value.sha256 }
$Compat = @{}
foreach ($p in $H.compat.PSObject.Properties) { $Compat[$p.Name] = $p.Value.sha256 }
$PluginHashes = @{}
foreach ($p in $H.plugins.PSObject.Properties) { $PluginHashes[$p.Name] = $p.Value.sha256 }
$PayloadHashes = @{}
foreach ($k in $Compat.Keys) { $PayloadHashes[$k] = $Compat[$k] }
foreach ($k in $PluginHashes.Keys) { $PayloadHashes[$k] = $PluginHashes[$k] }
# 短别名，便于脚本内引用；不参与 payload 文件名校验。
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
    Assert-Hash $Source $Expected "载荷 $Label"
    $dir = Split-Path -Parent $Dest
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    Copy-Item -LiteralPath $Source -Destination $Dest -Force
    Assert-Hash $Dest $Expected "部署后的 $Label"
}

function Backup-File {
    param([string]$Path, [string]$Name)
    if (Test-Path -LiteralPath $Path -PathType Leaf) {
        Copy-Item -LiteralPath $Path -Destination (Join-Path $BackupDir $Name) -Force
    }
}

Write-Host '=== MHGU-Overhaul PPTC 兼容一键启用 ===' -ForegroundColor Cyan

$running = @(Get-Process -Name 'Ryujinx.Ava' -ErrorAction SilentlyContinue)
if ($running.Count -gt 0) {
    throw '检测到 Ryujinx 正在运行。请先完全退出游戏（包括可能残留的启动器窗口），再运行本脚本。'
}

foreach ($name in $PayloadHashes.Keys) {
    Assert-Hash (Join-Path $Payload $name) $PayloadHashes[$name] "compat_payload\$name"
}

$current = @{
    subsdk1 = (Get-Sha256 $SubPath)
    ips     = (Get-Sha256 $IpsPath)
    rc      = (Get-Sha256 $RcPath)
    pf      = (Get-Sha256 $PfPath)
}
$isOriginal = ($current.subsdk1 -eq $Orig.subsdk1) -and ($current.ips -eq $Orig.ips) -and ($current.rc -eq $Orig.rc) -and ($current.pf -eq $Orig.pf)
$isCompat = ($current.subsdk1 -eq $Compat.subsdk1) -and ($current.ips -eq $Compat.ips) -and ($current.rc -eq $Compat.rc) -and ($current.pf -eq $Compat.pf)

if (-not $isOriginal -and -not $isCompat -and -not $Force) {
    Write-Host '当前 4 个 PPTC 相关文件既不匹配已记录的原版，也不匹配兼容版。' -ForegroundColor Yellow
    Write-Host '这通常意味着 Overhaul 已更新或文件被其他程序改动。不要直接覆盖：需要针对新版本重新生成 trampoline。' -ForegroundColor Yellow
    throw '当前 Overhaul 版本不匹配，已中止。'
}
if ($Force -and -not $isOriginal -and -not $isCompat) {
    Write-Host '[警告] 使用 -Force 强制覆盖未知版本文件；原文件会备份到 backups。' -ForegroundColor Yellow
}

$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$BackupDir = Join-Path $BackupRoot ("apply_$stamp")
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
Backup-File $SubPath 'subsdk1'
Backup-File $IpsPath 'main.ips'
Backup-File $RcPath 'release-candidate.json'
Backup-File $PfPath 'package-files.json'
Backup-File (Join-Path $Plugins 'mhgu_damage_hud.nro') 'mhgu_damage_hud.before.nro'
Backup-File (Join-Path $Plugins 'free_transmog.nro') 'free_transmog.before.nro'
Backup-File (Join-Path $Plugins 'zz_free_transmog.nro') 'zz_free_transmog.before.nro'
Backup-File (Join-Path $Plugins 'free_transmog.nro.off') 'free_transmog.off.before.nro'
Backup-File (Join-Path $Cheats 'FB08F1D20FD1204F.txt') 'cheat.before.txt'
Backup-File (Join-Path $Cheats 'enabled.txt') 'enabled.before.txt'
Write-Host "已备份当前文件到: $BackupDir"

Copy-Verified (Join-Path $Payload 'subsdk1') $SubPath $Compat.subsdk1 'subsdk1'
Copy-Verified (Join-Path $Payload 'main.ips') $IpsPath $Compat.ips 'main IPS'
Copy-Verified (Join-Path $Payload 'release-candidate.json') $RcPath $Compat.rc 'host\release-candidate.json'
Copy-Verified (Join-Path $Payload 'package-files.json') $PfPath $Compat.pf 'package-files.json'
Copy-Verified (Join-Path $Payload 'mhgu_damage_hud.nro') (Join-Path $Plugins 'mhgu_damage_hud.nro') $PayloadHashes['mhgu_damage_hud.nro'] 'mhgu_damage_hud.nro'
$ftDest = Join-Path $Plugins $FtInstallName
Copy-Verified (Join-Path $Payload 'free_transmog.nro') $ftDest $PayloadHashes['free_transmog.nro'] "Free-Transmog NRO（$FtInstallName）"
foreach ($legacyName in $FtLegacyNames) {
    $legacyPath = Join-Path $Plugins $legacyName
    if (Test-Path -LiteralPath $legacyPath -PathType Leaf) {
        Remove-Item -LiteralPath $legacyPath -Force
        Write-Host "已移除旧加载名: $legacyName（Free-Transmog 统一使用 $FtInstallName）"
    }
}
Write-Host "已部署：subsdk1、main IPS、两个校验清单、HUD 兼容 NRO、Free-Transmog NRO（安装名 $FtInstallName，排在 runtime_probe 之后）。"

if (-not $NoCheat) {
    $cheatFile = Join-Path $Cheats 'FB08F1D20FD1204F.txt'
    $enabledFile = Join-Path $Cheats 'enabled.txt'
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    if (-not (Test-Path -LiteralPath $cheatFile)) {
        throw "找不到 cheat 文件: $cheatFile"
    }
    $block = (Get-Content -LiteralPath (Join-Path $Payload 'cheat_itembox_three_state_v2.txt') -Raw -Encoding UTF8).Trim()
    $text = [System.IO.File]::ReadAllText($cheatFile)
    if ($text.IndexOf("[$CheatName]") -lt 0) {
        $newText = $text.TrimEnd() + "`r`n`r`n" + $block + "`r`n"
        [System.IO.File]::WriteAllText($cheatFile, $newText, $utf8NoBom)
        Write-Host '已追加道具箱三态金手指。'
    } else {
        Write-Host '道具箱三态金手指已存在，跳过追加。'
    }
    $etext = ''
    if (Test-Path -LiteralPath $enabledFile) { $etext = [System.IO.File]::ReadAllText($enabledFile) }
    $line = "FB08F1D20FD1204F-<$CheatName Cheat>"
    if ($etext.IndexOf($line) -lt 0) {
        $newE = $etext.TrimEnd() + "`r`n" + $line + "`r`n"
        [System.IO.File]::WriteAllText($enabledFile, $newE, $utf8NoBom)
        Write-Host '已在 enabled.txt 启用道具箱三态金手指。'
    } else {
        Write-Host 'enabled.txt 已包含道具箱三态金手指。'
    }
} else {
    Write-Host '已按 -NoCheat 跳过道具箱三态金手指。'
}

Write-Host ''
Write-Host '完成：MHGU-Overhaul 已应用 HUD + Free-Transmog 的 PPTC 兼容文件。' -ForegroundColor Green
Write-Host '现在可以运行 启动游戏.cmd；首次启动会按新的 exefs/IPS 自动建立新的 PPTC 缓存。'
