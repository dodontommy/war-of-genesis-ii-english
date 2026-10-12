"""MCP stdio server for wogctl: each tool is one rig command. The rig must already be running."""
import base64
import io
import json

from mcp.server.fastmcp import FastMCP, Image
from PIL import Image as PILImage

from .client import NOT_RUNNING, RigClient, RigCommandError, RigUnavailable

mcp = FastMCP("wogctl")
_client = RigClient()


def upscale(png: bytes) -> bytes:
    """Nearest-neighbour upscale so frames are at least 640 px wide (easier to read)."""
    img = PILImage.open(io.BytesIO(png))
    if img.width >= 640:
        return png
    k = max(2, -(-640 // img.width))
    buf = io.BytesIO()
    img.resize((img.width * k, img.height * k), PILImage.NEAREST).save(buf, "PNG")
    return buf.getvalue()


def _content(text: str, png_b64: str | None, width: int | None = None, height: int | None = None):
    if not png_b64:
        return text
    data = upscale(base64.b64decode(png_b64))
    if width and height:
        k = PILImage.open(io.BytesIO(data)).width // width
        if k > 1:
            text += f"\n(image upscaled {k}x from {width}x{height}; click() takes native {width}x{height} coordinates)"
    return [text, Image(data=data, format="png")]


def _call(cmd: str, **args):
    try:
        res = _client.call(cmd, **args)
    except RigUnavailable:
        return NOT_RUNNING
    except RigCommandError as e:
        extra = dict(e.extra or {})
        png = extra.pop("png", None)
        text = f"ERROR {e.code}: {e.message}" + (f"\n{json.dumps(extra)}" if extra else "")
        return _content(text, png, extra.get("width"), extra.get("height"))
    png = res.pop("png", None) if isinstance(res, dict) else None
    size = (res.get("width"), res.get("height")) if isinstance(res, dict) else (None, None)
    return _content(json.dumps(res, ensure_ascii=False), png, *size)


@mcp.tool()
def status():
    """Who has control (claude/player), frame number, loaded build, last state, viewer open, status message."""
    return _call("status")


@mcp.tool()
def screenshot():
    """The current frame (frames under 640 px wide come back upscaled 2x+ with nearest-neighbour)."""
    return _call("screenshot")


@mcp.tool()
def step(frames: int = 1, shot: bool = False):
    """Advance the paused game by `frames` frames (about 70 per second). shot=True also returns the frame."""
    return _call("step", frames=frames, shot=shot)


@mcp.tool()
def advance_until_still(max_frames: int = 600, still_frames: int = 20):
    """Step until the screen stops changing for `still_frames` frames (text finished typing), up to max_frames."""
    return _call("advance_until_still", max_frames=max_frames, still_frames=still_frames)


@mcp.tool()
def record(frames: int, every: int = 1):
    """Advance `frames` frames, capturing every `every`-th into one contact sheet (max 48 captures)."""
    return _call("record", frames=frames, every=every)


@mcp.tool()
def press(keys: list[str], hold: int = 3, shot: bool = False):
    """Press keys in order, each held `hold` frames. Names: enter, esc, space, up, down, left, right, a-z, 0-9, f1-f11..."""
    return _call("press", keys=keys, hold=hold, shot=shot)


@mcp.tool()
def type_text(text: str):
    """Type text (a-z 0-9 space . , - / \\ newline)."""
    return _call("type_text", text=text)


@mcp.tool()
def click(x: int, y: int, button: str = "left"):
    """Click at game-screen pixel (x, y) of the current frame, moving the cursor in a closed loop first."""
    return _call("click", x=x, y=y, button=button)


@mcp.tool()
def mouse_move(dx: int, dy: int, frames: int = 1):
    """Raw relative mouse move (mickeys) spread over `frames` frames."""
    return _call("mouse_move", dx=dx, dy=dy, frames=frames)


@mcp.tool()
def mouse_button(button: str, down: bool):
    """Raw mouse button press or release ('left' or 'right'). A held button is released on any hand-over."""
    return _call("mouse_button", button=button, down=down)


@mcp.tool()
def save_state(name: str, note: str = "", overwrite: bool = False):
    """Save the current moment as a named bookmark (a-z 0-9 _ -). For translation checks, save just BEFORE a scene."""
    return _call("save_state", name=name, note=note, overwrite=overwrite)


@mcp.tool()
def load_state(name: str):
    """Load a named state; warns if it was saved on a different build."""
    return _call("load_state", name=name)


@mcp.tool()
def list_states():
    """All saved states with notes, builds and frame numbers."""
    return _call("list_states")


@mcp.tool()
def load_build(name: str, state: str | None = None):
    """Boot a game build from game/builds/<name>.zip (e.g. 'base' or a patched build), optionally loading a state."""
    if state is None:
        return _call("load_build", name=name)
    return _call("load_build", name=name, state=state)


@mcp.tool()
def read_memory(addr: int, length: int):
    """Read emulated system RAM; returns hex, or unsupported if the core does not expose it."""
    return _call("read_memory", addr=addr, length=length)


@mcp.tool()
def message(text: str):
    """Show a note in the viewer's status strip."""
    return _call("message", text=text)


@mcp.tool()
def handoff(text: str):
    """Show `text` to the player and give them control; they press F12 to hand back."""
    return _call("handoff", text=text)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
