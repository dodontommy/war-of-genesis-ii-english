import zipfile

from wogtext import install


def make_zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return path


def test_sync_installs_then_updates_only_files_the_game_has_not_written(tmp_path):
    dest = tmp_path / "wog"
    install.sync(make_zip(tmp_path / "v1.zip", {"TALK.TBL": b"v1", "BLACKBOX.DAT": b"v1", "SUB/A.SCE": b"v1"}), dest)
    assert (dest / "game" / "SUB" / "A.SCE").read_bytes() == b"v1"

    (dest / "game" / "BLACKBOX.DAT").write_bytes(b"player's save")   # the game rewrote it while playing
    (dest / "game" / "SAVE.DAT").write_bytes(b"new save file")        # and created one the build never had

    written, kept = install.sync(make_zip(tmp_path / "v2.zip", {"TALK.TBL": b"v2", "BLACKBOX.DAT": b"v2",
                                                               "SUB/A.SCE": b"v2", "NEW.DAT": b"v2"}), dest)
    game = dest / "game"
    assert game.joinpath("TALK.TBL").read_bytes() == b"v2"
    assert game.joinpath("SUB/A.SCE").read_bytes() == b"v2"
    assert game.joinpath("NEW.DAT").read_bytes() == b"v2"
    assert game.joinpath("BLACKBOX.DAT").read_bytes() == b"player's save"
    assert game.joinpath("SAVE.DAT").read_bytes() == b"new save file"
    assert kept == ["BLACKBOX.DAT"]
    assert written == 3

    # a third build still leaves the player's file alone (its install record keeps the v1 hash)
    install.sync(make_zip(tmp_path / "v3.zip", {"BLACKBOX.DAT": b"v3"}), dest)
    assert game.joinpath("BLACKBOX.DAT").read_bytes() == b"player's save"


def test_sync_leaves_files_the_game_deleted_deleted(tmp_path):
    dest = tmp_path / "wog"
    install.sync(make_zip(tmp_path / "v1.zip", {"TALK.TBL": b"v1", "CONTMAP.DAT": b"1-2.SCE"}), dest)
    (dest / "game" / "CONTMAP.DAT").unlink()                          # no battle to continue

    install.sync(make_zip(tmp_path / "v2.zip", {"TALK.TBL": b"v2", "CONTMAP.DAT": b"1-2.SCE"}), dest)
    assert not (dest / "game" / "CONTMAP.DAT").exists()
    assert (dest / "game" / "TALK.TBL").read_bytes() == b"v2"


def test_conf_boots_the_game_with_the_cd_image(tmp_path):
    conf = install.conf_text(tmp_path)
    assert f'mount c "{tmp_path / "game"}"' in conf
    assert f'imgmount d "{tmp_path / "game" / "GENESIS2.CUE"}" -t iso' in conf
    assert conf.rstrip().endswith("c:\nGENE2.COM\nexit")
