# 历史构建脚本（仅作实现记录）
# 原始会话使用 <WORK> 作为本机工作目录；生产环境请使用 PPTC_Compat/regenerate_compat.py。
# 本文件中的路径占位符 <WORK> 需按你的本机目录调整。

"""Extend MHGU-Overhaul's preloaded PPTC trampoline table for third-party hook mods.

Reads the *original* main text, the backup preload subsdk1 and main IPS, and writes
new subsdk1 + main IPS files plus a mapping report.

Trampoline format used by the Overhaul (same as its own hooks):
    [original instruction 0]
    [original instruction 1]
    ldr pc, [pc, #-4]
    .word main_base + target + 8
    (padding to 32 bytes)

and the main entry is replaced by:
    ldr pc, [pc, #-4]
    .word subsdk1_base + stub_offset

PPTC caches only the first `ldr pc` (4 bytes) because it ends the basic block; the
literal at target+4 is read from guest memory at runtime, so Forge's normal
runtime hook (which rewrites those two words) continues to work under PPTC.
"""
from pathlib import Path
import struct
import hashlib

BASE = Path(r"<WORK>/_analysis\trampoline_build")
BACKUP = Path(r"<WORK>/_backup_20261219_trampoline")
MAIN_TEXT = Path(r"<WORK>/_analysis\main_text.bin")

MAIN_BASE = 0x704000
SUBSDK1_BASE = 0x2E19000
SUBSDK1_TEXT_FILE = 0x100
SUBSDK1_TEXT_SIZE = 0x4000
STUB_START = 0x2FC0
STUB_STRIDE = 0x20

HUD_TARGETS = [0x170968, 0x9D6F8]
# All free_transmog hook targets decoded from free_transmog.nro's forge_onInit.
# 0x3e0db8 is already covered by the Overhaul's own trampoline table (and is skipped).
FT_TARGETS = [
    0x3E1208, 0x3E0DB8, 0x2899FC, 0x28799C, 0x28A30C, 0x283BB8,
    0x51BED0, 0x2861F0, 0x6F0C70, 0x55BAC0, 0x714E34, 0x713CC4,
    0x5C1FA4, 0x713DB8, 0x288D10,
]
TARGETS = HUD_TARGETS + FT_TARGETS


def parse_ips(data):
    assert data[:5] == b"IPS32", data[:5]
    pos = 5
    entries = []
    while data[pos:pos + 4] != b"EEOF":
        off = struct.unpack_from(">I", data, pos)[0]
        size = struct.unpack_from(">H", data, pos + 4)[0]
        pos += 6
        if size == 0:
            rle_n = struct.unpack_from(">H", data, pos)[0]
            val = data[pos + 2]
            pos += 3
            entries.append((off, bytes([val]) * rle_n))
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
    BASE.mkdir(parents=True, exist_ok=True)
    text = MAIN_TEXT.read_bytes()
    subsdk1 = (BACKUP / "subsdk1").read_bytes()
    ips = (BACKUP / "main.ips").read_bytes()
    entries = parse_ips(ips)

    # existing text coverage (IPS offset = text offset + 0x100)
    existing = [(o - 0x100, len(d)) for o, d in entries]

    def covered(t):
        return [x for x in existing if x[0] <= t < x[0] + x[1]]

    chosen = []
    skipped = []
    for t in TARGETS:
        if covered(t):
            skipped.append((t, covered(t)))
        else:
            chosen.append(t)
    print("targets", len(TARGETS), "new", len(chosen), "skipped", [(hex(t), c) for t, c in skipped])
    assert [t for t, _ in skipped] == [0x3E0DB8], "unexpected existing coverage"

    next_off = STUB_START
    new_stubs = []
    new_entries = []
    for t in chosen:
        raw = text[t:t + 8]
        w0, w1 = struct.unpack("<II", raw)
        # no PC-relative branch in the copied pair
        assert (w0 & 0x0F000000) != 0x0A000000 and (w1 & 0x0F000000) != 0x0A000000, (hex(t), hex(w0), hex(w1))
        stub_addr = SUBSDK1_BASE + next_off
        stub = raw + struct.pack("<II", 0xE51FF004, MAIN_BASE + t + 8)
        stub = stub.ljust(STUB_STRIDE, b"\x00")
        assert len(stub) == STUB_STRIDE
        file_off = SUBSDK1_TEXT_FILE + next_off
        subsdk1 = bytearray(subsdk1)
        assert subsdk1[file_off:file_off + STUB_STRIDE] == b"\x00" * STUB_STRIDE, hex(next_off)
        subsdk1[file_off:file_off + STUB_STRIDE] = stub
        new_stubs.append((t, stub_addr, next_off, w0, w1))
        new_entries.append((t + 0x100, struct.pack("<II", 0xE51FF004, stub_addr)))
        next_off += STUB_STRIDE
    assert next_off <= SUBSDK1_TEXT_SIZE
    subsdk1 = bytes(subsdk1)

    # no overlaps among old and new patches
    all_patches = existing + [(o - 0x100, len(d)) for o, d in new_entries]
    all_patches.sort()
    for i in range(1, len(all_patches)):
        assert all_patches[i - 1][0] + all_patches[i - 1][1] <= all_patches[i][0], "IPS overlap"

    new_ips = encode_ips(entries + new_entries)
    (BASE / "subsdk1").write_bytes(subsdk1)
    (BASE / "main.ips").write_bytes(new_ips)

    print("subsdk1", len(subsdk1), hashlib.sha256(subsdk1).hexdigest())
    print("main.ips", len(new_ips), hashlib.sha256(new_ips).hexdigest())
    print("stub map:")
    for t, addr, off, w0, w1 in new_stubs:
        print(f"  main+0x{t:08x} -> stub 0x{addr:08x} (subsdk1+0x{off:x})  orig={w0:08x} {w1:08x}")
    (BASE / "stub_map.txt").write_text(
        "\n".join(f"0x{t:08x} 0x{addr:08x}" for t, addr, *_ in new_stubs) + "\n", encoding="ascii"
    )


if __name__ == "__main__":
    main()
