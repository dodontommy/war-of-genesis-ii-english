"""The game's English letters (NEWASCII.FNT): 256 glyphs of 8x16 pixels, one byte per row, high bit leftmost.

CHP.EXE, COMBATII.EXE and PACK.EXE load the file at start; the game draws each glyph in the text colour with a
one-pixel black outline all round. translation/font.txt redraws glyphs as text grids: a "== XX name" header
(XX = character code in hex), then 16 rows of 8, '#' for ink and '.' for blank. Lines starting with '#' and a space
are comments.
"""
from __future__ import annotations


class FontError(ValueError):
    pass


def parse(src: str) -> dict[int, bytes]:
    glyphs: dict[int, list[str]] = {}
    rows = None
    for line in src.splitlines():
        if line.startswith("== "):
            rows = glyphs.setdefault(int(line.split()[1], 16), [])
        elif line.strip() and not line.startswith("# ") and rows is not None:
            rows.append(line.strip())
    out = {}
    for code, rows in glyphs.items():
        if len(rows) != 16 or any(len(r) != 8 or set(r) - {"#", "."} for r in rows):
            raise FontError(f"glyph {code:02X} is not 16 rows of 8 '#'/'.' cells")
        out[code] = bytes(sum(0x80 >> x for x, c in enumerate(r) if c == "#") for r in rows)
    return out


def patch(data: bytes, glyphs: dict[int, bytes]) -> tuple[bytes, int]:
    out = bytearray(data)
    n = 0
    for code, rows in glyphs.items():
        at = slice(code * 16, code * 16 + 16)
        if out[at] != rows:
            out[at] = rows
            n += 1
    return bytes(out), n
