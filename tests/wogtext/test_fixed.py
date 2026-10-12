import pytest

from wogtext import fixed


def blob() -> bytes:
    return (b"\0\0" + "처음부터 하기".encode("johab") + b"\0" + "로드 게임".encode("johab") + b"\0\0\0\0"
            + b"\x07\0" + "그만둘래?".encode("johab") + b"\0" + b"\x05")


def test_find_reports_capacity_including_trailing_zero_padding():
    got = [(s.offset, s.text, s.capacity) for s in fixed.find(blob())]
    assert got == [(2, "처음부터 하기", 13), (16, "로드 게임", 12), (31, "그만둘래?", 9)]


def test_apply_writes_text_and_clears_the_rest_of_the_old_string():
    data = blob()
    slots = {s.offset: s for s in fixed.find(data)}
    out = fixed.apply(data, slots, {2: b"New Game", 16: b"Load a game!"})
    assert len(out) == len(data)
    assert out[2:2 + 14] == b"New Game" + bytes(6)
    assert out[16:16 + 13] == b"Load a game!\0"
    assert out[29] == 7 and out[30:] == data[30:]


def test_apply_rejects_text_over_capacity_and_unknown_offsets():
    data = blob()
    slots = {s.offset: s for s in fixed.find(data)}
    with pytest.raises(fixed.FixedError):
        fixed.apply(data, slots, {31: b"Quit the game?"})
    with pytest.raises(fixed.FixedError):
        fixed.apply(data, slots, {5: b"x"})


def test_items_are_fifteen_byte_fields_every_66_bytes():
    rec = bytearray(66 * 2)
    rec[1:1 + 4] = "단도".encode("johab")
    rec[16:22] = b"Dagger"
    rec[66 + 1:66 + 5] = "비수".encode("johab")
    slots = fixed.items(bytes(rec))
    assert [(s.id, s.text, s.capacity) for s in slots.values()] == [("i000", "단도", 14), ("i001", "비수", 14)]
