"""wogtext CLI.

  python -m wogtext sheet SCENE          Korean working sheet for a scene -> game/work/<scene>.txt
  python -m wogtext talk FIRST LAST      Korean sheet for TALK.TBL entries tFIRST..tLAST -> game/work/talk-<first>.txt
  python -m wogtext check                lint translation/ (fit, ASCII, coverage of chapter scope)
  python -m wogtext build [NAME]         write game/builds/NAME.zip (default: en); an en build also refreshes the install
  python -m wogtext install              unpack en.zip as a DOSBox Staging game + desktop shortcut (wogtext/install.py)
  python -m wogtext review UNIT          OpenRouter editor pass on a scene, or "talk [FIRST LAST --chapter N]" -> game/work/reviews/
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

from wogctl import paths

WORK = paths.GAME / "work"


def sheet(scene: str) -> Path:
    from . import sce
    with zipfile.ZipFile(paths.BUILDS / "base.zip") as z:
        s = sce.parse(z.read(f"SCENARIO/{scene.upper()}.SCE"))
    names = [x for x in s.slots if x.kind == "name"]
    lines = [f"# {scene.upper()}  ({sum(x.kind == 'dialogue' for x in s.slots)} lines)",
             "names: " + ", ".join(f"{x.id}={x.text.strip()}" for x in names), ""]
    for x in s.slots:
        if x.kind == "name":
            continue
        who = f"[{x.flag}:{x.speaker}]" if x.kind == "dialogue" else f"<{x.kind}>"
        lines.append(f"{x.id} {who} {x.text.rstrip()!s}".replace("\n", " / "))
    out = WORK / f"{scene.upper()}.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def talk_sheet(first: int, last: int) -> Path:
    from . import talk
    with zipfile.ZipFile(paths.BUILDS / "base.zip") as z:
        t = talk.parse(z.read("TALK.TBL"))
    lines = []
    for e in t.entries[first:last + 1]:
        body = " / ".join(l.strip() for l in e.text.replace("\r", "").split("\n"))
        lines.append(f"{e.id} [{e.number}] {e.label or '-'}: {body}")
    out = WORK / f"talk-{first:04d}.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if not a:
        print(__doc__)
        return 1
    cmd = a[0]
    if cmd == "sheet":
        print(sheet(a[1]))
    elif cmd == "talk":
        print(talk_sheet(int(a[1]), int(a[2])))
    elif cmd == "check":
        from . import check
        return check.main()
    elif cmd == "build":
        from . import build
        name = a[1] if len(a) > 1 else "en"
        rep = build.build(paths.BUILDS / f"{name}.zip")
        print(f"{name}.zip:", sum(rep.applied.values()), "strings in", len(rep.applied), "files")
        from . import install
        if name == "en" and (install.INSTALL_DIR / install.RECORD).exists():
            written, kept = install.sync(paths.BUILDS / "en.zip", install.INSTALL_DIR)
            print(f"{install.INSTALL_DIR}: {written} files updated, kept the game's own {kept or 'none'}")
    elif cmd == "install":
        from . import install
        print(install.install(paths.BUILDS / "en.zip"))
    elif cmd == "review":
        from . import review
        return review.main(a[1:])
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
