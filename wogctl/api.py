"""HTTP JSON front door for the rig (127.0.0.1 only). POST /cmd {"cmd": ..., "args": {...}}."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .rig import Rig, RigError

STATUS = {"bad_request": 400, "refused": 409, "failed": 500, "timeout": 504}


def make_server(rig: Rig, host: str, port: int, timeout: float = 60.0) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code: int, payload: dict) -> None:
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if self.path != "/cmd":
                return self._send(404, {"ok": False, "error": "not_found", "message": self.path})
            try:
                n = int(self.headers.get("Content-Length", "0"))
                req = json.loads(self.rfile.read(n) or b"{}")
                cmd, args = req["cmd"], req.get("args") or {}
                if not isinstance(cmd, str) or not isinstance(args, dict):
                    raise ValueError("cmd must be a string and args an object")
            except (ValueError, KeyError, TypeError) as e:
                return self._send(400, {"ok": False, "error": "bad_request", "message": f"bad request body: {e}"})
            try:
                result = rig.submit(cmd, args, timeout=timeout)
            except RigError as e:
                payload = {"ok": False, "error": e.code, "message": e.message}
                if e.extra:
                    payload["extra"] = e.extra
                return self._send(STATUS.get(e.code, 500), payload)
            except Exception as e:
                return self._send(500, {"ok": False, "error": "failed", "message": f"{type(e).__name__}: {e}"})
            self._send(200, {"ok": True, "result": result})

    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    return srv


def serve_in_thread(srv: ThreadingHTTPServer) -> threading.Thread:
    t = threading.Thread(target=srv.serve_forever, name="wogctl-api", daemon=True)
    t.start()
    return t
