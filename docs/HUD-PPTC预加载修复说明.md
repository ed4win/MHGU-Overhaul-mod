> 面向 GitHub 的整理版：保留原会话的验证记录；文中 `session-archive/...` 指原会话本机归档路径，未随仓库提交。

# MHGU-Damage-HUD PPTC 预加载兼容修复说明

日期：2026-12-19

> 后续更新：本文记录第一阶段（仅 HUD）的修改与验证。之后在同一构建上追加了 Free-Transmog NS 版的 15 个入口 trampoline，当前 exefs/IPS 哈希已不同于本文；组合构建与 Free-Transmog 验证见 [Free-Transmog-PPTC预加载说明.md](D:/MHGUmod/Free-Transmog-PPTC预加载说明.md)。本文的原始备份与 HUD 验证仍然有效。

## 目标与约束

- 目标：`启动游戏.cmd`（强制开启 PPTC）下，`mhgu_damage_hud.nro` 的伤害数字与池化吸血正常生效。
- 本次获准修改 Overhaul 的 PPTC trampoline 预加载表；修改前已备份原始源文件。
- 只加入 HUD 的两个入口：`main+0x170968`（命中检测）与 `main+0x9D6F8`（伤害入账）。
- 未加入 free_transmog 的目标；未改启动器或全局关闭 PPTC。

## 修改前的关键事实

- PPTC 在插件加载前预翻译 `main`；`mhgu_damage_hud.nro` 在 `forge_onInit` 运行期用 Forge 挂钩 `0x170968`、`0x9D6F8`，会被 PPTC 缓存绕过。
- Overhaul 自己的 PPTC 兼容机制：`subsdk1` 中放原始 prologue 副本的 trampoline，主 IPS 在目标入口写 `ldr pc` → subsdk1 stub。PPTC 只缓存入口的 4 字节 `ldr pc`，运行期 Forge 改写入口 literal 后仍能跳到 detour。
- CraftWheel 同样使用 Forge 钩子；Overhaul 为其 `craft_wheel_staged_menu_hooks` 的 4 个 main 入口做了预加载。因此 HUD 也应走同一机制。

## 修改内容

### 1. `zz-native-dynamic-v1\exefs\subsdk1`

- 新增两个 0x20 字节 trampoline stub：

| 目标 | 入口补丁 IPS 偏移 | stub 内存地址 | subsdk1 内偏移 | 复制原指令 | 跳回 |
|---|---|---|---|---|---|
| `main+0x170968` | `0x00170A68` | `0x02E1BFC0` | `0x2FC0` | `E92D41F0`, `E24DD010` | `0x00874970` (`main+0x170970`) |
| `main+0x9D6F8` | `0x0009D7F8` | `0x02E1BFE0` | `0x2FE0` | `E92D4BF0`, `ED2D8B02` | `0x007A1700` (`main+0x9D700`) |

- 更新 NSO 头 `0xA0..0xBF` 的 TextHash 为新 text 段 SHA-256（原为 `399c...`，新为 `a121203f...`）。
- 新文件：24832 字节，SHA-256 `88f672d853f2928365e4faeddaaa53b94e78e19741e98501b750875fda2b78c1`。

### 2. 主 IPS `exefs\FB08F1D2...ips`

- 在原文件末尾按偏移排序追加 2 条 8 字节入口补丁：
  - `0x0009D7F8`: `04 F0 1F E5 E0 BF E1 02` (`ldr pc,[pc,#-4]` → `0x02E1BFE0`)
  - `0x00170A68`: `04 F0 1F E5 C0 BF E1 02` (`ldr pc,[pc,#-4]` → `0x02E1BFC0`)
- 原有 761 条 IPS 条目全部原样保留。
- 新文件：22131 字节，SHA-256 `057a5192aeee866d17234e99367ba263f8acc2efdfe15f7f26739e6744c2e6a6`。

### 3. 校验清单

- `host\release-candidate.json`：
  - `preload.sha256` 更新为主 IPS 新哈希；
  - `pptc_compat.files["exefs/subsdk1"]`、主 IPS 的哈希同步更新。
- `package-files.json`：`files` 中 `subsdk1` 与主 IPS 的 `bytes` / `sha256` 更新。
- `BUILD.json` 未改（保留原记录）。

### 4. `mhgu_damage_hud.nro`

- 使用 v1.2.1 二进制补丁版（保留当前池化吸血逻辑与 INI 格式），只把 `0x6F3C` 的兼容性失败分支 `bne` NOP 掉。
  - 原因：`compatible()` 的 12 项锚点会检查入口原始 prologue；入口被 IPS 改成 `ldr pc` 后前两项必然不匹配。NOP 后继续执行成功路径并调用 `install_hooks`。
  - 其余锚点、`lifesteal::signatures_ok` 检查（`0x2A451C`、`0x276278`）均未改。
- 新文件：110592 字节，SHA-256 `69735aef2dfc89d00e6aa69ce8b01c28dc52aa136d595d00bce44db197acd7cb`。

### 5. 清理实验残留

- 已移除之前加在 `cheats\FB08F1D20FD1204F.txt` 的 `[显伤吸血 PPTC 入口兼容]` 块，并还原 `enabled.txt`（当前仅 `虫棍三灯常亮`）。
- `lifesteal.ini` 验证时曾临时设为 `log = true`，现已还原为原值 `log = false`（见备份）。
- 旧 PPTC profile `1.4.0-5964c...` 已从 `cache\cpu\0/1` 移走备份；用新 exefs 首次启动生成新 profile `1.4.0-dffa14b1970da3ecd0eb661fdb0a2c31`。

## 验证结果

### Run 1：新 exefs、无 PPTC 缓存首启（`df291d3e`）

- PPTC enabled: True；新 profile `1.4.0-dffa14b1...`。
- `mhgu_damage_hud v1.2.1: display + lifesteal, main=0x00704000`。
- 任务中 `[lifesteal] first hit form=hunter ...`。
- 截图确认伤害数字：`36`、`28`、`10`、`19`、`15`。
- 证据图：`docs/evidence/run1_pptc_preload_damage_*.webp`。

### Run 2：PPTC 缓存加载/重建后的实测（`71d65c2d`，决定性验证）

- 启动时加载 `.info`（52596 个函数），`Ptc MakeAndSaveTranslations: 52596 of 52596 translated | 0 functions blacklisted`，保存 `.cache`（40,840,505 字节）。
- 缓存中 `0x874968`、`0x7A16F8` 均为 **4 字节 `ldr pc` 条目，stub=0**（与 Overhaul 原生 PPTC hook 完全相同），没有被 stub/blacklist。
- HUD 加载成功；`[lifesteal] first hit` 触发；
- `[lifesteal] settle ... pool=342 heal=+13 hp=100/100`、`... pool=235 heal=+29 hp=45/100` 说明池化吸血实际回血。
- 截图确认伤害数字：`10`、`15`。
- 证据图：`...\evidence\run2_pptc_cached_damage_10_15.webp`。

### 缓存条目检查

```text
entries 2209032 [('0x874968', '0x4', stub=0), ('0x7a16f8', '0x4', stub=0)]
```

## 备份与还原

### 修改前备份

`session-archive/_backup_20261219_hud_pptc\`：

- `subsdk1`（原版，24832 B，SHA-256 `7cc0b2ea...`）
- `main.ips`（原版，22103 B，SHA-256 `8a0a029e...`）
- `release-candidate.json`（原版，SHA-256 `188d9874...`）
- `package-files.json`（原版，SHA-256 `4614d046...`）
- `BUILD.json`（原版，SHA-256 `34391645...`）
- `Config.before.json`
- `mhgu_damage_hud.compat-nop.nro`（本次使用的补丁版 HUD）
- `pptc_before\`（实验期间旧 5964 profile 的缓存；非原版，可忽略）

另有：

- `session-archive/_backup_20261219_plugin_only\`：原始 HUD NRO、原始 cheat 文件/enabled、`lifesteal.ini` 等。
- `docs/reports/`：生成产物、`report.json`、验证截图；`build_hud_pptc.py` 为生成脚本。
- `session-archive/_backup_20261219_trampoline\`：更早一轮 17 目标实验的原始备份（未使用）。

### 还原步骤

1. 关闭游戏。
2. 用 `_backup_20261219_hud_pptc\` 中的原版 `subsdk1`、`main.ips`、`release-candidate.json`、`package-files.json` 覆盖回原位（如要完全回原状，也还原 `BUILD.json`）。
3. 用 `_backup_20261219_plugin_only\mhgu_damage_hud.orig.nro` 覆盖回 `...\romfs\nativeNX\plugins\mhgu_damage_hud.nro`。
4. 还原 `lifesteal.ini`（`_backup_20261219_plugin_only\lifesteal.ini.before_logtest`，`log=false`）以及 cheats/enabled（如果改过）。
5. 删除新 profile `cache\cpu\{0,1}\1.4.0-dffa...`；如需恢复先前 PPTC 缓存，可从 `_backup_20261219_plugin_only\pptc_profile_pre_clean` 还原 5964 profile。

## 注意事项

- `host\tools\recipient_signatures.py` 里的发布版 allowlist（`RELEASED_SUBSDK1`、`RELEASED_MAIN_IPS` 等）没有加入这次定制文件的哈希；正常启动不受影响，但 Overhaul 的包裹修复/升级校验可能把当前文件视为“非发布版”。升级或重新覆盖 Overhaul 时，需要重新应用本修改或还原备份。
- 若 Overhaul 更新覆盖 `subsdk1`、主 IPS、`release-candidate.json`、`package-files.json`，本兼容会失效；可重新运行 `build_hud_pptc.py` 并部署（脚本输入使用本次备份）。
- `free_transmog` 未包含在这次两个入口中；如以后重新加入且同样使用运行期 Forge 钩子，需要单独评估。
