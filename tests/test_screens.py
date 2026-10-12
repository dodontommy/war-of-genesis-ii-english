import numpy as np

from wogctl import screens


def blank(h, w):
    return np.zeros((h, w, 3), np.uint8)


def test_menu_row_reads_bar_position():
    f = blank(400, 640)
    top = screens.MENU_FIRST_ROW_TOP + 2 * screens.MENU_ROW_PITCH
    f[top:top + 15, 10:630] = screens.MENU_HIGHLIGHT
    assert screens.menu_row(f) == 2


def test_menu_row_none_without_bar_or_wrong_size():
    assert screens.menu_row(blank(400, 640)) is None
    assert screens.menu_row(blank(200, 320)) is None


def test_dialogue_box_detection():
    f = blank(200, 320)
    f[[120, 185], 30:290] = screens.BOX_BORDER
    f[150:181, 30:290] = screens.BOX_FILL
    assert screens.has_dialogue_box(f)
    f[120, 30:290] = 0
    assert not screens.has_dialogue_box(f)
    assert not screens.has_dialogue_box(blank(400, 640))


def test_title_and_chapter_reject_blank_frames():
    assert not screens.is_title(blank(200, 320))
    assert not screens.is_chapter_select(blank(200, 320))


def plate(monkeypatch):
    """A stand-in for the stone plate behind the title and chapter select, with nothing in the version corner."""
    f = np.random.default_rng(1).integers(0, 255, (200, 320, 3), dtype=np.uint8)
    monkeypatch.setattr(screens, "PLATE_SHA1", screens.crop_sha1(f, *screens.PLATE))
    monkeypatch.setattr(screens, "CHAPTER_VERSION_SHA1", screens.crop_sha1(f, *screens.VERSION))
    return f


def test_title_is_the_plate_with_the_version_drawn_in_any_font(monkeypatch):
    f = plate(monkeypatch)
    assert not screens.is_title(f)                       # an empty version corner is the chapter select
    f[186:196, 10:60] = (247, 223, 113)                  # "Version 1.2", whatever the font
    assert screens.is_title(f)
    f[5, 5] = 0                                          # not the plate
    assert not screens.is_title(f)
