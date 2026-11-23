"""Status interface of the email assistant (AI-InquiryProcessingStatus, contract API-InquiryProcessingStatus 0.1.0).

GET /status answers with the time of the last (successful) mailbox check (ADR-007). Reachable only inside the Docker
network; the answer contains no credentials.
"""

import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _iso(moment: datetime | None) -> str | None:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if moment else None


class StatusBoard:
    def __init__(self, started_at: datetime | None = None):
        self._lock = threading.Lock()
        self._started_at = started_at or datetime.now(timezone.utc)
        self._last_check_at = self._last_success_at = None
        self._last_ok = self._last_error = None

    def record(self, ok: bool, error: str | None = None, at: datetime | None = None) -> None:
        at = at or datetime.now(timezone.utc)
        with self._lock:
            self._last_check_at, self._last_ok = at, ok
            self._last_error = None if ok else (error or "unknown error")[:200]
            if ok:
                self._last_success_at = at

    def snapshot(self) -> dict:
        with self._lock:
            return {"startedAt": _iso(self._started_at), "lastCheckAt": _iso(self._last_check_at),
                    "lastCheckOk": self._last_ok, "lastSuccessfulCheckAt": _iso(self._last_success_at),
                    "lastError": self._last_error}


def serve(board: StatusBoard, port: int = 8080, host: str = "0.0.0.0") -> ThreadingHTTPServer:
    """Start the status server in a background thread and return it."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/status":
                self.send_error(404)
                return
            body = json.dumps(board.snapshot()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):  # status checks every 30 s would flood the log
            pass

    server = ThreadingHTTPServer((host, port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True, name="status-server").start()
    return server
