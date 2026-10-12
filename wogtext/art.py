"""English drawn into the game's picture files, in the style of what it replaces.

SPECIAL.ICO holds the battle-ring technique glyphs (single hanja), four frames each: rest, a 3-row stretch, a 1-row
stretch, rest again (a bounce), anchored at the bottom edge. Each glyph becomes a word in 3x5 capitals: white ink,
a light-blue outline and a black shadow one pixel down and left, the ring's own palette indices.
"""
from __future__ import annotations

from . import sprite

INK, EDGE, SHADOW = 1, 42, 0         # GENESIS.PAL: white, light blue, black

FONT = {
    "A": [".#.", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", ".##"], "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
    "G": [".##", "#..", "#.#", "#.#", ".##"], "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"], "J": ["..#", "..#", "..#", "#.#", ".#."],
    "K": ["#.#", "#.#", "##.", "#.#", "#.#"], "L": ["#..", "#..", "#..", "#..", "###"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"], "N": ["#..#", "##.#", "#.##", "#..#", "#..#"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."], "P": ["##.", "#.#", "##.", "#..", "#.."],
    "Q": [".#.", "#.#", "#.#", "##.", ".##"], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": [".##", "#..", ".#.", "..#", "##."], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"], "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    "W": ["#...#", "#...#", "#.#.#", "##.##", "#...#"], "X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."], "Z": ["###", "..#", ".#.", "#..", "###"],
}
BOUNCE = (0, 3, 1, 0)               # extra rows per frame, as in the original glyphs (13, 16, 14, 13 tall)
STRETCH_ROWS = (3, 5, 7)            # rows doubled for the stretch, top first


def _ink(word: str) -> set[tuple[int, int]]:
    ink, x0 = set(), 0
    for ch in word:
        g = FONT[ch]
        ink |= {(x0 + x, y) for y, row in enumerate(g) for x, c in enumerate(row) if c == "#"}
        x0 += len(g[0]) + 1
    return ink


def _holes(ink: set[tuple[int, int]]) -> set[tuple[int, int]]:
    """Pixels enclosed by ink (the counters of A, B, D, O, P, Q, R), found by flooding in from outside."""
    xs, ys = [x for x, _ in ink], [y for _, y in ink]
    x0, x1, y0, y1 = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1
    outside, todo = set(), [(x0, y0)]
    while todo:
        x, y = todo.pop()
        if (x, y) in outside or (x, y) in ink or not (x0 <= x <= x1 and y0 <= y <= y1):
            continue
        outside.add((x, y))
        todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)} - outside - ink


def _base(word: str) -> tuple[dict[tuple[int, int], int], int, int]:
    """Rest frame: ink with an 8-way outline and a down-left shadow, inside a 1px margin. A letter's counters are
    filled with the shadow colour: in the outline colour they would close up at 3x5."""
    ink = {(x + 2, y + 1) for x, y in _ink(word)}
    holes = _holes(ink)
    edge = {(x + dx, y + dy) for x, y in ink for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - ink - holes
    shadow = ({(x - 1, y + 1) for x, y in ink | edge} - ink - edge) | holes
    px = {p: SHADOW for p in shadow} | {p: EDGE for p in edge} | {p: INK for p in ink}
    w = max(x for x, _ in px) + 1
    h = max(y for _, y in px) + 1
    return px, w, h


def _stretch(px: dict[tuple[int, int], int], extra: int) -> dict[tuple[int, int], int]:
    rows = STRETCH_ROWS[:extra]
    out = {}
    for (x, y), c in px.items():
        shift = sum(1 for r in rows if y > r)
        out[(x, y + shift)] = c
        if y in rows:
            out[(x, y + shift + 1)] = c
    return out


def ring_label(word: str, bottom: int) -> list[sprite.Sprite]:
    """The four bounce frames for `word`, centred on the anchor, bottom edge at `bottom` like the glyph."""
    px, w, h = _base(word.upper())
    frames = []
    for extra in BOUNCE:
        hh = h + extra
        frames.append(sprite.Sprite(w=w, h=hh, dx=-(w // 2), dy=bottom - hh, pixels=_stretch(px, extra)))
    return frames


def patch_special(data: bytes, labels: list[str]) -> tuple[bytes, int]:
    """Replace glyph k (frames 4k..4k+3) with labels[k]; glyphs past the list stay as they are."""
    sprites = sprite.parse(data)
    n = 0
    for k, word in enumerate(labels):
        if not word or 4 * k + 3 >= len(sprites):
            continue
        rest = sprites[4 * k]
        h = ring_label(word, bottom=0)[0].h                 # labels are shorter than the glyphs: centre them
        sprites[4 * k: 4 * k + 4] = ring_label(word, bottom=rest.dy + rest.h - (rest.h - h) // 2)
        n += 4
    return (sprite.rebuild(data, sprites), n) if n else (data, 0)
