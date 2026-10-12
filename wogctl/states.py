"""Named save-state library: <root>/<name>.state, <name>.png and index.json (written atomically)."""
import json
import os
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

NAME_RE = re.compile(r"^[a-z0-9_-]{1,64}$")


class StateError(ValueError):
    pass


@dataclass(frozen=True)
class StateEntry:
    name: str
    note: str
    build: str
    frame: int
    created: str


class StateLibrary:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root / "index.json"

    @staticmethod
    def check_name(name) -> None:
        if not isinstance(name, str) or not NAME_RE.match(name):
            raise StateError(f"bad state name {name!r}: use 1-64 characters from a-z 0-9 _ -")

    def _read(self) -> dict:
        if not self.index_path.exists():
            return {}
        try:
            return json.loads(self.index_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise StateError(f"{self.index_path} is not valid JSON: {e}") from e

    def _write(self, index: dict) -> None:
        tmp = self.index_path.with_name("index.json.tmp")
        tmp.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.index_path)

    def save(self, name, data: bytes, thumbnail: Image.Image, note: str, build: str, frame: int,
             overwrite: bool = False) -> StateEntry:
        self.check_name(name)
        index = self._read()
        if name in index and not overwrite:
            raise StateError(f"state {name!r} exists; pass overwrite=true to replace it")
        tmp = self.root / f"{name}.state.tmp"
        tmp.write_bytes(data)
        os.replace(tmp, self.root / f"{name}.state")
        thumbnail.save(self.root / f"{name}.png")
        entry = StateEntry(name, str(note), str(build), int(frame),
                           datetime.now(timezone.utc).isoformat(timespec="seconds"))
        index[name] = asdict(entry)
        self._write(index)
        return entry

    def get(self, name) -> StateEntry:
        self.check_name(name)
        index = self._read()
        if name not in index:
            raise StateError(f"no state named {name!r}")
        return StateEntry(**index[name])

    def load(self, name) -> tuple[StateEntry, bytes]:
        entry = self.get(name)
        p = self.root / f"{name}.state"
        if not p.exists():
            raise StateError(f"state file {p.name} is missing")
        return entry, p.read_bytes()

    def list(self) -> list[StateEntry]:
        return sorted((StateEntry(**v) for v in self._read().values()), key=lambda e: (e.created, e.name))
