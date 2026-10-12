import zipfile

import pytest

from tests.wogtext.test_sce import make_scene
from wogtext import build, sce, talk, text, tl


def test_to_game_maps_typography_and_rejects_other_unicode():
    assert text.to_game("Wait… it’s “him”—no") == b'Wait... it\'s "him"--no'
    with pytest.raises(text.TextError):
        text.to_game("Iolin 이올린")


def test_line_text_keeps_the_original_framing_newlines():
    assert text.line_text("Annihilate the goblins", "\n고블린 전멸\n".encode("johab")) == b"\nAnnihilate the goblins\n"
    assert text.line_text("A year…\n", "1년만인가//////\n".encode("johab")) == b"A year...\n"


def test_centered_names_fit_ten_columns():
    assert text.centered("Sara") == b"   Sara"
    with pytest.raises(text.TextError):
        text.centered("Imperial Soldier")


def test_build_writes_scene_talk_and_names(tmp_path):
    base = tmp_path / "base.zip"
    scene = make_scene()
    talk_src = ".299 {<< 1207년 16일 >>}}\r\n300.\r\n  - 사라 : { 안녕하세요.}}\r\n".encode("johab")
    with zipfile.ZipFile(base, "w") as z:
        z.writestr("SCENARIO/1-2.SCE", scene)
        z.writestr("TALK.TBL", talk_src)
        z.writestr("OTHER.DAT", b"untouched")
    t = tl.Translation(scenes={"1-2": {"d000": "Hello.", "c000": "North range", "obj": "Win"}},
                       talk={"t0001": " Hello there."}, names={"라그넘": "Ragnum"})
    out = tmp_path / "en.zip"
    rep = build.build(out, t, base=base)
    assert rep.applied == {"SCENARIO/1-2.SCE": 4, "TALK.TBL": 1}
    with zipfile.ZipFile(out) as z:
        s = sce.parse(z.read("SCENARIO/1-2.SCE"), english=True)
        assert [(x.id, x.raw) for x in s.slots] == [
            ("obj", b"Win"), ("n000", b"  Ragnum"), ("d000", b"Hello."), ("d001", "반갑습니다".encode("johab")),
            ("c000", b" " * 12 + b"North range")]
        assert talk.parse(z.read("TALK.TBL")).entries[1].text == " Hello there."
        assert z.read("OTHER.DAT") == b"untouched"


def test_town_labels_use_the_whole_20_byte_field_despite_editor_residue():
    # NPC record: 20-byte label field (residue after the NUL), then the u16 TALK number at +20
    label = "캘리퍼".encode("johab") + b"\0\x91\x65" + b"\0" * 11
    rec = b"\x01\x2c\x00\x23\x00" + label + b"\x2b\x00\x00\x00"
    out, n = build.patch_labels(rec, {"캘리퍼": "Kelifer"})
    assert n == 1 and len(out) == len(rec)
    assert out[5:13] == b"Kelifer\0" and out[25:27] == b"\x2b\x00"


def test_translation_files_load(tmp_path):
    (tmp_path / "scenes").mkdir()
    (tmp_path / "scenes" / "1-2.yaml").write_text("d000:\n  who: GS\n  en: |-\n    Line one\n    Line two\nd001: {who: Sara, en: ''}\n", encoding="utf-8")
    (tmp_path / "ui.yaml").write_text("TTL.EXE:\n  88488: New Game\n", encoding="utf-8")
    t = tl.load(tmp_path)
    assert t.scenes == {"1-2": {"d000": "Line one\nLine two"}}
    assert t.ui == {"TTL.EXE": {88488: "New Game"}}
