# The War of Genesis II, in English

A complete English fan translation of **The War of Genesis II** (창세기전 II, Softmax, 1996), the Korean
strategy RPG for DOS. Every scene script, every town and world-map conversation, the item and character
names, the menus and battle messages, the technique ring in battle and the subtitles in the opening movie
are in English. The game itself is untouched otherwise. This is the English patch for 창세기전 2 (War of
Genesis 2, Changeseggijeon 2); the original was never released outside Korea.

| | | |
|---|---|---|
| ![Title](docs/screenshots/title.png) | ![Dialogue](docs/screenshots/dialogue.png) | ![Battle](docs/screenshots/battle.png) |

The game is not included. `play.bat` fetches the disc image that is on archive.org (or uses your own),
writes the English into it and sets it up in DOSBox Staging.

## Play it (Windows)

1. Install these three, with their default settings:
   [Python 3.12](https://www.python.org/downloads/) (tick *py launcher*),
   [7-Zip](https://www.7-zip.org/) and
   [DOSBox Staging](https://www.dosbox-staging.org/).
2. Download this repository (the green **Code** button, *Download ZIP*) and unzip it somewhere you'll keep it.
3. Double-click **play.bat**. It downloads the game (about 700 MB), writes the English version to
   `C:\Games\War of Genesis II` and puts a **War of Genesis II** shortcut on your desktop.
   If you have the game as `The War Of Genesis Complete.isz`, drag that file onto play.bat instead.
4. Play from the shortcut. Save with the game's own menu; saves stay in the game folder.

To update to a newer translation, download the new version and run play.bat again. It keeps your saves.
DOSBox Staging's own settings (fullscreen, scaling) apply as usual; the translation only sets the CPU speed
and sound card.

## What to expect

- The 8x16 font is VileR's "DOS/V re. JPN16", the closest match to the game's look that has lowercase.
- Text boxes keep the game's own widths, so some lines are terse. Pauses in the original ("…") are kept.
- The status screen's *Special attack* panel still shows the technique names as Chinese characters; the ring
  in battle shows them in English. Magic icons are symbols in the original and stay as they are.
- "Version 1.2" on the title screen is the game's own version.
- Tested throughout in DOSBox Staging at the included settings and in DOSBox Pure.

`bible/` is the translator's reference and describes the **whole story, including the ending**. Don't open it
if you want to play unspoiled.

## Problems

Open an issue with a screenshot and roughly where you were in the game. Typos and lines that read badly are
welcome too; every line lives in a text file under `translation/` and can be fixed in minutes.

## How it works

`translation/` holds the English as YAML: one file per scene under `scenes/`, plus `talk.yaml` (towns and the
world map), `names.yaml`, `items.yaml`, `ui.yaml` (strings in the program files), `art.yaml` (the technique
ring) and `movie.yaml` (the opening). `wogtext` writes them into the game files; `wogctl` sets up the game
data and runs a DOSBox Pure rig that the translation was checked in. Nothing copyrighted is in this
repository; `game/` is built on your machine and ignored by git.

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -e ".[dev]"
    .venv\Scripts\wogctl setup --download                 # or --isz "...\The War Of Genesis Complete.isz"
    .venv\Scripts\python -m wogtext check                 # every string fits its box
    .venv\Scripts\python -m wogtext build                 # game/builds/en.zip
    .venv\Scripts\python -m wogtext install               # C:\Games\War of Genesis II + shortcut
    .venv\Scripts\python -m pytest -q                     # game tests skip until setup has run

`wogctl start` opens the rig: a window running DOSBox Pure with save states, scripted input and screenshots,
used to check text in place. `docs/notes/` records the game's text formats and the measured limits of each
text box.

## Credits

- **The War of Genesis II** is by Softmax. The disc image play.bat downloads is the
  [The War Of Genesis Complete](https://archive.org/details/the-war-of-genesis-complete) item on archive.org.
- Translation by dodontommy, drafted with Claude and checked line by line in the game.
- Font: "DOS/V re. JPN16" from VileR's [Oldschool PC Font Pack](https://int10h.org/oldschool-pc-fonts/),
  CC BY-SA 4.0.

## License

The code is MIT. The English text in `translation/` is CC BY-SA 4.0; see `translation/LICENSE`.
