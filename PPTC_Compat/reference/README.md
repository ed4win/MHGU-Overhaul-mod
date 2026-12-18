# reference/main_text.bin

本目录用于放置 `regenerate_compat.py` 校验目标 prologue 与生成 trampoline 所需的 **MHGU 1.4.0 `main` text 段**。

## 文件要求

- 路径：`PPTC_Compat\reference\main_text.bin`
- 大小：`20,913,644` 字节
- 起点：解压后的 `main` text（虚拟基址 `0x00704000`，文件偏移对应关系同 main text）
- SHA-256：`09ff3ff102cf7aa14c9be6be8b7fa70304ba7ab57ccd1215b17f7fb106428df0`

## 为什么没有随仓库提交

该文件是游戏本体可执行代码的提取段。为避免在公开仓库中分发游戏本体代码，本仓库只保留它的哈希与用途说明，不提交 `main_text.bin`（`.gitignore` 已忽略）。

## 如何准备

任选其一：

1. 从你自己的 MHGU 1.4.0 游戏 `main` NSO 提取 text 段，保存为上面的路径/大小，并核对 SHA-256。
2. 从你之前做 mod/分析的工作目录复制同名校验通过的 `main_text.bin`。

如果暂时没有该文件：

- 一键还原、一键启用仍可正常使用（它们不需要 main text）；
- 只有“一键重新生成”会中止并提示缺少 main 文本；也可通过 `--main-text <path>` 临时指定。

## 游戏版本变化时

若游戏本体/标题版本更新导致目标函数的原始 prologue 改变，`regenerate_compat.py` 会在校验阶段列出不一致并中止。此时需要：

1. 用新版本 `main` 重新提取 `main_text.bin`；
2. 更新 `regenerate_compat.py` 中的 `HUD_TARGETS` / `FT_TARGETS`（目标偏移与预期首两条指令）；
3. 用 `--main-text` 指定新文本，确认所有目标校验通过后再生成。
