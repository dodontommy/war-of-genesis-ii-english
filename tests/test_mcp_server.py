import asyncio
import base64
import io

from PIL import Image as PILImage

from wogctl import mcp_server
from wogctl.client import NOT_RUNNING, RigCommandError, RigUnavailable

TOOLS = {"status", "screenshot", "step", "advance_until_still", "record", "press", "type_text", "click",
         "mouse_move", "mouse_button", "save_state", "load_state", "list_states", "load_build", "read_memory",
         "message", "handoff"}


def png(w, h):
    buf = io.BytesIO()
    PILImage.new("RGB", (w, h), (9, 9, 9)).save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


class FakeClient:
    def __init__(self, result=None, exc=None):
        self.result, self.exc, self.calls = result, exc, []

    def call(self, cmd, **args):
        self.calls.append((cmd, args))
        if self.exc:
            raise self.exc
        return dict(self.result)


def test_all_tools_registered():
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert names == TOOLS


def test_screenshot_returns_text_and_upscaled_image(monkeypatch):
    monkeypatch.setattr(mcp_server, "_client", FakeClient({"frame": 5, "owner": "claude", "width": 320,
                                                           "height": 200, "png": png(320, 200)}))
    text, image = mcp_server.screenshot()
    assert '"frame": 5' in text and "upscaled 2x from 320x200" in text
    assert PILImage.open(io.BytesIO(image.data)).size == (640, 400)


def test_wide_frames_are_not_upscaled():
    raw = base64.b64decode(png(640, 400))
    assert mcp_server.upscale(raw) == raw


def test_rig_down_message(monkeypatch):
    monkeypatch.setattr(mcp_server, "_client", FakeClient(exc=RigUnavailable(NOT_RUNNING)))
    assert mcp_server.status() == NOT_RUNNING


def test_command_error_with_screenshot(monkeypatch):
    err = RigCommandError("failed", "cursor stopped at (1, 2)", {"last_cursor": [1, 2], "png": png(320, 200)})
    monkeypatch.setattr(mcp_server, "_client", FakeClient(exc=err))
    text, image = mcp_server.click(9, 9)
    assert text.startswith("ERROR failed: cursor stopped") and "last_cursor" in text
    assert image.data


def test_arguments_pass_through(monkeypatch):
    fake = FakeClient({"frame": 1})
    monkeypatch.setattr(mcp_server, "_client", fake)
    mcp_server.press(["down", "enter"], hold=4)
    mcp_server.load_build("patched")
    assert fake.calls == [("press", {"keys": ["down", "enter"], "hold": 4, "shot": False}),
                          ("load_build", {"name": "patched"})]
