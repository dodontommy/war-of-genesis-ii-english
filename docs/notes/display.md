# How text displays in WoG II (measured 2026-10-01, calibration builds + screenshots)

| Renderer | Source | Limits | Notes |
|---|---|---|---|
| Scene dialogue box | `SCENARIO/*.SCE` dialogue (`02` records) | 3 lines; the screen wraps at 36 columns from x≈22; we use **33** | A 4th line draws over the box border. Lines over the screen width wrap to x=0 and can corrupt the scene (the first calibration skipped a line and ended the event). |
| Captions | `SCE` `73` records | ~34 columns, centred with leading spaces | Leading `\n`s place them vertically; keep the original's. |
| Battle objective | `SCE` header @225 + `COMBATII.EXE` "[ Objective ]" | 32 cols x 3 lines (starts at column 8; no wrap, a 33rd column runs off screen) | |
| Portrait name tag, party | `BLACKBOX.DEF` (new-game roster; `.DAT` mirrors it) | 10 columns, centred | Changing the scene unit name does not change a party member's tag. |
| Portrait / box name tag, NPC | `SCE` unit record name | 10 columns (11-byte field) | |
| Town / castle box | `TALK.TBL` braced text | wraps hard at **26** columns, mid-word; first page 3 rows under the name row, later pages 4 rows | Source newlines + indentation collapse to one space. `#` is a line break, but entries with many `#` stall the scene, so the build pads rows with spaces to 26 instead. |
| Town box speaker row | `CSTLDATA/*.EVE` names, one byte per 16-bit word, 20-word field | 19 characters | The `TALK.TBL` label before `{` is never shown. |
| Town NPC name (speaker row) | `CSTLDATA/*.TWN` NPC records: 20-byte label, then the u16 `TALK.TBL` entry number at +20 | 19 characters | Bytes after the label's NUL can be editor residue. The `.MAP` named in the file identifies the town. |
| World-map box text | `CHAPDATA/N.CHP`: u16 `TALK.TBL` entry number just before each speaker name | `TALK.TBL` rules | Chapter 2 reuses chapter 1's tips (t1184–t1187); chapters 3–4 use t1180–t1183. |
| World-map box speaker row | `CHAPDATA/*.CHP` names, word-encoded, field size unknown | only the zero words that follow | `G/스케빈져`: `/` renders as `·`. |
| Title menu, camp, shops, combat messages | program files, fixed strings | bytes of the Korean + zero padding | Left-aligned; centre with leading spaces. |
| Pause / ellipsis | `/` in any text | each `/` draws a middle dot and waits | `…` in the English becomes `///`. |

Fonts: the 8x16 Latin font (`NEWASCII.FNT`) has full ASCII including lowercase, quotes, colons and semicolons. The
title, chapter select, world-map banners, dialogue, name tags and menus all draw it, in the text colour with a
one-pixel black outline on all eight sides; lines are 16 px apart. The build redraws printable ASCII from
`translation/font.txt` (DOS/V JPN16, seen in game 2026-10-03), keeping the game's `/` pause dot. The pink world-map
place labels ("Mt. gigantes") are blended into the map art in the original English and are not this font.
