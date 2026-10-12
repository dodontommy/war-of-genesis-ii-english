"""wogctl command line: setup, the rig lifecycle, and thin script commands over the rig's HTTP API."""
import argparse
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

from . import paths
from .client import RigClient, RigCommandError, RigUnavailable


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="wogctl")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("setup", help="rebuild game/builds/base.zip from the archive.org image")
    s.add_argument("--isz", type=Path, help="first .isz part (The War Of Genesis Complete.isz)")
    s.add_argument("--download", action="store_true", help="download the five parts from archive.org")
    s.add_argument("--core", type=Path, help="copy this dosbox_pure_libretro.dll instead of downloading")
    s.add_argument("--no-core", action="store_true", help="skip the dosbox-pure core (only the rig needs it)")

    s = sub.add_parser("start", help="start the rig (foreground; viewer unless --headless)")
    s.add_argument("--headless", action="store_true")
    s.add_argument("--build", default="base")
    s.add_argument("--state")
    s.add_argument("--port", type=int, default=paths.PORT)

    for name, help_ in (("stop", "stop the rig"), ("restart", "restart with the current build and last state"),
                        ("status", "print rig status")):
        sub.add_parser(name, help=help_).add_argument("--port", type=int, default=paths.PORT)

    s = sub.add_parser("shot", help="save a screenshot")
    s.add_argument("--out", type=Path, default=Path("shot.png"))
    s.add_argument("--port", type=int, default=paths.PORT)

    s = sub.add_parser("press", help="press keys in order")
    s.add_argument("keys", nargs="+")
    s.add_argument("--hold", type=int, default=3)
    s.add_argument("--port", type=int, default=paths.PORT)

    s = sub.add_parser("click", help="click at game-screen pixel x y")
    s.add_argument("x", type=int)
    s.add_argument("y", type=int)
    s.add_argument("--button", default="left", choices=["left", "right"])
    s.add_argument("--port", type=int, default=paths.PORT)

    s = sub.add_parser("save", help="save a named state")
    s.add_argument("name")
    s.add_argument("--note", default="")
    s.add_argument("--overwrite", action="store_true")
    s.add_argument("--port", type=int, default=paths.PORT)

    s = sub.add_parser("load", help="load a named state")
    s.add_argument("name")
    s.add_argument("--port", type=int, default=paths.PORT)

    sub.add_parser("capture-cursor", help="capture the game cursor sprite into game/cursor.png (rig must be stopped)")
    return p


def _err(msg: str) -> None:
    print(msg, file=sys.stderr)


def _spawn_start(argv: list[str]) -> None:
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    paths.GAME.mkdir(parents=True, exist_ok=True)
    log = open(paths.RIG_LOG, "a")
    subprocess.Popen([sys.executable, "-m", "wogctl.cli", *argv], cwd=str(paths.ROOT),
                     stdout=log, stderr=subprocess.STDOUT, creationflags=flags)


def _wait(client, up: bool, seconds: float) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            client.call("status")
            if up:
                return True
        except RigUnavailable:
            if not up:
                return True
        time.sleep(0.5)
    return False


def cmd_start(args, client) -> int:
    try:
        client.call("status")
        _err(f"rig already running on port {args.port}")
        return 2
    except RigUnavailable:
        pass
    build_zip = paths.BUILDS / f"{args.build}.zip"
    if not paths.CORE_DLL.exists() or not build_zip.exists():
        _err(f"missing {paths.CORE_DLL if not paths.CORE_DLL.exists() else build_zip}: run wogctl setup")
        return 2
    from . import boot
    from .api import make_server, serve_in_thread
    from .cursor import Clicker, Sprite
    from .libretro import Core
    from .profile import load_profile
    from .rig import Rig, RigError, run_forever
    from .states import StateLibrary
    prof = load_profile(paths.PROFILE)
    core = Core(paths.CORE_DLL, paths.SYSTEM, paths.SAVES, prof.core_options, log_path=paths.RIG_LOG)
    clicker = None
    if prof.cursor_sprite.exists():
        clicker = Clicker(core, Sprite.from_png(prof.cursor_sprite, prof.cursor_hotspot), prof.mickeys_per_pixel)
    rig = Rig(core, StateLibrary(paths.STATES), paths.BUILDS, booter=lambda c, p: boot.boot(c, p, prof),
              clicker=clicker, rig_file=paths.RIG_FILE)
    rig.meta = {"port": args.port, "headless": bool(args.headless)}
    try:
        rig.execute("load_build", {"name": args.build, **({"state": args.state} if args.state else {})})
    except RigError as e:
        _err(f"start failed: {e.message}")
        return 1
    srv = make_server(rig, paths.HOST, args.port)
    serve_in_thread(srv)
    viewer = None
    if not args.headless:
        from .viewer import Viewer
        viewer = Viewer(rig)
    print(f"rig up on http://{paths.HOST}:{args.port} (build {args.build}"
          f"{', state ' + args.state if args.state else ''})", flush=True)
    try:
        run_forever(rig, viewer)
    finally:
        srv.shutdown()
        core.unload()
        paths.RIG_FILE.unlink(missing_ok=True)
    return 0


def cmd_restart(args, client) -> int:
    if not paths.RIG_FILE.exists():
        _err("no game/rig.json to restart from; use wogctl start")
        return 2
    info = json.loads(paths.RIG_FILE.read_text())
    try:
        client.call("shutdown")
        _wait(client, up=False, seconds=15)
    except RigUnavailable:
        pass  # crashed rig: rig.json is stale, start a fresh one from it
    argv = ["start", "--build", info.get("build") or "base", "--port", str(info.get("port", paths.PORT))]
    if info.get("last_state"):
        argv += ["--state", info["last_state"]]
    if info.get("headless"):
        argv.append("--headless")
    _spawn_start(argv)
    if not _wait(client, up=True, seconds=180):
        _err(f"rig did not come back within 180 s; see {paths.RIG_LOG}")
        return 1
    print(json.dumps(client.call("status"), indent=2))
    return 0


def main(argv=None, client_factory=None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "setup":
        from .setup_game import SetupError, run_setup
        try:
            run_setup(args.isz, args.download, args.core, want_core=not args.no_core)
        except SetupError as e:
            _err(f"setup failed: {e}")
            return 2
        return 0
    if args.cmd == "capture-cursor":
        from .cursor import main as capture_main
        return capture_main()
    client = (client_factory or (lambda port: RigClient(port=port)))(args.port)
    try:
        if args.cmd == "start":
            return cmd_start(args, client)
        if args.cmd == "restart":
            return cmd_restart(args, client)
        if args.cmd == "stop":
            client.call("shutdown")
            return 0 if _wait(client, up=False, seconds=15) else 1
        if args.cmd == "status":
            print(json.dumps(client.call("status"), indent=2))
        elif args.cmd == "shot":
            res = client.call("screenshot")
            args.out.write_bytes(base64.b64decode(res["png"]))
            print(f"saved {args.out} (frame {res['frame']})")
        elif args.cmd == "press":
            print(json.dumps(client.call("press", keys=args.keys, hold=args.hold)))
        elif args.cmd == "click":
            res = client.call("click", x=args.x, y=args.y, button=args.button)
            res.pop("png", None)
            print(json.dumps(res))
        elif args.cmd == "save":
            print(json.dumps(client.call("save_state", name=args.name, note=args.note, overwrite=args.overwrite)))
        elif args.cmd == "load":
            res = client.call("load_state", name=args.name)
            res.pop("png", None)
            print(json.dumps(res))
        return 0
    except RigUnavailable as e:
        _err(str(e))
        return 2
    except RigCommandError as e:
        _err(f"{e.code}: {e.message}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
