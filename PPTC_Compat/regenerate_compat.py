#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regenerate Overhaul PPTC trampoline compatibility for HUD + Free-Transmog.

Run after updating MHGU-Overhaul (so the current exefs/IPS/manifests are the
new *original* Overhaul files). The script:

  1. validates the current Overhaul files are a consistent original baseline
     (or the previously recorded original baseline);
  2. reads the current subsdk1 + main IPS, appends trampolines only for hook
     targets not already preloaded by the new Overhaul;
  3. updates NSO TextHash, appends IPS entries, updates the two manifests;
  4. refreshes 原版PPTC备份, compat_payload, hashes.json and backups;
  5. applies the new compatibility files by default.

Only the Python standard library is used. Intended to be launched with the
portable Python shipped with MHGU-Overhaul (or any Python 3.9+).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import subprocess
import sys
from datetime import datetime
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
ROOT = TOOL_DIR.parent
PAYLOAD = TOOL_DIR / "compat_payload"
ORIG_BACKUP = ROOT / "原版PPTC备份"
REF_MAIN = TOOL_DIR / "reference" / "main_text.bin"
HASHES_FILE = TOOL_DIR / "hashes.json"
HASHES_MD = TOOL_DIR / "HASHES.md"
BACKUPS = TOOL_DIR / "backups"

TITLE_DIR = ROOT / "app" / "portable" / "mods" / "contents" / "0100770008dd8000"
NATIVE_DIR = TITLE_DIR / "zz-native-dynamic-v1"
EXEFS_DIR = NATIVE_DIR / "exefs"
PLUGINS_DIR = NATIVE_DIR / "romfs" / "nativeNX" / "plugins"
CHEATS_DIR = TITLE_DIR / "cheats"

IPS_NAME = "FB08F1D20FD1204FE7070672777F869B00000000000000000000000000000000.ips"
PATHS = {
    "subsdk1": EXEFS_DIR / "subsdk1",
    "main.ips": EXEFS_DIR / IPS_NAME,
    "release-candidate.json": ROOT / "host" / "release-candidate.json",
    "package-files.json": ROOT / "package-files.json",
}
HUD_PATH = PLUGINS_DIR / "mhgu_damage_hud.nro"
# Free-Transmog must load after mhgu_runtime_probe.nro; see README "0x3E0DB8 冲突".
# Its patched NRO also skips the 0x3e0db8 hook so Overhaul's character observer
# sees the original caller and its native smithy UI ("装备扩孔"/"工具升级") works.
FREE_PATH = PLUGINS_DIR / "zz_free_transmog.nro"
FREE_LEGACY_PATHS = [
    PLUGINS_DIR / "free_transmog.nro",
    PLUGINS_DIR / "free_transmog.nro.off",
    PLUGINS_DIR / "zz_free_transmog.nro.off",
]
CHEAT_PATH = CHEATS_DIR / "FB08F1D20FD1204F.txt"
ENABLED_PATH = CHEATS_DIR / "enabled.txt"
BUILD_PATH = ROOT / "BUILD.json"

CHEAT_NAME = "道具箱 按住L=装备箱 按住R=随从装备箱 不按=原版道具箱 v2"
CHEAT_ENABLED_LINE = f"FB08F1D20FD1204F-<{CHEAT_NAME} Cheat>"

DEFAULT_MAIN_BASE = 0x704000
DEFAULT_SUB_BASE = 0x2E19000
STUB_STRIDE = 0x20
E51FF004 = 0xE51FF004

# HUD hook targets (from mhgu_damage_hud.nro install_hooks).
HUD_TARGETS = [
    ("hud_collision", 0x170968, (0xE92D41F0, 0xE24DD010)),
    ("hud_damage", 0x9D6F8, (0xE92D4BF0, 0xED2D8B02)),
]
# Free-Transmog NS package hook targets (all 17 hook targets referenced by forge_onInit).
# 0x3e0db8 and 0x6f1ae8 are normally already preloaded by Overhaul and are skipped
# dynamically. The NS build itself does not register its 0x6f1ae8 hook; the
# 0x3e0db8 hook is removed by our compatibility patch (see README).
FT_TARGETS = [
    ("ft_2add4", 0x2ADD4, (0xE92D4010, 0xE1A04000)),
    ("ft_3e1208", 0x3E1208, (0xE92D48F0, 0xE1A07002)),
    ("ft_3e0db8", 0x3E0DB8, (0xE92D4FF0, 0xE24DDFA1)),
    ("ft_2899fc", 0x2899FC, (0xE92D4070, 0xE1A05001)),
    ("ft_28799c", 0x28799C, (0xE92D48F0, 0xE24DD008)),
    ("ft_28a30c", 0x28A30C, (0xE92D4FF0, 0xE24DD00C)),
    ("ft_283bb8", 0x283BB8, (0xE92D41F0, 0xE24DD008)),
    ("ft_51bed0", 0x51BED0, (0xE92D4FF0, 0xE28DB01C)),
    ("ft_2861f0", 0x2861F0, (0xE92D4FF0, 0xE24DDF59)),
    ("ft_6f0c70", 0x6F0C70, (0xE92D4800, 0xE3A01001)),
    ("ft_6f1ae8", 0x6F1AE8, (0xE92D41F0, 0xE24DD018)),
    ("ft_55bac0", 0x55BAC0, (0xE92D4070, 0xE1A04003)),
    ("ft_714e34", 0x714E34, (0xE92D4070, 0xE24DD008)),
    ("ft_713cc4", 0x713CC4, (0xE92D4830, 0xE1A04000)),
    ("ft_5c1fa4", 0x5C1FA4, (0xE92D4010, 0xE1A04000)),
    ("ft_713db8", 0x713DB8, (0xE92D4070, 0xE1A04000)),
    ("ft_288d10", 0x288D10, (0xE92D4FF0, 0xE24DD004)),
]
ALL_TARGETS = HUD_TARGETS + FT_TARGETS


class RegenError(Exception):
    pass


def die(msg: str, code: int = 1) -> "NoReturn":
    print(f"\n[错误] {msg}", file=sys.stderr)
    raise SystemExit(code)


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def align_up(n: int, a: int) -> int:
    return (n + a - 1) // a * a


def parse_ips(data: bytes):
    if data[:5] != b"IPS32":
        raise RegenError("main IPS 不是 IPS32 格式")
    pos = 5
    entries = []
    while data[pos:pos + 4] != b"EEOF":
        if pos + 6 > len(data):
            raise RegenError("main IPS 截断")
        off = struct.unpack_from(">I", data, pos)[0]
        size = struct.unpack_from(">H", data, pos + 4)[0]
        pos += 6
        if size == 0:
            n = struct.unpack_from(">H", data, pos)[0]
            val = data[pos + 2]
            pos += 3
            entries.append((off, bytes([val]) * n))
        else:
            entries.append((off, data[pos:pos + size]))
            pos += size
    return entries


def encode_ips(entries) -> bytes:
    out = bytearray(b"IPS32")
    for off, payload in sorted(entries, key=lambda x: x[0]):
        if not (0 < len(payload) <= 0xFFFF):
            raise RegenError(f"IPS 条目长度异常: {off:#x}")
        out += struct.pack(">I", off) + struct.pack(">H", len(payload)) + payload
    out += b"EEOF"
    return bytes(out)


def parse_u32(data: bytes, off: int) -> int:
    return struct.unpack_from("<I", data, off)[0]


def game_running() -> bool:
    try:
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq Ryujinx.Ava.exe", "/NH"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10,
        )
        return b"ryujinx.ava.exe" in r.stdout.lower()
    except Exception:
        return False


def collect_subsdk1_base_candidates(build_obj, main_ips_entries, main_base: int,
                                    text_size: int, text_off: int, old_sub: bytes):
    cands = [DEFAULT_SUB_BASE]

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "subsdk1_base":
                    try:
                        val = int(str(v), 0)
                        if val > 0:
                            cands.append(val)
                    except Exception:
                        pass
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    if isinstance(build_obj, dict):
        walk(build_obj)
    # Deduplicate, preserving order.
    out = []
    for c in cands:
        if c not in out:
            out.append(c)
    return out


def find_entry_covering(entries, text_offset: int):
    """Return IPS entry (file_offset, payload) covering a text offset."""
    target_off = text_offset + 0x100  # main IPS offsets include 0x100 text base
    for off, payload in entries:
        if off <= target_off < off + len(payload):
            return off, payload
    return None


def validate_existing_preload(target: int, entry, sub_base: int, text_size: int,
                               main_base: int, sub_text: bytes):
    """Check that an existing IPS entry is an 8-byte ldr-pc trampoline into subsdk1."""
    if entry is None:
        return False, "无覆盖"
    off, payload = entry
    if off != target + 0x100:
        return False, f"已有补丁从 {off - 0x100:#x} 开始（不是目标入口）"
    if len(payload) < 8 or parse_u32(payload, 0) != E51FF004:
        return False, "入口不是 ldr pc 预加载 trampoline"
    literal = parse_u32(payload, 4)
    if not (sub_base <= literal < sub_base + text_size):
        return False, f"literal {literal:#x} 不在 subsdk1 范围"
    so = literal - sub_base
    if so + 0x20 > text_size:
        return False, "stub 超出 subsdk1 text"
    stub = sub_text[so:so + 0x20]
    if parse_u32(stub, 8) != E51FF004:
        return False, "subsdk1 中未找到对应 stub"
    jump = parse_u32(stub, 12)
    if jump != main_base + target + 8:
        return False, f"stub 跳回地址 {jump:#x} 与预期 {main_base + target + 8:#x} 不一致"
    return True, f"已由 Overhaul 预加载（stub {literal:#x}）"


def update_manifest_references(obj, mapping):
    if isinstance(obj, str):
        return mapping.get(obj, obj)
    if isinstance(obj, list):
        return [update_manifest_references(v, mapping) for v in obj]
    if isinstance(obj, dict):
        return {k: update_manifest_references(v, mapping) for k, v in obj.items()}
    return obj


def write_original_backup(orig_files: dict, stubs=None):
    ORIG_BACKUP.mkdir(parents=True, exist_ok=True)
    for name, data in orig_files.items():
        (ORIG_BACKUP / name).write_bytes(data)

    lines = [
        "MHGU-Overhaul 原版 PPTC 文件备份",
        "==================================",
        "",
        "本目录是最近一次重新生成兼容时，修改前的原版 4 个文件备份。",
        "一键还原脚本（..\\一键还原原版Overhaul文件.cmd）会读取本目录。",
        "",
        "文件对应关系：",
        "  subsdk1                  -> app\\portable\\mods\\contents\\0100770008dd8000\\zz-native-dynamic-v1\\exefs\\subsdk1",
        "  main.ips                 -> app\\portable\\mods\\contents\\0100770008dd8000\\zz-native-dynamic-v1\\exefs\\" + IPS_NAME,
        "  release-candidate.json   -> host\\release-candidate.json",
        "  package-files.json       -> package-files.json",
        "",
        "SHA-256：",
    ]
    sums = []
    for name in ("subsdk1", "main.ips", "release-candidate.json", "package-files.json"):
        data = orig_files[name]
        h = sha_bytes(data)
        sums.append(f"{h}  {name}")
        lines.append(f"  {h}  {name}  ({len(data)} bytes)")
    lines += [
        "",
        "注意：",
        "- 这里只备份了上述 4 个 Overhaul PPTC 相关文件，不是整个 MHGU-Overhaul 目录。",
        "- 还原脚本只写回这 4 个文件，不会改动 mhgu_damage_hud.nro、zz_free_transmog.nro 或 cheats。",
        "- 请勿直接删除本目录；还原脚本与重新生成脚本依赖它。",
        "",
    ]
    (ORIG_BACKUP / "README.txt").write_text("\n".join(lines), encoding="utf-8")
    (ORIG_BACKUP / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="ascii")


def write_hashes_md(h: dict):
    lines = [
        "# PPTC 兼容哈希清单",
        "",
        "> 本文件由 `regenerate_compat.py` 自动生成；脚本实际读取同目录 `hashes.json`。",
        "",
        f"- 生成时间：`{h['generated_at']}`",
        f"- 参考 main 文本：`{h['reference']['main_text.bin']['sha256']}`（{h['reference']['main_text.bin']['bytes']} bytes）",
        "",
        "## 原版（`原版PPTC备份\\`）",
        "",
        "| 文件 | 字节 | SHA-256 |",
        "|---|---:|---|",
    ]
    for name in ("subsdk1", "main.ips", "release-candidate.json", "package-files.json"):
        e = h["original"][name]
        lines.append(f"| `{name}` | {e['bytes']} | `{e['sha256']}` |")
    lines += [
        "",
        "## 兼容版（`compat_payload\\` 的 Overhaul 4 文件）",
        "",
        "| 文件 | 字节 | SHA-256 |",
        "|---|---:|---|",
    ]
    for name in ("subsdk1", "main.ips", "release-candidate.json", "package-files.json"):
        e = h["compat"][name]
        lines.append(f"| `{name}` | {e['bytes']} | `{e['sha256']}` |")
    lines += [
        "",
        "## 插件 / cheat 载荷（`compat_payload\\`）",
        "",
        "| 文件 | 字节 | SHA-256 |",
        "|---|---:|---|",
    ]
    for name, e in h["plugins"].items():
        lines.append(f"| `{name}` | {e['bytes']} | `{e['sha256']}` |")
    lines += [
        "",
        "> Free-Transmog 载荷（已打 0x3E0DB8 hook 跳过补丁）安装为 `zz_free_transmog.nro`，"
        "排在 `mhgu_runtime_probe.nro` 之后加载；其 17 个目标中 `0x3E0DB8`、`0x6F1AE8` 由 Overhaul 预加载（NS 构建不注册 0x6F1AE8 hook）；详见 `README.md`。",
        "",
        "## 本次新增的 trampoline",
        "",
        "| 名称 | main 目标 | stub 内存地址 | 状态 |",
        "|---|---|---|---|",
    ]
    for s in h.get("stubs", []):
        state = "跳过：" + s.get("note", "已预加载") if s.get("skipped") else "新增"
        lines.append(f"| `{s['name']}` | `{s['target']}` | `{s['stub']}` | {state} |")
    lines.append("")
    HASHES_MD.write_text("\n".join(lines), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Regenerate MHGU-Overhaul PPTC compatibility for HUD + Free-Transmog.")
    ap.add_argument("--main-text", type=Path, default=None,
                    help="可选：新的 main 文本（默认使用 PPTC_Compat/reference/main_text.bin）")
    ap.add_argument("--generate-only", action="store_true",
                    help="只生成/更新备份、载荷与哈希，不立即覆盖当前 Overhaul 文件")
    ap.add_argument("--no-cheat", action="store_true", help="应用时不合并道具箱三态金手指")
    args = ap.parse_args(argv)

    print("=== MHGU-Overhaul PPTC 兼容：重新生成 trampoline ===", flush=True)

    if game_running():
        die("检测到 Ryujinx 正在运行。请先完全退出游戏（包括启动器窗口），再运行本脚本。")

    # --- locate and read current baseline files ---
    for label, path in PATHS.items():
        if not path.is_file():
            die(f"找不到 {label}: {path}")
    cur_bytes = {}
    for name, path in PATHS.items():
        cur_bytes[name] = path.read_bytes()
    cur = {name: sha_bytes(data) for name, data in cur_bytes.items()}
    print("当前 4 文件：")
    for name in ("subsdk1", "main.ips", "release-candidate.json", "package-files.json"):
        print(f"  {name:24s} {len(cur_bytes[name]):7d}  {cur[name]}")

    hashes = None
    if HASHES_FILE.is_file():
        try:
            hashes = json.loads(HASHES_FILE.read_text(encoding="utf-8"))
        except Exception as e:
            die(f"hashes.json 无法解析: {e}")

    prev_orig = hashes.get("original") if hashes else None
    prev_compat = hashes.get("compat") if hashes else None
    if prev_compat and all(cur[name] == prev_compat.get(name, {}).get("sha256") for name in PATHS):
        die("当前 4 个文件仍然是上一版兼容构建（与 hashes.json 的 compat 完全相同）。\n"
            "请先升级 Overhaul，或先运行一键还原得到原版后再执行重新生成。", 2)

    # --- read main text and validate all target prologues ---
    main_text_path = args.main_text if args.main_text else REF_MAIN
    if not main_text_path.is_file():
        die(f"找不到 main 文本: {main_text_path}（可用 --main-text 指定）")
    main_text = main_text_path.read_bytes()
    main_text_hash = sha_bytes(main_text)
    print(f"main 文本: {main_text_path} ({len(main_text)} bytes, {main_text_hash})")

    main_base = DEFAULT_MAIN_BASE
    bad = []
    for name, target, (e0, e1) in ALL_TARGETS:
        w0, w1 = struct.unpack_from("<II", main_text, target)
        if (w0, w1) != (e0, e1):
            bad.append(f"  {name}: {target:#x} 实际 {w0:08x} {w1:08x}，期望 {e0:08x} {e1:08x}")
    if bad:
        die("main 文本中部分目标函数的原始 prologue 与预期不符。\n"
            "这通常表示游戏版本/标题更新了，需要更新目标偏移表与 main 文本：\n" + "\n".join(bad))
    print(f"已校验 {len(ALL_TARGETS)} 个目标函数的原始 prologue。")

    # --- inspect subsdk1 NSO header/text ---
    old_sub = cur_bytes["subsdk1"]
    flags = parse_u32(old_sub, 0x0C)
    text_off = parse_u32(old_sub, 0x10)
    text_size = parse_u32(old_sub, 0x18)
    if flags & 0x7:
        die(f"检测到 subsdk1 压缩段（flags={flags:#x}）；当前生成器只支持未压缩 NSO，需要适配。")
    if not (flags & 0x08):
        die(f"subsdk1 NSO 头未声明 text hash（flags={flags:#x}），无法安全更新。")
    if text_off + text_size > len(old_sub):
        die("subsdk1 text 范围超出文件。")
    old_text = old_sub[text_off:text_off + text_size]
    if sha_bytes(old_text) != old_sub[0xA0:0xC0].hex():
        die("subsdk1 头部 TextHash 与当前 text 段不一致；它可能不是原版/未修改状态。")

    entries = parse_ips(cur_bytes["main.ips"])

    build_obj = None
    if BUILD_PATH.is_file():
        try:
            build_obj = json.loads(BUILD_PATH.read_text(encoding="utf-8"))
        except Exception:
            build_obj = None
    sub_candidates = collect_subsdk1_base_candidates(build_obj, entries, main_base, text_size, text_off, old_sub)

    # Determine target plan and which existing IPS entries are valid preloads.
    # Try each candidate subsdk1 base until all existing covered targets validate.
    chosen_plan = None
    chosen_sub_base = None
    last_errors = []
    for sub_base in sub_candidates:
        plan = []
        errors = []
        for name, target, words in ALL_TARGETS:
            entry = find_entry_covering(entries, target)
            if entry is None:
                plan.append((name, target, words, False, "无覆盖，需新增"))
            else:
                ok, why = validate_existing_preload(target, entry, sub_base, text_size, main_base, old_text)
                if ok:
                    plan.append((name, target, words, True, why))
                else:
                    errors.append(f"  {name} ({target:#x}): {why}")
        if not errors:
            chosen_plan = plan
            chosen_sub_base = sub_base
            break
        last_errors = errors

    if chosen_plan is None:
        die("无法安全识别新版 Overhaul 对目标入口的既有补丁（详见下方）。\n"
            "如果新版 Overhaul 改变了预加载格式或 subsdk1 基址，需要适配生成器。\n"
            + "\n".join(last_errors or ["subsdk1 基址候选均不匹配"]))
    sub_base = chosen_sub_base
    needed = [p for p in chosen_plan if not p[3]]
    skipped = [p for p in chosen_plan if p[3]]
    print(f"subsdk1 base = {sub_base:#x}; 目标共 {len(chosen_plan)}，已预加载跳过 {len(skipped)}，需新增 {len(needed)}")
    for name, target, words, is_skipped, note in chosen_plan:
        if is_skipped:
            print(f"  [跳过] {name:14s} main+{target:#x}  {note}")

    # --- find free space at end of subsdk1 text ---
    last_nz = len(old_text) - 1
    while last_nz >= 0 and old_text[last_nz] == 0:
        last_nz -= 1
    stub_start = align_up(last_nz + 1, STUB_STRIDE) if last_nz >= 0 else 0
    need_bytes = len(needed) * STUB_STRIDE
    if stub_start + need_bytes > text_size:
        die(f"subsdk1 text 剩余空间不足：从 {stub_start:#x} 至 {text_size:#x}，需要 {need_bytes:#x} 字节。\n"
            f"需要重新安排代码洞或增大 subsdk1 text。")
    print(f"subsdk1 text 大小 {text_size:#x}，现有末尾 {last_nz + 1:#x}，新 stub 从 {stub_start:#x} 开始，共 {len(needed)} 个。")

    # --- build new subsdk1 ---
    new_sub = bytearray(old_sub)
    new_text = bytearray(old_text)
    new_entries = []
    stubs_info = []
    for i, (name, target, words, is_skipped, note) in enumerate(chosen_plan):
        if is_skipped:
            # Recover the existing literal for reporting if possible.
            entry = find_entry_covering(entries, target)
            lit = parse_u32(entry[1], 4) if entry and len(entry[1]) >= 8 else 0
            stubs_info.append({"name": name, "target": f"0x{target:x}", "stub": f"0x{lit:x}", "skipped": True, "note": note})
            continue
        off = stub_start + len(new_entries) * STUB_STRIDE
        stub_addr = sub_base + off
        raw = main_text[target:target + 8]
        w0, w1 = struct.unpack("<II", raw)
        if (w0, w1) != words:
            die(f"内部错误：{name} prologue 不一致")
        stub = raw + struct.pack("<II", E51FF004, main_base + target + 8)
        stub = stub.ljust(STUB_STRIDE, b"\x00")
        new_text[off:off + STUB_STRIDE] = stub
        new_entries.append((target + 0x100, struct.pack("<II", E51FF004, stub_addr)))
        stubs_info.append({"name": name, "target": f"0x{target:x}", "stub": f"0x{stub_addr:x}", "skipped": False, "note": "新增"})
    new_sub[text_off:text_off + text_size] = new_text
    new_text_hash = sha_bytes(bytes(new_text))
    new_sub[0xA0:0xC0] = bytes.fromhex(new_text_hash)
    new_sub = bytes(new_sub)
    if sha_bytes(new_sub[text_off:text_off + text_size]) != new_sub[0xA0:0xC0].hex():
        die("内部错误：新 subsdk1 TextHash 不一致")

    # --- build new IPS, preserving all old entries ---
    all_entries = list(entries) + new_entries
    allp = sorted((o, len(p)) for o, p in all_entries)
    for i in range(1, len(allp)):
        if allp[i - 1][0] + allp[i - 1][1] > allp[i][0]:
            die(f"IPS 补丁重叠：{allp[i - 1][0]:#x}+{allp[i - 1][1]:#x} 与 {allp[i][0]:#x}")
    new_ips = encode_ips(all_entries)
    new_sub_hash = sha_bytes(new_sub)
    new_ips_hash = sha_bytes(new_ips)
    print(f"新 subsdk1: {len(new_sub)} bytes  {new_sub_hash}")
    print(f"新 main.ips: {len(new_ips)} bytes  {new_ips_hash}")

    # --- update release-candidate.json (text replacement preserves formatting) ---
    old_sub_h = cur["subsdk1"]
    old_ips_h = cur["main.ips"]
    old_rc_h = cur["release-candidate.json"]
    old_pf_h = cur["package-files.json"]

    rc_text = cur_bytes["release-candidate.json"].decode("utf-8")
    if old_sub_h not in rc_text or old_ips_h not in rc_text:
        die("release-candidate.json 中未找到当前 subsdk1/main IPS 的哈希引用；新版清单格式可能已变化，需要适配生成器。")
    new_rc_text = rc_text.replace(old_sub_h, new_sub_hash).replace(old_ips_h, new_ips_hash)
    if new_rc_text == rc_text:
        die("release-candidate.json 未能更新哈希。")
    new_rc = new_rc_text.encode("utf-8")
    new_rc_hash = sha_bytes(new_rc)

    # validate RC fields
    try:
        rc_obj = json.loads(new_rc_text)
    except Exception as e:
        die(f"更新后的 release-candidate.json 无法解析: {e}")
    if isinstance(rc_obj.get("preload"), dict) and "sha256" in rc_obj["preload"]:
        if rc_obj["preload"]["sha256"].lower() != new_ips_hash:
            die("release-candidate.json 的 preload.sha256 未随新 IPS 更新。")
    pptc = rc_obj.get("pptc_compat")
    if isinstance(pptc, dict) and isinstance(pptc.get("files"), dict):
        vals = {str(v).lower() for v in pptc["files"].values()}
        if new_sub_hash not in vals or new_ips_hash not in vals:
            die("release-candidate.json 的 pptc_compat.files 未包含新的 subsdk1/main IPS 哈希。")

    # --- update package-files.json (hash + bytes; also RC entry) ---
    if old_sub_h not in cur_bytes["package-files.json"].decode("utf-8") or \
       old_ips_h not in cur_bytes["package-files.json"].decode("utf-8"):
        die("package-files.json 中未找到当前 subsdk1/main IPS 的哈希引用；新版清单格式可能已变化，需要适配生成器。")
    pf_obj = json.loads(cur_bytes["package-files.json"].decode("utf-8"))
    mapping = {old_sub_h: new_sub_hash, old_ips_h: new_ips_hash, old_rc_h: new_rc_hash}
    pf_obj = update_manifest_references(pf_obj, mapping)

    def update_pf_bytes(obj):
        if isinstance(obj, list):
            for v in obj:
                update_pf_bytes(v)
        elif isinstance(obj, dict):
            p = obj.get("path")
            if isinstance(p, str) and isinstance(obj.get("sha256"), str):
                if p.endswith("/exefs/subsdk1"):
                    obj["sha256"] = new_sub_hash
                    obj["bytes"] = len(new_sub)
                elif p.endswith("/FB08F1D20FD1204FE7070672777F869B00000000000000000000000000000000.ips"):
                    obj["sha256"] = new_ips_hash
                    obj["bytes"] = len(new_ips)
                elif p == "host/release-candidate.json":
                    obj["sha256"] = new_rc_hash
                    obj["bytes"] = len(new_rc)
            for v in obj.values():
                update_pf_bytes(v)

    update_pf_bytes(pf_obj)
    new_pf_text = json.dumps(pf_obj, ensure_ascii=False, indent=2) + "\n"
    new_pf = new_pf_text.encode("utf-8")
    new_pf_hash = sha_bytes(new_pf)

    # validate package-files references
    pf_check = json.loads(new_pf_text)

    def check_pf(obj):
        found = {"sub": False, "ips": False, "rc": False}
        if isinstance(obj, dict):
            p = obj.get("path")
            if isinstance(p, str) and "sha256" in obj:
                if p.endswith("/exefs/subsdk1"):
                    found["sub"] = obj["sha256"].lower() == new_sub_hash and obj.get("bytes") == len(new_sub)
                elif p.endswith("/FB08F1D20FD1204FE7070672777F869B00000000000000000000000000000000.ips"):
                    found["ips"] = obj["sha256"].lower() == new_ips_hash and obj.get("bytes") == len(new_ips)
                elif p == "host/release-candidate.json":
                    found["rc"] = obj["sha256"].lower() == new_rc_hash and obj.get("bytes") == len(new_rc)
            for v in obj.values():
                for k, vv in check_pf(v).items():
                    found[k] = found[k] or vv
        elif isinstance(obj, list):
            for v in obj:
                for k, vv in check_pf(v).items():
                    found[k] = found[k] or vv
        return found

    found = check_pf(pf_check)
    if not (found["sub"] and found["ips"]):
        die("更新后的 package-files.json 未正确包含新 subsdk1/main IPS 条目。")
    if any(isinstance(e, dict) and e.get("path") == "host/release-candidate.json" for e in pf_check.get("files", [])) and not found["rc"]:
        die("更新后的 package-files.json 未正确更新 host/release-candidate.json 哈希。")
    print(f"新 release-candidate.json: {len(new_rc)} bytes  {new_rc_hash}")
    print(f"新 package-files.json: {len(new_pf)} bytes  {new_pf_hash}")

    # --- validate plugin payload before touching anything ---
    plugins = {}
    for fname, path in {
        "mhgu_damage_hud.nro": PAYLOAD / "mhgu_damage_hud.nro",
        "free_transmog.nro": PAYLOAD / "free_transmog.nro",
        "cheat_itembox_three_state_v2.txt": PAYLOAD / "cheat_itembox_three_state_v2.txt",
    }.items():
        if not path.is_file():
            die(f"compat_payload 缺失插件载荷: {path}")
        data = path.read_bytes()
        plugins[fname] = {"bytes": len(data), "sha256": sha_bytes(data)}

    # --- backup current state ---
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = BACKUPS / f"regenerate_{stamp}"
    (backup_dir / "current_core").mkdir(parents=True, exist_ok=True)
    for name in ("subsdk1", "main.ips", "release-candidate.json", "package-files.json"):
        (backup_dir / "current_core" / name).write_bytes(cur_bytes[name])
    if ORIG_BACKUP.is_dir():
        shutil.copytree(ORIG_BACKUP, backup_dir / "previous_original_backup")
    if PAYLOAD.is_dir():
        shutil.copytree(PAYLOAD, backup_dir / "previous_compat_payload")
    for p in (HUD_PATH, FREE_PATH, *FREE_LEGACY_PATHS, CHEAT_PATH, ENABLED_PATH):
        if p.is_file():
            (backup_dir / "current_plugins").mkdir(exist_ok=True)
            if p == CHEAT_PATH:
                shutil.copy2(p, backup_dir / "current_plugins" / "FB08F1D20FD1204F.txt")
            elif p == ENABLED_PATH:
                shutil.copy2(p, backup_dir / "current_plugins" / "enabled.txt")
            else:
                shutil.copy2(p, backup_dir / "current_plugins" / p.name)
    print(f"已备份当前状态到: {backup_dir}")

    # --- write new original backup, compat payload, hashes ---
    orig_files = {
        "subsdk1": cur_bytes["subsdk1"],
        "main.ips": cur_bytes["main.ips"],
        "release-candidate.json": cur_bytes["release-candidate.json"],
        "package-files.json": cur_bytes["package-files.json"],
    }
    write_original_backup(orig_files, stubs_info)

    PAYLOAD.mkdir(parents=True, exist_ok=True)
    (PAYLOAD / "subsdk1").write_bytes(new_sub)
    (PAYLOAD / "main.ips").write_bytes(new_ips)
    (PAYLOAD / "release-candidate.json").write_bytes(new_rc)
    (PAYLOAD / "package-files.json").write_bytes(new_pf)

    new_hashes = {
        "schema": "mhgu.pptc-compat-hashes.v1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "reference": {
            "main_text.bin": {"bytes": len(main_text), "sha256": main_text_hash},
            "main_base": f"0x{main_base:08x}",
            "subsdk1_base": f"0x{sub_base:08x}",
        },
        "original": {name: {"bytes": len(orig_files[name]), "sha256": sha_bytes(orig_files[name])}
                     for name in ("subsdk1", "main.ips", "release-candidate.json", "package-files.json")},
        "compat": {
            "subsdk1": {"bytes": len(new_sub), "sha256": new_sub_hash},
            "main.ips": {"bytes": len(new_ips), "sha256": new_ips_hash},
            "release-candidate.json": {"bytes": len(new_rc), "sha256": new_rc_hash},
            "package-files.json": {"bytes": len(new_pf), "sha256": new_pf_hash},
        },
        "plugins": plugins,
        "stubs": stubs_info,
    }
    HASHES_FILE.write_text(json.dumps(new_hashes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_hashes_md(new_hashes)

    if args.generate_only:
        print("\n已按要求只生成：原版备份、compat_payload、hashes.json 已更新；当前 exefs/清单未改动。")
        return 0

    # --- apply compat ---
    # Order: subsdk1 first, then IPS, then manifests.
    for name, data in (("subsdk1", new_sub), ("main.ips", new_ips),
                       ("release-candidate.json", new_rc), ("package-files.json", new_pf)):
        dest = PATHS[name]
        dest.write_bytes(data)
    HUD_PATH.write_bytes((PAYLOAD / "mhgu_damage_hud.nro").read_bytes())
    FREE_PATH.write_bytes((PAYLOAD / "free_transmog.nro").read_bytes())
    for legacy in FREE_LEGACY_PATHS:
        if legacy.is_file():
            legacy.unlink()
            print(f"已移除旧加载名: {legacy.name}（Free-Transmog 统一使用 {FREE_PATH.name}）")

    if not args.no_cheat:
        block = (PAYLOAD / "cheat_itembox_three_state_v2.txt").read_text(encoding="utf-8").strip()
        text = CHEAT_PATH.read_text(encoding="utf-8") if CHEAT_PATH.is_file() else ""
        if f"[{CHEAT_NAME}]" not in text:
            text = text.rstrip() + "\r\n\r\n" + block + "\r\n"
            CHEAT_PATH.write_text(text, encoding="utf-8", newline="")
            print("已追加道具箱三态金手指。")
        else:
            print("道具箱三态金手指已存在，跳过追加。")
        etext = ENABLED_PATH.read_text(encoding="utf-8") if ENABLED_PATH.is_file() else ""
        if CHEAT_ENABLED_LINE not in etext:
            etext = etext.rstrip() + "\r\n" + CHEAT_ENABLED_LINE + "\r\n"
            ENABLED_PATH.write_text(etext, encoding="utf-8", newline="")
            print("已在 enabled.txt 启用道具箱三态金手指。")
        else:
            print("enabled.txt 已包含道具箱三态金手指。")

    # verify deployed files
    for name, expected in (("subsdk1", new_sub_hash), ("main.ips", new_ips_hash),
                           ("release-candidate.json", new_rc_hash), ("package-files.json", new_pf_hash)):
        if sha_file(PATHS[name]) != expected:
            die(f"部署后校验失败: {name}")
    if sha_file(HUD_PATH) != plugins["mhgu_damage_hud.nro"]["sha256"] or sha_file(FREE_PATH) != plugins["free_transmog.nro"]["sha256"]:
        die("部署后插件校验失败")
    if any(p.exists() for p in FREE_LEGACY_PATHS):
        die("旧加载名的 Free-Transmog NRO 未清理干净")

    print("\n=== 完成：已针对当前 Overhaul 重新生成并应用 PPTC 兼容 ===")
    print(f"新 subsdk1:   {new_sub_hash}")
    print(f"新 main.ips:  {new_ips_hash}")
    print(f"新 RC:        {new_rc_hash}")
    print(f"新 PF:        {new_pf_hash}")
    print("原版备份、compat_payload、hashes.json、HASHES.md 已同步更新。")
    print("现在可以运行 启动游戏.cmd；首次启动会按新 exefs/IPS 建立新的 PPTC 缓存。")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RegenError as e:
        print(f"\n[错误] {e}", file=sys.stderr)
        raise SystemExit(1)
