import pytest

from tests.conftest import BASE
from wogctl import boot, cursor, screens

pytestmark = pytest.mark.game


def test_capture_then_click_new_game(core, profile, tmp_path):
    boot.boot(core, BASE, profile)
    title = core.serialize()
    img, bbox = cursor.capture_sprite(core)
    assert 4 <= img.width <= 40 and 4 <= img.height <= 40, bbox
    sprite_path = tmp_path / "cursor.png"
    img.save(sprite_path)

    core.unserialize(title)
    core.run(2)  # rewind mode: the first frame after a state load is stale
    sprite = cursor.Sprite.from_png(sprite_path, profile.cursor_hotspot)
    assert cursor.find_cursor(core.frame_array(), sprite) is not None, "captured sprite not found on the title"
    res = cursor.Clicker(core, sprite, profile.mickeys_per_pixel).click(150, 80)  # 처음부터 하기
    assert boot.wait_for(core, screens.is_chapter_select, 600), res
