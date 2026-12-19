# 第三方组件、来源与权利说明

本仓库是 **MHGU-Overhaul** 的 PPTC 兼容扩展与验证记录。仓库中除本次会话编写的脚本与文档外，还包含为兼容而制作或转存的二进制文件；这些文件的原始权利归各自作者/权利人所有。

## 1. 本次会话产出

- `PPTC_Compat\apply_compat.ps1`
- `PPTC_Compat\restore_original.ps1`
- `PPTC_Compat\regenerate_compat.py`
- 根目录 `*.cmd` 一键包装脚本
- `PPTC_Compat\README.md`、`PPTC_Compat\hashes.json`、`PPTC_Compat\HASHES.md`
- `docs\` 下的说明、报告与验证截图
- `tools\history\` 下的历史构建脚本
- `原版PPTC备份\` 的整理与校验文件

以上内容由本次会话生成；可随 MHGU-Overhaul 使用。除非另有明确书面许可，不提供任何明示或暗示担保。

## 2. MHGU-Overhaul

- `原版PPTC备份\` 中的 `subsdk1`、`main.ips`、`release-candidate.json`、`package-files.json`，以及 `PPTC_Compat\compat_payload\` 中对应的兼容版文件，均基于 **MHGU-Overhaul** 的对应基线文件修改而来。
- 相关权利归 MHGU-Overhaul 的作者/发布者所有；本仓库仅保存本次会话中用于兼容性修改与还原的基线文件与补丁。
- 使用、分发或再修改这些文件前，请遵守 MHGU-Overhaul 原项目的许可与署名要求。

## 3. MHGU-CraftWheel（设计参考）

- 仓库：<https://github.com/NovemLaurant/MHGU-CraftWheel>
- 本仓库参考了 CraftWheel 在 Overhaul 中的 PPTC 预加载思路：Overhaul 为其 main 文本 Hook 入口预加载 `ldr pc → subsdk1` trampoline（`craft_wheel_staged_menu_hooks`）。本次没有直接复制 CraftWheel 源码。
- 感谢作者 @仲冬临沧Novem 与 CraftWheel 项目。

## 4. MHGU-Free-Transmog（NS 版插件与配套金手指）

- 仓库：<https://github.com/Akumi-xu/MHGU-Free-Transmog>（脚本/源码为 v1.11.0-Recomp；NS 版安装包为较早构建，来自“自由幻化NS版本 附带新道具箱金手指”）。
- 许可证：MulanPSL-2.0；副本见 `licenses/MulanPSL-2.0.txt`。
- 本仓库包含：
  - `PPTC_Compat\compat_payload\free_transmog.nro`（NS 包二进制的兼容补丁版，1,929,216 字节；在文件偏移 `0xF490` 将注册 `0x3E0DB8` hook 的 `bl 0x230e8` 改为 NOP，避免破坏 Overhaul 的 `MHGU_ITEM_A` 角色绑定/扩展加工屋；其余 Hook 不变。原始未补丁 NRO 的 SHA-256 为 `c34650ff…42349f594`，补丁版为 `8736b048…5f91a2828ce`）
  - `PPTC_Compat\compat_payload\cheat_itembox_three_state_v2.txt`（NS 包附带的道具箱三态金手指）
- 权利归 Akumi-xu 及 Free-Transmog 贡献者所有；使用与再分发请遵守 MulanPSL-2.0 及原项目要求。

## 5. MHGUmod / mhgu_damage_hud.nro

- 仓库：<https://github.com/ed4win/MHGUmod>（本次会话参考的源码为 v1.0；实际安装的插件是 v1.2.1 池化吸血版）。
- 本仓库 `PPTC_Compat\compat_payload\mhgu_damage_hud.nro` 为 v1.2.1 的兼容补丁版：在 `0x6F3C` 做了一处 `bne → nop` 修改，使 `compatible()` 接受 trampoline 化入口；其余逻辑未改，保留当前池化吸血与 INI 格式。
- 权利归原作者所有；若需再分发该插件二进制，请确认并遵守原项目的许可/署名要求。

## 6. Forge / mhgu-forge

- Forge：<https://github.com/Lawrence-al/forge>
- MHGU-Overhaul 运行时包含 `mhgu-forge` 相关 Hook 机制（本次插件加载时使用 `mhgu-forge 1.5.0` 的 `forge_hook_create`）。
- 本仓库未修改 Forge 本体；仅利用 Overhaul 的预加载 trampoline 机制。

## 7. 游戏本体与游戏素材

- 《Monster Hunter Generations Ultimate》相关权利归 CAPCOM 所有。
- 本仓库不包含游戏 XCI、完整游戏数据、存档、录制或日志。
- `PPTC_Compat\reference\main_text.bin`（从游戏 main 提取的 20,913,644 字节 text 段）**未提交**，仅用于本地校验 prologue 与复制 trampoline；请使用自己的游戏副本提取。
- `docs\evidence\` 中为实机运行截图，仅用于展示兼容性验证结果。

## 8. 其他

- `host\tools\recipient_signatures.py` 的发布版 allowlist 未修改；本仓库的定制文件不被 Overhaul 原包裹修复/升级校验视为“发布版”。升级或使用修复功能前可先运行一键还原。
- 如果你认为本仓库中的任何内容侵犯了你的权利，请通过 GitHub issue 联系维护者处理。
