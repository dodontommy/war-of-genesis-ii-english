"""Fit English to the game's boxes. The numbers come from the calibration builds (docs/notes/display.md)."""
from __future__ import annotations

import textwrap
from dataclasses import dataclass, field

SCENE_COLS, SCENE_LINES = 33, 3      # 34 touches the box border; the Korean never went past ~32
CAPTION_COLS = 36
OBJECTIVE_COLS = 32                  # the objective screen starts at column 8 of 40 and does not wrap
TOWN_COLS = 25                       # the town box wraps hard at 26, mid-word


@dataclass
class Fitted:
    text: str
    lines: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def wrap(s: str, cols: int) -> list[str]:
    """Greedy word wrap; explicit newlines (or '#') are forced breaks."""
    out = []
    for para in s.replace("#", "\n").split("\n"):
        para = " ".join(para.split())
        out += textwrap.wrap(para, cols, break_long_words=False, break_on_hyphens=False) or [""]
    return out


def _check(lines: list[str], cols: int, max_lines: int | None) -> list[str]:
    probs = [f"line {i} is {len(l)} cols (max {cols})" for i, l in enumerate(lines, 1) if len(l) > cols]
    if max_lines and len(lines) > max_lines:
        probs.insert(0, f"{len(lines)} lines (max {max_lines})")
    return probs


def dialogue(en: str) -> Fitted:
    lines = wrap(en.strip("\n"), SCENE_COLS)
    return Fitted("\n".join(lines), lines, _check(lines, SCENE_COLS, SCENE_LINES))


def objective(en: str) -> Fitted:
    lines = wrap(en.strip("\n"), OBJECTIVE_COLS)
    return Fitted("\n".join(lines), lines, _check(lines, OBJECTIVE_COLS, SCENE_LINES))


def caption(en: str) -> Fitted:
    lines = [" ".join(l.split()) for l in en.strip("\n").split("\n")]
    centred = [" " * ((CAPTION_COLS - len(l)) // 2) + l if len(l) < CAPTION_COLS else l for l in lines]
    return Fitted("\n".join(centred), lines, _check(lines, CAPTION_COLS - 2, None))


TOWN_WRAP = 26                       # the engine's own hard wrap


def town(en: str) -> Fitted:
    """The town box wraps hard at 26 columns and stalls on entries with many "#" breaks, so rows are
    padded with spaces to exactly 26 (the first row includes the entry's leading space): the engine's
    wrap then always falls between words. "#" or a newline in the English forces a row break."""
    question, at, menu = en.partition("@[")    # ship menus: "@[A] [B] [] [] " must start a fresh row
    lines = wrap(question.strip(), TOWN_COLS)
    padded = [" " + lines[0].ljust(TOWN_WRAP - 1)] + [l.ljust(TOWN_WRAP) for l in lines[1:]]
    if at:
        return Fitted("".join(padded) + at + menu.rstrip() + " ", lines, _check(lines, TOWN_COLS, None))
    out = "".join(padded).rstrip() if len(lines) > 1 else " " + lines[0]
    return Fitted(out, lines, _check(lines, TOWN_COLS, None))
