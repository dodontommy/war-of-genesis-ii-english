import zipfile

import pytest

from wogctl import paths
from wogtext import sce

TERMS = {0: 8, 1: 8, 2: 10, 3: 7, 4: 7, 5: 8, 6: 8, 7: 11, 8: 7, 9: 5, 10: 5, 11: 5}


def unit_record(name: str) -> bytes:
    rec = bytearray(136)
    raw = name.encode("johab")
    rec[24:24 + len(raw)] = raw
    rec[24 + 20:24 + 28] = b"\xff" * 8
    return bytes(rec)


def dialogue(text: str, speaker: int = 1, flag: int = 0) -> bytes:
    raw = text.encode("johab") + b"\0"
    return bytes([2, flag, speaker]) + len(raw).to_bytes(2, "little") + raw


def caption(text: str) -> bytes:
    raw = text.encode("johab") + b"\0"
    return b"\x73\x28\x00" + len(raw).to_bytes(2, "little") + raw


def event(number: int, k: int, body: bytes) -> tuple[bytes, int]:
    """Return (bytes up to but excluding the next event, length value)."""
    head = number.to_bytes(2, "little") + bytes(k)
    rest = b"\0\0" + bytes(12) + b"\xff\x00\xff\x00" + body   # u16 extra, conditions, body
    return head, len(rest)


def make_scene(objective="적 전멸", lines=("안녕하세요", "반갑습니다"), cap="북쪽 산맥",
               name="라그넘") -> bytes:
    header = bytearray(400)
    obj = objective.encode("johab")
    header[225:225 + len(obj)] = obj
    pre = bytes(header) + unit_record(name)
    body = b"".join(dialogue(t) for t in lines) + b"\x66\x01\x07\x02\x05" + caption(cap)
    head, n = event(0, 4, body)
    ev = head + n.to_bytes(2, "little") + b"\0\0" + bytes(12) + b"\xff\x00\xff\x00" + body
    blocks = [ev + b"\xfa\x00\xfa\x00" + bytes(TERMS[0] - 4)]
    blocks += [b"\xfa\x00\xfa\x00" + bytes(TERMS[i] - 4) for i in range(1, 12)]
    ends, acc = [], 0
    for b in blocks:
        acc += len(b)
        ends.append(acc)
    table = b"".join(e.to_bytes(4, "little") for e in ends)
    return pre + table + b"".join(blocks)


def test_parse_finds_every_kind_of_text():
    s = sce.parse(make_scene())
    kinds = [(x.kind, x.text) for x in s.slots]
    assert kinds == [("objective", "적 전멸"), ("name", "라그넘"), ("dialogue", "안녕하세요"),
                     ("dialogue", "반갑습니다"), ("caption", "북쪽 산맥")]
    assert [x.id for x in s.slots] == ["obj", "n000", "d000", "d001", "c000"]


def test_rebuild_without_changes_is_identical():
    data = make_scene()
    assert sce.rebuild(sce.parse(data), {}) == data


def test_growing_a_line_fixes_event_length_and_block_table():
    data = make_scene()
    new = sce.rebuild(sce.parse(data), {"d000": b"Hello there, this is much longer"})
    s = sce.parse(new, english=True)
    assert [x.raw for x in s.slots if x.kind != "name"][1:] == [
        b"Hello there, this is much longer", "반갑습니다".encode("johab"), "북쪽 산맥".encode("johab")]
    assert s.table_end + s.block_ends[-1] - s.table_end == len(new)
    assert s.events[0].next == s.block_ends[0] - TERMS[0]


def test_fixed_fields_are_padded_and_capped():
    data = make_scene()
    s = sce.parse(data)
    new = sce.rebuild(s, {"n000": b"Ragnum", "obj": b"Defeat all enemies"})
    assert len(new) == len(data)
    t = sce.parse(new, english=True)
    assert t.slot("n000").raw == b"Ragnum" and t.slot("obj").raw == b"Defeat all enemies"
    with pytest.raises(sce.SceError):
        sce.rebuild(s, {"n000": b"Much too long name"})


def test_unknown_slot_id_is_rejected():
    with pytest.raises(sce.SceError):
        sce.rebuild(sce.parse(make_scene()), {"d099": b"x"})


BASE = paths.BUILDS / "base.zip"


@pytest.mark.game
@pytest.mark.skipif(not BASE.exists(), reason="no base build")
def test_every_game_scene_parses_and_round_trips():
    with zipfile.ZipFile(BASE) as z:
        names = [n for n in z.namelist() if n.upper().endswith(".SCE")]
        assert len(names) == 294
        total = 0
        for n in names:
            data = z.read(n)
            s = sce.parse(data)
            total += sum(1 for x in s.slots if x.kind == "dialogue")
            assert sce.rebuild(s, {}) == data, n
            assert sce.rebuild(s, {x.id: x.raw for x in s.slots}) == data, n
    assert total >= 4295


@pytest.mark.game
@pytest.mark.skipif(not BASE.exists(), reason="no base build")
def test_growing_every_line_keeps_every_chapter_one_scene_consistent():
    with zipfile.ZipFile(BASE) as z:
        for n in [n for n in z.namelist() if n.upper().startswith("SCENARIO/1-")]:
            s = sce.parse(z.read(n))
            grow = {x.id: b"G" * (len(x.raw) + 40) for x in s.slots if x.growable}
            t = sce.parse(sce.rebuild(s, grow), english=True)
            found = iter(x.raw for x in t.slots if x.growable)
            assert all(g in found for g in grow.values()), n   # every replacement, in order
            assert len(t.events) == len(s.events), n
