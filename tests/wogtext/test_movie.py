import io
import struct

import numpy as np
from PIL import Image

from wogtext import movie

W, H = 320, 200


def fli(frames: list[np.ndarray]) -> bytes:
    """A minimal FLI: palette + COPY chunk on frame 1, COPY chunks after (laid out like SOFTMAX.FLI's)."""
    pal = bytes(range(256)) * 3
    color = struct.pack("<IHH", 6 + 2 + 2 + 768, 11, 1) + b"\0\0" + pal[:768]      # 1 packet: skip 0, count 256
    body = b""
    for k, f in enumerate(frames):
        chunks = [movie.copy_chunk(f)]
        if k == 0:
            chunks.insert(0, color)
        data = b"".join(chunks)
        body += struct.pack("<IHH8x", 16 + len(data), 0xF1FA, len(chunks)) + data
    body += struct.pack("<IHH8x", 16, 0xF1FA, 0)                                       # the loop frame
    head = struct.pack("<IHHHHHHH", 128 + len(body), 0xAF11, len(frames), W, H, 8, 3, 5).ljust(128, b"\0")
    return head + body


def frames_of(data: bytes) -> list[np.ndarray]:
    im = Image.open(io.BytesIO(data))
    out = []
    for k in range(im.n_frames):
        im.seek(k)
        out.append(np.array(im))
    return out


def scene(text_at: tuple[int, int] | None) -> np.ndarray:
    a = np.full((H, W), 14, np.uint8)
    if text_at:
        x, y = text_at
        a[y:y + 10, x:x + 2] = 181                    # a stroke of 'Korean' in the text colour
        a[y:y + 10, x + 2] = 10
    return a


def test_copy_chunk_is_laid_out_like_the_movies_own_raw_frames():
    c = movie.copy_chunk(np.zeros((H, W), np.uint8))
    assert len(c) == 64006 and struct.unpack_from("<IH", c, 0) == (64004, 16)


def test_patch_erases_the_korean_draws_english_and_rewrites_the_next_frame():
    frames = [scene(None), scene((30, 140)), scene((30, 140)), scene(None), scene(None)]
    seg = movie.Segment(frames=(1, 2), erase=[(20, 130, 120, 160)], text=[(20, 132, "Hi")])
    font = bytes(4096)
    font = bytearray(font)
    for ch in "Hi":                                          # a solid 2-pixel column per glyph row 2..13
        for r in range(2, 14):
            font[ord(ch) * 16 + r] = 0b11000000
    out, n = movie.patch(fli(frames), [seg], bytes(font))
    got = frames_of(out)
    assert n == 3                                            # frames 1, 2 and the frame after
    for k in (1, 2):
        assert (got[k][134:146, 20:22] == 181).all() and (got[k][134:146, 28:30] == 181).all()   # "H", "i" ink
        assert got[k][134, 22] == 10                         # outlined
        assert got[k][148, 31] == 14 and got[k][148, 32] == 14   # the old stroke's tail is gone
    assert (got[3] == frames[3]).all() and (got[0] == frames[0]).all()


def test_untouched_movie_comes_back_byte_for_byte():
    data = fli([scene(None), scene(None)])
    assert movie.patch(data, [], bytes(4096)) == (data, 0)


def test_the_still_is_the_frame_where_the_text_shows_most():
    covered = scene((30, 140))
    covered[138:150, 25:40] = 77                             # something drawn over the text, fading away
    frames = [scene(None), covered, covered, scene((30, 140)), scene(None)]
    seg = movie.Segment(frames=(1, 3), erase=[(20, 130, 120, 160)], text=[(60, 132, "H")])
    out, _ = movie.patch(fli(frames), [seg], bytes(4096))
    got = frames_of(out)
    assert not (got[3][130:160, 20:120] == 181).any()        # no Korean left once the cover is gone
    assert not (got[1][130:160, 20:120] == 181).any()        # nor blended into the cover
    assert (got[1][138:150, 36:40] == 77).all()              # the cover away from the old text is untouched


def test_a_dissolve_mixes_the_edited_frame_before_into_the_frame_after():
    a, b = np.full((H, W), 5, np.uint8), np.full((H, W), 9, np.uint8)
    frames = [a, a, a, a, b]
    seg = movie.Segment(frames=(1, 3), erase=[], dissolve=True)
    out, n = movie.patch(fli(frames), [seg], bytes(4096))
    got = frames_of(out)
    shares = [float((got[k] == 9).mean()) for k in (1, 2, 3)]
    assert all(set(np.unique(got[k])) <= {5, 9} for k in (1, 2, 3))
    assert 0 < shares[0] < shares[1] < shares[2] < 1


def test_build_letters_the_movie_from_movie_yaml(tmp_path):
    import zipfile

    from wogtext import build, tl
    (tmp_path / "movie.yaml").write_text(
        "SOFTMAX.FLI:\n  - frames: [1, 2]\n    erase: [[20, 130, 120, 160]]\n    text:\n      - [20, 132, Hi]\n",
        encoding="utf-8")
    t = tl.load(tmp_path)
    assert t.movie[0]["frames"] == [1, 2]
    base = tmp_path / "base.zip"
    frames = [scene(None), scene((30, 140)), scene((30, 140)), scene(None)]
    with zipfile.ZipFile(base, "w") as z:                      # the font first, as in the game's zip
        z.writestr("NEWASCII.FNT", bytes(4096))
        z.writestr("SOFTMAX.FLI", fli(frames))
    rep = build.build(tmp_path / "out.zip", t, base=base)
    assert rep.applied.get("SOFTMAX.FLI") == 3
    with zipfile.ZipFile(tmp_path / "out.zip") as z:
        got = frames_of(z.read("SOFTMAX.FLI"))
    assert not (got[1][130:160, 20:120] == 181).any()
