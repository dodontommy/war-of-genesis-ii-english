# Hazards (FULL SPOILERS)

General traps come first, then traps by scene. The pipeline sends the general section plus every
`### <scene>` entry that matches the scene being translated.

## General

### Speakers
- Speaker numbers are **local to each scene**: they index the scene's unit list. The same number can
  mean different people in different scenes, and occasionally two people in the same scene, because
  allies and NPCs use separate lists.
- **[0]** is a variable speaker: whoever triggered the event. It can be an ally, an enemy or a monster.
  Write [0] lines so they fit anyone: no gender, rank or name.
- When unsure who is speaking, keep the line neutral rather than guessing.

### Line order and branches
- Files don't always store lines in playback order.
- Battle scenes interleave pre-battle lines, outcome branches and game-over lines.
- **Game-over and branch lines must make sense on their own.** Examples: "Is this where it ends…?",
  "After coming all this way…", Iolin's "The dream of Pendragon…", Rashid's "Sorry, Sis…", and any
  enemy line that announces a death which didn't happen in the main story.
- Near-duplicate scenes are alternate routes or builds. Translate shared lines **identically**:
  - 3-x ≈ 4-x
  - 9-3 ≈ 10-4
  - 9-8 ≈ 10-5
  - 42-3C ≈ 42-3D
  - Crow's introduction in 16-0 and 16-0A

### Control codes and formatting
- `///` is the game's ellipsis or pause (rendered "…").
- `//` and stray `/` inside words are wait or emphasis codes. Keep them in the same relative position.
- `( … )` is inner thought.
- Slash- or bang-separated syllables shout a move one syllable at a time (`아/수/라/파/천/무!`,
  `무!신!멸!뢰!옥!`).

### Homographs and misreadings
- 패자의 왕관 is 覇者, "conqueror", **not** 敗者, "loser". 패장 (敗將) is "defeated general".
- 영광의 홀: 홀 = 笏, "scepter", not "hall".
- 노 레인져: 노 = 老, "old ranger", not "No".
- 암기 (暗器) is a hidden weapon, not "memorisation".
- 범인 (凡人) is a commoner, not a criminal (犯人).
- 비역 (秘域) is a hidden sanctum. It is also an archaic vulgarity; don't let MT misread it.
- 신풍조 (神風組) is the Shinpung squad, **never** "Divine Wind" (reads as kamikaze).
- 요새 means "these days" in casual lines ("요새는 사냥도…"), not "fortress".
- 눈 can mean snow or eyes. Check the setting.
- 당신 is intimate between lovers, hostile in an argument, and an honorific reflexive for an elder
  ("당신의 그늘", "his own shadow").
- 안녕 means farewell or peace ("이로서 안타리아는 안녕이로군" plays on both).
- "칼" means "blade" in Hanzo's password couplet. Don't let the name "Karl" bleed into it.
- 칼스 (Kals) vs 칼 스타이너 (Karl Steiner): keep the spellings visibly distinct.
- 궁그닐 holds "샤크의 힘": 샤크 = **shark**, matching Landam's move Shark Fang Rip. It is not a
  person or god called Shak.

### Source errors (translate what was meant)
- Typos: 않된다→안 된다, 예기→얘기, 말슴→말씀, 쫏→쫓, 맞긴→맡긴, 놀라군→놀랍군, 돼지→되지,
  재패→제패, 깍아→깎아, 간난아기→갓난아기, 으시시→으스스, 무자수행→무사수행,
  불가사지→불가사의, 모자르구려→모자라구려, 잃은 수는 없어→잃을 수는 없어, 이로서→이로써,
  불노불사→불로불사, 어기서→어디서, 당시들→당신들.
- Spelling variants to normalise:
  - 팬드래건/펜드래건/팬드래곤 → Pendragon
  - 드라우프니르/드라우푸니르/드라우프르 → Draupnir
  - 머매니안/머메니안 → Mermanian
  - 블리자드/블리저드 → Blizzard
  - 레인져/레인저 → ranger
  - 엘 제나로르 → El Genaro
- "-여요" endings (Iolin's 아니어요; Rashid's and the sorceress's 거여요) are writer and era spelling,
  not dialect.

## By scene

### 1-1A
- [7], the fleeing man, is **Senator Ragnum** (from the lore). His last words are "Grand Duke Mozel… you were right."
- [8] is two people: an Imperial agent, then a Bifrost villager.
- [7] is probably a Council elder.

### TALK.TBL game tips (t1184-t1187)
- t1186 says two-handed weapons can take a shield; the equip errors in COMBATII say a held two-handed
  weapon blocks a shield. Translate the intended rule: one-handed weapons allow a shield.

### 1-7, 2-3
- The quick-save / AI-idle tutorial appears twice (GS in 1-7; Duran, then Locarno, in 2-3).
- Use one shared wording, adjusted only for each speaker's voice. Keep "PLAYER PHASE" in English.

### 2-1, 2-3, 2-4, 2-4A, 2-5, 2-6
- Speaker numbers with flag 0 are **global character IDs**: [1] Iolin, [2] Rashid, [3] Duran,
  [4] Locarno, [5] Michael, [106] Kashtar, [113] Bernstein. Flag-2 speakers are Imperial units:
  [2:5] in 2-4A is the convoy leader, and [2:4] in 2-6 is the officer holding the crossing.
- [10:0] is whoever triggers the event ("Come on, out of the way!", "Let's get out of here."). Keep
  it neutral.
- Iolin's "팬드래건 재건의 꿈은///" (2-3), "팬드래건 재건은 한낯 일장춘몽이었단 말인가///" (2-4A) and
  "팬드래건 재건은///" (2-6) are her death lines (game over). Each must stand alone.
- The Holy Knights Kevin, Joel, Cindy and Muller fight in this chapter but never speak.

### 2-1
- d016–d017: Michael lists the Three Divine Artifacts. The 패자의 왕관 is the Crown of the Overlord (覇者).
  Say that the Scepter blocks magic; it matters later.
- d010: "복수의 여신" is Iolin's epithet, "the Goddess of Vengeance". It is the name the world gave her.

### 2-3
- d004–d005: Rashid wonders whether goblins, which "don't usually attack people", were provoked. This
  echoes the monster thread from 1-10. Keep the wording plain; don't draw the link.
- d008–d017: the quick-save and AI-idle tutorial. See "1-7, 2-3".

### 2-4A
- d002: Rashid says 누님 here, the formal "Sister", because he is reporting.
- d010: Iolin uses 초필살 "ultimate technique" for her Blizzard Storm; d018 is Duran warning that
  overusing it is dangerous. d017 is the shout.

### 2-5
- Bernstein says the Black Prince "*led*" the Seven Champions, in the past tense. Keep the tense.
- d000–d013: Bernstein and Kashtar's private talk before the player's units arrive. The player hears it,
  the Pendragon party doesn't.
- d001: Kashtar's "네메시스 이올린, 복수의 여신" → "'Nemesis' Iolin, the Goddess of Vengeance".
- d013: "고립시키면 우리도 체면이 설꺼야" means that bottling her up in Bifrost lets them report a success
  without crushing her.
- d042–d048 are the game-over branch where Iolin falls (Rashid "Sis!!!", Kashtar's "Princess Iolin
  is dead", Bernstein's "her own fault"). d049–d053 fire if Iolin lingers instead of escaping north.

### 3-7A, 4-7A, 3-7C, 4-7B
- 4-7A/3-7A: the confession is stored before the reunion (GS finds Iolin, d039 onward in 4-7A) but plays
  after it. The reunion ends "…I never told you about myself", which leads into the confession.
- The ice dragon's lines are captions (the `c` slots in 3-7C/4-7B), interleaved with Rashid's
  replies. Translate them as the dragon speaking: ancient, amused, a few words per card.
- "아니면, 제국의 스파이였는지도..." must stay ambiguous. Plant it without signalling the twist.

### 3-*, 4-*
- Flag-0 speakers: [18] GS, [1] Iolin, [2] Rashid, [3] Duran, [4] Locarno, [5] Michael, [6] Raymond.
  [7] Joel, [10] Kevin, [13] Cindy (Holy Knights; global ID = roster position + 1, see BLACKBOX.DEF).
  Flag-3 speakers in x-4 are Kelifers.
- Most x-3 variant files hold the same few prompts ("Let's go back to the last cave", "Let's try this
  passage") and death lines. Keep one wording for each, used everywhere.
- GS's "로카르노씨" is "Locarno" (no "Mister"); Iolin's "GS님"/"GS씨" are just "GS". The warmth shows in
  her wording, not in titles.
- x-7C/4-7C caption: "로카르노가 마을로 돌아온 것은 3일후의 일이었다" ends the dungeon on a comic beat.

### 3-8, 4-8
- GS's "정의의 검이라고!" echoes Locarno's "이것이 정의의 응징이다!". Make the English lines mirror
  each other.
- [10] Kevin and [13] Cindy side with Locarno in 3-8.

### 3-8A
- Rashid praises the Black Prince's planning to GS's face. This is dramatic irony; keep it deadpan.

### 5-3
- Line ≈50: "베라딘은 제국의 공신이므로…" is a source error for **Bernstein**. Translate it as Bernstein.

### 6-4, 7-5
- GS is introduced to Landam twice. Make 7-5 read as "We never got a proper introduction" so it
  survives either order.

### 6-7B
- "앞쪽이다. 수련된 검사라면…" is probably Iolin, though it is unusually curt.

### 7-5, 7-6, 9-7, 9-8, 10-5
- Indices [1], [2], [3] and [8] are reused for NPCs in the middle of a scene (resistance fighters,
  Imperial pilots, the fortress commander). Go by content.

### 7-8
- "아직은 어려!" is probably "You're still too green!".

### t0634 (the ball)
- GS says he has recovered almost nothing "in over ten years" (10여년), but in 3-7A/4-7A his memories go
  back five years. Translate as "in all these years" so the two never contradict.

### 9-4
- [113] "자네얼굴은 분명 처음보는데 왠지 알고지내던 느낌" plants a later reveal (he is Bernstein, and
  GS is the masked Prince). Keep it suggestive.

### 12-10A
- "올라가자" ("go up") inside an underground palace. Use the neutral "On to the next level."

### 13-9
- [79] is an unattributed old man's line. [101] is probably Irus.
- Kun's gender: female (confirmed by later scenes). Use she/her.

### 15-2, 15-2A
- The closing lines "누나…." and "GS… 라시드를…." are defeat-branch or inner thoughts.

### 15-3
- The Silver Arrow creed must be archaic and must contain the name. The full English wording is set
  when this scene is translated, then locked.

### 16-0
- [10] and [6] are Kevin and Raymond, but the mapping contradicts itself. Address them by name only
  where the Korean does.

### 16-1A
- Crow's pause at "형님" is deliberate. Keep a kin word ("big brother") in that exchange.

### 18-4A
- Threatened sexual violence. Keep it menacing and not explicit.

### 23-4B, 23-5B, 26-3, 28-3, 31-2A, 35-1
- Branch lines are interleaved with the main dialogue. See the part-4 notes for which is which.

### 24-1A
- [18] continues as the same unit while the voice changes from GS to the Black Prince. Don't
  give the twist away before his own line does ("Why am I wearing these clothes…").

### 25-6, 26-0
- The bound elder's half of the dialogue is missing from the dump. Find it before translating
  Steiner's replies.

### 26-3, 31-1A, 37-3F
- Dramatic-irony lines ("This GS must look like me", "GS again! I've told you, I don't know the man!")
  must stay deadpan.

### 28-3, 33-4
- Steiner's anecdote and Ice's confession describe the same flight from Gratias. Use matching wording:
  "rode off alone and abandoned the field".

### 34-0
- "[1] 그렇다." is probably Iolin being curt ("Yes, he did.").

### 37-3*
- [1] is both the announcer and every challenger. Give each challenger a distinct voice, and keep the
  "awesome name" gag consistent.

### 39-3A
- [1] is first an ally (probably Iolin) and then the fake Black Prince.
- [2]'s two lines are branch variants.

### 43-0
- [2] is almost certainly a god (probably Wiesbaden), not Rashid. Keep it neutral: "it'd take twenty gods
  of our caliber".

### 43-4B
- Beramode's death speech is stored before the final battle but plays after it. Lines 504–507 may be
  the losing branch.
