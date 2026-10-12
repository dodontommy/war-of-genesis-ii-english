import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from tests.fakes import FakeCore  # noqa: E402
from wogctl.libretro import KEYS  # noqa: E402
from wogctl.rig import CLAUDE, PLAYER, Rig  # noqa: E402
from wogctl.states import StateLibrary  # noqa: E402
from wogctl.viewer import Viewer, fit_rect, pygame_keymap, status_text  # noqa: E402


def test_fit_rect_letterboxes_to_4_3():
    assert fit_rect(960, 696) == (16, 0, 928, 696)
    assert fit_rect(800, 900) == (0, 150, 800, 600)


def test_status_text():
    st = {"owner": CLAUDE, "frame": 7, "build": "base", "last_state": None, "message": "", "last_action": "press"}
    assert status_text(st) == "CLAUDE has control (F12 to take over)  |  frame 7  |  build base  |  state -  |  last: press"
    st.update(owner=PLAYER, message="too stiff?")
    assert status_text(st).startswith("YOU have control (F12 to hand back)") and status_text(st).endswith("too stiff?")


def test_keymap_targets_valid_keys_and_reserves_f12():
    m = pygame_keymap(pygame)
    assert set(m.values()) <= set(KEYS)
    assert pygame.K_F12 not in m and m[pygame.K_a] == "a" and m[pygame.K_RETURN] == "enter"


def test_viewer_toggle_and_input_forwarding(tmp_path):
    builds = tmp_path / "b"
    builds.mkdir()
    core = FakeCore()
    core.sample_rate = 48000.0  # dosbox-pure's real rate
    rig = Rig(core, StateLibrary(tmp_path / "s"), builds, booter=lambda c, p: None)
    v = Viewer(rig)
    try:
        assert pygame.mixer.get_init()[0] == 48000
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F12, mod=0, unicode="", scancode=0))
        assert v.handle_events() and rig.owner == PLAYER
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, mod=0, unicode="a", scancode=0))
        pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, rel=(5, -3), pos=(10, 10), buttons=(0, 0, 0)))
        v.handle_events()
        assert "a" in core.keys and (5, -3) in core.mouse_log
        v.draw()
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F12, mod=0, unicode="", scancode=0))
        v.handle_events()
        assert rig.owner == CLAUDE and core.keys == set()
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        assert v.handle_events() is False
    finally:
        v.close()
