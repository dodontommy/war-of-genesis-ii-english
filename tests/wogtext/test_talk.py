import zipfile

import pytest

from wogctl import paths
from wogtext import talk

SAMPLE = ("- TOWN TALK DATA\r\n.1\r\n남1 : { 안녕하세요.\r\n      반갑습니다.}}\r\n"
          ".299 {<< 1207년 16일 >>}}\r\n\r\n*메모\r\n300.\r\n"
          "  - 스트라이더   : { 안녕하셨습니까 공왕폐하.}}\r\n  화면 스크롤.\r\n"
          "337. { 한번 만나봤으면///}}\r\n").encode("johab")


def test_parse_finds_braced_text_with_entry_numbers_and_labels():
    t = talk.parse(SAMPLE)
    got = [(e.id, e.number, e.label, e.text) for e in t.entries]
    assert got == [
        ("t0000", ".1", "남1", " 안녕하세요.\r\n      반갑습니다."),
        ("t0001", ".299", None, "<< 1207년 16일 >>"),
        ("t0002", "300", "스트라이더", " 안녕하셨습니까 공왕폐하."),
        ("t0003", "337", None, " 한번 만나봤으면///"),
    ]


def test_rebuild_replaces_only_the_braced_text():
    t = talk.parse(SAMPLE)
    out = talk.rebuild(t, {"t0002": b" Good day, Your Grace.", "t0001": b"<< E.C. 1207, day 16 >>"})
    again = talk.parse(out, english=True)
    assert [e.text for e in again.entries] == [
        " 안녕하세요.\r\n      반갑습니다.", "<< E.C. 1207, day 16 >>", " Good day, Your Grace.",
        " 한번 만나봤으면///"]
    assert out.endswith("337. { 한번 만나봤으면///}}\r\n".encode("johab"))


def test_rebuild_rejects_braces_in_text():
    t = talk.parse(SAMPLE)
    with pytest.raises(talk.TalkError):
        talk.rebuild(t, {"t0002": b"oops }} here"})


def test_rebuild_without_changes_is_identical():
    assert talk.rebuild(talk.parse(SAMPLE), {}) == SAMPLE


BASE = paths.BUILDS / "base.zip"


@pytest.mark.game
@pytest.mark.skipif(not BASE.exists(), reason="no base build")
def test_game_talk_table_round_trips():
    with zipfile.ZipFile(BASE) as z:
        data = z.read("TALK.TBL")
    t = talk.parse(data)
    assert len(t.entries) == 2017
    assert talk.rebuild(t, {e.id: e.raw for e in t.entries}) == data
    castle = [e for e in t.entries if e.number in {str(n) for n in range(300, 331)}]
    assert castle[0].label == "스트라이더" and len(castle) >= 30
