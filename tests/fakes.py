from pathlib import Path

import numpy as np
from PIL import Image

from wogctl.libretro import KEYS


class FakeCore:
    """Stands in for libretro.Core. Frame pixel (0,0) encodes the frame number (capped at still_at)."""

    def __init__(self, w=320, h=200, still_at=None):
        self.w, self.h, self.still_at = w, h, still_at
        self.frame_number = 0
        self.keys: set[str] = set()
        self.key_log: list[tuple[str, bool, int]] = []
        self.mouse_log: list[tuple[int, int]] = []
        self.buttons: dict[str, bool] = {}
        self.release_calls = 0
        self.loaded: Path | None = None
        self.fps, self.sample_rate = 70.0, 44100.0
        self.audio_sink = None
        self.has_frame = True
        self.memory: bytes | None = bytes(range(256)) * 4

    def load(self, path):
        self.loaded = Path(path)
        self.frame_number = 0

    def unload(self):
        self.loaded = None

    def run(self, frames=1):
        self.frame_number += frames

    def set_key(self, name, down):
        if name not in KEYS:
            raise KeyError(name)
        (self.keys.add if down else self.keys.discard)(name)
        self.key_log.append((name, down, self.frame_number))

    def release_all(self):
        self.release_calls += 1
        for k in list(self.keys):
            self.set_key(k, False)
        self.buttons = {}

    def add_mouse(self, dx, dy):
        self.mouse_log.append((dx, dy))

    def set_mouse_button(self, button, down):
        self.buttons[button] = down

    def frame_array(self):
        a = np.zeros((self.h, self.w, 3), np.uint8)
        n = self.frame_number if self.still_at is None else min(self.frame_number, self.still_at)
        a[0, 0] = (n % 256, n // 256 % 256, 0)
        return a

    def frame_image(self):
        return Image.fromarray(self.frame_array())

    def serialize(self):
        return f"state@{self.frame_number}".encode()

    def unserialize(self, data):
        self.frame_number = int(data.decode().split("@")[1])

    def read_memory(self, addr, length):
        if self.memory is None:
            return None
        if addr + length > len(self.memory):
            raise ValueError("outside system RAM")
        return self.memory[addr:addr + length]
