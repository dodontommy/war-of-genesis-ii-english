"""The opening movie (SOFTMAX.FLI): erase the Korean dialogue drawn into its frames and draw the English in.

The movie is a 320x200 Autodesk FLI with one palette: line-delta (LC) frames and some raw COPY frames. Edited
frames, and the frame after each edited run, are written back as raw COPY frames laid out like the movie's own,
so every delta that follows still applies to the picture it expects.

A segment is a run of frames that show the same text box. Its still picture is the frame of the run where the
text shows most (a portrait or a fading figure may cover it in the others). Korean pixels (the text colours, plus a pixel around them) inside the segment's erase rectangles are filled in
from the box around them, and the English is drawn on that clean still in the game's 8x16 font (NEWASCII.FNT):
text-colour ink with a dark outline. In each frame only pixels that show the still are replaced, so portraits and
fades drawn over the box stay on top, as they did over the Korean. A segment without text only erases. A dissolve
segment replaces its frames with a dither from the (edited) frame before it to the frame after it, for a transition
that would carry the Korean text along in perspective.
"""
from __future__ import annotations

import io
import struct
from dataclasses import dataclass, field

import numpy as np

W, H = 320, 200
STRONG = (181, 219, 173, 174)        # the dialogue text colours
INK, OUTLINE = 181, 10
IMAGE_CHUNKS = {7, 12, 13, 15, 16}   # SS2, LC, BLACK, BRUN, COPY: replaced by COPY; palette chunks are kept


@dataclass
class Segment:
    frames: tuple[int, int]                                  # first, last (inclusive)
    erase: list[tuple[int, int, int, int]]                   # x0, y0, x1, y1 (exclusive ends)
    text: list[tuple[int, int, str]] = field(default_factory=list)   # x, y (top of the 8x16 cell), line
    dissolve: bool = False


def segments(spec: list[dict]) -> list[Segment]:
    """translation/movie.yaml entries -> Segments."""
    return [Segment(tuple(e["frames"]), [tuple(r) for r in e.get("erase") or []],
                    [tuple(t) for t in e.get("text") or []], bool(e.get("dissolve"))) for e in spec]


def copy_chunk(a: np.ndarray) -> bytes:
    return struct.pack("<IH", W * H + 4, 16) + np.ascontiguousarray(a, np.uint8).tobytes()


def _frames(data: bytes) -> list[tuple[int, int]]:
    n = struct.unpack_from("<H", data, 6)[0]
    off, out = 128, []
    for _ in range(n + 1):                                   # + the loop frame
        size = struct.unpack_from("<I", data, off)[0]
        out.append((off, size))
        off += size
    return out


def _chunks(frame: bytes) -> list[tuple[int, bytes]]:
    n = struct.unpack_from("<H", frame, 6)[0]
    off, out = 16, []
    for _ in range(n):
        size, kind = struct.unpack_from("<IH", frame, off)
        out.append((kind, frame[off: off + size]))
        off += size
    return out


def _decode(data: bytes, upto: int) -> list[np.ndarray]:
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    out = []
    for k in range(upto + 1):
        im.seek(k)
        out.append(np.array(im))
    return out


def _grow(mask: np.ndarray) -> np.ndarray:
    """Mask plus its 8 neighbours (no wrap at the screen edges)."""
    p = np.pad(mask, 1)
    h, w = mask.shape
    out = mask.copy()
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            out |= p[dy: dy + h, dx: dx + w]
    return out


def _fill(a: np.ndarray, hole: np.ndarray) -> np.ndarray:
    """Fill hole pixels with the commonest colour around them, from the edges inwards."""
    a, hole = a.copy(), hole.copy()
    while hole.any():
        ys, xs = np.nonzero(hole & _grow(~hole))
        for y, x in zip(ys, xs):
            y0, y1, x0, x1 = max(0, y - 2), min(H, y + 3), max(0, x - 2), min(W, x + 3)
            vals = a[y0:y1, x0:x1][~hole[y0:y1, x0:x1]]
            a[y, x] = np.bincount(vals).argmax()
        hole[ys, xs] = False
    return a


def _rects(rects) -> np.ndarray:
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in rects:
        m[y0:y1, x0:x1] = True
    return m


def _draw(a: np.ndarray, text, font: bytes) -> np.ndarray:
    ink = np.zeros((H, W), bool)
    for x, y, line in text:
        for i, ch in enumerate(line):
            g = font[ord(ch) * 16: ord(ch) * 16 + 16]
            for r, bits in enumerate(g):
                for c in range(8):
                    px, py = x + 8 * i + c, y + r
                    if bits & (0x80 >> c) and 0 <= px < W and 0 <= py < H:
                        ink[py, px] = True
    edge = np.zeros_like(ink)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        edge |= np.roll(np.roll(ink, dy, 0), dx, 1)
    out = a.copy()
    out[edge & ~ink] = OUTLINE
    out[ink] = INK
    return out


def patch(data: bytes, segments: list[Segment], font: bytes) -> tuple[bytes, int]:
    if not segments:
        return data, 0
    last = max(s.frames[1] for s in segments) + 1
    pics = _decode(data, last)
    new: dict[int, np.ndarray] = {}
    for s in sorted(segments, key=lambda s: s.frames):
        a, b = s.frames
        region = _rects(s.erase)
        if s.dissolve:
            start, end = new.get(a - 1, pics[a - 1]), pics[b + 1]
            noise = np.random.default_rng(a).random((H, W))
            for k in range(a, b + 1):
                new[k] = np.where(noise < (k - a + 1) / (b - a + 2), end, start)
        elif s.text:
            still = max(pics[a: b + 1], key=lambda f: int((np.isin(f, STRONG) & region).sum()))
            korean = _grow(_grow(np.isin(still, STRONG))) & region       # strokes, their outline and shadow
            clean = _fill(still, korean)
            english = _draw(clean, s.text, font)
            ink = english != clean                           # the English letters and their outline
            for k in range(a, b + 1):
                f = pics[k]
                show = region & (f == still)
                # Where something is drawn over the box the movie blends the Korean into it: paint those pixels
                # over from the picture around them (not from the text), then letter the English on top.
                g = _fill(np.where(show, english, f), (korean & ~show) | ink)
                new[k] = np.where(ink, english, g)
        else:
            for k in range(a, b + 1):
                f = pics[k]
                new[k] = _fill(f, _grow(np.isin(f, STRONG)) & region)
    for s in segments:                                       # the frame after a run: its delta expects the old picture
        after = s.frames[1] + 1
        new.setdefault(after, pics[after])
    frames = _frames(data)
    out = bytearray(data[:128])
    for k, (off, size) in enumerate(frames):
        frame = data[off: off + size]
        if k in new:
            chunks = [c for kind, c in _chunks(frame) if kind not in IMAGE_CHUNKS] + [copy_chunk(new[k])]
            body = b"".join(chunks)
            frame = struct.pack("<IHH8x", 16 + len(body), 0xF1FA, len(chunks)) + body
        out += frame
    struct.pack_into("<I", out, 0, len(out))
    return bytes(out), len(new)
