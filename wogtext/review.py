"""OpenRouter editor pass: two reviewers from different vendors read Claude's draft against the Korean,
with the bible as context, and return per-line verdicts. Output stays in game/work/reviews/ (spoilers).

usage: python -m wogtext review SCENE|PREFIX*|talk [FIRST LAST --chapter N] [--models a,b]
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from wogctl import paths

from . import layout, sce, talk, tl

BIBLE = Path(__file__).resolve().parents[1] / "bible"
ENV = Path(r"C:\dev\t-edition-play\.env")
MODELS = ["google/gemini-3.1-pro-preview", "openai/gpt-5.6-sol"]
OUT = paths.GAME / "work" / "reviews"

SYSTEM = """You are a senior Korean-to-English game localization editor reviewing a fan translation of
War of Genesis II (Softmax, 1996, DOS). The translator is Claude. You receive the translation bible (style
guide, glossary, world, characters, chapter synopses, known hazards), then one scene: for each line its
id, speaker, the Korean source and Claude's English draft.

Your job: catch real problems. For every line return a verdict.
- "ok" when the English is a faithful, natural, in-character translation. Do not nitpick taste.
- "fix" when there is a mistranslation, omission, added meaning, wrong speaker voice or register, wrong
  name/term versus the glossary, unnatural English, or a tone break. Give a corrected English line.
Rules for your suggestions: follow the style guide; translate meaning, never transliterate; keep names
and terms exactly as the glossary says. Line breaks are inserted automatically and a separate checker
enforces the box size (3 lines x 33 characters, roughly 90 characters in all; town scenes have no limit),
so never flag length or line breaks unless a line is clearly over ~90 characters. Keep suggestions about
as long as the draft. "…" marks a pause; keep the source's pauses where they carry the beat.

Reply with JSON only:
{"lines": [{"id": "...", "verdict": "ok"|"fix", "issue": "mistranslation|omission|addition|voice|register|term|naturalness|tone|other", "why": "one sentence", "suggestion": "English"}],
 "overall": "two or three sentences on the scene as a whole"}
Include every id. For "ok" lines omit issue/why/suggestion."""


def _key() -> str:
    for line in ENV.read_text().splitlines():
        if line.startswith("OPENROUTER_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    raise RuntimeError("OPENROUTER_API_KEY not found")


def _chapter_section(chapter: int) -> str:
    text = (BIBLE / "chapters.md").read_text(encoding="utf-8")
    parts = re.split(r"(?m)^## ", text)
    keep = [parts[0]]
    for p in parts[1:]:
        m = re.match(r"(\d+)", p)
        if m and int(m.group(1)) <= chapter:
            keep.append("## " + p if int(m.group(1)) >= chapter - 1 else "## " + p.split("\n", 2)[0] + "\n" +
                        (p.split("\n")[1] if p.count("\n") else "") + "\n")
    return "".join(keep)


def _hazards(scene: str) -> str:
    text = (BIBLE / "hazards.md").read_text(encoding="utf-8")
    general = text.split("## By scene")[0]
    blocks = re.split(r"(?m)^### ", text.split("## By scene", 1)[1])
    mine = [b for b in blocks[1:] if any(s.strip() == scene or (s.strip().endswith("*") and scene.startswith(s.strip()[:-1]))
                                         for s in b.split("\n", 1)[0].split(","))]
    return general + "".join("### " + b for b in mine)


def _characters(korean_text: str) -> str:
    chars = yaml.safe_load((BIBLE / "characters.yaml").read_text(encoding="utf-8"))
    keep = []
    for c in chars:
        kos = c.get("ko") or []
        kos = [kos] if isinstance(kos, str) else kos
        if c.get("core") or any(k and k.replace(" ", "") in korean_text.replace(" ", "") for k in kos):
            keep.append(c)
    return yaml.safe_dump(keep, allow_unicode=True, sort_keys=False, width=110)


def bundle(scene: str, korean_text: str, chapter: int) -> str:
    return "\n\n".join([
        "# STYLE GUIDE\n" + (BIBLE / "style.md").read_text(encoding="utf-8"),
        "# GLOSSARY\n" + (BIBLE / "glossary.yaml").read_text(encoding="utf-8"),
        "# WORLD\n" + (BIBLE / "world.md").read_text(encoding="utf-8"),
        "# CHARACTERS (main cast and everyone in this scene)\n" + _characters(korean_text),
        "# STORY SO FAR (current chapter in full)\n" + _chapter_section(chapter),
        "# HAZARDS\n" + _hazards(scene),
    ])


def scene_rows(scene: str) -> list[dict]:
    t = tl.load()
    data = yaml.safe_load((tl.ROOT / "scenes" / f"{scene}.yaml").read_text(encoding="utf-8")) or {}
    with zipfile.ZipFile(paths.BUILDS / "base.zip") as z:
        s = sce.parse(z.read(f"SCENARIO/{scene}.SCE"))
    rows = []
    for x in s.slots:
        if x.kind == "name" or x.id not in data:
            continue
        v = data[x.id]
        rows.append({"id": x.id, "speaker": v.get("who", "?") if isinstance(v, dict) else "?",
                     "korean": x.text.strip(), "english": (v.get("en") if isinstance(v, dict) else v).strip()})
    return rows


def talk_rows(first: int = 0, last: int = 9999) -> list[dict]:
    data = yaml.safe_load((tl.ROOT / "talk.yaml").read_text(encoding="utf-8")) or {}
    with zipfile.ZipFile(paths.BUILDS / "base.zip") as z:
        t = talk.parse(z.read("TALK.TBL"))
    rows = []
    for e in t.entries:
        if e.id in data and first <= int(e.id[1:]) <= last:
            v = data[e.id]
            ko = " ".join(l.strip() for l in e.text.replace("\r", "").split("\n"))
            rows.append({"id": e.id, "speaker": v.get("who", e.label or "?"), "korean": ko.strip(),
                         "english": v.get("en", "").strip()})
    return rows


def call(model: str, system: str, user: str) -> dict:
    body = json.dumps({"model": model, "messages": [{"role": "system", "content": system},
                                                    {"role": "user", "content": user}],
                       "temperature": 0.2, "response_format": {"type": "json_object"}}).encode()
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=body,
                                 headers={"Authorization": f"Bearer {_key()}", "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                res = json.load(r)
            text = res["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", text, re.S)
            out = json.loads(m.group(0))
            out["_usage"] = res.get("usage", {})
            return out
        except Exception as e:  # noqa: BLE001 - retry any transport/parse failure, then surface it
            err = e
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"{model}: {err}")


def review(unit: str, models: list[str], talk_range: tuple[int, int] = (0, 9999), chapter: int = 1) -> Path:
    if unit == "talk":
        rows, scene_key = talk_rows(*talk_range), f"talk-{talk_range[0]:04d}" if talk_range[0] else "talk"
    elif unit.endswith("*"):            # every scene file starting with the prefix, in one call
        scene_key = unit.upper()
        with zipfile.ZipFile(paths.BUILDS / "base.zip") as z:
            names = sorted(Path(n).stem.upper() for n in z.namelist()
                           if n.upper().startswith("SCENARIO/" + scene_key[:-1]) and n.upper().endswith(".SCE"))
        rows = [{**r, "id": f"{n}:{r['id']}"} for n in names if (tl.ROOT / "scenes" / f"{n}.yaml").exists()
                for r in scene_rows(n)]
        chapter = int(scene_key.split("-")[0])
    else:
        scene_key = unit.upper()
        rows = scene_rows(scene_key)
        head = scene_key.split("-")[0]
        chapter = int(head) if head.isdigit() else chapter    # unnumbered scenes (PAND, GRAVE) take --chapter
    korean = "\n".join(r["korean"] for r in rows)
    system = SYSTEM + "\n\n" + bundle(scene_key, korean, chapter)
    user = "SCENE " + scene_key + "\n\n" + json.dumps(rows, ensure_ascii=False, indent=1)
    with ThreadPoolExecutor(len(models)) as ex:
        results = dict(zip(models, ex.map(lambda m: call(m, system, user), models)))
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{scene_key.replace('*', 'x')}.json"
    out.write_text(json.dumps({"rows": rows, "reviews": results}, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def summarize(path: Path) -> str:
    d = json.loads(path.read_text(encoding="utf-8"))
    rows = {r["id"]: r for r in d["rows"]}
    lines = []
    for model, res in d["reviews"].items():
        fixes = [l for l in res.get("lines", []) if l.get("verdict") == "fix"]
        u = res.get("_usage", {})
        lines.append(f"## {model}: {len(fixes)} fixes / {len(res.get('lines', []))} lines "
                     f"(tokens in {u.get('prompt_tokens')}, out {u.get('completion_tokens')})")
        lines.append("overall: " + res.get("overall", ""))
        for l in fixes:
            r = rows.get(l["id"], {})
            lines.append(f"- {l['id']} [{l.get('issue')}] {l.get('why')}\n    KO: {r.get('korean')}\n"
                         f"    EN: {r.get('english')}\n    ->: {l.get('suggestion')}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    unit = argv[0]
    models = MODELS
    if "--models" in argv:
        models = argv[argv.index("--models") + 1].split(",")
    chapter = int(argv[argv.index("--chapter") + 1]) if "--chapter" in argv else 1
    nums = [int(a) for a in argv[1:3] if a.isdigit()]
    talk_range = (nums[0], nums[1]) if len(nums) == 2 else (0, 9999)
    path = review(unit, models, talk_range, chapter)
    print(path)
    print(summarize(path))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
