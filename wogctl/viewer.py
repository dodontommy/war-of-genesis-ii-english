"""pygame-ce window: frame at 4:3 with a status strip; F12 toggles who has control.

While the player has control their keyboard and (grabbed, relative) mouse go straight to the core and audio plays.
Runs on the rig's main thread, like everything that touches the core.
"""
import time

import numpy as np

from .rig import CLAUDE, PLAYER, Rig

WIN_W, WIN_H, STRIP_H = 960, 720, 24


def fit_rect(area_w: int, area_h: int, aspect: float = 4 / 3) -> tuple[int, int, int, int]:
    w, h = area_w, round(area_w / aspect)
    if h > area_h:
        h, w = area_h, round(area_h * aspect)
    return ((area_w - w) // 2, (area_h - h) // 2, w, h)


def status_text(st: dict) -> str:
    who = "CLAUDE has control (F12 to take over)" if st["owner"] == CLAUDE else "YOU have control (F12 to hand back)"
    parts = [who, f"frame {st['frame']}", f"build {st['build'] or '-'}", f"state {st['last_state'] or '-'}"]
    if st.get("message"):
        parts.append(st["message"])
    elif st.get("last_action"):
        parts.append(f"last: {st['last_action']}")
    return "  |  ".join(parts)


def pygame_keymap(pg) -> dict[int, str]:
    m = {pg.K_RETURN: "enter", pg.K_ESCAPE: "esc", pg.K_SPACE: "space", pg.K_BACKSPACE: "backspace",
         pg.K_TAB: "tab", pg.K_UP: "up", pg.K_DOWN: "down", pg.K_LEFT: "left", pg.K_RIGHT: "right",
         pg.K_INSERT: "insert", pg.K_DELETE: "delete", pg.K_HOME: "home", pg.K_END: "end",
         pg.K_PAGEUP: "pageup", pg.K_PAGEDOWN: "pagedown", pg.K_LSHIFT: "shift", pg.K_RSHIFT: "shift",
         pg.K_LCTRL: "ctrl", pg.K_RCTRL: "ctrl", pg.K_LALT: "alt", pg.K_RALT: "alt",
         pg.K_PERIOD: "period", pg.K_COMMA: "comma", pg.K_MINUS: "minus", pg.K_SLASH: "slash",
         pg.K_SEMICOLON: "semicolon", pg.K_QUOTE: "quote", pg.K_EQUALS: "equals",
         pg.K_LEFTBRACKET: "leftbracket", pg.K_RIGHTBRACKET: "rightbracket", pg.K_BACKSLASH: "backslash",
         pg.K_BACKQUOTE: "backquote"}
    for c in "abcdefghijklmnopqrstuvwxyz0123456789":
        m[getattr(pg, f"K_{c}")] = c
    for n in range(1, 12):  # F12 is reserved for the ownership toggle
        m[getattr(pg, f"K_F{n}")] = f"f{n}"
    return m


class Viewer:
    def __init__(self, rig: Rig):
        import pygame as pg
        self.pg, self.rig = pg, rig
        rate = int(rig.core.sample_rate or 44100)
        pg.mixer.pre_init(rate, -16, 2, 1024)  # pg.init() would otherwise open the mixer at 44.1 kHz
        pg.init()
        self.screen = pg.display.set_mode((WIN_W, WIN_H))
        pg.display.set_caption("War of Genesis II - wogctl")
        self.font = pg.font.SysFont("consolas", 16)
        self.keymap = pygame_keymap(pg)
        self._grabbed = False
        self._last_draw = 0.0
        self._audio_buf = bytearray()
        self.channel = None
        try:
            if pg.mixer.get_init() and pg.mixer.get_init()[0] != rate:
                pg.mixer.quit()  # opened earlier at another rate (e.g. by a previous Viewer)
            if not pg.mixer.get_init():
                pg.mixer.init(frequency=rate, size=-16, channels=2, buffer=1024)
            self.channel = pg.mixer.Channel(0)
            rig.core.audio_sink = self._on_audio
        except pg.error:
            self.channel = None  # no audio device: run silent
        rig.viewer_open = True

    def _grab(self, on: bool) -> None:
        pg = self.pg
        pg.event.set_grab(on)
        pg.mouse.set_visible(not on)
        try:
            pg.mouse.set_relative_mode(on)
        except (AttributeError, pg.error):
            pass
        self._grabbed = on

    def _on_audio(self, chunk: bytes) -> None:
        if self.rig.owner != PLAYER or self.channel is None:
            return
        self._audio_buf += chunk
        if len(self._audio_buf) >= 4 * 2048:
            snd = self.pg.mixer.Sound(buffer=bytes(self._audio_buf))
            self._audio_buf.clear()
            if self.channel.get_busy():
                self.channel.queue(snd)
            else:
                self.channel.play(snd)

    def handle_events(self) -> bool:
        pg, rig = self.pg, self.rig
        if (rig.owner == PLAYER) != self._grabbed:
            self._grab(rig.owner == PLAYER)  # handoff() can change the owner from a command
        for ev in pg.event.get():
            if ev.type == pg.QUIT:
                return False
            if ev.type == pg.KEYDOWN and ev.key == pg.K_F12:
                rig.toggle_owner()
                self._grab(rig.owner == PLAYER)
                continue
            if rig.owner != PLAYER:
                continue
            if ev.type in (pg.KEYDOWN, pg.KEYUP):
                name = self.keymap.get(ev.key)
                if name:
                    rig.core.set_key(name, ev.type == pg.KEYDOWN)
            elif ev.type == pg.MOUSEMOTION:
                rig.core.add_mouse(*ev.rel)
            elif ev.type in (pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP) and ev.button in (1, 3):
                rig.core.set_mouse_button("left" if ev.button == 1 else "right", ev.type == pg.MOUSEBUTTONDOWN)
        return True

    def draw(self) -> None:
        now = time.perf_counter()
        if self.rig.owner != PLAYER and now - self._last_draw < 1 / 30:
            return
        self._last_draw = now
        pg = self.pg
        self.screen.fill((0, 0, 0))
        try:
            frame = self.rig.core.frame_array()
        except Exception:
            frame = None
        if frame is not None:
            surf = pg.surfarray.make_surface(np.ascontiguousarray(frame.transpose(1, 0, 2)))
            x, y, w, h = fit_rect(WIN_W, WIN_H - STRIP_H)
            self.screen.blit(pg.transform.scale(surf, (w, h)), (x, y))
        color = (255, 200, 0) if self.rig.owner == PLAYER else (120, 200, 255)
        pg.draw.rect(self.screen, (20, 20, 20), (0, WIN_H - STRIP_H, WIN_W, STRIP_H))
        self.screen.blit(self.font.render(status_text(self.rig.cmd_status()), True, color), (6, WIN_H - STRIP_H + 3))
        pg.display.flip()

    def close(self) -> None:
        self._grab(False)
        self.rig.core.audio_sink = None
        self.rig.viewer_open = False
        self.pg.display.quit()
