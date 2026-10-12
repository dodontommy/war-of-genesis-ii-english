"""Repo-relative locations. Everything under game/ and states/ is gitignored (copyrighted data)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game"
BUILDS = GAME / "builds"
CORES = GAME / "cores"
CORE_DLL = CORES / "dosbox_pure_libretro.dll"
SAVES = GAME / "saves"
SYSTEM = GAME / "system"
SOURCE = GAME / "source"
STATES = ROOT / "states"
PROFILE = ROOT / "profiles" / "wog2.toml"
RIG_FILE = GAME / "rig.json"
RIG_LOG = GAME / "rig.log"
HOST = "127.0.0.1"
PORT = 8766
