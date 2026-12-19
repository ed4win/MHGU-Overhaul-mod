# MHGU-Overhaul-mod — HUD + Free-Transmog 的 PPTC 预加载兼容

本仓库记录并交付 2026-12-19 这次会话的成果：让 **MHGU-Overhaul** 在启动器强制开启 PPTC 的情况下，**mhgu_damage_hud.nro**（伤害数字 + 池化吸血）与 **free_transmog.nro**（NS 版，道具有外观幻化）都能正常使用，同时保证 Overhaul 自身的扩展加工屋（**装备扩孔 / 工具升级**）等功能不被 Free-Transmog 破坏。另提供还原、启用、以及 Overhaul 更新后的一键重新生成工具。

> 适配基线：MHGU 1.4.0 / MHGU-Overhaul（`b82-r70` 系列）/ `mhgu_damage_hud.nro v1.2.1` / Free-Transmog NS 包（1,929,216 字节，`mhgu-forge 1.5.0`）。
> 如果游戏本体版本或这些插件的 Hook 目标变化，需要更新目标表（见下文“限制”）。

## 背景：为什么运行期 Forge Hook 在 PPTC 下失效

- `启动游戏.cmd` 会把 `enable_ptc` 设为 `true`；Ryujinx 的 PPTC 在插件加载**之前**就预翻译了 `main`。
- `mhgu_damage_hud.nro` 与 `free_transmog.nro` 都在 `forge_onInit` 里用 `forge_hook_create` 挂钩 `main` 文本；PPTC 缓存绕过这些运行期写入，所以普通 Forge Hook 不生效。
- Overhaul 自己对 CraftWheel 等功能的兼容，是在 PPTC 缓存建立前通过 **main IPS + subsdk1 trampoline** 把入口预加载：入口写成 `ldr pc, [pc,#-4]` → `subsdk1` 的 stub（复制原始 prologue 再跳回 `main+target+8`）。PPTC 缓存只缓存入口的 4 字节 `ldr pc`，运行期 literal 被 Forge 改写后仍能跳到 detour。

本次沿用同一机制：

| 插件 | Hook 目标 | 处理 |
|---|---|---|
| `mhgu_damage_hud.nro` | `main+0x170968`（命中检测）、`main+0x9D6F8`（伤害入账） | 新增 2 个 trampoline |
| `free_transmog.nro`（NS 版） | 从二进制解出 17 个 Hook 目标 | 新增 15 个；`0x3E0DB8`、`0x6F1AE8` 已由 Overhaul 预加载，自动跳过（NS 构建本身不注册 0x6F1AE8） |
| 合计 | 19 个目标 | 2 个跳过，新增 17 个 stub（`subsdk1+0x2FC0` 起，到 `0x31C0`） |

另外，`mhgu_damage_hud.nro` 的 `compatible()` 会检查入口的原始 prologue；入口被改成 trampoline 后前两项必然不匹配，所以对 v1.2.1 二进制做了最小补丁：仅把 `0x6F3C` 的兼容性失败分支 `bne` NOP 掉。Free-Transmog NS 版自带 `compatibility checks reported mismatches; chaining anyway` 的 fallback，PPTC 部分无需改 NRO；但它与 Overhaul 在 `0x3E0DB8` 还有一处 Hook 语义冲突，因此对 Free-Transmog NRO 做了单指令补丁并调整加载顺序（见下节）。

## 仓库内容

```text
.
├─ 一键还原原版Overhaul文件.cmd        ← 还原 4 个原版 Overhaul 文件
├─ 一键启用显伤吸血与自由幻化兼容.cmd  ← 部署兼容版 4 文件 + 两个插件 + 配套金手指
├─ 一键重新生成PPTC兼容.cmd            ← Overhaul 更新后重新生成并应用
├─ restore_original.cmd / apply_compat.cmd / regenerate_compat.cmd  （英文别名）
├─ 原版PPTC备份\                       ← 当前基线的 4 个原版 Overhaul 文件 + 校验
├─ PPTC_Compat\                        ← 工具本体、载荷、哈希清单（详见其 README）
│   ├─ apply_compat.ps1
│   ├─ restore_original.ps1
│   ├─ regenerate_compat.py
│   ├─ patch_free_transmog_no_3e0db8.py ← Free-Transmog 0x3E0DB8 hook 跳过补丁脚本
│   ├─ hashes.json / HASHES.md
│   ├─ compat_payload\                 ← 兼容版 4 文件、HUD、Free-Transmog NRO、金手指
│   └─ reference\                      ← 说明如何放置 main_text.bin（未提交游戏本体代码）
├─ docs\
│   ├─ HUD-PPTC预加载修复说明.md
│   ├─ Free-Transmog-PPTC预加载说明.md
│   ├─ evidence\                       ← 实机验证截图
│   └─ reports\                        ← 两阶段构建报告 JSON
├─ tools\history\                      ← 本次会话的历史构建脚本（路径已脱敏，仅作记录）
├─ licenses\MulanPSL-2.0.txt           ← Free-Transmog 仓库使用的许可证
├─ NOTICE.md                           ← 第三方组件/来源与权利说明
└─ .gitignore / .gitattributes
```

## 快速开始

### 方式 A：合并到已有的 MHGU-Overhaul 目录

1. 关闭游戏。
2. 把本仓库根目录的内容（三个中文 `.cmd` 及英文别名、`原版PPTC备份\`、`PPTC_Compat\`）复制/合并到 `MHGU-Overhaul` 根目录。
   - `PPTC_Compat\reference\main_text.bin` 未随仓库提交（见下节），需从你自己的游戏提取或从原工作目录复制一份。
3. 如果当前 Overhaul 是**本次适配的原版基线**，运行 `一键启用显伤吸血与自由幻化兼容.cmd`。
   - 如果 Overhaul 已更新到新版本，直接运行 `一键重新生成PPTC兼容.cmd`（它会按新版生成新的 trampoline 并应用）。
4. 运行 `启动游戏.cmd`。首次启动会按新 exefs/IPS 建立新的 PPTC 缓存。

### 方式 B：作为全新目录

本仓库**不是**完整的 MHGU-Overhaul（不含游戏、host、12 GB 运行数据等）。需要先有可用的 MHGU-Overhaul 安装，再把本仓库文件合并进去。脚本全部使用相对路径，整个 `MHGU-Overhaul` 文件夹可以复制到另一台电脑使用。

### 关于 `main_text.bin`

- `PPTC_Compat\reference\main_text.bin` 是游戏 1.4.0 `main` 的 text 段（**20,913,644 字节**，解压后、基址 `0x704000`，SHA-256 `09ff3ff102cf7aa14c9be6be8b7fa70304ba7ab57ccd1215b17f7fb106428df0`），用于校验 19 个目标的原始 prologue 与复制 stub prologue。
- 为避免在公开仓库中分发游戏本体代码，**本仓库没有提交该文件**（`.gitignore` 已忽略）。请从自己的游戏提取后放到 `PPTC_Compat\reference\main_text.bin`，或用 `--main-text <path>` 指定。
- 没有它时，一键启用/还原仍可用；只有“一键重新生成”会因缺少参考 main 文本而中止。

## 三个一键脚本

| 脚本 | 行为 |
|---|---|
| `一键还原原版Overhaul文件.cmd` | 校验 `原版PPTC备份\`，把 `subsdk1`、`main.ips`、`release-candidate.json`、`package-files.json` 恢复为当前记录的原版基线；自动备份当前文件到 `PPTC_Compat\backups\restore_<时间戳>\`。只还原这 4 个 Overhaul 文件，不动插件/cheat。 |
| `一键启用显伤吸血与自由幻化兼容.cmd` | 校验 `compat_payload\` 与 `hashes.json`；检测当前是原版或已是兼容版后，部署兼容版 4 文件、HUD 兼容 NRO、Free-Transmog 补丁 NRO（安装为 `zz_free_transmog.nro`，并清理旧加载名），并合并/启用道具箱三态金手指；自动备份。遇到未知版本会中止，不覆盖。 |
| `一键重新生成PPTC兼容.cmd` | **Overhaul 更新后使用**：以当前新版原版 4 文件为基线，校验清单一致性、19 个目标 prologue、已有预加载；为需要的新目标追加 stub、更新 NSO TextHash/IPS/两个清单；刷新 `原版PPTC备份`、`compat_payload`、`hashes.json`、`HASHES.md`；默认立即应用。 |

所有脚本在检测到 `Ryujinx.Ava` 正在运行时会中止并提示先完全退出游戏。脚本不修改 `lifesteal.ini`、`attack_damage_display.ini` 或 Ryujinx `Config.json`；不主动删除 PPTC 缓存（profile 哈希会随 exefs 变化自动切换）。

更详细参数与行为见 [PPTC_Compat/README.md](PPTC_Compat/README.md)。

## Overhaul 更新后如何重新生成

1. 关闭游戏。
2. 用新版 Overhaul 更新当前目录（保留/合并本仓库的 `PPTC_Compat\`、`原版PPTC备份\` 和根目录 `.cmd`）。
3. 运行 `一键重新生成PPTC兼容.cmd`。
   - 若当前 4 文件仍是旧兼容版，脚本会拒绝并提示先升级（不会在旧 trampoline 上叠加）。
- 若新版已自行预加载了某些目标（8 字节 `ldr pc` 指向新版 `subsdk1` 且 stub 合法），会自动跳过；当前版本中 `0x3E0DB8`、`0x6F1AE8` 就是这种情况。
   - 若新版 `subsdk1` 的剩余 text 空间不足、清单格式/NSO 压缩方式改变、或目标 prologue 与 1.4.0 不一致，脚本会明确报错中止，不会硬写。
4. 启动游戏，首次会重建 PPTC 缓存。

`regenerate_compat.py` 支持：

```text
--generate-only      只更新备份/载荷/哈希，不改当前 exefs/清单
--no-cheat           应用时不合并道具箱三态金手指
--main-text <path>   指定另一份 main text（游戏版本变化时）
```

## Free-Transmog 与 Overhaul 扩展加工屋的 0x3E0DB8 冲突（已修复）

### 现象

- 启用 Free-Transmog 时，Overhaul 加工屋只显示原版 4 行（生产武器 / 生产防具 / 装备强化 / 装饰品），缺少 Overhaul 扩展的 **装备扩孔** 与 **工具升级**。
- 把 Free-Transmog 改名禁用后，6 行菜单恢复。
- 对比截图：`docs/evidence/smithy_ft_on_only4rows.png`（启用 FT，仅 4 行）、`docs/evidence/smithy_normal_6rows.png`（禁用 FT，6 行）与 `docs/evidence/smithy_patched_ft_6rows.webp`（补丁后 FT 仍启用，6 行恢复）。

### 根因

- Overhaul `mhgu_runtime_probe.nro` 的 `MHGU_ITEM_A` 在 `main+0x3E0DB8` 安装 `character` 观察 Hook，并要求调用者 `lr == main+0x3E25A8`（`restore_caller_offset`）。
- Free-Transmog 的 `load_character` Hook 也挂在 `0x3E0DB8`。仅调整加载顺序（FT 排在 runtime_probe 后）虽能修好 `0x3E0DB8 unavailable entry=0x3e0db8 phase=prewrite`（11 个挂点全装），但进入 Overhaul hook 的 `lr` 变成 FT 的 detour 地址，Overhaul 记录 `character_non_restore_caller`（actor=0/slot=-1），无法完成角色绑定，`native_smith_entry_ready rows=6` 不触发。

### 修复

1. Free-Transmog NS NRO 的 `forge_onInit` 实际引用 17 个 Hook 目标；`0x6F1AE8` 在 NS 构建中只做兼容性探测、没有安装调用（Overhaul 已预加载该入口）。
2. 对 Free-Transmog NRO 做单指令补丁：把 `forge_onInit` 中注册 `0x3E0DB8` Hook 的 `bl 0x230e8`（文件偏移 `0xF490`，`14 4f 00 eb`）改为 NOP（`00 00 a0 e1`）。`0x3E1208` 的 `copy_saved_equipment`、兼容性探测及其余 Hook 全部保留；`0x6F1AE8` 本来就不安装。
   - 原始 NRO：`c34650ff8d2c5278d0d84ca0e85b27b444c0b89add80622262c7f0742349f594`
   - 补丁后：`8736b048998df629001be9fbf5d8be722876e66dfe67e2a812d405f91a2828ce`
   - 复现脚本：[`PPTC_Compat/patch_free_transmog_no_3e0db8.py`](PPTC_Compat/patch_free_transmog_no_3e0db8.py)
3. 安装名改为 `zz_free_transmog.nro`（排在 `mhgu_runtime_probe.nro` 之后）；一键脚本会清理旧 `free_transmog.nro`、`free_transmog.nro.off`、`zz_free_transmog.nro.off`，避免重复加载。
4. `compat_payload\free_transmog.nro`、`hashes.json`、`SHA256SUMS.txt`、`HASHES.md` 已同步为补丁版。

### 修复后验证（run `20261219T011223777266Z-085e47d8`，PPTC 开启、缓存加载）

- `zz_free_transmog.nro` 加载成功，`native smithy and item box appearance hooks ready`。
- `MHGU_ITEM_A` 11 个挂点全部安装；`0x3e0db8` 事件为 `character_box_equal_not_save`（caller=0x3e25a8，actor=6，slot=1）。
- `MHGU_WORKSHOP event=native_smith_entry_ready ok=true rows=6` → `native_ui_opened service=expansion`，6 行扩展加工屋菜单恢复（含 **装备扩孔**、**工具升级**）；用户实机确认。
- Free-Transmog 仍正常：`loaded appearance profile 6`、`opened native item box appearance menu`、`saved category 13 selection 32831`。
- 说明：退出游戏时仍可能出现 Ryujinx 1.3.3 的 `MapViewOfFile3`（发生在 `TerminationRequested` 之后，NRO 卸载阶段），这早于本次改动，与本冲突无关。

### 已知取舍

- 被跳过的是 Free-Transmog 在 `0x3E0DB8` 的 `load_character` 后置逻辑（旧存档归属迁移标记 + 角色加载后立即 load profile/palico）。实测外观配置仍会自动加载、道具箱外观菜单可正常保存；若旧存档迁移或随从自动加载出现缺失，应把这段逻辑迁移到别的 Hook，而不要重新挂回 `0x3E0DB8`。

## 验证结果（2026-12-19）

- **HUD**
  - Run `df291d3e`（新 exefs 首启）：`[lifesteal] first hit form=hunter ...`；截图伤害数字 `36`、`28`、`10`、`19`、`15`。
  - Run `71d65c2d`（PPTC 缓存加载/重建后）：`Ptc MakeAndSaveTranslations: 52596 of 52596 | 0 blacklisted`；缓存中 `0x874968`/`0x7A16F8` 为 4 字节 `ldr pc` 条目；`[lifesteal] settle ... heal=+13 / +29 / +26 / +31 / +30 / +27`；截图伤害数字 `10`、`15`。
- **Free-Transmog**
  - Run `3357c208`（首启）：`[free_transmog] compatibility checks reported mismatches; chaining anyway`、`native smithy and item box appearance hooks ready`、`opened native item box appearance menu`。
  - Run `b761ab67`（PPTC 缓存加载/重建后）：40,117 函数缓存；菜单实际打开，出现“应用所选外观？”，`saved category 5 selection 31`、`saved category 13 selection 32832`。
- **回归**
  - 一键还原 → 4 文件恢复原版哈希；一键启用 → 恢复兼容哈希与插件；一键重新生成（含 `--generate-only`、`.cmd` 包装脚本）→ 生成结果与手工验证构建一致；重新生成后会启动游戏验证 PPTC/插件加载正常。
  - 在已兼容状态再次运行重新生成会按设计中止（退出码 2）。
  - **2026-12-19 追加**：Free-Transmog 0x3E0DB8 冲突修复后，run `085e47d8` 验证了 6 行扩展加工屋（`native_smith_entry_ready rows=6` / `native_ui_opened service=expansion`）与 Free-Transmog 道具箱外观菜单可同时使用；run `87ac98b8` 再次由用户实机确认。

截图见 `docs/evidence/`；构建报告见 `docs/reports/`；完整运行日志未随仓库提交（体积大且含本机路径）。

## 当前已知限制与注意事项

1. **游戏版本绑定**：HUD 2 个目标与 Free-Transmog 17 个目标按 MHGU 1.4.0 固定；`reference/main_text.bin` 也对应 1.4.0。若游戏本体更新导致 prologue 不同，重新生成会中止并列出目标；此时需要新的 main text，并更新 `regenerate_compat.py` 的 `HUD_TARGETS` / `FT_TARGETS`。
2. **插件版本**：`compat_payload` 中 HUD 为 v1.2.1 池化吸血版、Free-Transmog 为 NS 包版的补丁版（17 个 Hook 目标；跳过 0x3E0DB8 的 load_character）。若插件本身更新，需要重新分析 Hook 目标并重新评估 `0x3E0DB8` 冲突；仅 Overhaul 更新时无需改插件载荷。
3. **Overhaul 更新格式变化**：若新版改了 `subsdk1` 压缩/加载基址、IPS 格式、`release-candidate.json` / `package-files.json` 结构或预加载格式，重新生成会安全中止，需要适配脚本后重试。
4. **`package-files.json` 的规范哈希**：重新生成时会同步更新其中 `host/release-candidate.json` 的条目，因此兼容版 `package-files.json` 是 `1deb25332ee1ce7f0416a5f3921b18fc54204ec514bad5fbc487af5c11763830`；脚本实际读取 `PPTC_Compat/hashes.json`。
5. **Overhaul 包裹修复/升级校验**：`host/tools/recipient_signatures.py` 的发布版 allowlist 未加入定制文件哈希；正常启动不受影响，但使用 Overhaul 自带修复/升级时可能先把当前文件视为“非发布版”。升级前可先一键还原。
6. **还原范围**：`一键还原原版Overhaul文件.cmd` 只还原 4 个 Overhaul 文件；插件 NRO、cheat 与 `lifesteal.ini` 不动。
7. **不包含**：完整 Overhaul 包、游戏 XCI、存档、运行日志、PPTC 缓存、原始备份的全部历史版本；这些未提交。

## 第三方组件与来源

见 [NOTICE.md](NOTICE.md)。本仓库中的脚本与文档为本次会话产出；补丁二进制与插件二进制是衍生/第三方作品，其权利归原作者所有，使用时请遵守各自许可证与署名要求。

## 验证截图索引

- `docs/evidence/run1_pptc_preload_damage_36_28.webp` — HUD 首启伤害数字 36/28
- `docs/evidence/run1_pptc_preload_damage_19_15.webp` — HUD 首启伤害数字 19/15
- `docs/evidence/run2_pptc_cached_damage_10_15.webp` — PPTC 缓存后 HUD 伤害数字 10/15
- `docs/evidence/run1_ft_menu_weapon_6of10_uncached.webp` — Free-Transmog 菜单首启
- `docs/evidence/run2_ft_apply_prompt.webp` — Free-Transmog 应用确认框
- `docs/evidence/run2_ft_menu_weapon_9of10_cached.webp` — PPTC 缓存后 Free-Transmog 菜单
- `docs/evidence/smithy_ft_on_only4rows.png` — 修复前：启用 Free-Transmog 时加工屋只有 4 行（缺装备扩孔/工具升级）
- `docs/evidence/smithy_normal_6rows.png` — 正常 6 行加工屋（禁用 Free-Transmog）
- `docs/evidence/smithy_patched_ft_6rows.webp` — 修复后：启用补丁版 Free-Transmog，加工屋恢复 6 行（含装备扩孔/工具升级）
- `docs/evidence/smithy_patched_ft_6rows_log.txt` — 修复后实机日志（rows=6、native_ui_opened、FT 菜单保存成功）

## 许可与声明

除非另有说明，本仓库的脚本与说明文档按现状提供，用于与 MHGU-Overhaul 配合使用；不提供任何明示或暗示担保。重新分发或修改游戏本体、MHGU-Overhaul、MHGUmod、Free-Transmog 相关文件前，请确认你拥有相应权利并遵守原项目许可证。详见 [NOTICE.md](NOTICE.md) 与 `licenses/`。
