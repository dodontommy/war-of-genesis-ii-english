"""Talk to a running rig over its local HTTP API."""
import json
import urllib.error
import urllib.request

from . import paths

NOT_RUNNING = 'rig not running: run "wogctl start"'


class RigUnavailable(RuntimeError):
    pass


class RigCommandError(RuntimeError):
    def __init__(self, code: str, message: str, extra: dict | None = None):
        super().__init__(message)
        self.code, self.message, self.extra = code, message, extra or {}


class RigClient:
    def __init__(self, host: str = paths.HOST, port: int = paths.PORT, timeout: float = 65.0):
        self.host, self.port, self.timeout = host, port, timeout

    def call(self, cmd: str, **args) -> dict:
        body = json.dumps({"cmd": cmd, "args": args}).encode()
        req = urllib.request.Request(f"http://{self.host}:{self.port}/cmd", data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.loads(r.read())["result"]
        except urllib.error.HTTPError as e:
            try:
                payload = json.loads(e.read() or b"{}")
            except json.JSONDecodeError:
                payload = {}
            raise RigCommandError(payload.get("error", "failed"), payload.get("message", str(e)),
                                  payload.get("extra")) from None
        except urllib.error.URLError as e:
            if isinstance(e.reason, TimeoutError):
                raise RigCommandError("timeout", f"rig did not answer within {self.timeout:.0f}s") from None
            raise RigUnavailable(NOT_RUNNING) from None
        except TimeoutError:
            raise RigCommandError("timeout", f"rig did not answer within {self.timeout:.0f}s") from None
        except ConnectionError:
            raise RigUnavailable(NOT_RUNNING) from None
