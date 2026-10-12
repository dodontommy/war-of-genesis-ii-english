"""Scene (.SCE) files: find the translatable text and rebuild them with replacements.

The format is written up in docs/notes/sce-format.md. Dialogue and captions live inside event chains
and may change length; the enclosing event's u16 length and the block table absorb the difference.
Unit names and the objective are fixed fields and are overwritten in place.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

CHAINS = {0: 4, 1: 4, 2: 6, 4: 3, 5: 4, 6: 4, 11: 1}   # block -> parameter bytes before the length
TERMINATOR = 0xFA
OBJECTIVE_AT, OBJECTIVE_FIELD = 225, 100
NAME_FIELD = 11
NAME_ANCHOR = b"\xff" * 8
OPCODES = {0x02: "dialogue", 0x73: "caption"}
PREFIX = {"dialogue": "d", "caption": "c", "name": "n"}
HANGUL = re.compile("[가-힣]")


class SceError(ValueError):
    pass


@dataclass
class Event:
    block: int
    start: int
    len_pos: int
    length: int

    @property
    def next(self) -> int:
        return self.len_pos + 2 + self.length


@dataclass
class Slot:
    id: str
    kind: str
    offset: int            # first byte of the text
    raw: bytes             # original text, without the NUL
    field: int | None = None   # fixed fields: bytes available including the NUL; None = growable
    speaker: int | None = None
    flag: int | None = None

    @property
    def growable(self) -> bool:
        return self.field is None

    @property
    def text(self) -> str:
        return self.raw.decode("johab")


@dataclass
class Scene:
    data: bytes
    table_pos: int
    events: list[Event]
    slots: list[Slot]

    @property
    def table_end(self) -> int:
        return self.table_pos + 48

    @property
    def block_ends(self) -> list[int]:
        return [self.table_end + _u32(self.data, self.table_pos + 4 * i) for i in range(12)]

    def slot(self, slot_id: str) -> Slot:
        for s in self.slots:
            if s.id == slot_id:
                return s
        raise SceError(f"no slot {slot_id!r}")


def _u16(d: bytes, i: int) -> int:
    return int.from_bytes(d[i:i + 2], "little")


def _u32(d: bytes, i: int) -> int:
    return int.from_bytes(d[i:i + 4], "little")


def _texty(raw: bytes, english: bool = False) -> bool:
    """Korean game text; with english=True also plain ASCII text (for checking translated files)."""
    try:
        s = raw.decode("johab")
    except UnicodeDecodeError:
        return False
    if not all(c == "\n" or ord(c) >= 0x20 for c in s):
        return False
    if HANGUL.search(s):
        return True
    return english and s.isascii() and sum(c.isalpha() for c in s) >= 2


def find_table(d: bytes) -> int:
    hits = []
    for p in range(0, len(d) - 47):
        if p + 48 + _u32(d, p + 44) != len(d):
            continue
        v = [_u32(d, p + 4 * i) for i in range(12)]
        if v[0] > 0 and all(a <= b for a, b in zip(v, v[1:])):
            hits.append(p)
    if len(hits) != 1:
        raise SceError(f"expected one block table, found {len(hits)}")
    return hits[0]


def _chain(d: bytes, block: int, start: int, end: int) -> list[Event] | None:
    k, q, events = CHAINS[block], start, []
    while q + 2 <= end:
        if _u16(d, q) == TERMINATOR:
            return events
        e = Event(block, q, q + 2 + k, _u16(d, q + 2 + k))
        if e.length < 2 or e.next > end:
            return None
        events.append(e)
        q = e.next
    return None


def _records(d: bytes, start: int, end: int, english: bool = False):
    i = start
    while i < end - 5:
        kind = OPCODES.get(d[i])
        if kind:
            n = _u16(d, i + 3)
            stop = i + 5 + n
            if n >= 2 and stop <= end and d[stop - 1] == 0 and _texty(d[i + 5:stop - 1], english):
                yield i, kind, d[i + 5:stop - 1]
                i = stop
                continue
        i += 1


def unit_names(d: bytes, english: bool = False) -> list[tuple[int, bytes]]:
    """(offset, name) for every unit record: an 11-byte name, then zeros at +16 and eight 0xff at +20.
    The same 136-byte record is used by BLACKBOX.DAT, the character roster."""
    out, i = [], d.find(NAME_ANCHOR)
    while i >= 0:
        o = i - 20
        if o >= 0 and d[o + 16:o + 20] == b"\0\0\0\0":
            raw = d[o:o + NAME_FIELD].split(b"\0", 1)[0]
            if raw and _texty(raw, english):
                out.append((o, raw))
        i = d.find(NAME_ANCHOR, i + 1)
    return out


def parse(data: bytes, english: bool = False) -> Scene:
    """english=True also finds ASCII text: use it to check a translated file, never to key translations."""
    d = bytes(data)
    table_pos = find_table(d)
    table_end = table_pos + 48
    ends = [table_end + _u32(d, table_pos + 4 * i) for i in range(12)]
    starts = [table_end] + ends[:-1]
    found: list[tuple[int, str, bytes, int | None, int, int]] = []   # offset, kind, raw, field, flag, speaker

    if d[OBJECTIVE_AT] != 0:
        raw = d[OBJECTIVE_AT:d.index(b"\0", OBJECTIVE_AT)]
        if _texty(raw, english):
            found.append((OBJECTIVE_AT, "objective", raw, OBJECTIVE_FIELD, None, None))

    events: list[Event] = []
    for block, _k in CHAINS.items():
        chain = _chain(d, block, starts[block], ends[block])
        if chain is None:   # unknown layout: text there may only be replaced at the same size or smaller
            for i, kind, raw in _records(d, starts[block], ends[block], english):
                found.append((i + 5, kind, raw, len(raw) + 1, d[i + 1], d[i + 2]))
            continue
        events += chain
        for e in chain:
            for i, kind, raw in _records(d, e.len_pos + 2, e.next, english):
                found.append((i + 5, kind, raw, None, d[i + 1], d[i + 2]))

    taken = {f[0] for f in found}
    found += [(o, "name", raw, NAME_FIELD, None, None) for o, raw in unit_names(d, english) if o not in taken]

    found.sort(key=lambda f: f[0])
    counts: dict[str, int] = {}
    slots = []
    for off, kind, raw, field, flag, speaker in found:
        if kind == "objective":
            sid = "obj"
        else:
            n = counts.get(kind, 0)
            counts[kind] = n + 1
            sid = f"{PREFIX[kind]}{n:03d}"
        slots.append(Slot(sid, kind, off, raw, field,
                          speaker if kind == "dialogue" else None, flag if kind == "dialogue" else None))
    return Scene(d, table_pos, events, slots)


def rebuild(scene: Scene, replacements: dict[str, bytes]) -> bytes:
    """Return the scene's bytes with each slot's text replaced (raw game bytes, no NUL)."""
    d = scene.data
    by_id = {s.id: s for s in scene.slots}
    edits: list[tuple[int, int, bytes]] = []
    for sid, new in replacements.items():
        s = by_id.get(sid)
        if s is None:
            raise SceError(f"no slot {sid!r}")
        if b"\0" in new:
            raise SceError(f"{sid}: NUL inside text")
        if s.growable:
            body = new + b"\0"
            if len(body) > 0xFFFF:
                raise SceError(f"{sid}: text too long")
            edits.append((s.offset - 2, s.offset + len(s.raw) + 1, len(body).to_bytes(2, "little") + body))
        else:
            if len(new) + 1 > s.field:
                raise SceError(f"{sid}: {len(new)} bytes, field holds {s.field - 1}")
            size = max(len(s.raw), len(new)) + 1
            edits.append((s.offset, s.offset + size, new.ljust(size, b"\0")))
    edits.sort()
    for (a0, a1, _), (b0, _b1, _bn) in zip(edits, edits[1:]):
        if b0 < a1:
            raise SceError("overlapping edits")

    out, pos = bytearray(), 0
    for a, b, new in edits:
        out += d[pos:a] + new
        pos = b
    out += d[pos:]

    def delta_in(lo: int, hi: int) -> int:
        return sum(len(new) - (b - a) for a, b, new in edits if lo <= a < hi)

    def new_pos(p: int) -> int:
        return p + delta_in(0, p)

    for e in scene.events:
        grow = delta_in(e.len_pos + 2, e.next)
        if grow:
            length = e.length + grow
            if not 2 <= length <= 0xFFFF:
                raise SceError(f"event at {e.start}: length {length} out of range")
            q = new_pos(e.len_pos)
            out[q:q + 2] = length.to_bytes(2, "little")
    for i, end in enumerate(scene.block_ends):
        grow = delta_in(scene.table_end, end)
        if grow:
            q = new_pos(scene.table_pos + 4 * i)
            out[q:q + 4] = (_u32(d, scene.table_pos + 4 * i) + grow).to_bytes(4, "little")
    return bytes(out)
