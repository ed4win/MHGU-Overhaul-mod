# MHGU-Overhaul PPTC 兼容工具（HUD + Free-Transmog）

本目录是随 `MHGU-Overhaul` 一起迁移的自包含工具包，用于：

- 一键**还原**原版 Overhaul 的 4 个 PPTC 相关文件；
- 一键**启用** `mhgu_damage_hud.nro` 与 `free_transmog.nro`（NS 版，已打 0x3E0DB8 hook 跳过补丁，安装为 `zz_free_transmog.nro`）在 PPTC 开启下的兼容。

脚本全部使用 `%~dp0` / `$PSScriptRoot` 相对路径，**复制整个 `MHGU-Overhaul` 文件夹到另一台电脑后可直接使用**，不依赖 `D:` 盘或 `F:` 盘符。

## 一键脚本（在 `MHGU-Overhaul` 根目录）

| 脚本 | 作用 |
|---|---|
| `一键还原原版Overhaul文件.cmd` | 从 `原版PPTC备份\` 还原 4 个原版 Overhaul 文件 |
| `一键启用显伤吸血与自由幻化兼容.cmd` | 部署兼容版 4 个文件 + 兼容版 HUD NRO + Free-Transmog 兼容 NRO（`zz_free_transmog.nro`）+ 配套道具箱金手指 |
| `一键重新生成PPTC兼容.cmd` | **Overhaul 更新后使用**：按新版重新生成 trampoline、备份、载荷、哈希，并自动应用兼容 |
| `restore_original.cmd` / `apply_compat.cmd` / `regenerate_compat.cmd` | 上述三个脚本的英文文件名别名，内容相同 |

使用前**必须完全退出游戏和启动器**；脚本检测到 `Ryujinx.Ava` 进程会中止并提示。

也可以直接调用 PowerShell（可选高级参数）：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\PPTC_Compat\apply_compat.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\PPTC_Compat\apply_compat.ps1 -NoCheat   # 不安装道具箱金手指
powershell -NoProfile -ExecutionPolicy Bypass -File .\PPTC_Compat\apply_compat.ps1 -Force     # 强制覆盖未知版本（不推荐）
powershell -NoProfile -ExecutionPolicy Bypass -File .\PPTC_Compat\restore_original.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\PPTC_Compat\restore_original.ps1 -Force # 覆盖未知版本（不推荐）

# Overhaul 更新后重新生成（默认自动应用；可加 --generate-only 只生成不改当前文件）
.\python\python.exe -X utf8 .\PPTC_Compat\regenerate_compat.py
.\python\python.exe -X utf8 .\PPTC_Compat\regenerate_compat.py --generate-only
.\python\python.exe -X utf8 .\PPTC_Compat\regenerate_compat.py --no-cheat
.\python\python.exe -X utf8 .\PPTC_Compat\regenerate_compat.py --main-text path\to\new_main_text.bin
```

## 目录结构

```text
MHGU-Overhaul\
├─ 一键还原原版Overhaul文件.cmd
├─ 一键启用显伤吸血与自由幻化兼容.cmd
├─ 一键重新生成PPTC兼容.cmd
├─ restore_original.cmd / apply_compat.cmd / regenerate_compat.cmd
├─ 原版PPTC备份\                      ← 与当前基线对应的 4 个原版文件（重新生成时自动更新）
│   ├─ subsdk1
│   ├─ main.ips
│   ├─ release-candidate.json
│   ├─ package-files.json
│   ├─ README.txt
│   └─ SHA256SUMS.txt
└─ PPTC_Compat\
    ├─ apply_compat.ps1
    ├─ restore_original.ps1
    ├─ regenerate_compat.py          ← 重新生成 trampoline / 清单 / 载荷 / 哈希
    ├─ patch_free_transmog_no_3e0db8.py ← 生成跳过 0x3E0DB8 hook 的 Free-Transmog 兼容 NRO
    ├─ hashes.json                   ← 脚本实际读取的哈希清单（自动更新）
    ├─ HASHES.md                     ← 人可读的哈希与 stub 清单（自动生成）
    ├─ reference\
    │   └─ main_text.bin             ← 游戏 1.4.0 的 main text（校验目标 prologue 用）
    ├─ compat_payload\               ← 兼容版文件载荷（全部带哈希校验）
    │   ├─ subsdk1
    │   ├─ main.ips
    │   ├─ release-candidate.json
    │   ├─ package-files.json
    │   ├─ mhgu_damage_hud.nro
    │   ├─ free_transmog.nro         ← 已打 0x3E0DB8 hook 跳过补丁（安装为 zz_free_transmog.nro）
    │   └─ cheat_itembox_three_state_v2.txt
    ├─ backups\                      ← 每次运行脚本自动生成的时间戳备份
    ├─ HUD-PPTC预加载修复说明.md
    ├─ Free-Transmog-PPTC预加载说明.md
    └─ README.md
```

## 四个文件分别放回哪里

| `原版PPTC备份\` 中文件 | 还原目标（相对 Overhaul 根） |
|---|---|
| `subsdk1` | `app\portable\mods\contents\0100770008dd8000\zz-native-dynamic-v1\exefs\subsdk1` |
| `main.ips` | `app\portable\mods\contents\0100770008dd8000\zz-native-dynamic-v1\exefs\FB08F1D20FD1204FE7070672777F869B00000000000000000000000000000000.ips` |
| `release-candidate.json` | `host\release-candidate.json` |
| `package-files.json` | `package-files.json` |

兼容版同样覆盖这四个目标；另外：

| `compat_payload\` 中文件 | 部署目标 |
|---|---|
| `mhgu_damage_hud.nro` | `...\zz-native-dynamic-v1\romfs\nativeNX\plugins\mhgu_damage_hud.nro` |
| `free_transmog.nro`（已打补丁） | `...\zz-native-dynamic-v1\romfs\nativeNX\plugins\zz_free_transmog.nro`（必须排在 `mhgu_runtime_probe.nro` 之后；旧 `free_transmog.nro` / `.off` 会被清理） |
| 道具箱金手指（脚本合并，不整文件覆盖） | `...\0100770008dd8000\cheats\FB08F1D20FD1204F.txt` 与 `enabled.txt` |

## 哈希清单

脚本实际读取 `PPTC_Compat\hashes.json`；人可读汇总见 `PPTC_Compat\HASHES.md`。两者由 `regenerate_compat.py` 每次自动更新，因此 Overhaul 更新后不需要手改脚本里的哈希。

当前基线（2026-12-19 最近一次生成）关键值：

- 原版：
  - `subsdk1` `7cc0b2ea…f3761cb2`
  - `main.ips` `8a0a029e…de42c02`
  - `release-candidate.json` `188d9874…225c88e`
  - `package-files.json` `4614d046…5771d411`
- 兼容版：
  - `subsdk1` `4da3d314…d282626`
  - `main.ips` `ded31b14…bfb1f908`
  - `release-candidate.json` `8b4ddbaa…ee13b097`
  - `package-files.json` `1deb25332ee1ce7f0416a5f3921b18fc54204ec514bad5fbc487af5c11763830`
- 插件载荷：
  - `mhgu_damage_hud.nro` `69735aef…b197acd7cb`
  - `free_transmog.nro`（compat_payload 中的补丁版）`8736b048…5f91a2828ce`
  - 原始未打补丁的 Free-Transmog NRO：`c34650ff…42349f594`（保留在备份；不要直接用于 Overhaul）
  - `cheat_itembox_three_state_v2.txt` `70bf2823…44f3900f`

> 注意：`package-files.json` 里也记录了 `host/release-candidate.json` 的哈希；重新生成时会同步更新该条目，因此兼容版 `package-files.json` 的哈希会随基线变化。

## 行为说明

### 一键启用 compat

1. 校验 `compat_payload\` 里的所有文件哈希，损坏/混入其他版本会中止。
2. 检查 Overhaul 当前 4 个文件：
   - 全等于**原版哈希** → 正常应用；
   - 全等于**兼容版哈希** → 仍可重复运行（刷新插件/cheat，幂等）；
   - 其他 → 中止，提示 Overhaul 已更新或文件被改动，**不会盲目覆盖**。
3. 自动备份当前 4 个文件、当前 HUD / Free-Transmog NRO（含旧加载名）、cheat 文件到 `PPTC_Compat\backups\apply_<时间戳>\`。
4. 按顺序部署：`subsdk1` → 主 IPS → 两个清单 → HUD NRO → Free-Transmog 补丁 NRO（安装名 `zz_free_transmog.nro`）；同时移除 `free_transmog.nro`、`free_transmog.nro.off`、`zz_free_transmog.nro.off`，避免重复加载或旧加载顺序。
5. 合并道具箱三态金手指并确保其出现在 `enabled.txt`（不会重复追加；已有自定义 cheat 保留）。
6. 不改动 `lifesteal.ini`、`attack_damage_display.ini` 或 `Config.json`。
7. 不主动删除 PPTC 缓存；新的 `subsdk1`/IPS 会改变 PPTC profile 哈希，Ryujinx 会自动建立/加载对应缓存。

### 一键还原原版 Overhaul 文件

1. 校验 `原版PPTC备份\` 四文件哈希。
2. 检查当前 4 个文件：若已经是原版则直接结束；若为兼容版则正常还原；若都不匹配则中止（`-Force` 才会覆盖）。
3. 自动备份当前 4 个文件到 `PPTC_Compat\backups\restore_<时间戳>\`。
4. 按 `subsdk1` → 主 IPS → 清单顺序写回原版。
5. **只还原这 4 个 Overhaul 文件**；`mhgu_damage_hud.nro`、`zz_free_transmog.nro`、cheat、`lifesteal.ini` 不会被本脚本还原/删除。这样不会误删你自选的插件；如需连插件一起回原版，可手动换回原版 `mhgu_damage_hud.nro`，并删除 `zz_free_transmog.nro`（含 `.off`）、`enabled.txt` 中对应的道具箱三态条目（本工具不负责插件还原，因为备份范围明确限定为 4 个 Overhaul 文件）。

### Free-Transmog 与 Overhaul 加工屋的 0x3E0DB8 冲突（2026-12-19 修复）

**现象**：同时启用 Free-Transmog 时，Overhaul 加工屋只显示原版 4 行（生产武器/生产防具/装备强化/装饰品），缺少 Overhaul 扩展的 **装备扩孔** 与 **工具升级**；把 `free_transmog.nro` 改名禁用后 6 行恢复。

**根因**：

- Overhaul 的 `mhgu_runtime_probe.nro` 通过 `MHGU_ITEM_A` 在 `main+0x3E0DB8`（character）安装自己的观察 Hook，并要求调用者 `lr == main+0x3E25A8`（`restore_caller_offset`）。
- Free-Transmog 的 `load_character` Hook 也挂在 `0x3E0DB8`。即使先让 runtime_probe 安装、再让 Free-Transmog 链式挂上，进入 Overhaul hook 的调用者也会变成 Free-Transmog 的 detour 地址；Overhaul 日志变为 `character_non_restore_caller`（actor=0 / slot=-1），不再完成角色绑定，扩展加工屋的 `native_smith_entry_ready rows=6` 不触发。
- 只调整加载顺序（把 FT 改名为 `zz_free_transmog.nro`）能修复 `MHGU_ITEM_A unavailable entry=0x3e0db8`（11 个挂点全装），但仍无法修复上述调用者问题。

**修复**：

1. Free-Transmog NS 构建的 `forge_onInit` 实际有 **17 个 Hook 目标**；其中 `0x3E0DB8` 与 `0x6F1AE8` 已由 Overhaul 预加载，NS 构建本身也**没有注册** `0x6F1AE8` 的安装调用（Overhaul 预加载该入口）。
2. 对 Free-Transmog NRO 打一个单指令补丁：把 `forge_onInit` 中注册 `0x3E0DB8` Hook 的 `bl 0x230e8`（文件偏移 `0xF490`，原字节 `14 4f 00 eb`）改成 NOP（`00 00 a0 e1`）。`0x3E1208` 的 `copy_saved_equipment` Hook、兼容性探测及其余 Hook 全部保留。
3. 安装名改为 `zz_free_transmog.nro`，让 Free-Transmog 排在 `mhgu_runtime_probe.nro` 之后加载（双保险；并清理旧 `free_transmog.nro` / `.off`）。

**结果**（run `20261219T011223777266Z-085e47d8`，PPTC 开启、已加载缓存）：

- `zz_free_transmog.nro` 加载成功；`native smithy and item box appearance hooks ready`。
- `MHGU_ITEM_A` 11 个挂点全部安装；`0x3e0db8` 事件恢复为 `character_box_equal_not_save`（caller=0x3e25a8，actor=6，slot=1）。
- `MHGU_WORKSHOP event=native_smith_entry_ready ok=true ... rows=6` → `native_ui_opened service=expansion`：6 行扩展加工屋菜单（含 **装备扩孔**、**工具升级**）正常打开。
- Free-Transmog 道具箱外观菜单仍可打开并保存（`opened native item box appearance menu`、`saved category 13 selection 32831`）；`loaded appearance profile 6` 仍自动发生。
- 截图证据：`docs/evidence/smithy_ft_on_only4rows.png`（修复前）、`docs/evidence/smithy_normal_6rows.png`（6 行正常）、`docs/evidence/smithy_patched_ft_6rows.webp`（补丁后 FT 启用时 6 行恢复）与 `docs/evidence/smithy_patched_ft_6rows_log.txt`（对应日志）。

**副作用/说明**：

- 被跳过的仅是 Free-Transmog 在 `0x3E0DB8` 的 `load_character` 后置逻辑（旧存档迁移标记 `observe_legacy_owner` 及角色加载后立即 load profile）。实测在进入加工屋/道具箱外观菜单时仍能加载当前槽位外观配置（`loaded appearance profile 6` + 菜单可用）；如后续发现某些存档不再自动套用外观，可再评估把加载逻辑迁移到其他 Hook，而不是重新挂回 `0x3E0DB8`。
- 补丁脚本：`PPTC_Compat\patch_free_transmog_no_3e0db8.py`，可从原始未打补丁 NRO（SHA-256 `c34650ff…`）复现补丁版（SHA-256 `8736b048…`）。
- 六个 `.cmd` / `apply_compat.ps1` / `regenerate_compat.py` 已统一以 `zz_free_transmog.nro` 安装并校验补丁版哈希；不会再装回原始未补丁版。

## 一键重新生成（Overhaul 更新后）

### 使用时机

当你用新版 Overhaul 覆盖更新后，`subsdk1`、主 IPS、`release-candidate.json`、`package-files.json` 都已变成**新版原版文件**（4 个文件不再等于 `hashes.json` 里的旧 original / 旧 compat），此时运行：

- 根目录 `一键重新生成PPTC兼容.cmd`（英文别名 `regenerate_compat.cmd`）
- 或 `python.exe -X utf8 PPTC_Compat\regenerate_compat.py`

**不要**在旧兼容版仍生效时直接运行；脚本检测到当前 4 文件仍等于旧 compat 会中止并提示先升级或先还原。

### 它做了什么

1. 检查游戏未运行。
2. 校验当前 Overhaul 文件是一份**自洽的原版基线**：
   - `release-candidate.json` 的 `preload.sha256` 与 `pptc_compat.files` 对应当前主 IPS / `subsdk1`；
   - `package-files.json` 中 `subsdk1`、主 IPS、`host/release-candidate.json` 条目对应当前文件；
   - 否则中止，避免把旧 trampoline 写入不认识的新版。
3. 用 `reference\main_text.bin` 校验 **19 个目标函数**（HUD 2 个 + Free-Transmog 17 个）的原始 prologue 是否仍与游戏版本一致。
   - 若游戏本体/标题版本更新导致 prologue 不同，会列出不一致并中止；此时需要新的 main 文本与新的目标偏移表（可用 `--main-text` 传入新文本，偏移表在 `regenerate_compat.py` 的 `HUD_TARGETS` / `FT_TARGETS` 中维护）。
4. 解析新版 `subsdk1` 的 NSO 头与 text 段：
   - 从 text 末尾（最后一个非零字节后按 0x20 对齐）寻找可用代码洞；
   - 空间不足会中止，不会覆盖已有代码。
5. 动态判断目标是否已被新版 Overhaul 预加载：
   - 如果目标入口已有合法的 8 字节 `ldr pc` preload trampoline（指向新版 `subsdk1` 且 stub 能正确跳回 `main+target+8`），则**跳过**；
   - 当前旧版中 `0x3E0DB8`、`0x6F1AE8` 会被跳过；如果新版 Overhaul 自己新增了 HUD/Free-Transmog 入口预加载，也会自动跳过；
   - 如果目标被以其他方式修改/覆盖，则中止，不会叠加错误补丁。
6. 为剩余目标追加 stub（原始前 8 字节 + `ldr pc` 跳回）、更新 NSO TextHash、追加 IPS 入口补丁。
7. 更新 `release-candidate.json` 与 `package-files.json`（包括 `package-files` 中 `host/release-candidate.json` 的条目）。
8. 备份当前状态到 `PPTC_Compat\backups\regenerate_<时间戳>\`（原 4 文件、旧原版备份、旧载荷、插件/cheat）。
9. 更新：
   - `原版PPTC备份\`（新版原版 4 文件 + README + SHA256SUMS）；
   - `PPTC_Compat\compat_payload\`（新版兼容 4 文件，插件载荷不变）；
   - `PPTC_Compat\hashes.json`、`HASHES.md`（还原/启用脚本随之使用新哈希）；
   - `HASHES.md` 可查看本次跳过了哪些、新增了哪些 stub。
10. 默认**立即应用**新兼容版到当前 Overhaul（可用 `--generate-only` 只生成不应用）。
11. 不删除旧 PPTC 缓存；新的 exefs/IPS 会改变 PPTC profile 哈希，Ryujinx 自动建立新缓存。

### 升级流程建议

1. 先关闭游戏。
2. 用新版 Overhaul 覆盖/更新当前目录（保留 `PPTC_Compat\`、`原版PPTC备份\` 和根目录三个 `.cmd`；如果新版是整包覆盖，把这些先另存再合并回来）。
3. 运行 `一键重新生成PPTC兼容.cmd`。
4. 看到“完成”后启动 `启动游戏.cmd`；首次会重建 PPTC 缓存。

### 已验证的回归

在本机当前版本上执行了完整回归：

- 先一键还原到原版（4 文件哈希恢复为 `7cc0…/8a0a…/188d…/4614…`）；
- 运行 `regenerate_compat.py`（包括通过 `regenerate_compat.cmd` 包装脚本）：
   - 共 19 目标，跳过已有预加载的 `0x3E0DB8`、`0x6F1AE8`，新增 17 个 stub（从 `0x2FC0` 开始）；
  - 生成的 `subsdk1` / `main.ips` 与先前手工构建完全一致（`4da3…` / `ded3…`）；
  - RC 一致（`8b4d…`）；`package-files.json` 因同步更新 RC 条目而得到新的规范哈希（`1deb…`）；
- 在“已兼容”状态再次运行重新生成：脚本按设计中止（退出码 2），不修改文件。
- 重新生成后，一键还原、一键启用脚本继续正常工作（它们读取新的 `hashes.json`）。

## 注意：Overhaul 包裹修复/升级校验

`host\tools\recipient_signatures.py` 的发布版 allowlist 未加入本次定制文件哈希。正常启动不受影响；但如果使用 Overhaul 的安装/升级/包裹修复功能，它可能把当前 `subsdk1`/IPS 视为“非发布版”而拒绝覆盖。需要时：

- 先运行还原脚本恢复 4 个原版文件，再执行 Overhaul 自己的修复/升级；
- 升级完成后再判断是否需要重新制作/应用兼容。

## 验证摘要

- HUD：PPTC 缓存加载/重建后仍出现伤害数字（36/28/10/19/15、10/15）与 `[lifesteal] first hit` / `settle heal=+...`。
- Free-Transmog：PPTC 缓存加载/重建后日志 `opened native item box appearance menu`、`saved category 5 selection 31` 等，并实际打开「武器外观 6/10」「武器外观 9/10」、出现「应用所选外观？」确认框。
- 详细记录见本目录下两份说明文档。
