from wogctl import paths
from wogctl.profile import load_profile


def test_wog2_profile_loads():
    p = load_profile(paths.PROFILE)
    assert p.menu_row == 3
    assert p.core_options["dosbox_pure_mouse_input"] == "true"
    assert p.cursor_sprite == paths.ROOT / "game" / "cursor.png"
    assert p.cursor_hotspot == (0, 0)
    assert p.mickeys_per_pixel == (1.5, 1.5)


def test_profile_pins_a_fixed_cpu_speed():
    """AUTO/MAX make dosbox-pure's emulated speed follow host load, so replays diverge."""
    assert load_profile(paths.PROFILE).core_options["dosbox_pure_cycles"] not in ("auto", "max")
