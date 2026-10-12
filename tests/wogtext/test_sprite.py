import struct

import pytest

from wogtext import sprite


def bank(sprites: list[sprite.Sprite]) -> bytes:
    return sprite.rebuild(sprite.SIGNATURE.ljust(128, b"\0"), sprites)


def test_encode_then_decode_gives_back_the_pixels_and_the_anchor():
    px = {(0, 0): 5, (1, 0): 6, (13, 0): 7, (2, 3): 8, (3, 3): 9, (4, 3): 10, (5, 3): 11, (6, 3): 12}
    s = sprite.Sprite(w=14, h=4, dx=-7, dy=-2, pixels=px)
    [back] = sprite.parse(bank([s]))
    assert (back.w, back.h, back.dx, back.dy) == (14, 4, -7, -2)
    assert back.pixels == px


def test_payload_is_runs_of_dwords_and_bytes_with_screen_stride_skips():
    s = sprite.Sprite(w=8, h=2, dx=0, dy=0, pixels={(1, 0): 1, (2, 0): 2, (3, 0): 3, (4, 0): 4, (5, 0): 5, (2, 1): 9})
    payload = sprite.encode(s)
    runs, start = struct.unpack_from("<HH", payload, 0)
    assert (runs, start) == (2, 1)
    assert payload[4:6] == bytes([1, 1])                  # 5 pixels = 1 dword + 1 byte
    assert payload[6:11] == bytes([1, 2, 3, 4, 5])
    assert struct.unpack_from("<H", payload, 11)[0] == 320 + 2 - 6   # from x=6 on row 0 to x=2 on row 1
    assert payload[13:16] == bytes([0, 1, 9])


def test_rebuild_keeps_the_bank_header_and_updates_the_count():
    a = sprite.Sprite(w=2, h=1, dx=0, dy=0, pixels={(0, 0): 1})
    data = bank([a, a, a])
    assert data.startswith(sprite.SIGNATURE)
    assert struct.unpack_from("<H", data, 66)[0] == 3
    assert len(sprite.parse(data)) == 3


def test_parse_rejects_other_files():
    with pytest.raises(sprite.SpriteError):
        sprite.parse(b"MZ" + b"\0" * 200)


def test_every_real_bank_survives_a_re_encode():
    import zipfile

    from tests.conftest import BASE
    if not BASE.exists():
        pytest.skip("game/ not set up")
    with zipfile.ZipFile(BASE) as z:
        for name in ("SPECIAL.ICO", "MAGIC.ICO", "MAINRING.ICO", "MENUSTAT.SYB", "BATTLE.SYB"):
            data = z.read(name)
            old = sprite.parse(data)
            fresh = [sprite.Sprite(s.w, s.h, s.dx, s.dy, s.pixels) for s in old]
            new = sprite.parse(sprite.rebuild(data, fresh))
            assert [(s.w, s.h, s.dx, s.dy, s.pixels) for s in new] == [(s.w, s.h, s.dx, s.dy, s.pixels) for s in old], name
