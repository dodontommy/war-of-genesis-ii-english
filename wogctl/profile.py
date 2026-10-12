"""Game profile (profiles/wog2.toml): core options, boot sequence, cursor settings."""
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Profile:
    core_options: dict[str, str]
    menu_row: int
    menu_wait_frames: int
    title_wait_frames: int
    cursor_sprite: Path
    cursor_hotspot: tuple[int, int]
    mickeys_per_pixel: tuple[float, float]


def load_profile(path: Path) -> Profile:
    path = Path(path)
    d = tomllib.loads(path.read_text(encoding="utf-8"))
    root = path.resolve().parents[1]
    return Profile(
        core_options={str(k): str(v) for k, v in d["core"]["options"].items()},
        menu_row=int(d["boot"]["menu_row"]),
        menu_wait_frames=int(d["boot"]["menu_wait_frames"]),
        title_wait_frames=int(d["boot"]["title_wait_frames"]),
        cursor_sprite=root / d["cursor"]["sprite"],
        cursor_hotspot=(int(d["cursor"]["hotspot"][0]), int(d["cursor"]["hotspot"][1])),
        mickeys_per_pixel=(float(d["cursor"]["mickeys_per_pixel"][0]), float(d["cursor"]["mickeys_per_pixel"][1])),
    )
