"""The rig: sole owner of the emulator core.

Commands arrive on a queue from any thread (submit) and run on the main thread between frames (pump).
While Claude owns control the game is paused and advances only through commands; while the player owns it,
run_forever runs it in real time with his input from the viewer.
"""
import base64
import inspect
import io
import json
import math
import os
import queue
import time
from concurrent.futures import Future
from dataclasses import asdict
from pathlib import Path

import numpy as np
from PIL import Image

from .cursor import ClickError
from .libretro import KEYS, CoreError
from .states import NAME_RE, StateError, StateLibrary

CLAUDE, PLAYER = "claude", "player"
DRIVING = {"step", "advance_until_still", "record", "press", "type_text", "click", "mouse_move",
           "mouse_button", "load_state", "load_build", "handoff"}
OBSERVING = {"status", "screenshot", "list_states", "read_memory", "save_state", "message"}
INTERNAL = {"shutdown"}
REFUSED = "The player has control (press F12 in the viewer to hand back)"
TYPEABLE = {**{c: c for c in "abcdefghijklmnopqrstuvwxyz0123456789"},
            " ": "space", ".": "period", ",": "comma", "-": "minus", "/": "slash", "\\": "backslash", "\n": "enter"}


class RigError(Exception):
    def __init__(self, code: str, message: str, extra: dict | None = None):
        super().__init__(message)
        self.code, self.message, self.extra = code, message, extra or {}


def png_b64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def contact_sheet(images: list[Image.Image], cols: int = 6) -> Image.Image:
    w, h = images[0].size
    if w > 320:
        w, h = 320, round(h * 320 / w)
    cols = min(cols, len(images))
    rows = math.ceil(len(images) / cols)
    sheet = Image.new("RGB", (cols * (w + 2), rows * (h + 2)), (255, 0, 255))
    for k, img in enumerate(images):
        cell = img if img.size == (w, h) else img.resize((w, h), Image.NEAREST)
        sheet.paste(cell, ((k % cols) * (w + 2), (k // cols) * (h + 2)))
    return sheet


def _int(v, name: str, lo: int, hi: int) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or (isinstance(v, float) and not v.is_integer()):
        raise RigError("bad_request", f"{name} must be an integer, got {v!r}")
    v = int(v)
    if not lo <= v <= hi:
        raise RigError("bad_request", f"{name} must be between {lo} and {hi}, got {v}")
    return v


def _keys(keys) -> list[str]:
    if isinstance(keys, str):
        keys = [keys]
    if not isinstance(keys, list) or not keys or not all(isinstance(k, str) for k in keys):
        raise RigError("bad_request", "keys must be a non-empty list of key names")
    bad = [k for k in keys if k not in KEYS]
    if bad:
        raise RigError("bad_request", f"unknown keys {bad}; valid keys: {', '.join(sorted(KEYS))}")
    return keys


def _button(button) -> str:
    if button not in ("left", "right"):
        raise RigError("bad_request", f"button must be 'left' or 'right', got {button!r}")
    return button


class Rig:
    def __init__(self, core, states: StateLibrary, builds_dir: Path, booter, clicker=None,
                 rig_file: Path | None = None):
        self.core, self.states, self.builds_dir = core, states, Path(builds_dir)
        self.booter, self.clicker, self.rig_file = booter, clicker, rig_file
        self.owner = CLAUDE
        self.message = ""
        self.build: str | None = None
        self.last_state: str | None = None
        self.viewer_open = False
        self.last_action = ""
        self.running = True
        self.meta: dict = {}
        self._queue: queue.Queue = queue.Queue()

    # ---- any thread ----
    def submit(self, cmd: str, args: dict | None = None, timeout: float = 60.0) -> dict:
        fut: Future = Future()
        self._queue.put((cmd, args or {}, fut))
        try:
            return fut.result(timeout=timeout)
        except TimeoutError:
            fut.cancel()
            raise RigError("timeout", f"{cmd} did not finish within {timeout:.0f}s") from None

    # ---- main thread ----
    def pump(self) -> None:
        while True:
            try:
                cmd, args, fut = self._queue.get_nowait()
            except queue.Empty:
                return
            if not fut.set_running_or_notify_cancel():
                continue
            try:
                fut.set_result(self.execute(cmd, args))
            except BaseException as e:
                fut.set_exception(e)

    def execute(self, cmd: str, args: dict) -> dict:
        handler = getattr(self, f"cmd_{cmd}", None)
        if handler is None or cmd not in DRIVING | OBSERVING | INTERNAL:
            raise RigError("bad_request", f"unknown command {cmd!r}")
        if cmd in DRIVING and self.owner == PLAYER:
            raise RigError("refused", REFUSED)
        try:
            inspect.signature(handler).bind(**args)
        except TypeError as e:
            raise RigError("bad_request", f"{cmd}: {e}") from None
        result = handler(**args)
        if cmd in DRIVING:
            self.last_action = cmd
        return result

    def set_owner(self, owner: str) -> None:
        if owner == self.owner:
            return
        self.core.release_all()
        self.owner = owner
        if owner == CLAUDE:
            self.message = ""
        self._persist()

    def toggle_owner(self) -> None:
        self.set_owner(PLAYER if self.owner == CLAUDE else CLAUDE)

    def viewer_closed(self) -> None:
        self.viewer_open = False
        self.set_owner(CLAUDE)

    def _persist(self) -> None:
        if self.rig_file is None:
            return
        info = {"pid": os.getpid(), "build": self.build, "last_state": self.last_state, **self.meta}
        tmp = Path(self.rig_file).with_name("rig.json.tmp")
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(info, indent=2))
        os.replace(tmp, self.rig_file)

    def _shot(self) -> dict:
        img = self.core.frame_image()
        return {"frame": self.core.frame_number, "width": img.width, "height": img.height, "png": png_b64(img)}

    # ---- observing ----
    def cmd_status(self) -> dict:
        return {"owner": self.owner, "frame": self.core.frame_number, "build": self.build,
                "last_state": self.last_state, "viewer_open": self.viewer_open,
                "message": self.message, "last_action": self.last_action}

    def cmd_screenshot(self) -> dict:
        return {**self._shot(), "owner": self.owner}

    def cmd_list_states(self) -> dict:
        try:
            return {"states": [asdict(e) for e in self.states.list()]}
        except StateError as e:
            raise RigError("failed", str(e)) from None

    def cmd_read_memory(self, addr, length) -> dict:
        addr, length = _int(addr, "addr", 0, 2**32), _int(length, "length", 1, 65536)
        try:
            data = self.core.read_memory(addr, length)
        except ValueError as e:
            raise RigError("bad_request", str(e)) from None
        if data is None:
            return {"unsupported": True}
        return {"addr": addr, "hex": data.hex()}

    def cmd_save_state(self, name, note: str = "", overwrite: bool = False) -> dict:
        try:
            entry = self.states.save(name, self.core.serialize(), self.core.frame_image(), note,
                                     self.build or "", self.core.frame_number, overwrite=bool(overwrite))
        except StateError as e:
            raise RigError("bad_request", str(e)) from None
        self.last_state = name
        self._persist()
        return asdict(entry)

    def cmd_message(self, text) -> dict:
        self.message = str(text)[:200]
        return {"ok": True}

    def cmd_shutdown(self) -> dict:
        self.running = False
        return {"ok": True}

    # ---- driving ----
    def cmd_step(self, frames=1, shot: bool = False) -> dict:
        self.core.run(_int(frames, "frames", 1, 100_000))
        return self._shot() if shot else {"frame": self.core.frame_number}

    def cmd_advance_until_still(self, max_frames=600, still_frames=20) -> dict:
        max_frames = _int(max_frames, "max_frames", 1, 100_000)
        still_frames = _int(still_frames, "still_frames", 1, 10_000)
        prev = self.core.frame_array()
        same = n = 0
        while n < max_frames and same < still_frames:
            self.core.run(1)
            n += 1
            cur = self.core.frame_array()
            same = same + 1 if np.array_equal(cur, prev) else 0
            prev = cur
        return {"advanced": n, "settled": same >= still_frames, **self._shot()}

    def cmd_record(self, frames, every=1) -> dict:
        frames, every = _int(frames, "frames", 1, 2000), _int(every, "every", 1, 1000)
        if frames // every > 48:
            raise RigError("bad_request", "record: at most 48 captures (frames / every)")
        if frames // every < 1:
            raise RigError("bad_request", "record: frames must be at least every")
        first = self.core.frame_number + 1
        shots = []
        for i in range(frames):
            self.core.run(1)
            if (i + 1) % every == 0:
                shots.append(self.core.frame_image())
        return {"first": first, "last": self.core.frame_number, "count": len(shots),
                "png": png_b64(contact_sheet(shots))}

    def cmd_press(self, keys, hold=3, shot: bool = False) -> dict:
        names, hold = _keys(keys), _int(hold, "hold", 1, 600)
        for k in names:
            self.core.set_key(k, True)
            self.core.run(hold)
            self.core.set_key(k, False)
            self.core.run(3)
        return self._shot() if shot else {"frame": self.core.frame_number}

    def cmd_type_text(self, text) -> dict:
        if not isinstance(text, str) or not text:
            raise RigError("bad_request", "type_text: text must be a non-empty string")
        bad = sorted({c for c in text.lower() if c not in TYPEABLE})
        if bad:
            raise RigError("bad_request", f"type_text: cannot type {bad}; allowed: a-z 0-9 space . , - / \\ newline")
        return self.cmd_press([TYPEABLE[c] for c in text.lower()])

    def cmd_click(self, x, y, button="left") -> dict:
        if self.clicker is None:
            raise RigError("failed", "no cursor sprite yet: run 'wogctl capture-cursor' and restart the rig")
        h, w = self.core.frame_array().shape[:2]
        x, y, button = _int(x, "x", 0, w - 1), _int(y, "y", 0, h - 1), _button(button)
        try:
            res = self.clicker.click(x, y, button)
        except ClickError as e:
            raise RigError("failed", str(e), {"last_cursor": list(e.last) if e.last else None,
                                              **self._shot()}) from None
        return {**res, **self._shot()}

    def cmd_mouse_move(self, dx, dy, frames=1) -> dict:
        dx, dy = _int(dx, "dx", -5000, 5000), _int(dy, "dy", -5000, 5000)
        frames = _int(frames, "frames", 1, 600)
        sx = sy = 0
        for i in range(1, frames + 1):
            tx, ty = round(dx * i / frames), round(dy * i / frames)
            self.core.add_mouse(tx - sx, ty - sy)
            sx, sy = tx, ty
            self.core.run(1)
        return {"frame": self.core.frame_number}

    def cmd_mouse_button(self, button, down) -> dict:
        self.core.set_mouse_button(_button(button), bool(down))
        self.core.run(1)
        return {"frame": self.core.frame_number}

    def cmd_load_state(self, name) -> dict:
        try:
            entry, data = self.states.load(name)
        except StateError as e:
            raise RigError("bad_request", str(e)) from None
        warnings = []
        if entry.build and self.build and entry.build != self.build:
            warnings.append(f"state was saved on build {entry.build!r}; the loaded build is {self.build!r}")
        try:
            self.core.unserialize(data)
        except CoreError as e:
            raise RigError("failed", str(e)) from None
        self.core.run(2)  # in rewind mode the first frame after a state load still shows the old picture
        self.last_state = name
        self._persist()
        return {**asdict(entry), "warnings": warnings, **self._shot()}

    def cmd_load_build(self, name, state=None) -> dict:
        if not isinstance(name, str) or not NAME_RE.match(name):
            raise RigError("bad_request", f"bad build name {name!r}")
        path = self.builds_dir / f"{name}.zip"
        if not path.exists():
            have = sorted(p.stem for p in self.builds_dir.glob("*.zip"))
            raise RigError("bad_request", f"no build {name!r} in {self.builds_dir} (have: {have})")
        try:
            self.booter(self.core, path)
        except Exception as e:
            self.build = None
            raise RigError("failed", f"boot of {name!r} failed: {e}") from None
        self.build = name
        self._persist()
        if state:
            return {"build": name, **self.cmd_load_state(state)}
        return {"build": name, **self._shot()}

    def cmd_handoff(self, text) -> dict:
        if not self.viewer_open:
            raise RigError("failed", "no viewer is open, so nobody could hand control back; "
                                     "start the rig without --headless first")
        self.message = str(text)[:200]
        msg = self.message
        self.set_owner(PLAYER)
        self.message = msg
        return {"owner": self.owner}


def run_forever(rig: Rig, viewer=None) -> None:
    """Main loop: commands between frames; real-time frames only while the player owns control."""
    next_t = time.perf_counter()
    while rig.running:
        rig.pump()
        if viewer is not None and not viewer.handle_events():
            viewer.close()
            viewer = None
            rig.viewer_closed()
        if rig.owner == PLAYER:
            rig.core.run(1)
            next_t += 1.0 / rig.core.fps
            delay = next_t - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            else:
                next_t = time.perf_counter()
        else:
            time.sleep(0.005)
            next_t = time.perf_counter()
        if viewer is not None:
            viewer.draw()
