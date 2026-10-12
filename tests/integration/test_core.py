import numpy as np
import pytest

from tests.conftest import BASE
from wogctl import boot, libretro, screens

pytestmark = pytest.mark.game


def menu_move_after_one_down(core, profile) -> int:
    core.load(BASE)
    assert boot.wait_for(core, lambda f: screens.menu_row(f) is not None, profile.menu_wait_frames)
    start = screens.menu_row(core.frame_array())
    boot.tap(core, "down")
    core.run(5)
    return screens.menu_row(core.frame_array()) - start


def test_probe_keyboard_paths(core, profile):
    """Reports how far one 'down' moves the start-menu bar on each input path (run with -s to read it)."""
    results = {}
    for mode in ("callback", "poll"):
        core.keyboard_mode = mode
        results[mode] = menu_move_after_one_down(core, profile)
    core.keyboard_mode = libretro.KEYBOARD_MODE
    print("keyboard probe:", results)
    assert 1 in results.values(), results


def test_default_keyboard_mode_moves_exactly_one_row(core, profile):
    core.keyboard_mode = libretro.KEYBOARD_MODE
    assert menu_move_after_one_down(core, profile) == 1


def test_boot_reaches_title(core, profile):
    boot.boot(core, BASE, profile)
    f = core.frame_array()
    assert f.shape == (200, 320, 3)
    assert screens.is_title(f)


def test_serialize_round_trip_is_deterministic(core, profile):
    boot.boot(core, BASE, profile)
    s = core.serialize()
    core.run(120)
    a = core.frame_array()
    core.unserialize(s)
    core.run(120)
    assert np.array_equal(a, core.frame_array())


def test_read_memory_is_bytes_or_unsupported(core, profile):
    boot.boot(core, BASE, profile)
    data = core.read_memory(0, 16)
    assert data is None or len(data) == 16
