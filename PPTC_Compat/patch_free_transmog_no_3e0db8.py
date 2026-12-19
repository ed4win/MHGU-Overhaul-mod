#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Create the Overhaul-compatible Free-Transmog NRO (skip its 0x3E0DB8 hook).

Why:
    Overhaul's MHGU_ITEM_A installs a preloaded hook at main+0x3E0DB8
    ("character") and expects the caller to be the original game return
    address 0x3E25A8.  Free-Transmog's load_character hook wraps the same
    entry; with that hook present Overhaul logs
    ``character_non_restore_caller`` instead of
    ``character_box_equal_not_save``, and the native smithy expansion
    (6 rows: 装备扩孔 / 工具升级) does not initialize.

What this patch changes:
    Exactly one instruction: in Free-Transmog's forge_onInit, NOP the
    ``bl 0x230e8`` at file offset 0xF490 that registers the 0x3E0DB8
    load_character hook.  The 0x3E1208 copy_saved_equipment hook, the
    0x3E0DB8 compatibility probe, and all other Free-Transmog hooks are
    left untouched.  In the NS build the 0x6F1AE8 registration call is
    already absent (Overhaul preloads that entry too).

Result:
    Input  SHA-256 c34650ff8d2c5278d0d84ca0e85b27b444c0b89add80622262c7f0742349f594
    Output SHA-256 8736b048998df629001be9fbf5d8be722876e66dfe67e2a812d405f91a2828ce

Usage:
    python -X utf8 patch_free_transmog_no_3e0db8.py --input <original/free_transmog.nro> --output <patched/free_transmog.nro>
    python -X utf8 patch_free_transmog_no_3e0db8.py --check <file>       # verify patched/unpatched hash
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ORIGINAL_SHA256 = "c34650ff8d2c5278d0d84ca0e85b27b444c0b89add80622262c7f0742349f594"
PATCHED_SHA256 = "8736b048998df629001be9fbf5d8be722876e66dfe67e2a812d405f91a2828ce"
PATCH_OFFSET = 0xF490
ORIGINAL_WORD = bytes.fromhex("144f00eb")   # bl 0x230e8 (register 0x3e0db8 hook)
PATCHED_WORD = bytes.fromhex("0000a0e1")    # mov r0, r0 (NOP)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", type=Path, help="original (unpatched) free_transmog.nro")
    ap.add_argument("--output", type=Path, help="output patched NRO")
    ap.add_argument("--check", type=Path, help="only identify an existing NRO")
    args = ap.parse_args()

    if args.check:
        h = sha256(args.check.read_bytes())
        kind = "original" if h == ORIGINAL_SHA256 else "patched" if h == PATCHED_SHA256 else "unknown"
        print(f"{args.check}: {h} ({kind})")
        return 0 if kind != "unknown" else 2

    if not args.input or not args.output:
        ap.error("--input and --output are required (or use --check)")
    data = bytearray(args.input.read_bytes())
    h = sha256(data)
    if h == PATCHED_SHA256:
        print("输入已经是打补丁版本。")
        args.output.write_bytes(data)
        return 0
    if h != ORIGINAL_SHA256:
        print(f"[错误] 输入不是已知的原始 Free-Transmog NRO。\n  实际: {h}\n  期望: {ORIGINAL_SHA256}", file=sys.stderr)
        return 2
    if data[PATCH_OFFSET:PATCH_OFFSET + 4] != ORIGINAL_WORD:
        print(f"[错误] 文件偏移 0x{PATCH_OFFSET:X} 不是预期的 bl 0x230e8（实际 {data[PATCH_OFFSET:PATCH_OFFSET + 4].hex()}）。", file=sys.stderr)
        return 2
    data[PATCH_OFFSET:PATCH_OFFSET + 4] = PATCHED_WORD
    out = bytes(data)
    out_hash = sha256(out)
    if out_hash != PATCHED_SHA256:
        print(f"[错误] 补丁后哈希与预期不符: {out_hash}", file=sys.stderr)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(out)
    print(f"已生成: {args.output}")
    print(f"原始 SHA-256: {h}")
    print(f"补丁 SHA-256: {out_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
