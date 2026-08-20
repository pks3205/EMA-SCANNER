#!/usr/bin/env python3
"""Generate simple PWA PNG icons without third-party image libs."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path


def png(size: int, rgb: tuple[int, int, int] = (11, 16, 23)) -> bytes:
    raw = bytearray()
    cx = cy = size / 2
    gold = (212, 179, 106)
    for y in range(size):
        raw.append(0)
        for x in range(size):
            dx, dy = x - cx + 0.5, y - cy + 0.5
            r = (dx * dx + dy * dy) ** 0.5
            # dark bg
            px = list(rgb)
            for rad, w in ((size * 0.42, 2), (size * 0.28, 2), (size * 0.08, 4)):
                if abs(r - rad) < w:
                    px = list(gold)
            if r < size * 0.04:
                px = list(gold)
            if abs(dx) < size * 0.02 and r < size * 0.42:
                px = list(gold)
            raw.extend(px)
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")


def main() -> None:
    out = Path(__file__).resolve().parents[1] / "frontend" / "public" / "icons"
    out.mkdir(parents=True, exist_ok=True)
    (out / "icon-192.png").write_bytes(png(192))
    (out / "icon-512.png").write_bytes(png(512))
    print("wrote", out)


if __name__ == "__main__":
    main()
