# PPTC 兼容哈希清单

> 本文件由 `regenerate_compat.py` 自动生成；脚本实际读取同目录 `hashes.json`。

- 生成时间：`2026-12-19T09:24:08`
- 参考 main 文本：`09ff3ff102cf7aa14c9be6be8b7fa70304ba7ab57ccd1215b17f7fb106428df0`（20913644 bytes）

## 原版（`原版PPTC备份\`）

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `subsdk1` | 24832 | `7cc0b2ea3ce78a2025a388afaf4aa28201754f7845c09419bb0e5975f3761cb2` |
| `main.ips` | 22103 | `8a0a029e390b2b698b120616c9932492b88b0922a2d42c35bf82b29d4de42c02` |
| `release-candidate.json` | 38053 | `188d9874105235e94a4f6104afe54120f60027c7e4a60ef61ece5ab74225c88e` |
| `package-files.json` | 196490 | `4614d0460b2095801afc7c49644c78635f2823751c0b34baa6f74f215771d411` |

## 兼容版（`compat_payload\` 的 Overhaul 4 文件）

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `subsdk1` | 24832 | `4da3d314791ceb4517022be62c76a949469e9a34b12dc373edd380804d282626` |
| `main.ips` | 22341 | `ded31b14e5d628324883c76d80e13d494e2f50df97b513b9c3db2c87bfb1f908` |
| `release-candidate.json` | 38053 | `8b4ddbaafe4a89c69127d9b734d9b1bbdf9d644831a7932e77858996ee13b097` |
| `package-files.json` | 196490 | `1deb25332ee1ce7f0416a5f3921b18fc54204ec514bad5fbc487af5c11763830` |

## 插件 / cheat 载荷（`compat_payload\`）

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `mhgu_damage_hud.nro` | 110592 | `69735aef2dfc89d00e6aa69ce8b01c28dc52aa136d595d00bce44db197acd7cb` |
| `free_transmog.nro` | 1929216 | `8736b048998df629001be9fbf5d8be722876e66dfe67e2a812d405f91a2828ce` |
| `cheat_itembox_three_state_v2.txt` | 501 | `70bf28235403d29d51db29c666c2e176d9106811e6674081c4174ac744f3900f` |

> Free-Transmog 载荷（已打 0x3E0DB8 hook 跳过补丁）安装为 `zz_free_transmog.nro`，排在 `mhgu_runtime_probe.nro` 之后加载；其 17 个目标中 `0x3E0DB8`、`0x6F1AE8` 由 Overhaul 预加载（NS 构建不注册 0x6F1AE8 hook）；详见 `README.md`。

## 本次新增的 trampoline

| 名称 | main 目标 | stub 内存地址 | 状态 |
|---|---|---|---|
| `hud_collision` | `0x170968` | `0x2e1bfc0` | 新增 |
| `hud_damage` | `0x9d6f8` | `0x2e1bfe0` | 新增 |
| `ft_2add4` | `0x2add4` | `0x2e1c000` | 新增 |
| `ft_3e1208` | `0x3e1208` | `0x2e1c020` | 新增 |
| `ft_3e0db8` | `0x3e0db8` | `0x2e1b064` | 跳过：已由 Overhaul 预加载（stub 0x2e1b064） |
| `ft_2899fc` | `0x2899fc` | `0x2e1c040` | 新增 |
| `ft_28799c` | `0x28799c` | `0x2e1c060` | 新增 |
| `ft_28a30c` | `0x28a30c` | `0x2e1c080` | 新增 |
| `ft_283bb8` | `0x283bb8` | `0x2e1c0a0` | 新增 |
| `ft_51bed0` | `0x51bed0` | `0x2e1c0c0` | 新增 |
| `ft_2861f0` | `0x2861f0` | `0x2e1c0e0` | 新增 |
| `ft_6f0c70` | `0x6f0c70` | `0x2e1c100` | 新增 |
| `ft_6f1ae8` | `0x6f1ae8` | `0x2e1b7a4` | 跳过：已由 Overhaul 预加载（stub 0x2e1b7a4） |
| `ft_55bac0` | `0x55bac0` | `0x2e1c120` | 新增 |
| `ft_714e34` | `0x714e34` | `0x2e1c140` | 新增 |
| `ft_713cc4` | `0x713cc4` | `0x2e1c160` | 新增 |
| `ft_5c1fa4` | `0x5c1fa4` | `0x2e1c180` | 新增 |
| `ft_713db8` | `0x713db8` | `0x2e1c1a0` | 新增 |
| `ft_288d10` | `0x288d10` | `0x2e1c1c0` | 新增 |
