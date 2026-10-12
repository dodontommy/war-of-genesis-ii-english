"""Find the game's software cursor in a frame, and click precisely with closed-loop relative moves.

The game reads the mouse as relative motion (mickeys), so absolute targets are reached by
moving, re-finding the cursor sprite in the frame, correcting, and learning mickeys-per-pixel.
"""
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image


class ClickError(RuntimeError):
    def __init__(self, message: str, last: tuple[int, int] | None):
        super().__init__(message)
        self.last = last


@dataclass(frozen=True)
class Sprite:
    rgb: np.ndarray            # (h, w, 3) uint8
    mask: np.ndarray           # (h, w) bool: True where the sprite is opaque
    hotspot: tuple[int, int]   # click point inside the sprite, (x, y)

    @classmethod
    def from_png(cls, path: Path, hotspot=(0, 0)) -> "Sprite":
        a = np.asarray(Image.open(path).convert("RGBA"))
        return cls(a[:, :, :3].copy(), a[:, :, 3] > 0, (int(hotspot[0]), int(hotspot[1])))


def find_cursor(frame: np.ndarray, sprite: Sprite) -> tuple[int, int] | None:
    """Hotspot position of an exact masked match of the sprite, or None."""
    h, w = sprite.mask.shape
    H, W = frame.shape[:2]
    if h > H or w > W:
        return None
    ys, xs = np.nonzero(sprite.mask)
    best = None
    for color in {tuple(sprite.rgb[y, x]) for y, x in zip(ys, xs)}:
        n = int(np.all(frame == color, axis=2).sum())
        if n == 0:
            return None
        if best is None or n < best[0]:
            best = (n, color)
    anchor = next((y, x) for y, x in zip(ys, xs) if tuple(sprite.rgb[y, x]) == best[1])
    for cy, cx in np.argwhere(np.all(frame == best[1], axis=2)):
        y0, x0 = cy - anchor[0], cx - anchor[1]
        if y0 < 0 or x0 < 0 or y0 + h > H or x0 + w > W:
            continue
        if np.array_equal(frame[y0:y0 + h, x0:x0 + w][sprite.mask], sprite.rgb[sprite.mask]):
            return (int(x0 + sprite.hotspot[0]), int(y0 + sprite.hotspot[1]))
    return None


def move_relative(core, mx: int, my: int, max_step: int = 8, settle: int = 3) -> None:
    """Send (mx, my) mickeys spread over frames, at most max_step per axis per frame, then let the game redraw."""
    frames = max(1, math.ceil(max(abs(mx), abs(my)) / max_step))
    sx = sy = 0
    for i in range(1, frames + 1):
        tx, ty = round(mx * i / frames), round(my * i / frames)
        core.add_mouse(tx - sx, ty - sy)
        sx, sy = tx, ty
        core.run(1)
    core.run(settle)


def _nonzero_round(v: float) -> int:
    r = round(v)
    if r == 0 and v != 0:
        return 1 if v > 0 else -1
    return int(r)


class Clicker:
    def __init__(self, core, sprite: Sprite, mickeys_per_pixel=(1.5, 1.5), max_step: int = 8,
                 attempts: int = 5, tolerance: int = 1, settle_frames: int = 3):
        self.core, self.sprite = core, sprite
        self.mpp = [float(mickeys_per_pixel[0]), float(mickeys_per_pixel[1])]
        self.max_step, self.attempts, self.tolerance, self.settle = max_step, attempts, tolerance, settle_frames

    def locate(self) -> tuple[int, int] | None:
        return find_cursor(self.core.frame_array(), self.sprite)

    def _move(self, mx: int, my: int) -> None:
        move_relative(self.core, mx, my, self.max_step, self.settle)

    def _learn(self, axis: int, mickeys: int, moved: int) -> None:
        if mickeys and moved and (mickeys > 0) == (moved > 0):
            observed = mickeys / moved
            if 0.05 <= observed <= 20:
                self.mpp[axis] = 0.5 * self.mpp[axis] + 0.5 * observed

    def _close(self, pos, x, y) -> bool:
        return abs(x - pos[0]) <= self.tolerance and abs(y - pos[1]) <= self.tolerance

    def move_to(self, x: int, y: int) -> tuple[tuple[int, int], int]:
        pos = self.locate()
        if pos is None:
            move_relative(self.core, -4000, -4000, max_step=64, settle=self.settle)  # home to the clamp
            pos = self.locate()
            if pos is None:
                self._move(round(x * self.mpp[0]), round(y * self.mpp[1]))  # blind move from (0, 0)
                pos = self.locate()
                if pos is None:
                    raise ClickError("cursor not visible, even after homing it to the top-left", None)
        for attempt in range(self.attempts):
            if self._close(pos, x, y):
                return pos, attempt
            mx = _nonzero_round((x - pos[0]) * self.mpp[0])
            my = _nonzero_round((y - pos[1]) * self.mpp[1]) if y != pos[1] else 0
            if x == pos[0]:
                mx = 0
            self._move(mx, my)
            new = self.locate()
            if new is None:
                raise ClickError("lost the cursor while moving it", pos)
            self._learn(0, mx, new[0] - pos[0])
            self._learn(1, my, new[1] - pos[1])
            pos = new
        if self._close(pos, x, y):
            return pos, self.attempts
        raise ClickError(f"cursor stopped at {pos}, target was {(x, y)}", pos)

    def click(self, x: int, y: int, button: str = "left") -> dict:
        pos, attempts = self.move_to(x, y)
        self.core.set_mouse_button(button, True)
        self.core.run(3)
        self.core.set_mouse_button(button, False)
        self.core.run(3)
        return {"cursor": [pos[0], pos[1]], "attempts": attempts}


def capture_sprite(core, region: int = 64) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """Home the cursor, nudge it into view, then move it far away; what changed near the corner is the cursor."""
    move_relative(core, -4000, -4000, max_step=64)
    move_relative(core, 30, 30)
    core.run(5)
    a = core.frame_array()
    move_relative(core, 400, 400, max_step=64)
    core.run(5)
    b = core.frame_array()
    diff = np.any(a[:region, :region] != b[:region, :region], axis=2)
    if not diff.any():
        raise ClickError("no cursor found near the top-left corner", None)
    ys, xs = np.nonzero(diff)
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[:, :, :3] = a[y0:y1, x0:x1]
    rgba[:, :, 3] = np.where(diff[y0:y1, x0:x1], 255, 0)
    return Image.fromarray(rgba, "RGBA"), (x0, y0, x1, y1)


def main() -> int:
    from . import boot, paths
    from .libretro import Core
    from .profile import load_profile
    prof = load_profile(paths.PROFILE)
    core = Core(paths.CORE_DLL, paths.SYSTEM, paths.SAVES / "capture", prof.core_options,
                log_path=paths.GAME / "capture.log")
    boot.boot(core, paths.BUILDS / "base.zip", prof)
    img, bbox = capture_sprite(core)
    prof.cursor_sprite.parent.mkdir(parents=True, exist_ok=True)
    img.save(prof.cursor_sprite)
    print(f"saved {prof.cursor_sprite} ({img.width}x{img.height}, found at {bbox})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
