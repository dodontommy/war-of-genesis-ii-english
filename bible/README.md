# War of Genesis II translation bible

> **SPOILER WARNING.** Every file in this folder except this README describes the whole story,
> including twists and the ending. The translator is playing the game blind: don't open the other files
> if you're them, and never quote them to them.

This folder is the reference that travels with every translation call: Claude's drafts, and every
OpenRouter editor and reviewer pass. A line can't be edited well without knowing the story, who is
speaking, and how they talk.

## Files

| File | What it holds | Sent with each call |
|---|---|---|
| `style.md` | Tone, register-to-English rules, formatting constraints (32-char lines, pause codes), recurring barks | always, in full |
| `glossary.yaml` | Canonical English for every name, place, title, move, item and term, marked `locked` or `proposed` | always, in full |
| `characters.yaml` | Every character: names, role, relationships, voice guide, how they address others and are addressed | main cast always; a full sheet for everyone present in the scene |
| `world.md` | Nations, factions, gods, technology, magic, calendar | always, in full |
| `chapters.md` | Chapter-by-chapter synopsis, mapped to scene files | the current chapter, the one before, and a one-line digest of everything earlier |
| `hazards.md` | Known traps: homographs, misattributed speakers, branch and game-over lines, control codes | the entries that touch the scene |
| `memory/` | Translation memory: decisions made scene by scene (written by the pipeline) | matching entries |

## Status levels

- **locked**: canonical. Editors must use it as written. Only a deliberate decision changes it.
- **proposed**: a best guess. Editors may challenge it with a reason, and Claude rules on the challenge.

Character and place names are locked by decision. Who makes the call:

- **Claude** decides anything that would reveal plot.
- **The translator** decides anything spoiler-safe.

## Sources

| Source | What it gives |
|---|---|
| `game/research/script_ko.txt` | The full Korean scene script: 4,295 lines across 260 scenes |
| `game/research/talk_ko.txt` | TALK.TBL: town chatter plus whole chapters that have no scene file, including the ending |
| `game/research/notes/` | Reader notes per script part, and web lore research |
| `PACK.EXE` / `CHP.EXE` name tables | Cast, chapter titles, gods, places |
| `game/research/lore/` | The 2023 remake's official English string table (`remake_en_locres.json`) and 162 cleaned namu.wiki pages (`namu_clean/`, URLs in `namu_index.txt`) |
