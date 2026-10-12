import numpy as np
import pytest

from wogctl import boot, screens


class FakeMenuCore:
    """dosbox-pure start menu that only runs the program after `enters_needed` Enter presses
    (the real one ignores Run until it has finished mounting the content in the background)."""

    def __init__(self, enters_needed=3, row=0):
        self.row, self.need, self.enters = row, enters_needed, 0
        self.launched = False
        self.frame_number = 0
        self.has_frame = True

    def run(self, frames=1):
        self.frame_number += frames

    def set_key(self, name, down):
        if not down or self.launched:
            return
        if name == "down":
            self.row += 1
        elif name == "up":
            self.row -= 1
        elif name == "enter":
            self.enters += 1
            self.launched = self.enters >= self.need

    def frame_array(self):
        if self.launched:
            return np.zeros((200, 320, 3), np.uint8)
        f = np.zeros((400, 640, 3), np.uint8)
        top = screens.MENU_FIRST_ROW_TOP + screens.MENU_ROW_PITCH * self.row
        f[top:top + 15, 10:630] = screens.MENU_HIGHLIGHT
        return f


def test_launch_selects_row_and_retries_enter_until_menu_goes():
    core = FakeMenuCore(enters_needed=3)
    assert boot.launch(core, row=3, timeout_s=5, pause=0) == 3
    assert core.launched and core.row == 3


def test_launch_moves_up_when_past_the_row():
    core = FakeMenuCore(enters_needed=1, row=5)
    boot.launch(core, row=3, timeout_s=5, pause=0)
    assert core.row == 3 and core.launched


def test_launch_gives_up_after_timeout():
    core = FakeMenuCore(enters_needed=10**9)
    with pytest.raises(boot.BootError, match="did not start"):
        boot.launch(core, row=0, timeout_s=0.2, pause=0.01)
