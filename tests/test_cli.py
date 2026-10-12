import json

import pytest

from wogctl import cli, paths
from wogctl.client import NOT_RUNNING, RigUnavailable


class FakeClient:
    def __init__(self, up=False, answers=None):
        self.up, self.answers, self.calls = up, answers or {}, []

    def call(self, cmd, **args):
        self.calls.append((cmd, args))
        if not self.up:
            raise RigUnavailable(NOT_RUNNING)
        if cmd == "shutdown":
            self.up = False
        return self.answers.get(cmd, {"ok": True})


def run(argv, client):
    return cli.main(argv, client_factory=lambda port: client)


def test_status_when_rig_down(capsys):
    assert run(["status"], FakeClient(up=False)) == 2
    assert NOT_RUNNING in capsys.readouterr().err


def test_press_forwards_keys_and_hold():
    c = FakeClient(up=True)
    assert run(["press", "down", "down", "enter", "--hold", "4"], c) == 0
    assert c.calls == [("press", {"keys": ["down", "down", "enter"], "hold": 4})]


def test_click_and_save_forward_arguments():
    c = FakeClient(up=True)
    run(["click", "150", "80"], c)
    run(["save", "title", "--note", "title screen", "--overwrite"], c)
    assert c.calls == [("click", {"x": 150, "y": 80, "button": "left"}),
                       ("save_state", {"name": "title", "note": "title screen", "overwrite": True})]


def test_start_refuses_when_rig_running(capsys):
    assert run(["start"], FakeClient(up=True)) == 2
    assert "already running" in capsys.readouterr().err


def test_start_needs_setup(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(paths, "CORE_DLL", tmp_path / "missing.dll")
    assert run(["start"], FakeClient(up=False)) == 2
    assert "wogctl setup" in capsys.readouterr().err


def test_restart_after_crash_starts_new_rig(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "RIG_FILE", tmp_path / "rig.json")
    (tmp_path / "rig.json").write_text(json.dumps(
        {"pid": 1, "build": "patched", "last_state": "opening", "port": 8766, "headless": True}))
    spawned = []
    client = FakeClient(up=False)

    def fake_spawn(argv):
        spawned.append(argv)
        client.up = True  # the new rig comes up

    monkeypatch.setattr(cli, "_spawn_start", fake_spawn)
    assert run(["restart"], client) == 0
    assert spawned == [["start", "--build", "patched", "--port", "8766", "--state", "opening", "--headless"]]


def test_restart_without_rig_file(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(paths, "RIG_FILE", tmp_path / "rig.json")
    assert run(["restart"], FakeClient(up=False)) == 2
    assert "wogctl start" in capsys.readouterr().err
