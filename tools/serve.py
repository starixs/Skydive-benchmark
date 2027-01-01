"""Serve only the offline catalogue, replay and guide on loopback."""

import argparse
import json
import mimetypes
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path as P

root = P(__file__).resolve().parents[1]


SCREENS = {
    f"/realbench/captures/{p['id']}.js"
    for p in json.loads((root / "realbench/data/displays.json").read_bytes())["profiles"]
    if re.fullmatch("[a-z0-9-]+", p["id"])
}
STATIC = {"/", "/index.html", "/screens.html", "/replay.html", "/README.md", "/realbench/guide/DISPLAYS.md"}


def resource(path):
    # Never expose answer data, old simulations or private observer directories.
    if path in STATIC or path in SCREENS:
        file = root / ("index.html" if path == "/" else path[1:])
        if any(item.is_symlink() for item in (file, *[p for p in file.parents if p.is_relative_to(root)])):
            return None
        return file if file.is_file() and file.resolve().is_relative_to(root) else None
    return None


class ReadOnly(BaseHTTPRequestHandler):
    def send_data(self, body):
        f = resource(self.path)
        if not f:
            self.send_error(404)
            return
        mime = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
        if f.suffix == ".js":
            mime = "text/javascript"
        if f.suffix in (
            ".md",
            ".txt",
            ".psv",
            ".jsonl",
            ".srt",
            ".py",
            ".sh",
            ".sql",
            ".rs",
            ".patch",
            ".lock",
            ".ps1",
            ".ts",
            ".c",
            ".cpp",
            ".h",
        ):
            mime = "text/plain"
        if mime.startswith("text/"):
            mime += "; charset=utf-8"
        size = f.stat().st_size
        start = 0
        end = size - 1
        status = 200
        match = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if match:
            start = int(match[1])
            end = min(end, int(match[2])) if match[2] else end
            if not 0 <= start <= end < size:
                self.send_error(416)
                return
            status = 206
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Accept-Ranges", "bytes")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if f.suffix == ".csv":
            self.send_header("Content-Disposition", "attachment")
        self.end_headers()
        if body:
            with f.open("rb") as h:
                h.seek(start)
                remain = end - start + 1
                try:
                    while remain:
                        b = h.read(min(65536, remain))
                        if not b:
                            break
                        self.wfile.write(b)
                        remain -= len(b)
                except (BrokenPipeError, ConnectionResetError):
                    pass

    def do_HEAD(self):
        self.send_data(False)

    def do_GET(self):
        self.send_data(True)

    def log_message(self, *args):
        return


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--port", type=int, default=0)
    q = cli.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", q.port), ReadOnly) as server:
        print("http://127.0.0.1:" + str(server.server_port) + "/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
