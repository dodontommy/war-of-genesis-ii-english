"""TALK.TBL: the plain-text Johab table of town talk and town-scene dialogue.

Each displayed text sits between "{" and "}}". Entry numbers ("300." or ".299") and speaker labels
("- 스트라이더 :") precede the braces; everything outside braces (stage directions, "*" notes) is ignored
by the game. Braces are found in the decoded text because Johab trail bytes include 0x7B/0x7D.
Inside braces "#" forces a line break, "/" is a pause.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

BRACE = re.compile(r"\{(.*?)\}\}", re.S)
NUMBER = re.compile(r"(?m)^[ \t]*(\.\d+|\d+\.)")


class TalkError(ValueError):
    pass


@dataclass
class Entry:
    id: str
    number: str | None     # "300" or ".299"
    label: str | None
    text: str              # what is inside the braces
    start: int             # str index of the text
    end: int

    @property
    def raw(self) -> bytes:
        return self.text.encode("johab")


@dataclass
class Table:
    source: str
    entries: list[Entry]

    def entry(self, entry_id: str) -> Entry:
        for e in self.entries:
            if e.id == entry_id:
                return e
        raise TalkError(f"no entry {entry_id!r}")


def parse(data: bytes, english: bool = False) -> Table:
    """english is accepted for symmetry with sce.parse; ASCII decodes the same either way."""
    src = data.decode("johab")
    entries, prev = [], 0
    for i, m in enumerate(BRACE.finditer(src)):
        before = src[prev:m.start()]
        nums = NUMBER.findall(before)
        number = nums[-1].strip(".") if nums and not nums[-1].startswith(".") else (nums[-1] if nums else None)
        line = before.rsplit("\n", 1)[-1]
        line = NUMBER.sub("", line, count=1).strip().lstrip("-").strip().rstrip(":").strip()
        entries.append(Entry(f"t{i:04d}", number, line or None, m.group(1), m.start(1), m.end(1)))
        prev = m.end()
    return Table(src, entries)


def rebuild(table: Table, replacements: dict[str, bytes]) -> bytes:
    by_id = {e.id: e for e in table.entries}
    for k, v in replacements.items():
        if k not in by_id:
            raise TalkError(f"no entry {k!r}")
        s = v.decode("johab")
        if "{" in s or "}" in s or "\0" in s:
            raise TalkError(f"{k}: braces or NUL inside text")
    out, pos = [], 0
    for e in table.entries:
        if e.id in replacements:
            out.append(table.source[pos:e.start].encode("johab"))
            out.append(replacements[e.id])
            pos = e.end
    out.append(table.source[pos:].encode("johab"))
    return b"".join(out)
