import pytest

from wogctl import setup_game


def test_requires_isz_or_download(tmp_path):
    with pytest.raises(setup_game.SetupError, match="--isz"):
        setup_game.run_setup(None, False, None, game_dir=tmp_path, log=lambda *a: None)


def test_missing_isz(tmp_path):
    with pytest.raises(setup_game.SetupError, match="not found"):
        setup_game.run_setup(tmp_path / "nope.isz", False, None, game_dir=tmp_path, log=lambda *a: None)


def test_interrupted_decode_leaves_no_iso(tmp_path, monkeypatch):
    src = tmp_path / "x.isz"
    src.write_bytes(b"IsZ!")

    def broken_decode(first, out):
        out.write_bytes(b"partial")
        raise KeyboardInterrupt

    monkeypatch.setattr(setup_game.isz, "decode", broken_decode)
    with pytest.raises(KeyboardInterrupt):
        setup_game.run_setup(src, False, None, game_dir=tmp_path, log=lambda *a: None)
    assert not (tmp_path / "source" / "wog.iso").exists()
    assert not (tmp_path / "source" / "wog.iso.tmp").exists()
