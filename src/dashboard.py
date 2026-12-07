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
STATUS_CACHE: dict[str, dict] = {}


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
            targets = self._requested_targets(parsed.query)
            if targets is None:
                self.send_error(400, "Provide at most 10 targets, each no longer than 253 characters")
                return
            results = [check_target(t) for t in targets]
            STATUS_CACHE.update({result["target"]: result for result in results})
            payload = json.dumps({"results": results}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if parsed.path == "/metrics":
            targets = self._requested_targets(parsed.query)
            if targets is None:
                self.send_error(400, "Provide at most 10 targets, each no longer than 253 characters")
                return
            results = [STATUS_CACHE[target] for target in targets if target in STATUS_CACHE]
            lines = [
                "# HELP netpulse_target_up Whether the target responded to the latest ping check.",
                "# TYPE netpulse_target_up gauge",
                "# HELP netpulse_latency_seconds Latest approximate ping process duration in seconds; absent when target is down.",
                "# TYPE netpulse_latency_seconds gauge",
                "# HELP netpulse_last_check_timestamp_seconds Unix timestamp of the latest target check.",
                "# TYPE netpulse_last_check_timestamp_seconds gauge",
            ]
            for result in results:
                label = json.dumps(result["target"], ensure_ascii=True)
                lines.append(f"netpulse_target_up{{target={label}}} {1 if result['up'] else 0}")
                if result["latency_ms"] is not None:
                    lines.append(f"netpulse_latency_seconds{{target={label}}} {result['latency_ms'] / 1000:.6f}")
                checked = datetime.fromisoformat(result["checked_at"]).timestamp()
                lines.append(f"netpulse_last_check_timestamp_seconds{{target={label}}} {checked:.3f}")
            payload = ("\n".join(lines) + "\n").encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        self.send_error(404)

    @staticmethod
    def _requested_targets(query_string: str) -> list[str] | None:
        query = parse_qs(query_string)
        targets = query.get("target", DEFAULT_TARGETS)
        targets = [target.strip() for target in targets if target.strip()]
        if len(targets) > MAX_TARGETS or any(len(target) > MAX_TARGET_LENGTH for target in targets):
            return None
        return targets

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
