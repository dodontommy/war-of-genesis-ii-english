"""Test helpers that drive the real game. Mouse moves below were measured in the spike from the title state."""
import shutil
import zipfile
from pathlib import Path

import numpy as np

from wogctl import boot, screens

FILLER = "ENGLISH TEST LINE "


def patch_dialogue(data: bytes) -> tuple[bytes, int]:
    """Overwrite every SCE dialogue record (02 flag speaker len16 johab-text 00) with same-length ASCII."""
    b = bytearray(data)
    i = n = 0
    while i < len(b) - 5:
        if b[i] == 0x02:
            length = int.from_bytes(b[i + 3:i + 5], "little")
            end = i + 5 + length
            if 2 <= length < 2000 and end <= len(b) and b[end - 1] == 0:
                try:
                    s = bytes(b[i + 5:end - 1]).decode("johab")
                except UnicodeDecodeError:
                    s = ""
                if any("\uac00" <= c <= "\ud7a3" for c in s) and all(c == "\n" or ord(c) >= 0x20 for c in s):
                    lines = s.split("\n")
                    new = "\n".join((FILLER * 8)[:len(line.encode("johab"))] for line in lines).encode("ascii")
                    b[i + 5:end - 1] = new
                    n += 1
                    i = end
                    continue
        i += 1
    return bytes(b), n


def make_patched_build(base: Path, out: Path) -> int:
    total = 0
    with zipfile.ZipFile(base) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_STORED, allowZip64=True) as zout:
        for info in zin.infolist():
            if info.filename.upper().startswith("SCENARIO/") and info.filename.upper().endswith(".SCE"):
                data, n = patch_dialogue(zin.read(info))
                total += n
                zout.writestr(info, data)
            else:
                with zin.open(info) as src, zout.open(info, "w", force_zip64=True) as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
    return total


def nudge(core, dy: int, frames: int) -> None:
    for _ in range(frames):
        core.add_mouse(0, dy)
        core.run(1)


def click_here(core) -> None:
    core.set_mouse_button("left", True)
    core.run(3)
    core.set_mouse_button("left", False)
    core.run(3)


def play_to_dialogue(core) -> np.ndarray:
    """From the title (cursor untouched): New game -> first chapter -> click until a dialogue box shows."""
    nudge(core, -4, 5)
    core.run(5)
    nudge(core, -4, 5)
    core.run(5)
    click_here(core)
    assert boot.wait_for(core, screens.is_chapter_select, 600), "chapter select not reached"
    nudge(core, -4, 4)
    core.run(4)
    click_here(core)
    for _ in range(12):
        core.run(240)
        if screens.has_dialogue_box(core.frame_array()):
            return core.frame_array()
        click_here(core)
    raise AssertionError("no dialogue box within 12 clicks")
