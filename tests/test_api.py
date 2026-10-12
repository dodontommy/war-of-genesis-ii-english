import json
import socket
import threading
import time
import urllib.error
import urllib.request

import pytest

from tests.fakes import FakeCore
from wogctl.api import make_server, serve_in_thread
from wogctl.client import NOT_RUNNING, RigClient, RigCommandError, RigUnavailable
from wogctl.rig import PLAYER, Rig
from wogctl.states import StateLibrary


@pytest.fixture
def live(tmp_path):
    builds = tmp_path / "builds"
    builds.mkdir()
    (builds / "base.zip").write_bytes(b"")
    rig = Rig(FakeCore(), StateLibrary(tmp_path / "states"), builds, booter=lambda c, p: c.load(p))
    rig.execute("load_build", {"name": "base"})
    srv = make_server(rig, "127.0.0.1", 0, timeout=2.0)
    serve_in_thread(srv)
    stop = threading.Event()

    def loop():
        while not stop.is_set():
            rig.pump()
            time.sleep(0.005)

    t = threading.Thread(target=loop, daemon=True)
    t.start()
    yield rig, srv, RigClient("127.0.0.1", srv.server_address[1], timeout=5)
    stop.set()
    srv.shutdown()


def test_status_and_screenshot(live):
    rig, srv, client = live
    assert client.call("status")["build"] == "base"
    assert "png" in client.call("screenshot")


def test_refused_maps_to_409(live):
    rig, srv, client = live
    rig.owner = PLAYER
    with pytest.raises(RigCommandError) as e:
        client.call("step", frames=1)
    assert e.value.code == "refused"


def test_bad_body_is_400(live):
    rig, srv, client = live
    req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/cmd", data=b"{oops",
                                 headers={"Content-Type": "application/json"})
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req)
    assert e.value.code == 400 and json.loads(e.value.read())["error"] == "bad_request"


def test_unknown_command(live):
    with pytest.raises(RigCommandError) as e:
        live[2].call("explode")
    assert e.value.code == "bad_request"


def test_not_running():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    with pytest.raises(RigUnavailable) as e:
        RigClient("127.0.0.1", port, timeout=5).call("status")  # Windows reports a refused connect after ~2 s
    assert str(e.value) == NOT_RUNNING


def test_timeout_is_504(tmp_path):
    builds = tmp_path / "b"
    builds.mkdir()
    rig = Rig(FakeCore(), StateLibrary(tmp_path / "s"), builds, booter=lambda c, p: None)
    srv = make_server(rig, "127.0.0.1", 0, timeout=0.2)  # nobody pumps this rig
    serve_in_thread(srv)
    try:
        with pytest.raises(RigCommandError) as e:
            RigClient("127.0.0.1", srv.server_address[1], timeout=5).call("status")
        assert e.value.code == "timeout"
    finally:
        srv.shutdown()
