"""Town event files (CSTLDATA/*.EVE): character names stored one byte per 16-bit word.

These names feed the speaker row of the town dialogue box. A name field is 20 words; text is
written back the same way, padded with zero words, and never past the field.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from . import text

FIELD_WORDS = 20
HANGUL = re.compile("[가-힣]")


@dataclass
class Slot:
    offset: int
    text: str
    capacity: int      # characters (bytes) that fit, a NUL word always follows


def find(data: bytes, english: bool = False) -> list[Slot]:
    out, i, n = [], 0, len(data) - 1
    while i < n:
        j, raw = i, bytearray()
        while j < n and data[j + 1] == 0 and data[j] != 0 and len(raw) < FIELD_WORDS:
            raw.append(data[j])
            j += 2
        if len(raw) >= 2:
            try:
                s = bytes(raw).decode("johab")
            except UnicodeDecodeError:
                s = ""
            ok = s and all(ord(c) >= 0x20 for c in s) and (HANGUL.search(s) or (english and s.isascii()))
            if ok:   # the field is always 20 words; bytes after the NUL are editor residue (often "!")
                out.append(Slot(i, s, FIELD_WORDS - 1))
                i = j
                continue
        i += 2   # retry one word on: a name may follow a word that is a number, not text
    return out


def tight_capacity(data: bytes, s: Slot) -> int:
    """Characters that fit using only the zero words that actually follow the name (CHAPDATA files,
    where the field size is not known)."""
    k = s.offset + 2 * len(s.text.encode("johab"))
    while k + 1 < len(data) and data[k] == 0 and data[k + 1] == 0 and (k - s.offset) // 2 < FIELD_WORDS:
        k += 2
    return (k - s.offset) // 2 - 1


def patch(data: bytes, names: dict[str, str], tight: bool = False) -> tuple[bytes, int]:
    """tight=True (world-map files): a name that doesn't fit the zero words after it is left alone."""
    out, n = bytearray(data), 0
    for s in find(data):
        key = text.name_key(s.text)
        if key not in names:
            continue
        raw = text.to_game(names[key])
        cap = tight_capacity(data, s) if tight else s.capacity
        if len(raw) > cap:
            if tight:
                continue
            raise text.TextError(f"EVE name {names[key]!r} longer than {cap}")
        old_words = len(s.text.encode("johab"))
        size = max(len(raw), old_words) + 1
        out[s.offset:s.offset + 2 * size] = b"".join(bytes([b, 0]) for b in raw.ljust(size, b"\0"))
        n += 1
    return bytes(out), n
