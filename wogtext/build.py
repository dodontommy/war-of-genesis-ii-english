"""Build game/builds/<name>.zip: the base build with every translated string written in."""
from __future__ import annotations

import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from wogctl import paths

from . import art, eve, fixed, font, layout, movie, sce, talk, text, tl

UI_FILES = {"TTL.EXE", "CHP.EXE", "PACK.EXE", "COMBATII.EXE", "MAIN.EXE"}


@dataclass
class Report:
    applied: dict[str, int] = field(default_factory=dict)

    def add(self, name: str, n: int) -> None:
        if n:
            self.applied[name] = self.applied.get(name, 0) + n


def _name_bytes(en: str, width: int = text.NAME_WIDTH) -> bytes:
    return text.centered(en, width)


def patch_scene(data: bytes, en: dict[str, str], names: dict[str, str]) -> tuple[bytes, int]:
    s = sce.parse(data)
    repl = {}
    for slot in s.slots:
        if slot.kind == "name":
            key = text.name_key(slot.text)
            if key in names:
                repl[slot.id] = _name_bytes(names[key])
        elif slot.id in en:
            repl[slot.id] = text.line_text(fit_scene(slot.kind, en[slot.id]).text, slot.raw)
    return (sce.rebuild(s, repl), len(repl)) if repl else (data, 0)


def fit_scene(kind: str, en: str) -> layout.Fitted:
    en = text.pauses(en)
    if kind == "caption":
        return layout.caption(en)
    if kind == "objective":
        return layout.objective(en)
    return layout.dialogue(en)


def patch_talk(data: bytes, en: dict[str, str]) -> tuple[bytes, int]:
    t = talk.parse(data)
    repl = {e.id: text.to_game(layout.town(text.pauses(en[e.id])).text) for e in t.entries if e.id in en}
    return (talk.rebuild(t, repl), len(repl)) if repl else (data, 0)


def patch_roster(data: bytes, names: dict[str, str]) -> tuple[bytes, int]:
    slots, repl = {}, {}
    for o, raw in sce.unit_names(data):
        key = text.name_key(raw.decode("johab"))
        if key in names:
            slots[o] = fixed.Slot(str(o), o, raw, sce.NAME_FIELD - 1)
            repl[o] = _name_bytes(names[key])
    return (fixed.apply(data, slots, repl), len(repl)) if repl else (data, 0)


LABEL_FIELD = 20    # town NPC label; the NPC's TALK number follows at +20. Bytes after the NUL are residue.


def patch_labels(data: bytes, names: dict[str, str]) -> tuple[bytes, int]:
    slots, repl = {}, {}
    for s in fixed.find(data):
        key = text.name_key(s.text)
        if key in names:
            slots[s.offset] = fixed.Slot(s.id, s.offset, s.raw, max(s.capacity, LABEL_FIELD - 1))
            repl[s.offset] = text.to_game(names[key])
    return (fixed.apply(data, slots, repl), len(repl)) if repl else (data, 0)


def patch_ui(data: bytes, en: dict[int, str]) -> tuple[bytes, int]:
    slots = {s.offset: s for s in fixed.find(data)}
    for o in en:
        if o not in slots:   # a string right after binary data (no NUL before it): take it as listed
            s = fixed.at(data, o)
            if s is None:
                raise fixed.FixedError(f"no Korean string at offset {o}")
            slots[o] = s
    repl = {o: text.to_game(s) for o, s in en.items()}
    return fixed.apply(data, slots, repl), len(repl)


def patch_items(data: bytes, en: dict[str, str]) -> tuple[bytes, int]:
    slots = fixed.items(data)
    repl = {k: text.to_game(v) for k, v in en.items()}
    return fixed.apply(data, slots, repl), len(repl)


def patch_member(name: str, data: bytes, t: tl.Translation) -> tuple[bytes, int]:
    up = name.upper()
    stem = Path(up).stem
    if up.startswith("SCENARIO/") and up.endswith(".SCE"):
        return patch_scene(data, t.scenes.get(stem, {}), t.names)
    if up == "TALK.TBL" and t.talk:
        return patch_talk(data, t.talk)
    if up in ("BLACKBOX.DAT", "BLACKBOX.DEF"):
        return patch_roster(data, t.names)
    if up.startswith("CSTLDATA/") and up.endswith(".TWN"):
        return patch_labels(data, t.names)
    if up.startswith("CSTLDATA/") and up.endswith(".EVE") and t.names:
        return eve.patch(data, t.names)
    if up.startswith("CHAPDATA/") and (up.endswith(".CHP") or up.endswith(".TMP")) and t.names:
        return eve.patch(data, t.names, tight=True)
    if up in UI_FILES and up in t.ui:
        return patch_ui(data, t.ui[up])
    if up == "ITEM.DAT" and t.items:
        return patch_items(data, t.items)
    if up == "SPECIAL.ICO" and t.art.get(up):
        return art.patch_special(data, t.art[up])
    if up == "NEWASCII.FNT" and t.font:
        return font.patch(data, t.font)
    return data, 0


def build(out: Path, t: tl.Translation | None = None, base: Path = paths.BUILDS / "base.zip",
          only: set[str] | None = None, post=None) -> Report:
    """Write `out`. `only` limits patching to those member names (upper case), for quick test builds;
    `post(name, data) -> data` may rewrite a patched member afterwards (calibration experiments)."""
    t = t if t is not None else tl.load()
    rep = Report()
    tmp = out.with_suffix(".tmp")
    with zipfile.ZipFile(base) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED, allowZip64=True) as zout:
        # read up front: copying a member below hands its ZipInfo to zout, which rewrites its offset
        letters = font.patch(zin.read("NEWASCII.FNT"), t.font)[0] if t.movie else b""   # the movie uses the new font
        for info in zin.infolist():
            up = info.filename.upper()
            small = info.file_size < 4_000_000 and not info.is_dir()
            if up == "SOFTMAX.FLI" and t.movie and (only is None or up in only):
                data, n = movie.patch(zin.read(info), movie.segments(t.movie), letters)
                if n:
                    rep.add(info.filename, n)
                    z = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                    zout.writestr(z, data)
                    continue
            if small and (only is None or up in only):
                data, n = patch_member(info.filename, zin.read(info), t)
                if post:
                    new = post(up, data)
                    n += new != data
                    data = new
                if n:
                    rep.add(info.filename, n)
                    z = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                    z.compress_type = zipfile.ZIP_STORED
                    zout.writestr(z, data)
                    continue
            with zin.open(info) as src, zout.open(info, "w", force_zip64=True) as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
    tmp.replace(out)
    return rep
