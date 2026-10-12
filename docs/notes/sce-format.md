# Scene file (.SCE) format

Reverse-engineered 2026-10-01 against all 294 files in `SCENARIO/`. Text is Johab.

## Layout

- **Header.** Map file name near the start (`YOU01.MAP`). The battle objective is a NUL-terminated
  string at offset **225**. The field runs to the next structure at 393; the longest Korean
  objective is 70 bytes.
- **Initial unit records**, before the block table.
- **Block table**: 12 little-endian u32s. Entry *i* is the end of block *i*, measured from the end of
  the table. The last entry is the file length, so `table_end + entry[11] == len(file)` in every file.
  Eight files have a stray u32 just before the table that also passes an ascending check; the table's
  *end* is the same either way.
- **Blocks** follow the table. Blocks 0, 1, 2, 4, 5, 6 and 11 are event chains. The other blocks are
  only terminators.

## Event chains

```
event      = u16 number, K parameter bytes, u16 length, u16 extra, header/conditions..., body...
next event = (end of the u16 length field) + length
terminator = fa 00 fa 00 ...   (8 bytes in blocks 0/1/5/6, 10 in block 2, 7 in block 4, 5 in block 11)
```

| Block | K | Holds |
|---|---|---|
| 0 | 4 | scene script (cutscene dialogue, unit spawns) |
| 1, 5, 6 | 4 | other event lists |
| 2 | 6 | position-triggered events (the 6 bytes are a trigger rectangle) |
| 4 | 3 | |
| 11 | 1 | unit-triggered events (deaths and talks) |

Event numbers are normally 0, 1, 2…, but a few files skip numbers. `extra` is usually 0 (1-10
block 6 has 0x14), so read the length as a **u16**. Bodies are linear opcode streams. A statistical
search over every body found no other length or skip fields.

## Text inside event bodies (these can grow)

- **Dialogue**: `02 flag speaker u16:len text 00`. `len` counts the text plus the NUL. `speaker`
  indexes the scene's unit list; 0 is "whoever triggered the event".
  With flag 0, `speaker` is a global character ID: roster position in `BLACKBOX.DEF` + 1 (1 Iolin,
  2 Rashid, 3 Duran, 4 Locarno, 5 Michael, 6 Raymond, 7 Joel, 10 Kevin, 13 Cindy, 18 GS,
  106 Kashtar, 113 Bernstein, 118 Strider, 119 Sara). Flag 10 is the variable speaker.
- **Caption**: `73 u16:duration u16:len text 00`. Used for place, date and narration cards (166 in
  the game).

When a string grows by *d* bytes, two fix-ups are enough:
1. the u16 length of the event that contains it gets *+d*;
2. every block-table entry whose end lies after the string gets *+d*.

## Fixed fields (in place)

- **Unit name**: 11 bytes (10 + NUL). Anchor: `name+16..+20 == 00 00 00 00` and
  `name+20..+28 == ff * 8`. The same 136-byte unit record is used in `BLACKBOX.DAT`.
- **Objective**: header offset 225.
