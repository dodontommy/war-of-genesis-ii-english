"""CD image helpers: find where audio really starts in a raw .bin, rewrite a broken cue, pack a build zip.

The shipped Genesis2.cue lists track times for a much longer data track than the .bin holds
(the repacker shrank it to a 25-sector stub), so every audio track must move back by the same shift.
"""
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

RAW = 2352
SYNC = bytes([0] + [0xFF] * 10 + [0])
TRACK_RE = re.compile(r"TRACK\s+(\d+)\s+(\S+)(?:(?!TRACK).)*?INDEX\s+01\s+(\d+):(\d+):(\d+)", re.S)


class DiscError(ValueError):
    pass


@dataclass(frozen=True)
class Track:
    number: int
    mode: str
    start: int  # INDEX 01, in sectors


def msf(sector: int) -> str:
    return f"{sector // 4500:02d}:{(sector // 75) % 60:02d}:{sector % 75:02d}"


def parse_cue(text: str) -> list[Track]:
    tracks = [Track(int(n), mode, (int(m) * 60 + int(s)) * 75 + int(f))
              for n, mode, m, s, f in TRACK_RE.findall(text)]
    if not tracks:
        raise DiscError("no TRACK/INDEX 01 entries in cue")
    return tracks


def first_audio_sector(bin_path: Path) -> int:
    """Index of the first sector that is neither a data sector (sync header) nor all zeros."""
    zero = bytes(RAW)
    with open(bin_path, "rb") as f:
        n = 0
        while True:
            s = f.read(RAW)
            if len(s) < RAW:
                raise DiscError(f"no audio sectors found in {Path(bin_path).name}")
            if s[:12] != SYNC and s != zero:
                return n
            n += 1


def fixed_cue(original: str, bin_name: str, bin_size: int, audio_start: int) -> str:
    tracks = parse_cue(original)
    if len(tracks) < 2 or tracks[1].mode != "AUDIO":
        raise DiscError("expected a data track followed by audio tracks")
    total = bin_size // RAW
    shift = tracks[1].start - audio_start
    lines = [f'FILE "{bin_name}" BINARY']
    prev = -1
    for t in tracks:
        start = 0 if t is tracks[0] else t.start - shift
        if start <= prev or start >= total:
            raise DiscError(f"track {t.number} would start at sector {start} (bin has {total} sectors)")
        prev = start
        lines += [f"  TRACK {t.number:02d} {t.mode}", f"    INDEX 01 {msf(start)}"]
    return "\n".join(lines) + "\n"


def build_zip(hdd_dir: Path, cue_text: str, bin_path: Path, out: Path) -> int:
    """Stored (uncompressed, zip64) zip: HDD files at the root plus GENESIS2.CUE/.BIN. Returns member count."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    n = 0
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
            for p in sorted(Path(hdd_dir).rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(hdd_dir).as_posix())
                    n += 1
            z.writestr("GENESIS2.CUE", cue_text)
            z.write(bin_path, "GENESIS2.BIN")
            n += 2
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    tmp.replace(out)
    return n
