import numpy as np
import pytest

from wogctl import cursor


def arrow_sprite(hotspot=(0, 0)) -> cursor.Sprite:
    h, w = 10, 7
    mask = np.zeros((h, w), bool)
    for y in range(h):
        mask[y, :min(w, y + 1)] = True
    rgb = np.zeros((h, w, 3), np.uint8)
    rgb[mask] = (250, 250, 250)
    rgb[0, 0] = (10, 200, 30)
    return cursor.Sprite(rgb, mask, hotspot)


class FakeMouseCore:
    """Noise background; a sprite drawn at a simulated DOS cursor that moves 1 px per `true_mpp` mickeys."""

    def __init__(self, sprite, true_mpp=(2.0, 1.0), start=(160, 100), visible=True):
        self.bg = np.random.default_rng(0).integers(0, 256, (200, 320, 3), dtype=np.uint8)
        self.sprite, self.true, self.visible = sprite, true_mpp, visible
        self.fx, self.fy = float(start[0]), float(start[1])
        self.pending = [0, 0]
        self.presses = []
        self.frame_number = 0

    def add_mouse(self, dx, dy):
        self.pending[0] += dx
        self.pending[1] += dy

    def run(self, frames=1):
        for _ in range(frames):
            self.fx = min(max(self.fx + self.pending[0] / self.true[0], 0), 319)
            self.fy = min(max(self.fy + self.pending[1] / self.true[1], 0), 199)
            self.pending = [0, 0]
            self.frame_number += 1

    def set_mouse_button(self, button, down):
        self.presses.append((button, down, (int(self.fx), int(self.fy))))

    def frame_array(self):
        f = self.bg.copy()
        if self.visible:
            h, w = self.sprite.mask.shape
            x0 = int(self.fx) - self.sprite.hotspot[0]
            y0 = int(self.fy) - self.sprite.hotspot[1]
            for y in range(h):
                for x in range(w):
                    if self.sprite.mask[y, x] and 0 <= y0 + y < 200 and 0 <= x0 + x < 320:
                        f[y0 + y, x0 + x] = self.sprite.rgb[y, x]
        return f


def test_find_cursor_at_known_position():
    s = arrow_sprite()
    core = FakeMouseCore(s, start=(40, 30))
    assert cursor.find_cursor(core.frame_array(), s) == (40, 30)


def test_find_cursor_applies_hotspot():
    s = arrow_sprite(hotspot=(2, 3))
    core = FakeMouseCore(s, start=(40, 30))
    assert cursor.find_cursor(core.frame_array(), s) == (40, 30)


def test_find_cursor_absent():
    s = arrow_sprite()
    assert cursor.find_cursor(FakeMouseCore(s, visible=False).frame_array(), s) is None


def test_click_converges_with_wrong_initial_calibration():
    s = arrow_sprite()
    core = FakeMouseCore(s, true_mpp=(2.0, 1.0), start=(160, 100))
    clicker = cursor.Clicker(core, s, mickeys_per_pixel=(1.0, 1.0))
    res = clicker.click(60, 150)
    assert abs(res["cursor"][0] - 60) <= 1 and abs(res["cursor"][1] - 150) <= 1
    assert core.presses == [("left", True, tuple(res["cursor"])), ("left", False, tuple(res["cursor"]))]
    assert abs(clicker.mpp[0] - 2.0) < abs(1.0 - 2.0)


def test_click_near_top_left_corner():
    s = arrow_sprite()
    core = FakeMouseCore(s, start=(200, 150))
    res = cursor.Clicker(core, s).click(3, 2)
    assert abs(res["cursor"][0] - 3) <= 1 and abs(res["cursor"][1] - 2) <= 1


def test_invisible_cursor_raises_after_homing():
    s = arrow_sprite()
    with pytest.raises(cursor.ClickError) as e:
        cursor.Clicker(FakeMouseCore(s, visible=False), s).click(100, 100)
    assert e.value.last is None
