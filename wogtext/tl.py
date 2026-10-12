"""Load the committed English (translation/). Korean never lives here except short name/term keys.

translation/
  scenes/<scene>.yaml   slot id -> {who, en}      (d000 dialogue, c000 captions, obj objective)
  talk.yaml             TALK.TBL entry id -> {who, en}
  names.yaml            Korean name (spaces removed) -> English   (unit names, roster, town NPC labels)
  ui.yaml               program/data file -> {offset: English}
  items.yaml            item id -> English
  art.yaml              picture file -> [{ko, en}] in file order (labels drawn by wogtext/art.py)
  movie.yaml            SOFTMAX.FLI -> dialogue-box segments (drawn by wogtext/movie.py)
  font.txt              NEWASCII.FNT glyphs redrawn as 8x16 text grids (wogtext/font.py)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import font

ROOT = Path(__file__).resolve().parents[1] / "translation"


@dataclass
class Translation:
    scenes: dict[str, dict[str, str]] = field(default_factory=dict)
    talk: dict[str, str] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)
    ui: dict[str, dict[int, str]] = field(default_factory=dict)
    items: dict[str, str] = field(default_factory=dict)
    art: dict[str, list[str]] = field(default_factory=dict)
    movie: list[dict] = field(default_factory=list)
    font: dict[int, bytes] = field(default_factory=dict)


def _en(v) -> str | None:
    if isinstance(v, dict):
        return v.get("en")
    return v


def _read(p: Path):
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {} if p.exists() else {}


def load(root: Path = ROOT) -> Translation:
    t = Translation()
    for p in sorted((root / "scenes").glob("*.yaml")):
        t.scenes[p.stem.upper()] = {k: e for k, v in _read(p).items() if (e := _en(v))}
    t.talk = {k: e for k, v in _read(root / "talk.yaml").items() if (e := _en(v))}
    t.names = {k: v for k, v in _read(root / "names.yaml").items() if v}
    t.ui = {f.upper(): {int(o): s for o, s in (m or {}).items() if s} for f, m in _read(root / "ui.yaml").items()}
    t.items = {k: v for k, v in _read(root / "items.yaml").items() if v}
    t.art = {f.upper(): [_en(v) or "" for v in (lst or [])] for f, lst in _read(root / "art.yaml").items()}
    t.movie = _read(root / "movie.yaml").get("SOFTMAX.FLI") or []
    if (root / "font.txt").exists():
        t.font = font.parse((root / "font.txt").read_text(encoding="utf-8"))
    return t
