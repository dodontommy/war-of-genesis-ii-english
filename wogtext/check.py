"""Lint translation/: every string fits its box, is plain ASCII after the text rules, chapter scope is
fully covered, and locked glossary terms appear when the Korean uses them."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

import yaml

from wogctl import paths

from . import build, eve, layout, sce, talk, text, tl

BIBLE = Path(__file__).resolve().parents[1] / "bible"
SCOPE = {"scenes": ("1-", "2-", "3-", "4-", "5-", "6-", "7-", "8-", "9-", "10-", "12-", "13-", "15-", "16-", "17-", "18-", "19-", "20-", "22-", "23-", "24-", "25-", "26-", "27-", "28-", "29-", "30-", "31-", "33-", "34-", "35-", "36-", "37-", "38-", "39-", "41-", "42-", "43-", "GRAVE", "PAND"),
         "talk": [("t0000", "t9999"),  # the whole table now; filler entries (".") are skipped
                  ("t0018", "t0018"), ("t0029", "t0029"), ("t0122", "t0127"), ("t0134", "t0142"),
                  ("t0203", "t0214"), ("t0433", "t0434"), ("t0510", "t0518"), ("t0520", "t0526"), ("t0533", "t0673"), ("t1116", "t1129"),
                  ("t1148", "t1157"), ("t1173", "t1173"), ("t1696", "t1697"), ("t1712", "t1712"),
                  ("t1740", "t1745"), ("t1748", "t1754"),
                  ("t0085", "t0100"), ("t0219", "t0232"), ("t0297", "t0383"), ("t0390", "t0432"), ("t0440", "t0483"), ("t0490", "t0506"),
                  ("t1180", "t1187"), ("t0674", "t0681"), ("t0685", "t0722"), ("t0725", "t0745"),
                  ("t0746", "t0750"), ("t0752", "t0767"), ("t0770", "t0784"), ("t0800", "t0803"),
                  ("t0804", "t0873"), ("t0875", "t0936"), ("t0940", "t0943"), ("t0944", "t0975"), ("t0976", "t0987"), ("t0989", "t1052"),
                  ("t1054", "t1054"), ("t1059", "t1060"), ("t1062", "t1064"), ("t1068", "t1074"), ("t1091", "t1115"),
                  ("t1158", "t1168"), ("t1172", "t1172"), ("t1174", "t1174"), ("t1199", "t1220"), ("t1221", "t1231"), ("t1232", "t1239"), ("t1240", "t1251"), ("t1252", "t1264"), ("t1270", "t1284"), ("t1285", "t1287"), ("t1760", "t1765"), ("t1288", "t1304"), ("t1310", "t1325"), ("t1330", "t1348"), ("t1350", "t1352"), ("t1358", "t1370"), ("t1371", "t1411"), ("t1416", "t1443"), ("t1445", "t1457"), ("t1460", "t1554"), ("t1818", "t2016")],
         "eve": None}
PROPER = {"places", "gods_and_lore", "machines_and_ships", "items", "moves_and_spells"}


def _glossary() -> list[tuple[list[str], str]]:
    g = yaml.safe_load((BIBLE / "glossary.yaml").read_text(encoding="utf-8"))
    out = []
    for name, section in g.items():
        if name not in PROPER:
            continue
        for e in section or []:
            if not isinstance(e, dict) or e.get("status") != "locked":
                continue
            kos = [k.strip() for k in str(e.get("ko", "")).split("/") if k.strip()]
            ens = [x.strip() for x in str(e.get("en", "")).split("/")]
            for k, en in zip(kos, ens + ens[-1:] * len(kos)):
                if len(k) >= 2:
                    en = re.sub(r"\s*\(.*?\)", "", en.strip('"'))
                    out.append(([k], re.sub(r"^the ", "", en, flags=re.I)))
    return out


def run() -> tuple[list[str], list[str]]:
    """(problems, warnings). Problems block a build; warnings are for a human look."""
    t = tl.load()
    problems: list[str] = []
    warnings: list[str] = []
    gloss = _glossary()
    with zipfile.ZipFile(paths.BUILDS / "base.zip") as z:
        scenes = {Path(n).stem.upper(): z.read(n) for n in z.namelist()
                  if n.upper().startswith(tuple("SCENARIO/" + p for p in SCOPE["scenes"]))
                  and n.upper().endswith(".SCE")}
        table = talk.parse(z.read("TALK.TBL"))
        eves = {n: z.read(n) for n in z.namelist() if n.upper().endswith(".EVE")}

    def lint(where: str, korean: str, en: str, fitted: layout.Fitted) -> None:
        problems.extend(f"{where}: {p}" for p in fitted.problems)
        try:
            text.to_game(fitted.text)
        except text.TextError as e:
            problems.append(f"{where}: {e}")
        for kos, term in gloss:
            if any(k in korean for k in kos) and term.lower() not in en.lower():
                warnings.append(f"{where}: glossary term {term!r} not used ({kos[0]})")

    for name, data in sorted(scenes.items()):
        s = sce.parse(data)
        en = t.scenes.get(name, {})
        for slot in s.slots:
            where = f"{name}:{slot.id}"
            if slot.kind == "name":
                key = text.name_key(slot.text)
                if key not in t.names:
                    problems.append(f"{where}: no English name for {slot.text.strip()!r}")
                elif len(t.names[key]) > text.NAME_WIDTH:
                    problems.append(f"{where}: name {t.names[key]!r} wider than {text.NAME_WIDTH}")
                continue
            if slot.id not in en:
                problems.append(f"{where}: untranslated")
                continue
            lint(where, slot.text, en[slot.id], build.fit_scene(slot.kind, en[slot.id]))
        for extra in set(en) - {x.id for x in s.slots}:
            problems.append(f"{name}:{extra}: no such slot")

    for e in table.entries:
        if e.id in t.talk:              # every translated entry is linted, in scope or not
            ko = " ".join(e.text.split())
            lint(f"talk:{e.id}", ko, t.talk[e.id], layout.town(text.pauses(t.talk[e.id])))
        elif e.text.strip() not in ("", ".", "/") and any(lo <= e.id <= hi for lo, hi in SCOPE["talk"]):
            problems.append(f"talk:{e.id}: untranslated")

    for n, data in eves.items():
        for s in eve.find(data):
            key = text.name_key(s.text)
            if key in t.names and len(t.names[key]) > s.capacity:
                problems.append(f"{n}: name {t.names[key]!r} longer than {s.capacity}")
    return problems, warnings


def main() -> int:
    probs, warns = run()
    for w in warns:
        print("warning:", w)
    for p in probs:
        print(p)
    print(f"{len(probs)} problem(s), {len(warns)} warning(s)")
    return 1 if probs else 0
