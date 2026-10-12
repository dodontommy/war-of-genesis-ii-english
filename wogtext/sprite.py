"""Softmax sprite banks ("New Fast&Compress Sprite Ver3.0 for 13h mode"): *.ICO, *.SYB, *.SPR, *.CUR.

Bank: the 48-byte signature, " SOFTMAX(C)1994.", u16 0x031e @64, u16 sprite count @66, zeros to 128.
Sprite: u32 payload size, u16 w, u16 h, i16 dx, i16 dy (the anchor), then the payload:
  u16 runs, u16 start (screen offset of the first run, stride 320), then `runs` times
  u8 dwords, u8 bytes, 4*dwords+bytes palette indices, with a u16 screen skip between runs.
Pixels a run does not cover are transparent. A few banks (TEXT.CHR, TIME_GRA) hold raw bitmaps instead;
parse() keeps those as they are and encode() never writes one.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

SIGNATURE = b"New Fast&Compress Sprite Ver3.0 for 13h mode!!!. SOFTMAX(C)1994."
STRIDE = 320


class SpriteError(ValueError):
    pass


@dataclass
class Sprite:
    w: int
    h: int
    dx: int
    dy: int
    pixels: dict[tuple[int, int], int] = field(default_factory=dict)
    raw: bytes | None = None          # the payload as read, for sprites passed through untouched


def decode(w: int, h: int, payload: bytes) -> dict[tuple[int, int], int]:
    runs, pos = struct.unpack_from("<HH", payload, 0)
    s, i, px = payload[4:], 0, {}
    for r in range(runs):
        n = 4 * s[i] + s[i + 1]
        i += 2
        for k in range(n):
            y, x = divmod(pos + k, STRIDE)
            px[(x, y)] = s[i + k]
        i += n
        pos += n
        if r < runs - 1:
            pos += struct.unpack_from("<H", s, i)[0]
            i += 2
    return px


def encode(sp: Sprite) -> bytes:
    """One run per horizontal stretch of opaque pixels, in screen order."""
    runs, row = [], None
    for x, y in sorted(sp.pixels, key=lambda p: (p[1], p[0])):
        if row and row[1] == y and row[0] + len(row[2]) == x:
            row[2].append(sp.pixels[(x, y)])
        else:
            row = [x, y, [sp.pixels[(x, y)]]]
            runs.append(row)
    if not runs:
        return struct.pack("<HH", 1, 0) + b"\0\0"
    out = bytearray(struct.pack("<HH", len(runs), runs[0][1] * STRIDE + runs[0][0]))
    end = None
    for x, y, cols in runs:
        start = y * STRIDE + x
        if end is not None:
            out += struct.pack("<H", start - end)
        n = len(cols)
        out += bytes([n // 4, n % 4]) + bytes(cols)
        end = start + n
    return bytes(out)


def parse(data: bytes) -> list[Sprite]:
    if not data.startswith(SIGNATURE[:24]):
        raise SpriteError("not a Softmax sprite bank")
    n = struct.unpack_from("<H", data, 66)[0]
    off, out = 128, []
    for _ in range(n):
        size, w, h, dx, dy = struct.unpack_from("<IHHhh", data, off)
        payload = data[off + 12: off + 12 + size]
        off += 12 + size
        if len(payload) == 4 + w * h and struct.unpack_from("<HH", payload, 0) == (w, h):
            out.append(Sprite(w, h, dx, dy, raw=payload))
        else:
            out.append(Sprite(w, h, dx, dy, decode(w, h, payload), raw=payload))
    return out


def rebuild(header: bytes, sprites: list[Sprite]) -> bytes:
    """A bank with `header`'s first 128 bytes (count updated) and `sprites`, re-encoding only changed ones."""
    out = bytearray(header[:128])
    struct.pack_into("<H", out, 66, len(sprites))
    for sp in sprites:
        payload = sp.raw if sp.raw is not None else encode(sp)
        out += struct.pack("<IHHhh", len(payload), sp.w, sp.h, sp.dx, sp.dy) + payload
    return bytes(out)
