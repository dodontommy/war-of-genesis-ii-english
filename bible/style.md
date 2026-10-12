# Style guide

## The target

Produce an English script that reads as if it had been written for this game in 1996 by a good
localization team: earnest high-fantasy war melodrama, crisp and speakable. Do not transliterate.
Translate meaning, intent and relationship.

- **Short lines in small boxes.** Keep sentences punchy and avoid stacked subordinate clauses. Never
  pad the text.
- **Earnest, not ironic.** Play deaths, sacrifices, oaths and creeds straight. Don't undercut them with
  modern snark, and don't make them purple either.
- **Comedy is deliberate and broad.** This covers the bandits, Robin needling Gishne, the cowardly
  Robel, and the tournament gag names. Lean into it there and nowhere else.
- **Villains have dignity.** Beradin is courtly and quiet, and the Empire's generals are honourable.
  Only the brutes (Irus, the bandits, leering soldiers) are crude.
- **No anachronism.** Avoid modern slang ("okay" is acceptable in moderation, "dude" is not), memes,
  and real-world brands. Military and court vocabulary is good.

## Speech level carries relationship

Korean speech levels encode who outranks whom and how close two people are. English has no
grammatical equivalent, so carry the level through word choice, titles, contractions and rhythm.
**Never add honorific suffixes** (-nim, -ssi, -sama).

| Korean level | Signals | English technique |
|---|---|---|
| 합쇼체 (-습니다/-십시오) | formal deference, reports, court speech | Full sentences, few contractions, titles ("Your Highness", "sir"), "Shall I…", "With respect…" |
| 해요체 (-요) | polite and warm | Natural polite English with contractions; warm but correct |
| 하오체 (-오/-소) | dignified, speaking as an equal or to a stranger; anger without crudeness; old-fashioned martial-hero talk | Measured, slightly formal, clipped, no "sir". Archaic touches allowed for Nangcheon ("I've heard you are the strongest man on this continent") |
| 하게체 (-네/-게, 자네) | elder to younger, superior to junior, paternal | Warm authority: "lad", "my friend", "come now", "young man". Never rude |
| 해라체 / 반말 | intimacy (family, close friends), or contempt (enemies) | Plain contractions with family; terse, blunt, insulting with enemies |
| Narrative 하다체 in creeds and proclamations | archaic or ceremonial | Elevated diction is allowed ("Ye shall be called…") |

**Register shifts are plot beats. Translate each shift as a change in the English, not as a constant.**
Examples:

- Rashid moves from 누님 to 누나 when he breaks down.
- Iolin moves from 오라버니 to 오빠 when she pleads.
- The way Iolin addresses GS moves from 왕녀님 terms to just "GS".
- GS drops into 하오체 when confronting Locarno.
- Crow moves from 자네 to 너.

## Forms of address

- **Titles:**
  - 왕녀님: "Princess" or "Your Highness".
  - 왕자님: "Your Highness" or "Prince Rashid".
  - 전하: "Your Highness".
  - 폐하: "Your Majesty".
  - 공왕: "Grand Duke"; address as "Your Grace".
  - 재상(각하): "Chancellor" / "Your Excellency".
  - 경: "Sir".
  - 대장(님): "Captain".
  - 주군: "my liege" / "my lord".
- **Kinship terms:**
  - 형님 among sworn brothers: "brother", or just the name.
  - 형/형님 from Rashid to GS or Crow: use the name, keeping "big brother" only where the line turns on it.
  - 누나/누님: use the name, or "Sister" when formal or ceremonial. Never "noona".
- **Mockery:** 도련님 from Robin is "Your Lordship" (mocking). 꼬마 왕자 is "little prince" or "kiddo".
- **Never** keep 씨/님/군 as suffixes. "GS군" from Landam or Alcion becomes "GS, my boy", "lad", or just "GS".

## Format constraints

- **Box size (measured in game):** at most **3 lines of 33 characters** in scene boxes. The build
  inserts the line breaks at word boundaries, and a checker rejects anything that won't fit, so drafts and
  reviews don't need manual breaks. "…" is drawn as three dots, so it counts as 3 characters.
- **Town scenes** (the castle and town dialogue box) have no line limit: the box pages on its own,
  25 characters per row.
  - In the source, 37% of boxes use 1 line, 39% use 2 and 24% use 3.
  - A full Korean box holds about 48 syllables, which natural English needs about 120 characters to
    say. So long boxes must be phrased tightly: cut filler, not meaning.
- **Re-splitting:** a box may hold several lines. Re-split the English so each box reads on its own;
  don't copy the Korean line breaks.
- **One sentence across several boxes** is common in the source. Re-split it so each box reads
  naturally while keeping the same number of boxes, since box count is fixed by the script.
- **Pauses.** `///` in the source is the game's ellipsis or pause, rendered `…`. Use "…" sparingly and
  never more than one per box unless it is a stutter. Stray `//` and `/` are wait codes or
  syllable-by-syllable display. The text toolchain preserves the codes, and the translation keeps
  them in the same relative place.
- **Moves shouted syllable by syllable** ("무!신!멸!뢰!옥!", "아/수/라/파/천/무!") become spaced or
  hyphenated capitals: "LIGHTNING… PUR… GATORY!" Keep the shouted rhythm.
- **Laughs and grunts.** Map them to a fixed English set and keep each character consistent:

  | Korean | English |
  |---|---|
  | 후후 / 훗 | "Heh." / "Hmph." |
  | 크크크 / 쿠쿠쿠 / 크흐흐 (villain) | "Heh heh heh…" |
  | 호호 / 오~호호호 | "Ohoho…" (Kun, Robin) |
  | 흥 | "Hmph!" |
  | 우욱 / 크윽 | "Ngh…" / "Ugh…" |
  | 꺄악 | "Eek!" |
  | 허허 | "Ha ha…" (old men) |

## Recurring lines

The same Korean recurring line always gets the same English. These are locked:

| Korean | English |
|---|---|
| 두고보자! | "You'll pay for this!" |
| 이것으로 끝나진 않을 것이다! | "This isn't over!" |
| 작전상 후퇴다! | "Tactical retreat!" |
| 실버애로우에게 영광을! | "Glory to Silver Arrow!" |
| 흑태자 전하 만세! | "Long live His Highness the Black Prince!" |
| 커티스의 자유 독립을 위하여! | "For the freedom of Curtis!" |
| 더 이상의 자비는 없다! | "No more mercy!" |
| 자, 어서 이곳을 빠져나가도록 합시다 | "Let's get out of here." |
| 자, 다음층으로 | "On to the next level." |
| 여기까지 와서…. | "After coming all this way…" |
| 이런 곳에서… 죽어버리는 건가… | "Is this where it ends…?" |

**Game-over and branch lines** fire on their own, often stored next to story lines. Each must make
sense on its own: no "and then".

## Source errors

The 1996 script has typos, missing spaces and occasional wrong names. Translate what was meant and
never reproduce the error. Known cases are listed in `hazards.md`.

## Real-world references

Arthurian (Pendragon, Excalibur, Arondight), Norse (Bifrost, Draupnir, Gungnir, Valkyries, Urd),
Indian (Vishnu, Asura) and East Asian (Iljimae, Hanzo, Baek Okdang) names are deliberate. Use their
standard English forms and don't "fix" them.

## Naming policy (decided 2026-10-01)

- **People and places use natural, intended English names**:
  - Iolin, Rashid, Pendragon, Curtis, Duran, Draupnir, Beradin, Kals, Kashtar, Agassi, Landam, Alcion.
  - Where a name plainly points at a real reference, use that reference: Pendragon (Arthurian),
    Wiesbaden, Hamill (a Mark Hamill joke).
- **Skills, weapons, items and invented terms use the 2023 remake's official English**, and keep its
  slightly "Engrish" flavour on purpose:
  - Asura Heaven Divide, World Breaker, Snow Blossom Shadowbrand, Lightning Purgatory, Shark Fang Rip,
    Giga Death, Balisada, Gae Bulg, Crown of the Overlord, Machina, Heaven's Castle.
- **Don't "correct" that flavour into idiomatic English.** Look up the official form in
  `game/research/lore/remake_en_locres.json`.

## Spoiler discipline for reviewers' notes

Notes shown to the translator (questions, flags) may only reference the current scene and earlier ones.
