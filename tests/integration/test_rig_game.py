import numpy as np
import pytest

from tests.support import click_here
from wogctl import boot, paths, screens
from wogctl.cursor import Clicker, Sprite
from wogctl.rig import Rig
from wogctl.states import StateLibrary

pytestmark = pytest.mark.game


@pytest.fixture(scope="module")
def rig(core, profile, tmp_path_factory):
    if not profile.cursor_sprite.exists():
        pytest.skip("no cursor sprite: run wogctl capture-cursor")
    clicker = Clicker(core, Sprite.from_png(profile.cursor_sprite, profile.cursor_hotspot), profile.mickeys_per_pixel)
    r = Rig(core, StateLibrary(tmp_path_factory.mktemp("states")), paths.BUILDS,
            booter=lambda c, p: boot.boot(c, p, profile), clicker=clicker)
    r.execute("load_build", {"name": "base"})
    r.execute("save_state", {"name": "title", "note": "title screen"})
    return r


def test_click_new_game_reaches_chapter_select(rig):
    rig.execute("load_state", {"name": "title"})
    rig.execute("click", {"x": 150, "y": 80})
    assert boot.wait_for(rig.core, screens.is_chapter_select, 600)


def test_opening_shows_dialogue_box(rig):
    rig.execute("load_state", {"name": "title"})
    rig.execute("click", {"x": 150, "y": 80})
    assert boot.wait_for(rig.core, screens.is_chapter_select, 600)
    rig.execute("click", {"x": 160, "y": 90})  # 회색의 레인저
    for _ in range(12):
        rig.execute("step", {"frames": 240})
        if screens.has_dialogue_box(rig.core.frame_array()):
            return
        click_here(rig.core)
    pytest.fail("no dialogue box after 12 clicks")


def test_same_inputs_give_identical_frames(rig):
    def run():
        rig.execute("load_state", {"name": "title"})
        rig.execute("click", {"x": 150, "y": 80})
        frames = []
        for _ in range(6):  # through the animated transition into chapter select
            rig.execute("step", {"frames": 70})
            frames.append(rig.core.frame_array().copy())
        return frames
    a, b = run(), run()
    assert len({f.tobytes() for f in a}) > 1, "nothing changed on screen: the test would prove nothing"
    assert all(np.array_equal(x, y) for x, y in zip(a, b))


def test_advance_until_still_settles_on_title(rig):
    rig.execute("load_state", {"name": "title"})
    assert rig.execute("advance_until_still", {"max_frames": 300, "still_frames": 20})["settled"]
