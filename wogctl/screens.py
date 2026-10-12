"""Recognise WoG II and dosbox-pure screens. Frames are numpy (h, w, 3) uint8 RGB.

All constants were measured from spike screenshots of this exact core and game:
- the dosbox-pure start menu is 640x400; its highlight bar is (16,125,182), row 0 starts at y=68, rows are 14 px apart
- the title and chapter select are 320x200; the crops below are static (the cursor never covers them at boot)
- the battle dialogue box (320x200) has border rows at y=120 and y=185 and a flat fill
"""
import hashlib

import numpy as np

MENU_HIGHLIGHT = (16, 125, 182)
MENU_FIRST_ROW_TOP = 68
MENU_ROW_PITCH = 14
PLATE = (0, 0, 320, 24)                                            # the stone plate's top edge, no text
PLATE_SHA1 = "29a9450172f42b78308abee51f48378f1ec2e631"            # same on the title and chapter select
VERSION = (2, 182, 95, 198)                                        # "Version 1.2" on the title
CHAPTER_VERSION_SHA1 = "815cd36afc5382c739437dc06f5516ebca45a72e"  # VERSION on chapter select (no text)
CHAPTER_LOWER_SHA1 = "842da4f0fa7b0b478fe79d517f428928e4c59257"    # crop (100,130)-(220,148) on chapter select
BOX_BORDER = (97, 109, 121)
BOX_FILL = (69, 77, 97)


def crop_sha1(frame: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> str:
    return hashlib.sha1(np.ascontiguousarray(frame[y0:y1, x0:x1]).tobytes()).hexdigest()


def menu_row(frame: np.ndarray) -> int | None:
    """Row index of the dosbox-pure start-menu highlight bar, or None when no bar is visible."""
    if frame.shape[:2] != (400, 640):
        return None
    rows = np.flatnonzero(np.all(frame == MENU_HIGHLIGHT, axis=2).sum(axis=1) > 400)
    if rows.size == 0:
        return None
    return int(round((rows[0] - MENU_FIRST_ROW_TOP) / MENU_ROW_PITCH))


def is_title(frame: np.ndarray) -> bool:
    """The plate with text in the version corner. The text itself is not matched: it is drawn in NEWASCII.FNT,
    which the translation redraws."""
    return (frame.shape[:2] == (200, 320)
            and crop_sha1(frame, *PLATE) == PLATE_SHA1
            and crop_sha1(frame, *VERSION) != CHAPTER_VERSION_SHA1)


def is_chapter_select(frame: np.ndarray) -> bool:
    return (frame.shape[:2] == (200, 320)
            and crop_sha1(frame, *VERSION) == CHAPTER_VERSION_SHA1
            and crop_sha1(frame, 100, 130, 220, 148) == CHAPTER_LOWER_SHA1)


def has_dialogue_box(frame: np.ndarray) -> bool:
    if frame.shape[:2] != (200, 320):
        return False
    border = np.all(frame[[120, 185], 30:290] == BOX_BORDER, axis=2).mean()
    fill = np.all(frame[150:181, 30:290] == BOX_FILL, axis=2).mean()
    return bool(border >= 0.95 and fill >= 0.6)
