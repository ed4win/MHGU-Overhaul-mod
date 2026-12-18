# 历史构建脚本（仅作实现记录）
# 原始会话使用 <WORK> 作为本机工作目录；生产环境请使用 PPTC_Compat/regenerate_compat.py。
# 本文件中的路径占位符 <WORK> 需按你的本机目录调整。

"""Minimal PPTC preload trampoline extension for mhgu_damage_hud.

Adds only the two HUD hook entry points (0x170968, 0x9D6F8) to Overhaul's
preloaded trampoline table:
  - appends two 0x20-byte stubs to subsdk1's text section
  - updates the NSO TextHash at header offset 0xA0
  - appends two 8-byte ldr-pc entry patches to the main IPS

Inputs are the backups taken before modifying Overhaul
(<WORK>/_backup_20261219_hud_pptc).
"""
from pathlib import Path
import hashlib
import json
import struct

ROOT = Path(r"<WORK>/_analysis\hud_pptc_build")
BK = Path(r"<WORK>/_backup_20261219_hud_pptc")
MAIN_TEXT = Path(r"<WORK>/_analysis\main_text.bin")
MAIN_BASE = 0x704000
SUBSDK1_BASE = 0x2E19000
SUBSDK1_TEXT_FILE = 0x100
SUBSDK1_TEXT_SIZE = 0x4000
STUB_START = 0x2FC0
STUB_STRIDE = 0x20
TARGETS = [0x170968, 0x9D6F8]


def parse_ips(data):
    assert data[:5] == b"IPS32", data[:5]
    pos = 5
    entries = []
    while data[pos:pos + 4] != b"EEOF":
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


def encode_ips(entries):
    out = bytearray(b"IPS32")
    for off, payload in sorted(entries, key=lambda x: x[0]):
        assert 0 < len(payload) <= 0xFFFF
        out += struct.pack(">I", off) + struct.pack(">H", len(payload)) + payload
    out += b"EEOF"
    return bytes(out)


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    text = MAIN_TEXT.read_bytes()
    subsdk1 = bytearray((BK / "subsdk1").read_bytes())
    ips = (BK / "main.ips").read_bytes()
    entries = parse_ips(ips)

    covers = [(o - 0x100, len(d)) for o, d in entries]

    def covered(t):
        return [(a, b) for a, b in covers if a <= t < a + b]

    chosen = [t for t in TARGETS if not covered(t)]
    assert chosen == TARGETS, [(hex(t), covered(t)) for t in TARGETS if covered(t)]

    # Sanity: original prologue words and no PC-relative branch in the copied pair.
    for t in TARGETS:
        w0, w1 = struct.unpack_from("<II", text, t)
        assert (w0 & 0x0F000000) != 0x0A000000 and (w1 & 0x0F000000) != 0x0A000000
        assert subsdk1[SUBSDK1_TEXT_FILE + STUB_START:SUBSDK1_TEXT_FILE + STUB_START + 0x40] == b"\x00" * 0x40

    stubs = []
    new_entries = []
    off = STUB_START
    for t in TARGETS:
        raw = text[t:t + 8]
        w0, w1 = struct.unpack("<II", raw)
        stub_addr = SUBSDK1_BASE + off
        stub = raw + struct.pack("<II", 0xE51FF004, MAIN_BASE + t + 8)
        stub = stub.ljust(STUB_STRIDE, b"\x00")
        file_off = SUBSDK1_TEXT_FILE + off
        subsdk1[file_off:file_off + STUB_STRIDE] = stub
        stubs.append({"target": t, "stub_mem": stub_addr, "stub_off": off, "w0": w0, "w1": w1})
        new_entries.append((t + 0x100, struct.pack("<II", 0xE51FF004, stub_addr)))
        off += STUB_STRIDE

    assert off <= SUBSDK1_TEXT_SIZE
    assert len(subsdk1) == 24832

    # Update NSO TextHash (SHA-256 of the whole 0x4000-byte text section).
    text_hash = hashlib.sha256(bytes(subsdk1[SUBSDK1_TEXT_FILE:SUBSDK1_TEXT_FILE + SUBSDK1_TEXT_SIZE])).digest()
    subsdk1[0xA0:0xC0] = text_hash
    subsdk1 = bytes(subsdk1)
    assert hashlib.sha256(subsdk1[0x100:0x4100]).digest() == subsdk1[0xA0:0xC0]

    # No overlap among all patches.
    allp = sorted(covers + [(o - 0x100, len(d)) for o, d in new_entries])
    for i in range(1, len(allp)):
        assert allp[i - 1][0] + allp[i - 1][1] <= allp[i][0], "IPS overlap"

    new_ips = encode_ips(entries + new_entries)
    (ROOT / "subsdk1").write_bytes(subsdk1)
    (ROOT / "main.ips").write_bytes(new_ips)

    report = {
        "targets": [hex(t) for t in TARGETS],
        "stubs": [
            {k: (hex(v) if isinstance(v, int) else v) for k, v in s.items()} for s in stubs
        ],
        "subsdk1": {"bytes": len(subsdk1), "sha256": hashlib.sha256(subsdk1).hexdigest(), "text_sha256": text_hash.hex()},
        "main_ips": {"bytes": len(new_ips), "sha256": hashlib.sha256(new_ips).hexdigest()},
    }
    (ROOT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
