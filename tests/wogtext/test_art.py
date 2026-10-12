from wogtext import art, sprite


def glyph_bank(n: int) -> bytes:
    """A stand-in for SPECIAL.ICO: n glyphs x 4 bounce frames, 14 wide, bottom edge at +7."""
    frames = [(13, -6), (16, -9), (14, -7), (13, -6)]
    sprites = [sprite.Sprite(w=14, h=h, dx=-7, dy=dy, pixels={(7, 5): 1}) for _ in range(n) for h, dy in frames]
    return sprite.rebuild(sprite.SIGNATURE.ljust(128, b"\0"), sprites)


def test_label_frames_bounce_like_the_original_and_keep_the_bottom_edge():
    frames = art.ring_label("COMBO", bottom=7)
    heights = [f.h for f in frames]
    assert heights[1] == heights[0] + 3 and heights[2] == heights[0] + 1 and heights[3] == heights[0]
    assert {f.dy + f.h for f in frames} == {7}
    assert all(f.dx == -(f.w // 2) for f in frames)
    assert {c for f in frames for c in f.pixels.values()} == {art.INK, art.EDGE, art.SHADOW}


def test_label_ink_spells_the_word_in_the_small_capitals():
    f = art.ring_label("LI", bottom=7)[0]
    ink = {p for p, c in f.pixels.items() if c == art.INK}
    xs = sorted({x for x, _ in ink})
    assert len(ink) == 7 + 9                               # L: a column of 5 + 2 foot; I: 3 + 1 + 1 + 1 + 3
    assert xs[0] >= 1 and xs[-1] <= f.w - 2                 # room for the outline


def test_patch_special_replaces_every_glyph_and_keeps_the_count():
    data = glyph_bank(2)
    out, n = art.patch_special(data, ["COMBO", "SLAY"])
    sprites = sprite.parse(out)
    assert n == 8 and len(sprites) == 8
    assert sprites[0].w > 14 and sprites[4].w < sprites[0].w      # COMBO is wider than SLAY
    assert len({s.dy + s.h for s in sprites[:4]}) == 1                  # one bottom edge for the bounce
    rest = sprites[0]
    assert abs((rest.dy + rest.h / 2) - (-6 + 13 / 2)) <= 1              # centred where the glyph was


def test_patch_special_leaves_glyphs_without_a_label_alone():
    data = glyph_bank(2)
    out, n = art.patch_special(data, ["COMBO"])
    old, new = sprite.parse(data), sprite.parse(out)
    assert n == 4 and new[4:] == old[4:]


def test_build_draws_the_ring_labels_from_the_translation():
    from wogtext import build, tl
    t = tl.Translation(art={"SPECIAL.ICO": ["COMBO", "SLAY"]})
    out, n = build.patch_member("SPECIAL.ICO", glyph_bank(2), t)
    assert n == 8 and sprite.parse(out)[0].w > 14


def test_art_yaml_loads_as_a_label_list(tmp_path):
    from wogtext import tl
    (tmp_path / "art.yaml").write_text("SPECIAL.ICO:\n  - {ko: 超, en: Ultimate}\n  - {ko: 連, en: Combo}\n",
                                       encoding="utf-8")
    assert tl.load(tmp_path).art == {"SPECIAL.ICO": ["Ultimate", "Combo"]}


def test_letter_counters_are_dark_so_they_stay_open():
    f = art.ring_label("O", bottom=7)[0]
    left = min(x for (x, y), c in f.pixels.items() if c == art.INK)
    top = min(y for (x, y), c in f.pixels.items() if c == art.INK)
    counter = [(left + 1, top + y) for y in (1, 2, 3)]            # the O's middle column inside the ring
    assert [f.pixels[p] for p in counter] == [art.SHADOW] * 3
