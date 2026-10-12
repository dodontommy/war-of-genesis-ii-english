import json
import threading
import time

import pytest

from tests.fakes import FakeCore
from wogctl.cursor import ClickError
from wogctl.rig import CLAUDE, REFUSED, PLAYER, Rig, RigError
from wogctl.states import StateLibrary


class FakeClicker:
    def __init__(self, fail=False):
        self.fail, self.calls = fail, []

    def click(self, x, y, button="left"):
        self.calls.append((x, y, button))
        if self.fail:
            raise ClickError("cursor stopped at (1, 2), target was (9, 9)", (1, 2))
        return {"cursor": [x, y], "attempts": 1}


def make_rig(tmp_path, core=None, clicker=None, booter=None):
    builds = tmp_path / "builds"
    builds.mkdir(exist_ok=True)
    (builds / "base.zip").write_bytes(b"")
    (builds / "patched.zip").write_bytes(b"")
    core = core or FakeCore()
    r = Rig(core, StateLibrary(tmp_path / "states"), builds,
            booter=booter or (lambda c, p: c.load(p)), clicker=clicker, rig_file=tmp_path / "rig.json")
    r.execute("load_build", {"name": "base"})
    return r


def code_of(fn):
    with pytest.raises(RigError) as e:
        fn()
    return e.value.code


def test_driving_refused_and_observing_allowed_when_player_owns(tmp_path):
    r = make_rig(tmp_path)
    r.set_owner(PLAYER)
    for cmd, args in [("step", {}), ("press", {"keys": ["enter"]}), ("load_state", {"name": "x"}),
                      ("handoff", {"text": "hi"}), ("click", {"x": 1, "y": 1})]:
        with pytest.raises(RigError) as e:
            r.execute(cmd, args)
        assert e.value.code == "refused" and e.value.message == REFUSED
    assert r.execute("status", {})["owner"] == PLAYER
    assert "png" in r.execute("screenshot", {})
    assert r.execute("save_state", {"name": "played"})["name"] == "played"
    assert r.execute("message", {"text": "nice"}) == {"ok": True}


def test_toggle_releases_inputs_both_ways(tmp_path):
    core = FakeCore()
    r = make_rig(tmp_path, core)
    core.set_key("a", True)
    r.toggle_owner()
    assert r.owner == PLAYER and core.keys == set() and core.release_calls == 1
    core.set_key("b", True)
    r.toggle_owner()
    assert r.owner == CLAUDE and core.keys == set() and core.release_calls == 2


def test_hand_back_clears_message(tmp_path):
    r = make_rig(tmp_path)
    r.viewer_open = True
    r.execute("handoff", {"text": "is this line too stiff?"})
    assert r.owner == PLAYER and r.message == "is this line too stiff?"
    r.toggle_owner()
    assert r.owner == CLAUDE and r.message == ""


def test_viewer_closed_returns_control_to_claude(tmp_path):
    r = make_rig(tmp_path)
    r.viewer_open = True
    r.set_owner(PLAYER)
    r.viewer_closed()
    assert r.owner == CLAUDE and r.viewer_open is False
    assert r.execute("step", {"frames": 1})["frame"] > 0


def test_press_holds_then_releases_each_key(tmp_path):
    core = FakeCore()
    r = make_rig(tmp_path, core)
    start = core.frame_number
    r.execute("press", {"keys": ["down", "enter"], "hold": 4})
    assert [(k, d) for k, d, _ in core.key_log] == [("down", True), ("down", False), ("enter", True), ("enter", False)]
    assert core.frame_number - start == 2 * (4 + 3)
    assert core.keys == set()


def test_press_accepts_single_string(tmp_path):
    core = FakeCore()
    make_rig(tmp_path, core).execute("press", {"keys": "enter"})
    assert core.key_log[0][0] == "enter"


def test_unknown_key_lists_valid_keys(tmp_path):
    r = make_rig(tmp_path)
    with pytest.raises(RigError) as e:
        r.execute("press", {"keys": ["return"]})
    assert e.value.code == "bad_request" and "enter" in e.value.message


def test_type_text_maps_and_rejects(tmp_path):
    core = FakeCore()
    r = make_rig(tmp_path, core)
    r.execute("type_text", {"text": "Gene2"})
    assert [k for k, d, _ in core.key_log if d] == ["g", "e", "n", "e", "2"]
    assert code_of(lambda: r.execute("type_text", {"text": "hi!"})) == "bad_request"


@pytest.mark.parametrize("bad", [0, -1, "3", 2.5, True, None])
def test_step_validates_frames(tmp_path, bad):
    r = make_rig(tmp_path)
    assert code_of(lambda: r.execute("step", {"frames": bad})) == "bad_request"


def test_step_accepts_integral_float(tmp_path):
    r = make_rig(tmp_path)
    assert r.execute("step", {"frames": 2.0})["frame"] == 2


def test_unknown_command_and_extra_args(tmp_path):
    r = make_rig(tmp_path)
    assert code_of(lambda: r.execute("explode", {})) == "bad_request"
    assert code_of(lambda: r.execute("step", {"frames": 1, "speed": 9})) == "bad_request"


def test_advance_until_still_settles(tmp_path):
    r = make_rig(tmp_path, FakeCore(still_at=50))
    res = r.execute("advance_until_still", {"max_frames": 600, "still_frames": 20})
    assert res["settled"] is True and res["advanced"] == 70 and "png" in res


def test_advance_until_still_gives_up(tmp_path):
    r = make_rig(tmp_path, FakeCore())
    res = r.execute("advance_until_still", {"max_frames": 30, "still_frames": 20})
    assert res["settled"] is False and res["advanced"] == 30


def test_record_caps_captures(tmp_path):
    r = make_rig(tmp_path)
    assert r.execute("record", {"frames": 12, "every": 3})["count"] == 4
    assert code_of(lambda: r.execute("record", {"frames": 100, "every": 1})) == "bad_request"


def test_mouse_move_spreads_exact_total(tmp_path):
    core = FakeCore()
    r = make_rig(tmp_path, core)
    r.execute("mouse_move", {"dx": 10, "dy": -7, "frames": 3})
    assert len(core.mouse_log) == 3
    assert sum(d[0] for d in core.mouse_log) == 10 and sum(d[1] for d in core.mouse_log) == -7


def test_click_paths(tmp_path):
    assert code_of(lambda: make_rig(tmp_path).execute("click", {"x": 5, "y": 5})) == "failed"
    ok = make_rig(tmp_path, clicker=FakeClicker())
    assert ok.execute("click", {"x": 5, "y": 6})["cursor"] == [5, 6]
    assert code_of(lambda: ok.execute("click", {"x": 400, "y": 6})) == "bad_request"
    bad = make_rig(tmp_path, clicker=FakeClicker(fail=True))
    with pytest.raises(RigError) as e:
        bad.execute("click", {"x": 9, "y": 9})
    assert e.value.code == "failed" and e.value.extra["last_cursor"] == [1, 2] and "png" in e.value.extra


def test_save_load_state_and_build_mismatch_warning(tmp_path):
    core = FakeCore()
    r = make_rig(tmp_path, core)
    r.execute("step", {"frames": 10})
    r.execute("save_state", {"name": "ten", "note": "frame ten"})
    r.execute("step", {"frames": 5})
    res = r.execute("load_state", {"name": "ten"})
    assert res["warnings"] == [] and core.frame_number == 12  # load_state renders 2 frames
    r.execute("load_build", {"name": "patched"})
    res = r.execute("load_state", {"name": "ten"})
    assert "base" in res["warnings"][0] and r.last_state == "ten"
    assert [e["name"] for e in r.execute("list_states", {})["states"]] == ["ten"]


def test_load_build_errors(tmp_path):
    r = make_rig(tmp_path)
    assert code_of(lambda: r.execute("load_build", {"name": "nope"})) == "bad_request"

    def explode(core, path):
        raise RuntimeError("title screen not reached")

    r.booter = explode
    with pytest.raises(RigError) as e:
        r.execute("load_build", {"name": "base"})
    assert e.value.code == "failed" and r.build is None


def test_read_memory(tmp_path):
    core = FakeCore()
    r = make_rig(tmp_path, core)
    assert r.execute("read_memory", {"addr": 1, "length": 3})["hex"] == "010203"
    core.memory = None
    assert r.execute("read_memory", {"addr": 0, "length": 1}) == {"unsupported": True}


def test_persist_writes_rig_file(tmp_path):
    r = make_rig(tmp_path)
    r.meta = {"port": 8766, "headless": True}
    r.execute("save_state", {"name": "s1"})
    info = json.loads((tmp_path / "rig.json").read_text())
    assert info["build"] == "base" and info["last_state"] == "s1" and info["headless"] is True


def test_submit_from_thread_runs_on_pump(tmp_path):
    r = make_rig(tmp_path)
    out = {}
    t = threading.Thread(target=lambda: out.setdefault("r", r.submit("step", {"frames": 2})))
    t.start()
    deadline = time.time() + 5
    while t.is_alive() and time.time() < deadline:
        r.pump()
        time.sleep(0.01)
    t.join(1)
    assert out["r"]["frame"] == 2


def test_submit_times_out_and_is_cancelled(tmp_path):
    core = FakeCore()
    r = make_rig(tmp_path, core)
    with pytest.raises(RigError) as e:
        r.submit("step", {"frames": 5}, timeout=0.1)
    assert e.value.code == "timeout"
    r.pump()
    assert core.frame_number == 0


def test_handoff_refused_without_viewer(tmp_path):
    r = make_rig(tmp_path)
    with pytest.raises(RigError) as e:
        r.execute("handoff", {"text": "your call"})
    assert e.value.code == "failed" and "viewer" in e.value.message and r.owner == CLAUDE


def test_screenshot_reports_native_size(tmp_path):
    res = make_rig(tmp_path, FakeCore(w=320, h=200)).execute("screenshot", {})
    assert (res["width"], res["height"]) == (320, 200)
