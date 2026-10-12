"""wogctl setup: rebuild game/builds/base.zip from the archive.org disc image."""
import json
import shutil
import subprocess
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from . import disc, isz, paths

ARCHIVE_ITEM = "the-war-of-genesis-complete"
ISZ_NAME = "The War Of Genesis Complete.isz"
PART_NAMES = [ISZ_NAME] + [f"The War Of Genesis Complete.i{n:02d}" for n in range(1, 5)]
CORE_URL = "https://buildbot.libretro.com/nightly/windows/x86_64/latest/dosbox_pure_libretro.dll.zip"
SEVEN_ZIP = Path(r"C:\Program Files\7-Zip\7z.exe")
WOG2 = Path("The War Of Genesis Complete") / "The War Of Genesis II"


class SetupError(RuntimeError):
    pass


def download_parts(dest: Path, log=print) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    meta = json.load(urllib.request.urlopen(f"https://archive.org/metadata/{ARCHIVE_ITEM}"))
    sizes = {f["name"]: int(f["size"]) for f in meta["files"] if f["name"] in PART_NAMES}
    for name in PART_NAMES:
        out = dest / name
        if out.exists() and out.stat().st_size == sizes.get(name):
            log(f"have {name}")
            continue
        log(f"downloading {name}")
        url = f"https://archive.org/download/{ARCHIVE_ITEM}/{urllib.parse.quote(name)}"
        tmp = out.with_name(out.name + ".part")
        with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        tmp.replace(out)
    return dest / ISZ_NAME


def extract(iso_path: Path, dest: Path, log=print) -> Path:
    root = dest / WOG2
    if (root / "HDD" / "GENE2.COM").exists():
        log("already extracted")
        return root
    if not SEVEN_ZIP.exists():
        raise SetupError(f"7-Zip not found at {SEVEN_ZIP}")
    log("extracting with 7-Zip")
    subprocess.run([str(SEVEN_ZIP), "x", "-y", f"-o{dest}", str(iso_path)], check=True, stdout=subprocess.DEVNULL)
    if not (root / "HDD" / "GENE2.COM").exists():
        raise SetupError(f"extraction did not produce {root / 'HDD' / 'GENE2.COM'}")
    return root


def fetch_core(dest: Path, core: Path | None, log=print) -> Path:
    out = dest / "dosbox_pure_libretro.dll"
    if out.exists():
        log("core present (never auto-updated)")
        return out
    dest.mkdir(parents=True, exist_ok=True)
    if core:
        shutil.copy2(core, out)
        log(f"copied core from {core}")
        return out
    log("downloading dosbox-pure core")
    tmp = dest / "core.zip"
    urllib.request.urlretrieve(CORE_URL, tmp)
    with zipfile.ZipFile(tmp) as z:
        z.extract("dosbox_pure_libretro.dll", dest)
    tmp.unlink()
    return out


def run_setup(isz_path: Path | None, download: bool, core: Path | None,
              game_dir: Path = paths.GAME, log=print, want_core: bool = True) -> Path:
    if not isz_path and not download:
        raise SetupError("give --isz PATH (the first .isz part) or --download")
    src = Path(game_dir) / "source"
    if download:
        isz_path = download_parts(src, log)
    isz_path = Path(isz_path)
    if not isz_path.exists():
        raise SetupError(f"{isz_path} not found")
    src.mkdir(parents=True, exist_ok=True)
    iso = src / "wog.iso"
    if not iso.exists():
        tmp = src / "wog.iso.tmp"
        log("decoding ISZ")
        try:
            isz.decode(isz_path, tmp)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
        tmp.replace(iso)
    root = extract(iso, src / "iso", log)
    bin_path = root / "CD" / "Genesis2.bin"
    cue = disc.fixed_cue((root / "CD" / "Genesis2.cue").read_text(), "GENESIS2.BIN",
                         bin_path.stat().st_size, disc.first_audio_sector(bin_path))
    out = Path(game_dir) / "builds" / "base.zip"
    n = disc.build_zip(root / "HDD", cue, bin_path, out)
    log(f"wrote {out} ({n} members)")
    if want_core:
        fetch_core(Path(game_dir) / "cores", core, log)
    return out
