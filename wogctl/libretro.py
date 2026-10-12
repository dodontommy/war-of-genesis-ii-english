"""ctypes binding to a libretro core (dosbox-pure).

One Core per process: the DLL keeps global state. Call everything from one thread.
"""
import ctypes as C
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

# Measured 2026-09-30 by tests/integration/test_core.py::test_probe_keyboard_paths: {'callback': 1, 'poll': 0}
KEYBOARD_MODE = "callback"

KEYS: dict[str, int] = {
    "backspace": 8, "tab": 9, "enter": 13, "esc": 27, "space": 32, "quote": 39, "comma": 44, "minus": 45,
    "period": 46, "slash": 47, "semicolon": 59, "equals": 61, "leftbracket": 91, "backslash": 92,
    "rightbracket": 93, "backquote": 96, "delete": 127,
    "up": 273, "down": 274, "right": 275, "left": 276, "insert": 277, "home": 278, "end": 279,
    "pageup": 280, "pagedown": 281, "shift": 304, "ctrl": 306, "alt": 308,
}
KEYS.update({c: ord(c) for c in "abcdefghijklmnopqrstuvwxyz0123456789"})
KEYS.update({f"f{n}": 281 + n for n in range(1, 13)})  # RETROK_F1 = 282

DEVICE_MOUSE, DEVICE_KEYBOARD = 2, 3
MOUSE_X, MOUSE_Y, MOUSE_LEFT, MOUSE_RIGHT = 0, 1, 2, 3
MEMORY_SYSTEM_RAM = 2

ENV_CB = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VIDEO_CB = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUDIO_CB = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
AUDIO_BATCH_CB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POLL_CB = C.CFUNCTYPE(None)
STATE_CB = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
LOG_CB = C.CFUNCTYPE(None, C.c_int, C.c_char_p)
KEYBOARD_CB = C.CFUNCTYPE(None, C.c_bool, C.c_uint, C.c_uint32, C.c_uint16)


class GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class Variable(C.Structure):
    _fields_ = [("key", C.c_char_p), ("value", C.c_char_p)]


class Geometry(C.Structure):
    _fields_ = [("base_width", C.c_uint), ("base_height", C.c_uint), ("max_width", C.c_uint),
                ("max_height", C.c_uint), ("aspect_ratio", C.c_float)]


class Timing(C.Structure):
    _fields_ = [("fps", C.c_double), ("sample_rate", C.c_double)]


class AVInfo(C.Structure):
    _fields_ = [("geometry", Geometry), ("timing", Timing)]


class CoreError(RuntimeError):
    pass


class Core:
    def __init__(self, core_path: Path, system_dir: Path, save_dir: Path, options: dict[str, str],
                 keyboard_mode: str = KEYBOARD_MODE, log_path: Path | None = None):
        if keyboard_mode not in ("callback", "poll", "both"):
            raise ValueError(f"keyboard_mode must be callback, poll or both, not {keyboard_mode!r}")
        self.keyboard_mode = keyboard_mode
        self.log_path = Path(log_path) if log_path else None
        Path(system_dir).mkdir(parents=True, exist_ok=True)
        Path(save_dir).mkdir(parents=True, exist_ok=True)
        # bytes objects handed to the core must outlive the calls that receive them
        self._sysdir = str(system_dir).encode()
        self._savedir = str(save_dir).encode()
        self._options = {k.encode(): v.encode() for k, v in options.items()}
        self.pixel_format = 0
        self._frame: tuple[bytes, int, int, int] | None = None
        self._keys: set[int] = set()
        self._mouse = [0, 0]
        self._buttons = {"left": False, "right": False}
        self._kbcb = None
        self._loaded = False
        self.frame_number = 0
        self.fps = 60.0
        self.sample_rate = 44100.0
        self.content: Path | None = None
        self.audio_sink: Callable[[bytes], None] | None = None

        self.lib = C.CDLL(str(core_path))
        self._cbs = [ENV_CB(self._env), VIDEO_CB(self._video), AUDIO_CB(lambda l, r: None),
                     AUDIO_BATCH_CB(self._audio_batch), POLL_CB(lambda: None), STATE_CB(self._state),
                     LOG_CB(self._log)]
        L = self.lib
        L.retro_set_environment(self._cbs[0])
        L.retro_set_video_refresh(self._cbs[1])
        L.retro_set_audio_sample(self._cbs[2])
        L.retro_set_audio_sample_batch(self._cbs[3])
        L.retro_set_input_poll(self._cbs[4])
        L.retro_set_input_state(self._cbs[5])
        L.retro_serialize_size.restype = C.c_size_t
        L.retro_serialize.restype = C.c_bool
        L.retro_serialize.argtypes = [C.c_void_p, C.c_size_t]
        L.retro_unserialize.restype = C.c_bool
        L.retro_unserialize.argtypes = [C.c_void_p, C.c_size_t]
        L.retro_load_game.restype = C.c_bool
        L.retro_load_game.argtypes = [C.POINTER(GameInfo)]
        L.retro_get_memory_data.restype = C.c_void_p
        L.retro_get_memory_data.argtypes = [C.c_uint]
        L.retro_get_memory_size.restype = C.c_size_t
        L.retro_get_memory_size.argtypes = [C.c_uint]
        L.retro_init()

    # ---- callbacks (called by the core) ----
    def _log(self, level, fmt):
        if self.log_path:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(f"[{level}] {fmt.decode(errors='replace').rstrip()}\n")

    def _env(self, cmd, data):
        base = cmd & 0xFFFF
        if base == 3:  # GET_CAN_DUPE
            C.cast(data, C.POINTER(C.c_bool))[0] = True
            return True
        if base == 9:  # GET_SYSTEM_DIRECTORY
            C.cast(data, C.POINTER(C.c_char_p))[0] = self._sysdir
            return True
        if base == 31:  # GET_SAVE_DIRECTORY
            C.cast(data, C.POINTER(C.c_char_p))[0] = self._savedir
            return True
        if base == 10:  # SET_PIXEL_FORMAT
            self.pixel_format = C.cast(data, C.POINTER(C.c_int))[0]
            return self.pixel_format in (0, 1, 2)
        if base == 12:  # SET_KEYBOARD_CALLBACK
            self._kbcb = C.cast(C.cast(data, C.POINTER(C.c_void_p))[0], KEYBOARD_CB)
            return True
        if base == 15:  # GET_VARIABLE
            var = C.cast(data, C.POINTER(Variable))
            value = self._options.get(var[0].key)
            if value is None:
                return False
            var[0].value = value
            return True
        if base == 17:  # GET_VARIABLE_UPDATE
            C.cast(data, C.POINTER(C.c_bool))[0] = False
            return True
        if base == 27:  # GET_LOG_INTERFACE
            C.cast(data, C.POINTER(C.c_void_p))[0] = C.cast(self._cbs[6], C.c_void_p).value
            return True
        if base == 52:  # GET_CORE_OPTIONS_VERSION: 0 = legacy SET_VARIABLES
            C.cast(data, C.POINTER(C.c_uint))[0] = 0
            return True
        if base == 47:  # GET_AUDIO_VIDEO_ENABLE
            C.cast(data, C.POINTER(C.c_int))[0] = 3
            return True
        return base in (6, 8, 11, 13, 16, 18, 32, 34, 35, 36, 37)  # benign SET_* calls

    def _video(self, data, w, h, pitch):
        if data:
            self._frame = (C.string_at(data, h * pitch), w, h, pitch)

    def _audio_batch(self, data, frames):
        if self.audio_sink and data:
            self.audio_sink(C.string_at(data, frames * 4))
        return frames

    def _state(self, port, device, index, id_):
        if port != 0:
            return 0
        if device == DEVICE_MOUSE:
            if id_ == MOUSE_X:
                return self._mouse[0]
            if id_ == MOUSE_Y:
                return self._mouse[1]
            if id_ == MOUSE_LEFT:
                return int(self._buttons["left"])
            if id_ == MOUSE_RIGHT:
                return int(self._buttons["right"])
            return 0
        if device == DEVICE_KEYBOARD and self.keyboard_mode in ("poll", "both"):
            return int(id_ in self._keys)
        return 0

    # ---- control ----
    @property
    def has_frame(self) -> bool:
        return self._frame is not None

    def load(self, content: Path) -> None:
        self.unload()
        path = str(content).encode()
        info = GameInfo(path, None, 0, None)
        if not self.lib.retro_load_game(C.byref(info)):
            raise CoreError(f"core refused to load {content}")
        av = AVInfo()
        self.lib.retro_get_system_av_info(C.byref(av))
        self.fps = av.timing.fps or 60.0
        self.sample_rate = av.timing.sample_rate or 44100.0
        self._loaded = True
        self.content = Path(content)
        self.frame_number = 0
        self._frame = None

    def unload(self) -> None:
        if self._loaded:
            self.lib.retro_unload_game()
            self._loaded = False

    def run(self, frames: int = 1) -> None:
        if not self._loaded:
            raise CoreError("no content loaded")
        for _ in range(frames):
            self.lib.retro_run()
            self._mouse = [0, 0]
            self.frame_number += 1

    def set_key(self, name: str, down: bool) -> None:
        code = KEYS[name]
        if down:
            self._keys.add(code)
        else:
            self._keys.discard(code)
        if self.keyboard_mode in ("callback", "both") and self._kbcb:
            self._kbcb(bool(down), code, 0, 0)

    def release_all(self) -> None:
        names = {v: k for k, v in KEYS.items()}
        for code in list(self._keys):
            self.set_key(names[code], False)
        self._buttons = {"left": False, "right": False}

    def add_mouse(self, dx: int, dy: int) -> None:
        self._mouse[0] += int(dx)
        self._mouse[1] += int(dy)

    def set_mouse_button(self, button: str, down: bool) -> None:
        if button not in self._buttons:
            raise ValueError(f"button must be left or right, not {button!r}")
        self._buttons[button] = bool(down)

    def frame_image(self) -> Image.Image:
        if self._frame is None:
            raise CoreError("no frame rendered yet")
        data, w, h, pitch = self._frame
        raw = {1: "BGRX", 2: "BGR;16", 0: "BGR;15"}[self.pixel_format]
        return Image.frombuffer("RGB", (w, h), data, "raw", raw, pitch, 1).copy()

    def frame_array(self) -> np.ndarray:
        if self._frame is None:
            raise CoreError("no frame rendered yet")
        data, w, h, pitch = self._frame
        if self.pixel_format == 1:
            a = np.frombuffer(data, np.uint8).reshape(h, pitch // 4, 4)[:, :w, :3]
            return a[:, :, ::-1].copy()
        return np.asarray(self.frame_image()).copy()

    def serialize(self) -> bytes:
        n = self.lib.retro_serialize_size()
        buf = C.create_string_buffer(n)
        if not self.lib.retro_serialize(buf, n):
            raise CoreError("retro_serialize failed")
        return buf.raw

    def unserialize(self, data: bytes) -> None:
        if not self.lib.retro_unserialize(C.create_string_buffer(data, len(data)), len(data)):
            raise CoreError("core rejected the save state")

    def read_memory(self, addr: int, length: int) -> bytes | None:
        ptr = self.lib.retro_get_memory_data(MEMORY_SYSTEM_RAM)
        size = self.lib.retro_get_memory_size(MEMORY_SYSTEM_RAM)
        if not ptr or not size:
            return None
        if addr < 0 or length < 1 or addr + length > size:
            raise ValueError(f"range {addr:#x}+{length} is outside system RAM ({size:#x} bytes)")
        return C.string_at(ptr + addr, length)
