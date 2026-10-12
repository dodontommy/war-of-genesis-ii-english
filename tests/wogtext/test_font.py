import zipfile

import pytest

from wogtext import font

BLANK = "........\n" * 16
CORNER = "#.......\n" + "........\n" * 14 + ".......#\n"


def test_parse_reads_each_grid_row_as_a_byte_high_bit_left():
    glyphs = font.parse(f"# comment\n== 41 A\n{CORNER}== 20 space\n{BLANK}")
    assert glyphs == {0x41: bytes([0x80] + [0] * 14 + [0x01]), 0x20: bytes(16)}


def test_parse_rejects_a_glyph_that_is_not_8x16():
    with pytest.raises(font.FontError, match="41"):
        font.parse("== 41 A\n#........\n" + "........\n" * 15)
    with pytest.raises(font.FontError, match="42"):
        font.parse("== 42 B\n" + "........\n" * 15)


def test_patch_replaces_the_listed_glyphs_and_counts_only_real_changes():
    data = bytes(range(256)) * 16
    same = data[0x42 * 16: 0x43 * 16]
    out, n = font.patch(data, {0x41: bytes([0xFF] * 16), 0x42: same})
    assert n == 1
    assert out[0x41 * 16: 0x42 * 16] == bytes([0xFF] * 16)
    assert out[:0x41 * 16] == data[:0x41 * 16] and out[0x42 * 16:] == data[0x42 * 16:]


def test_committed_font_redraws_printable_ascii_and_keeps_the_pause_dot():
    from wogtext import tl
    glyphs = tl.load().font
    assert set(glyphs) == set(range(0x20, 0x7F))
    assert glyphs[ord("/")] == bytes([0] * 7 + [0x18, 0x18] + [0] * 7)     # "/" draws the game's pause dot
    assert glyphs[ord(" ")] == bytes(16)


def test_build_writes_the_font_and_letters_the_movie_with_it(tmp_path):
    from tests.wogtext.test_movie import fli, frames_of, scene
    from wogtext import build, tl
    (tmp_path / "font.txt").write_text("== 48 H\n" + "########\n" * 16, encoding="utf-8")
    (tmp_path / "movie.yaml").write_text(
        "SOFTMAX.FLI:\n  - frames: [1, 2]\n    erase: [[20, 130, 120, 160]]\n    text:\n      - [20, 132, H]\n",
        encoding="utf-8")
    t = tl.load(tmp_path)
    base = tmp_path / "base.zip"
    with zipfile.ZipFile(base, "w") as z:
        z.writestr("NEWASCII.FNT", bytes(4096))
        z.writestr("SOFTMAX.FLI", fli([scene(None), scene((30, 140)), scene((30, 140)), scene(None)]))
    rep = build.build(tmp_path / "out.zip", t, base=base)
    assert rep.applied["NEWASCII.FNT"] == 1
    with zipfile.ZipFile(tmp_path / "out.zip") as z:
        assert z.read("NEWASCII.FNT")[0x48 * 16: 0x49 * 16] == bytes([0xFF] * 16)
        frame = frames_of(z.read("SOFTMAX.FLI"))[1]
    assert (frame[132:148, 20:28] == 181).all()                               # the movie's "H" in the new font
