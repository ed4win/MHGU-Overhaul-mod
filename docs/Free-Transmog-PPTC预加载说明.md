> 面向 GitHub 的整理版：保留原会话的验证记录；文中 `session-archive/...` 指原会话本机归档路径，未随仓库提交。

# Free-Transmog NS 版 PPTC 预加载兼容说明

日期：2026-12-19（2026-12-19 09:xx 追加 0x3E0DB8/加工屋冲突修复）

## 结论

可以，用和 HUD 完全相同的方式即可：

- Free-Transmog 的 NS 版安装包使用 `mhgu-forge 1.5.0` 的 `forge_hook_create`，`forge_onInit` 实际引用 **17 个 main 文本 Hook 目标**；其中 `0x3E0DB8`、`0x6F1AE8` 已由 Overhaul 原始预加载表覆盖。NS 构建在 `0x6F1AE8` 处只做兼容性探测、没有注册安装调用；本次真正新增 **15 个 trampoline**。
- **2026-12-19 追加修正**：只做 PPTC trampoline 还不够。Free-Transmog 在 `0x3E0DB8` 的 `load_character` Hook 会改变 Overhaul `MHGU_ITEM_A` 观察到的调用者地址，导致 Overhaul 扩展加工屋 6 行菜单（含 **装备扩孔**、**工具升级**）不出现。现已对 Free-Transmog NRO 打单指令补丁跳过该 Hook，并以 `zz_free_transmog.nro` 在 `mhgu_runtime_probe.nro` 之后加载；详见第 10 节。
- 新增后，在 PPTC 开启、缓存已加载/重建的情况下，Free-Transmog 的道具箱外观菜单已实际打开，并完成「选择外观 → 应用 → 保存」流程；同时 HUD 仍正常加载。
- 日志中的 `[free_transmog] compatibility checks reported mismatches; chaining anyway` 是入口被改成 trampoline 后的预期提示；插件仍继续安装全部 Hook，并正常打开菜单。

## 为什么仓库源码和 NS 包不完全一样

- 仓库 [Akumi-xu/MHGU-Free-Transmog](https://github.com/Akumi-xu/MHGU-Free-Transmog) 当前 main 是 **v1.11.0-Recomp**（PC/Recomp、Forge 2.0、`#[forge::hook]` 宏，Hook 数量更多）。
- 本次适配的是实际安装包 `自由幻化NS版本 附带新道具箱金手指` 里的 `free_transmog.nro`：
  - 1,929,216 字节，SHA-256 `c34650ff8d2c5278d0d84ca0e85b27b444c0b89add80622262c7f0742349f594`
  - 编译时使用 mhgu-forge 1.5.0，`forge_onInit` 内有 16 次 `forge_hook_create` 调用。
  - 对应 NS 版的「仅道具箱外观」集成版本，带俄/log「native smithy and item box appearance hooks ready」。
- 这 16 个已注册/预加载目标是从 NS 二进制中反汇编确认的；另外 `0x6F1AE8` 也在 `forge_onInit` 的兼容性探测中被引用（Overhaul 已预加载该入口，NS 构建本身不注册它的 Hook，见第 10 节），所以总目标数为 17。

## Free-Transmog 的 Hook 目标与本次新增的 15 个 stub

`0x3E0DB8` 已在 Overhaul 原始预加载表中，跳过；其余 15 个追加到 `subsdk1` 当前可用空间 `0x3000` 起：

| 目标偏移 | stub 内存地址 | subsdk1 偏移 | 原 prologue（前 8 字节） |
|---|---|---|---|
| `0x2ADD4` | `0x02E1C000` | `0x3000` | `E92D4010 E1A04000` |
| `0x3E1208` | `0x02E1C020` | `0x3020` | `E92D48F0 E1A07002` |
| `0x2899FC` | `0x02E1C040` | `0x3040` | `E92D4070 E1A05001` |
| `0x28799C` | `0x02E1C060` | `0x3060` | `E92D48F0 E24DD008` |
| `0x28A30C` | `0x02E1C080` | `0x3080` | `E92D4FF0 E24DD00C` |
| `0x283BB8` | `0x02E1C0A0` | `0x30A0` | `E92D41F0 E24DD008` |
| `0x51BED0` | `0x02E1C0C0` | `0x30C0` | `E92D4FF0 E28DB01C` |
| `0x2861F0` | `0x02E1C0E0` | `0x30E0` | `E92D4FF0 E24DDF59` |
| `0x6F0C70` | `0x02E1C100` | `0x3100` | `E92D4800 E3A01001` |
| `0x55BAC0` | `0x02E1C120` | `0x3120` | `E92D4070 E1A04003` |
| `0x714E34` | `0x02E1C140` | `0x3140` | `E92D4070 E24DD008` |
| `0x713CC4` | `0x02E1C160` | `0x3160` | `E92D4830 E1A04000` |
| `0x5C1FA4` | `0x02E1C180` | `0x3180` | `E92D4010 E1A04000` |
| `0x713DB8` | `0x02E1C1A0` | `0x31A0` | `E92D4070 E1A04000` |
| `0x288D10` | `0x02E1C1C0` | `0x31C0` | `E92D4FF0 E24DD004` |

> 注：早期分析中曾把 init 函数内的一个寄存器目标误记为 `base+0`；按 `forge_onInit` 实际寄存器计算，17 个引用目标中包含 `0x2ADD4`。其中 `0x3E0DB8`、`0x6F1AE8` 已由 Overhaul 预加载；NS 构建在 `0x6F1AE8` 处没有安装调用，因此实际新增 15 个 stub。第 10 节说明为什么还需要跳过 `0x3E0DB8` 的 `load_character` Hook。

每个 stub 仍采用 Overhaul 原生格式：

```text
[原始第 1 条指令]
[原始第 2 条指令]
ldr pc, [pc, #-4]        ; E51FF004
.word main_base + target + 8
```

入口 IPS 补丁仍为：

```text
ldr pc, [pc, #-4]
.word subsdk1_base + stub_offset
```

## 文件变化（在 HUD 兼容版本基础上的第二阶段）

### 1. `exefs\subsdk1`

- 在 HUD 的 2 个 stub（`0x2FC0`、`0x2FE0`）之后，追加 15 个 Free-Transmog stub（`0x3000`..`0x31C0`）。
- 更新 NSO TextHash（`0xA0..0xBF`）为当前 text 段 SHA-256。
- 新文件：24832 字节，SHA-256 `4da3d314791ceb4517022be62c76a949469e9a34b12dc373edd380804d282626`。

### 2. 主 IPS

- 在 HUD 两条入口补丁基础上，追加 15 条 Free-Transmog 入口补丁。
- 原有 761 条 + HUD 2 条全部保留。
- 新文件：22341 字节，SHA-256 `ded31b14e5d628324883c76d80e13d494e2f50df97b513b9c3db2c87bfb1f908`。

### 3. 校验清单

- `host\release-candidate.json`：`preload.sha256`、`pptc_compat.files` 同步为上述新哈希。
- `package-files.json`：`subsdk1`、主 IPS 的 `bytes`/`sha256` 同步更新。

### 4. 插件与 cheat

- 从 `session-archive/_analysis\ft_pkg\自由幻化NS版本 附带新道具箱金手指\` 恢复安装 `free_transmog.nro` 到 `romfs\nativeNX\plugins\`。
- 启用其配套金手指 `道具箱 按住L=装备箱 按住R=随从装备箱 不按=原版道具箱 v2`（已追加到 `cheats\FB08F1D20FD1204F.txt` 并写入 `enabled.txt`）。
  - 该金手指使用代码洞 `0x13F1E00..0x13F1E34`，与现有 `虫棍三灯常亮`（`0x13F1E78..`）不重叠。
- `mhgu_damage_hud.nro` 仍是上一阶段的兼容版（`69735aef...`），没有回退。

## 验证记录

### Run 1：新 exefs、无 PPTC 缓存首启（`20261218T224511209776Z-3357c208`）

- 新 profile：`1.4.0-ae227aa3fe22868e2c0f37440755562c`
- 日志：
  - `[free_transmog] compatibility checks reported mismatches; chaining anyway`
  - `[free_transmog] native smithy and item box appearance hooks ready`
  - `mhgu_damage_hud v1.2.1: display + lifesteal, main=0x00704000`
- 进入游戏后：
  - `[free_transmog] opened native item box appearance menu`
  - 截图确认出现「武器外观 6/10」菜单（`run1_ft_menu_weapon_6of10_uncached.webp`）。

### Run 2：加载/重建 PPTC 缓存后的实测（`20261218T224715889856Z-b761ab67`，决定性验证）

- 启动加载 `.info`（40117 函数），
  - `Ptc MakeAndSaveTranslations: 40117 of 40117 translated | 0 functions blacklisted`
  - 保存 `.cache`：30,818,674 字节，40,117 函数。
- 缓存中检查（缓存条目 = 4 字节 `ldr pc`，stub=0）：
  - 已进入缓存的 Free-Transmog 目标：`0x2ADD4, 0x3E1208, 0x3E0DB8, 0x2899FC, 0x28799C, 0x28A30C, 0x283BB8, 0x51BED0, 0x2861F0, 0x55BAC0, 0x714E34, 0x5C1FA4, 0x713DB8, 0x288D10` 均为 4 字节入口。
  - 未在 `.info` 中出现的 `0x6F0C70`、`0x713CC4` 及 HUD 两个入口没有被缓存（运行时首次调用会在 Hook 安装后 JIT 翻译），不存在旧函数体直接绕过入口的缓存条目。
- 日志：
  - `[free_transmog] opened native item box appearance menu`
  - `[free_transmog] write: savedata:/free_transmog_2.b ok (56 bytes)`
  - `[free_transmog] saved category 5 selection 31 in save slot 2`
  - 再次 `opened native item box appearance menu`
- 截图确认：
  - 「应用所选外观？ 是/否」确认框（`run2_ft_apply_prompt.webp`）
  - 应用后重新打开「武器外观 9/10」菜单（`run2_ft_menu_weapon_9of10_cached.webp`）
- 无崩溃、无 `Invalid memory access`、无 `Unhandled exception`。

> 由于多个入口现在以 `ldr pc` 开头，Free-Transmog 初始化时的原版 prologue 兼容性检查会报 mismatches；这正是其设计好的 fallback 路径：日志明确写 `chaining anyway`，随后全部 Hook 正常安装。这与 HUD 需要 NOP 兼容性分支不同，Free-Transmog 不需要改 NRO 二进制。

## 新增备份

- `session-archive/_backup_20261219_hud_pptc\stage_hud_only\`：仅 HUD 兼容阶段的 `subsdk1`、主 IPS、两个清单（如要退回 HUD-only 阶段）。
- `session-archive/_backup_20261219_hud_pptc\stage_free_transmog_install\`：
  - `cheats.before.txt`、`enabled.before.txt`（安装 Free-Transmog 配套金手指之前）
  - `free_transmog.before.nro`（若安装前存在则备份；本次安装前插件文件不存在）
- 原始 Overhaul 文件仍在 `session-archive/_backup_20261219_hud_pptc\`（`subsdk1`、`main.ips`、`release-candidate.json`、`package-files.json`、`BUILD.json`、`Config.before.json`）。
- 原始 HUD/cheat/`lifesteal.ini` 仍在 `session-archive/_backup_20261219_plugin_only\`。

## 还原

- **退回仅 HUD 兼容**：用 `stage_hud_only\subsdk1`、`stage_hud_only\main.ips`、`stage_hud_only\release-candidate.json`、`stage_hud_only\package-files.json` 覆盖回原位；删除 `plugins\free_transmog.nro`；还原 `stage_free_transmog_install\cheats.before.txt` 和 `enabled.before.txt`；删除旧 profile `1.4.0-ae227...`。
- **完全还原原始 Overhaul**：见 `HUD-PPTC预加载修复说明.md` 的还原步骤，使用 `_backup_20261219_hud_pptc\` 根目录下的原版文件。

## 注意

- `lifesteal.ini` 已还原为原值 `log = false`。

## 10. 2026-12-19 追加修复：Free-Transmog 导致 Overhaul 加工屋「装备扩孔/工具升级」丢失

### 现象

- 启用 Free-Transmog 时，Overhaul 加工屋只有原版 4 行：生产武器 / 生产防具 / 装备强化 / 装饰品。
- 禁用（改名）Free-Transmog 后，恢复 6 行：上述 4 行 + **装备扩孔** + **工具升级**。
- 截图对比：`docs/evidence/smithy_ft_on_only4rows.png`（启用 FT，4 行）、`docs/evidence/smithy_normal_6rows.png`（禁用 FT，6 行）与 `docs/evidence/smithy_patched_ft_6rows.webp`（补丁后 FT 仍启用，6 行恢复）。

### 根因

- Overhaul 的 `mhgu_runtime_probe.nro` 中 `MHGU_ITEM_A` 在 `main+0x3E0DB8` 上安装 `character` 观察 Hook，并检查调用者 `lr == main+0x3E25A8`（`restore_caller_offset=0x3E25A8`）。
- Free-Transmog 的 `load_character` Hook（`slots.rs`，`#[forge::hook(offset = 0x3e_0db8)]`）也挂在入口 `0x3E0DB8`。
- 只调整加载顺序（FT 改名 `zz_free_transmog.nro` 排在 runtime_probe 之后）后：
  - `MHGU_ITEM_A` 的 11 个挂点都能安装（修复了之前 `0x3E0DB8 unavailable entry=0x3e0db8 phase=prewrite` 和 `read_request`/`read_worker` 缺失）；
  - 但经过 FT detour 再进入 Overhaul hook 时，`lr` 变成 FT 的动态 detour 地址；Overhaul 记录 `character_non_restore_caller`（actor=0 / slot=-1），不再完成角色绑定，`native_smith_entry_ready rows=6` 不触发 → 扩展加工屋菜单不出现。
  - 禁用 FT 时该事件是 `character_box_equal_not_save`（caller=0x3E25A8，actor=6，slot=1），`native_smith_entry_ready ok=true rows=6` 正常。

### 修复内容

1. Free-Transmog NS NRO 的 `forge_onInit` 实际有 17 个 Hook 目标；`0x6F1AE8` 在 NS 构建中只做兼容性探测、没有调用安装（该入口由 Overhaul 预加载）。
2. 对原始 `free_transmog.nro`（SHA-256 `c34650ff…42349f594`）做单指令补丁：
   - 文件偏移 `0xF490`：`bl 0x230e8`（`14 4f 00 eb`）→ NOP（`00 00 a0 e1`）；
   - 该调用是 `forge_onInit` 中注册 `0x3E0DB8` 的 `load_character` Hook；
   - `0x3E1208` 的 `copy_saved_equipment` Hook、`0x3E0DB8` 兼容性探测及其余全部 Hook 保持不变；
   - 补丁后 SHA-256：`8736b048998df629001be9fbf5d8be722876e66dfe67e2a812d405f91a2828ce`；
   - 复现脚本：`PPTC_Compat\patch_free_transmog_no_3e0db8.py`。
3. 安装名统一为 `zz_free_transmog.nro`（排在 `mhgu_runtime_probe.nro` 之后）；`apply_compat.ps1` / `regenerate_compat.py` 会清理旧 `free_transmog.nro`、`free_transmog.nro.off`、`zz_free_transmog.nro.off`。
4. `compat_payload\free_transmog.nro`、`hashes.json`、`SHA256SUMS.txt`、`HASHES.md` 已更新为补丁版。

### 验证（run `20261219T011223777266Z-085e47d8`，PPTC 开启、缓存加载）

- 插件：`zz_free_transmog.nro` 正常加载，`[free_transmog] native smithy and item box appearance hooks ready`。
- Overhaul：
  - `MHGU_ITEM_A` 11 个挂点全部安装；
  - `MHGU_ITEM_A event ... entry=0x3e0db8 caller=0x3e25a8 ... action=character_box_equal_not_save ... actor=6 ... slot=1`；
  - `MHGU_WORKSHOP boot=... event=native_smith_entry_ready ok=true ... rows=6`；
  - `MHGU_WORKSHOP ... event=native_ui_opened service=expansion`。
- Free-Transmog：
  - `loaded appearance profile 6 for save slot 2`（仍自动加载）；
  - `opened native item box appearance menu`、`saved category 13 selection 32831` 正常。
- 之前用户实机已确认修复后 6 行菜单恢复（含 `装备扩孔`）。
- 说明：退出游戏时仍可能出现 Ryujinx 1.3.3 的 `MapViewOfFile3`（发生在 `TerminationRequested` 之后，NRO 卸载阶段），与本冲突无关。

### 副作用

- 被跳过的是 Free-Transmog 在 `0x3E0DB8` 的 `load_character` 后置逻辑（旧存档归属迁移标记 + 角色加载后立即 `load_for`/`load palico`）。
- 实测角色加载后外观配置仍被加载（`loaded appearance profile 6` 在进入加工屋/道具箱前发生），道具箱外观菜单可正常保存；如果后续版本发现某些旧存档迁移或随从外观自动加载缺失，应把该逻辑迁移到其它 Hook，而不是重新挂回 `0x3E0DB8`。

## 一键工具与迁移（2026-12-19 追加）

- 原版 4 个 Overhaul 备份现在位于 `原版PPTC备份\`。
- 一键脚本位于 ``：
  - `一键还原原版Overhaul文件.cmd` / `restore_original.cmd`
  - `一键启用显伤吸血与自由幻化兼容.cmd` / `apply_compat.cmd`
- 工具载荷、备份与使用说明位于 `PPTC_Compat\`（README.md）。
- 脚本全部使用相对路径；迁移时复制整个 `MHGU-Overhaul` 文件夹即可。两个脚本均已实测：还原 → 恢复原版哈希；启用 → 恢复兼容哈希/插件/金手指并可在 PPTC 下启动。
- Overhaul 更新后，可运行 `一键重新生成PPTC兼容.cmd`（内部 `PPTC_Compat\regenerate_compat.py`）按新版 `subsdk1`/主 IPS/清单重新生成 trampoline、更新 `原版PPTC备份`、`compat_payload`、`hashes.json` 并自动应用。详见 `PPTC_Compat\README.md`。
- 重新生成时 `package-files.json` 还会同步更新其中 `host/release-candidate.json` 的条目，因此规范兼容版 `package-files.json` 哈希为 `1deb25332ee1ce7f0416a5f3921b18fc54204ec514bad5fbc487af5c11763830`；历史哈希以 `PPTC_Compat\HASHES.md` 为准。
- `host\tools\recipient_signatures.py` 的发布版 allowlist 未加入定制哈希，包裹修复/升级校验相关注意同 HUD 说明。
- 若以后升级/重装 Overhaul 或 Free-Transmog，需要重新应用本阶段修改。
