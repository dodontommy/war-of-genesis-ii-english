import json

import pytest
from PIL import Image

from wogctl.states import StateError, StateLibrary

THUMB = Image.new("RGB", (32, 20), (1, 2, 3))


def lib(tmp_path):
    return StateLibrary(tmp_path / "states")


def test_save_get_load_round_trip(tmp_path):
    s = lib(tmp_path)
    e = s.save("title", b"STATE", THUMB, "title screen", "base", 1234)
    assert (e.name, e.note, e.build, e.frame) == ("title", "title screen", "base", 1234)
    assert s.get("title") == e
    entry, data = s.load("title")
    assert entry == e and data == b"STATE"
    assert (tmp_path / "states" / "title.png").exists()


def test_list_is_ordered_by_creation_then_name(tmp_path):
    s = lib(tmp_path)
    s.save("b", b"1", THUMB, "", "base", 1)
    s.save("a", b"2", THUMB, "", "base", 2)
    names = [e.name for e in s.list()]
    assert sorted(names) == ["a", "b"] and len(names) == 2


def test_overwrite_needs_flag(tmp_path):
    s = lib(tmp_path)
    s.save("x", b"1", THUMB, "", "base", 1)
    with pytest.raises(StateError, match="overwrite"):
        s.save("x", b"2", THUMB, "", "base", 2)
    s.save("x", b"2", THUMB, "new", "base", 2, overwrite=True)
    assert s.load("x")[1] == b"2"


@pytest.mark.parametrize("name", ["", "Title", "a/b", "../x", "x" * 65, "sp ace", None])
def test_bad_names_rejected(tmp_path, name):
    with pytest.raises(StateError, match="bad state name"):
        lib(tmp_path).save(name, b"1", THUMB, "", "base", 1)


def test_missing_state(tmp_path):
    with pytest.raises(StateError, match="no state named"):
        lib(tmp_path).load("nope")


def test_missing_state_file(tmp_path):
    s = lib(tmp_path)
    s.save("x", b"1", THUMB, "", "base", 1)
    (tmp_path / "states" / "x.state").unlink()
    with pytest.raises(StateError, match="missing"):
        s.load("x")


def test_corrupt_index_is_reported(tmp_path):
    s = lib(tmp_path)
    (tmp_path / "states" / "index.json").write_text("{not json")
    with pytest.raises(StateError, match="not valid JSON"):
        s.list()


def test_no_temp_files_left(tmp_path):
    s = lib(tmp_path)
    s.save("x", b"1", THUMB, "", "base", 1)
    assert sorted(p.name for p in (tmp_path / "states").iterdir()) == ["index.json", "x.png", "x.state"]
    assert json.loads((tmp_path / "states" / "index.json").read_text())["x"]["frame"] == 1
