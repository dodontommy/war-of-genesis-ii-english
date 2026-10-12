"""Install the English build as a plain DOSBox Staging game: a desktop shortcut, no rig.

`python -m wogtext install` unpacks game/builds/en.zip into INSTALL_DIR/game and writes dosbox.conf and the
shortcut. Every later `wogtext build` of en.zip re-syncs the folder. A file whose bytes no longer match what we
last wrote there has been rewritten by the game (a save), so a sync keeps it; one we wrote that is gone was
deleted by the game, so a sync leaves it gone.
"""
from __future__ import annotations

import json
import os
import subprocess
import zipfile
import zlib
from pathlib import Path

INSTALL_DIR = Path(os.environ.get("WOG_INSTALL_DIR", r"C:\Games\War of Genesis II"))
DOSBOX = Path(os.environ.get("WOG_DOSBOX") or
              Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "DOSBox Staging" / "dosbox.exe")
RECORD = ".installed.json"      # CRC32 of each game file as we last wrote it


def sync(build_zip: Path, dest: Path) -> tuple[int, list[str]]:
    """Write build_zip into dest/game, keeping files the game has changed. Returns (files written, names kept)."""
    game, record_path = dest / "game", dest / RECORD
    record = json.loads(record_path.read_text()) if record_path.exists() and game.exists() else {}
    written, kept = 0, []
    try:
        with zipfile.ZipFile(build_zip) as z:
            for info in z.infolist():
                name, target = info.filename, game / info.filename
                if info.is_dir() or (target.exists() and record.get(name) == info.CRC):
                    continue
                if name in record and not target.exists():     # the game deleted it (CONTMAP.DAT after a battle)
                    continue
                if target.exists() and zlib.crc32(target.read_bytes()) != record.get(name):
                    kept.append(name)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                tmp = target.with_name(target.name + ".new")
                tmp.write_bytes(z.read(info))
                os.replace(tmp, target)     # all or nothing, so a failed write never looks like a save
                record[name] = info.CRC
                written += 1
    finally:                                # the game may be running: keep the record true to what landed
        record_path.write_text(json.dumps(record, indent=0, sort_keys=True))
    return written, kept


def conf_text(dest: Path) -> str:
    game = dest / "game"
    return f"""# War of Genesis II, English fan translation. Written by `python -m wogtext install`; edits get overwritten.
[dosbox]
memsize = 16

[cpu]
# the speed the translation was tested at (about a Pentium 100)
cpu_cycles = 77000
cpu_cycles_protected = 77000

[sblaster]
sbtype = sb16
sbbase = 220
irq = 7
dma = 1

[autoexec]
mount c "{game}"
imgmount d "{game / 'GENESIS2.CUE'}" -t iso
c:
GENE2.COM
exit
"""


def shortcut(dest: Path) -> Path:
    """Desktop shortcut that starts DOSBox Staging on our conf (the user's own DOSBox settings still load first)."""
    ps = (
        "$d = [Environment]::GetFolderPath('Desktop'); "
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut(\"$d\\War of Genesis II.lnk\"); "
        f"$s.TargetPath = '{DOSBOX}'; "
        f"$s.Arguments = '--conf \"{dest / 'dosbox.conf'}\"'; "
        f"$s.WorkingDirectory = '{dest}'; "
        f"$s.IconLocation = '{dest / 'game' / 'GENESIS2.ICO'}'; "
        "$s.Save(); Write-Output \"$d\\War of Genesis II.lnk\""
    )
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, check=True)
    return Path(out.stdout.strip())


def install(build_zip: Path, dest: Path = INSTALL_DIR) -> str:
    if not DOSBOX.exists():
        raise FileNotFoundError(f"DOSBox Staging not found at {DOSBOX}")
    written, kept = sync(build_zip, dest)
    (dest / "dosbox.conf").write_text(conf_text(dest), encoding="utf-8")
    link = shortcut(dest)
    return f"{dest}: {written} files written, {len(kept)} kept; shortcut {link}"
