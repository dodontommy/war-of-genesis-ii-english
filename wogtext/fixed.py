"""Fixed-size strings: program-file text, item names, town NPC labels, roster names.

These can't move, so English must fit the bytes the Korean string used plus the zero padding after it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

HANGUL = re.compile("[가-힣]")
ITEM_SIZE, ITEM_NAME_AT, ITEM_NAME_FIELD = 66, 1, 15


class FixedError(ValueError):
    pass


@dataclass
class Slot:
    id: str
    offset: int
    raw: bytes
    capacity: int      # bytes of text that fit (a NUL always follows)

    @property
    def text(self) -> str:
        return self.raw.decode("johab")


def _decodes(raw: bytes) -> str | None:
    try:
        s = raw.decode("johab")
    except UnicodeDecodeError:
        return None
    if HANGUL.search(s) and all(c == "\n" or ord(c) >= 0x20 for c in s):
        return s
    return None


def find(data: bytes) -> list[Slot]:
    """Every NUL-terminated Korean string; capacity runs over the zero padding up to the next byte in use."""
    slots, i, n = [], 0, len(data)
    while i < n:
        if data[i] != 0 and (i == 0 or data[i - 1] == 0):
            end = data.find(b"\0", i)
            if end > i and _decodes(data[i:end]):
                z = end
                while z < n and data[z] == 0:
                    z += 1
                slots.append(Slot(str(i), i, data[i:end], z - i - 1))
                i = z
                continue
        i += 1
    return slots


def at(data: bytes, offset: int) -> Slot | None:
    """The Korean string starting exactly at `offset`, with its zero padding, or None."""
    end = data.find(b"\0", offset)
    if end <= offset or not _decodes(data[offset:end]):
        return None
    z = end
    while z < len(data) and data[z] == 0:
        z += 1
    return Slot(str(offset), offset, data[offset:end], z - offset - 1)


def items(data: bytes) -> dict[str, Slot]:
    out = {}
    for k in range(len(data) // ITEM_SIZE):
        o = k * ITEM_SIZE + ITEM_NAME_AT
        raw = data[o:o + ITEM_NAME_FIELD].split(b"\0", 1)[0]
        if raw:
            out[f"i{k:03d}"] = Slot(f"i{k:03d}", o, raw, ITEM_NAME_FIELD - 1)
    return out


def apply(data: bytes, slots: dict, replacements: dict) -> bytes:
    """slots and replacements share keys (offset ints or ids); replacement values are raw game bytes."""
    out = bytearray(data)
    for key, new in replacements.items():
        s = slots.get(key)
        if s is None:
            raise FixedError(f"no fixed string at {key!r}")
        if b"\0" in new:
            raise FixedError(f"{key}: NUL inside text")
        if len(new) > s.capacity:
            raise FixedError(f"{key}: {len(new)} bytes, room for {s.capacity}: {new!r}")
        size = max(len(s.raw), len(new)) + 1
        out[s.offset:s.offset + size] = new.ljust(size, b"\0")
    return bytes(out)
