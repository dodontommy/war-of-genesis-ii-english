from wogtext import eve


def words(s: str) -> bytes:
    return b"".join(bytes([b, 0]) for b in s.encode("johab"))


def record(name: str) -> bytes:
    field = words(name).ljust(40, b"\0")
    return b"\xff\x02\x97\x00\x97\x00\x01\x00\x0d\x00\x10\x00\x10\x00\x08\x00\x00\x00" + field + b"\x4b\x00\x02\x00"


def test_find_word_strings_with_capacity():
    data = record("스트라이터") + record("모젤 공왕")
    got = [(s.offset, s.text, s.capacity) for s in eve.find(data)]
    assert got == [(18, "스트라이터", 19), (80, "모젤 공왕", 19)]


def test_patch_writes_english_as_words_and_keeps_length():
    data = record("스트라이터") + record("모젤 공왕")
    out, n = eve.patch(data, {"스트라이터": "Strider", "모젤공왕": "Grand Duke Mozel"})
    assert n == 2 and len(out) == len(data)
    assert [s.text for s in eve.find(out, english=True)] == ["Strider", "Grand Duke Mozel"]
    assert out[18:18 + 16] == words("Strider") + b"\0\0"


def test_tight_mode_skips_names_that_overrun_the_following_zeros():
    rec = b"\x06\x00" + words("흑태자") + b"\x00\x00" * 2 + b"\xcb\x00"
    out, n = eve.patch(rec, {"흑태자": "Black Prince"}, tight=True)
    assert (out, n) == (rec, 0)
    out, n = eve.patch(rec, {"흑태자": "Prince"}, tight=True)
    assert n == 1 and eve.find(out, english=True)[0].text == "Prince"
