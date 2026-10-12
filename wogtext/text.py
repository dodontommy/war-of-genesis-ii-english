"""English text to game bytes. The game's Latin font is ASCII; "///" is the game's own pause/ellipsis code."""
from __future__ import annotations

SUBS = {"…": "...", "’": "'", "‘": "'", "“": '"', "”": '"', "—": "--", "–": "-", " ": " "}
NAME_WIDTH = 10


class TextError(ValueError):
    pass


def to_game(s: str) -> bytes:
    for a, b in SUBS.items():
        s = s.replace(a, b)
    try:
        return s.encode("ascii")
    except UnicodeEncodeError as e:
        raise TextError(f"non-ASCII {s[e.start]!r} in {s!r}") from None


def pauses(s: str) -> str:
    """Story text: an ellipsis becomes the game's own pause code, "///" (drawn as three dots, with a beat
    on each), which is how the Korean script paces hesitation."""
    return s.replace("…", "///").replace("...", "///")


def trailing_newlines(raw: bytes) -> int:
    return len(raw) - len(raw.rstrip(b"\n"))


def leading_newlines(raw: bytes) -> int:
    return len(raw) - len(raw.lstrip(b"\n"))


def line_text(en: str, original: bytes) -> bytes:
    """A dialogue/caption/objective body: the English lines, framed by the original's leading and
    trailing newlines (captions and objectives use them for vertical placement)."""
    return b"\n" * leading_newlines(original) + to_game(en.strip("\n")) + b"\n" * trailing_newlines(original)


def centered(en: str, width: int = NAME_WIDTH) -> bytes:
    raw = to_game(en)
    if len(raw) > width:
        raise TextError(f"{en!r} is wider than {width}")
    return b" " * ((width - len(raw)) // 2) + raw


def name_key(korean: str) -> str:
    """Korean names are space-padded for centring; compare them without spaces."""
    return "".join(korean.split())
