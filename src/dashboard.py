"""Small dependency-free web dashboard for NetPulse."""

from __future__ import annotations

import json
import platform
import subprocess
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parent
HTML_PATH = ROOT / "templates" / "index.html"
DEFAULT_TARGETS = ["1.1.1.1", "google.com"]
MAX_TARGETS = 10
MAX_TARGET_LENGTH = 253


def ping_command(host: str, timeout: int) -> list[str]:
    system = platform.system()
    if system == "Windows":
        return ["ping", "-n", "1", "-w", str(timeout * 1000), host]
    if system == "Linux":
        return ["ping", "-c", "1", "-W", str(timeout), host]
    if system == "Darwin":
        return ["ping", "-c", "1", "-W", str(timeout * 1000), host]
    raise RuntimeError(f"Unsupported operating system: {system}")


def check_target(host: str, timeout: int = 2) -> dict:
    start = time.perf_counter()
    try:
        result = subprocess.run(
            ping_command(host, timeout),
            capture_output=True,
            text=True,
            timeout=timeout + 2,
            check=False,
        )
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "target": host,
            "up": result.returncode == 0,
            "latency_ms": elapsed_ms if result.returncode == 0 else None,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
    except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
        return {
            "target": host,
            "up": False,
            "latency_ms": None,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "error": str(exc),
        }


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            try:
                body = HTML_PATH.read_bytes()
            except OSError:
                self.send_error(500, "Dashboard template not found")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/status":
            query = parse_qs(parsed.query)
            targets = query.get("target", DEFAULT_TARGETS)
            targets = [target.strip() for target in targets if target.strip()]
            if len(targets) > MAX_TARGETS or any(len(t) > MAX_TARGET_LENGTH for t in targets):
                self.send_error(400, "Provide at most 10 targets, each no longer than 253 characters")
                return
            payload = json.dumps({"results": [check_target(t) for t in targets]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        self.send_error(404)

    def log_message(self, format, *args):
        print(f"[{self.log_date_time_string()}] {format % args}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Run the NetPulse web dashboard")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: localhost only)")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), DashboardHandler)
    print(f"NetPulse dashboard listening at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping NetPulse dashboard")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
