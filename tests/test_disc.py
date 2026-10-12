import zipfile

import pytest

from wogctl import disc

SYNC = bytes([0] + [0xFF] * 10 + [0])

SHIPPED_STYLE_CUE = """FILE "Genesis2.bin" BINARY
  TRACK 01 MODE1/2352
    INDEX 01 00:00:00
  TRACK 02 AUDIO
    INDEX 01 00:13:25
  TRACK 03 AUDIO
    INDEX 01 00:17:25
  TRACK 04 AUDIO
    INDEX 01 00:20:00
"""

EXPECTED_CUE = """FILE "GENESIS2.BIN" BINARY
  TRACK 01 MODE1/2352
    INDEX 01 00:00:00
  TRACK 02 AUDIO
    INDEX 01 00:02:27
  TRACK 03 AUDIO
    INDEX 01 00:06:27
  TRACK 04 AUDIO
    INDEX 01 00:09:02
"""


def make_bin(path, data=25, zeros=152, audio=(300, 200, 100)):
    """Same shape as the real Genesis2.bin: stub data track, zero gap, then audio."""
    with open(path, "wb") as f:
        for _ in range(data):
            f.write(SYNC + bytes([0, 2, 0, 1]) + bytes(2352 - 16))
        f.write(bytes(2352 * zeros))
        for n, length in enumerate(audio):
            f.write(bytes([n + 1, 7]) * (1176 * length))
    return path


def test_first_audio_sector_skips_data_and_zero_sectors(tmp_path):
    assert disc.first_audio_sector(make_bin(tmp_path / "g.bin")) == 177


def test_first_audio_sector_without_audio(tmp_path):
    with pytest.raises(disc.DiscError, match="no audio"):
        disc.first_audio_sector(make_bin(tmp_path / "g.bin", audio=()))


def test_fixed_cue_shifts_audio_tracks(tmp_path):
    b = make_bin(tmp_path / "g.bin")
    cue = disc.fixed_cue(SHIPPED_STYLE_CUE, "GENESIS2.BIN", b.stat().st_size, 177)
    assert cue == EXPECTED_CUE


def test_fixed_cue_rejects_track_past_end(tmp_path):
    b = make_bin(tmp_path / "g.bin")
    bad = SHIPPED_STYLE_CUE.replace("00:20:00", "00:30:00")
    with pytest.raises(disc.DiscError, match="track 4"):
        disc.fixed_cue(bad, "GENESIS2.BIN", b.stat().st_size, 177)


def test_real_cue_shift_matches_spike():
    real = 'FILE "Genesis2.bin" BINARY\n  TRACK 01 MODE1/2352\n    INDEX 01 00:00:00\n  TRACK 02 AUDIO\n    INDEX 01 16:04:16\n'
    tracks = disc.parse_cue(real)
    assert tracks[1].start - 177 == 72139


def test_msf():
    assert disc.msf(177) == "00:02:27"
    assert disc.msf(4500 + 75 + 1) == "01:01:01"


def test_build_zip_is_stored_with_cd_at_root(tmp_path):
    hdd = tmp_path / "HDD"
    (hdd / "SCENARIO").mkdir(parents=True)
    (hdd / "GENE2.COM").write_bytes(b"com")
    (hdd / "SCENARIO" / "1-1.SCE").write_bytes(b"sce")
    b = make_bin(tmp_path / "g.bin", audio=(10,))
    out = tmp_path / "builds" / "base.zip"
    n = disc.build_zip(hdd, EXPECTED_CUE, b, out)
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        assert sorted(names) == ["GENE2.COM", "GENESIS2.BIN", "GENESIS2.CUE", "SCENARIO/1-1.SCE"]
        assert all(i.compress_type == zipfile.ZIP_STORED for i in z.infolist())
        assert z.read("GENESIS2.CUE").decode() == EXPECTED_CUE
    assert n == 4


def test_build_zip_failure_leaves_nothing(tmp_path):
    hdd = tmp_path / "HDD"
    hdd.mkdir()
    (hdd / "GENE2.COM").write_bytes(b"com")
    out = tmp_path / "builds" / "base.zip"
    with pytest.raises(FileNotFoundError):
        disc.build_zip(hdd, EXPECTED_CUE, tmp_path / "missing.bin", out)
    assert not out.exists()
    assert not out.with_suffix(".tmp").exists()
