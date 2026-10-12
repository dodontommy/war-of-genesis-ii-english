from wogtext import build, layout


def test_wrap_breaks_at_word_boundaries_and_keeps_forced_breaks():
    assert layout.wrap("one two three four", 9) == ["one two", "three", "four"]
    assert layout.wrap("first\nsecond line here", 20) == ["first", "second line here"]


def test_dialogue_fits_three_lines_of_33():
    ok = layout.dialogue("I've walked these mountains for a whole year, and nothing has changed.")
    assert ok.lines == ["I've walked these mountains for a", "whole year, and nothing has", "changed."]
    assert ok.problems == []
    long = layout.dialogue("word " * 30)
    assert long.problems == ["5 lines (max 3)"]


def test_town_text_rows_are_space_padded_to_the_engine_wrap():
    out = layout.town("Words that wrap naturally because this sentence is long.")
    assert out.lines == ["Words that wrap naturally", "because this sentence is", "long."]
    assert "#" not in out.text
    rows = [out.text[i:i + 26] for i in range(0, len(out.text), 26)]
    assert rows == [" Words that wrap naturally", "because this sentence is  ", "long."]


def test_town_forced_break_pads_the_row():
    out = layout.town("I demand an answer!#You ignore it.")
    assert out.text == " I demand an answer!      You ignore it."


def test_caption_lines_are_centred_in_36():
    out = layout.caption("Bifrost: the Gigantes Range")
    assert out.text == "    Bifrost: the Gigantes Range"


def test_too_long_word_is_reported():
    assert layout.dialogue("A" * 40).problems == ["line 1 is 40 cols (max 33)"]


def test_town_menu_starts_on_a_fresh_row_and_is_kept_verbatim():
    # Korean: " 항해를 하실려구요?" + spaces to column 26, then "@[예] [아니오] [] [] "
    out = layout.town("Going to set sail?@[Yes] [No] [] [] ").text
    assert out == " Going to set sail?".ljust(26) + "@[Yes] [No] [] [] "
    two_rows = layout.town("Choose where you want to go from here.@[Wyvern] [Curtis] [] []").text   # space restored
    assert two_rows.index("@") == 52 and two_rows.endswith("@[Wyvern] [Curtis] [] [] ")


def test_objective_wraps_at_32_because_the_objective_screen_starts_at_column_8():
    # seen in game (1-7): a 33-column objective line ran one letter off the right edge of the screen
    fitted = build.fit_scene("objective", "Search the cave for traces of the Machina and the advance search party.")
    assert all(len(l) <= 32 for l in fitted.lines)
    assert layout.objective("A" * 33).problems == ["line 1 is 33 cols (max 32)"]
