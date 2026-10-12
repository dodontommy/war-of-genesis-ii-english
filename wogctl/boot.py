"""Boot a build: load the zip, pick GENE2.COM in the dosbox-pure start menu, wait for the title screen."""
import time
from pathlib import Path

from . import screens


class BootError(RuntimeError):
    pass


def wait_for(core, pred, max_frames: int, every: int = 10) -> bool:
    done = 0
    while True:
        if core.has_frame and pred(core.frame_array()):
            return True
        if done >= max_frames:
            return False
        core.run(every)
        done += every


def tap(core, key: str, hold: int = 3, after: int = 3) -> None:
    core.set_key(key, True)
    core.run(hold)
    core.set_key(key, False)
    core.run(after)


def launch(core, row: int, timeout_s: float = 15.0, pause: float = 0.1) -> int:
    """Select `row` in the dosbox-pure start menu and press Enter until the menu goes away.

    dosbox-pure ignores Run until it has finished mounting the content in a background thread,
    about 0.5 s of wall-clock time after load however fast frames run, so Enter is retried
    with short real-time pauses. Returns the number of Enter presses it took.
    """
    deadline = time.monotonic() + timeout_s
    enters = 0
    while time.monotonic() < deadline:
        current = screens.menu_row(core.frame_array())
        if current is None:
            return enters
        if current != row:
            tap(core, "down" if current < row else "up")
            continue
        tap(core, "enter")
        enters += 1
        core.run(30)
        if screens.menu_row(core.frame_array()) is None:
            return enters
        time.sleep(pause)
    raise BootError(f"dosbox-pure did not start the program within {timeout_s:.0f}s")


def boot(core, content: Path, profile) -> None:
    core.load(content)
    if not wait_for(core, lambda f: screens.menu_row(f) is not None, profile.menu_wait_frames):
        raise BootError("the dosbox-pure start menu did not appear")
    launch(core, profile.menu_row)
    if not wait_for(core, screens.is_title, profile.title_wait_frames, every=30):
        raise BootError(f"title screen not reached within {profile.title_wait_frames} frames")
