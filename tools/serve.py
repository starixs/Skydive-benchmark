"""Local reviewer, localhost only; no uploads, evaluator calls or directory listings."""

import argparse
import mimetypes
import os
import re
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path as P

root = P(__file__).resolve().parents[1]
inputs = P(os.getenv("SD_TEXT_CACHE", root.parent / "upstream" / "StarDive-public-inputs")).resolve()


def resource(path):
    path = urllib.parse.unquote(urllib.parse.urlsplit(path).path)
    if path == "/":
        path = "/index.html"
    if re.fullmatch(
        r"/upstream/StarDive-public-inputs/speech/(?:[a-z0-9]+[.]js|[a-f0-9]{64}[.]wav)", path
    ):
        f = (inputs / "speech" / P(path).name).resolve()
        return f if f.parent == inputs / "speech" and f.is_file() else None
    if re.fullmatch(r"/upstream/StarDive-public-inputs/[a-z0-9]+[.]js", path):
        f = (inputs / P(path).name).resolve()
        return f if f.parent == inputs and f.is_file() else None
    if (
        not path.startswith("/")
        or "\\" in path
        or "\0" in path
        or any(s.startswith(".") for s in path.split("/"))
    ):
        return None
    f = (root / path.lstrip("/")).resolve()
    if root not in f.parents or not f.is_file():
        return None
    rel = f.relative_to(root)
    if rel.parts[0] not in {
        "index.html",
        "README.md",
        "评测预注册.md",
        "assets",
        "docs",
        "catalog",
        "domains",
        "media",
        "cases",
        "results",
        "samples",
        "examples",
        "requirements",
        "sources",
    }:
        return None
    if f.suffix.lower() not in {
        ".js",
        ".html",
        ".svg",
        ".mp3",
        ".wav",
        ".mp4",
        ".md",
        ".json",
        ".jsonl",
        ".csv",
        ".txt",
        ".psv",
        ".pdf",
        ".docx",
        ".xlsx",
        ".pptx",
        ".png",
        ".jpg",
        ".jpeg",
        ".ics",
        ".eml",
        ".srt",
        ".sqlite",
        ".db",
        ".sqlite3",
        ".tsv",
        ".zip",
        ".mov",
        ".m4a",
        ".ogg",
        ".flac",
        ".mpg",
        ".xml",
        ".vtt",
        ".log",
        ".toml",
        ".yaml",
        ".yml",
        ".ods",
        ".odt",
        ".odp",
        ".rtf",
        ".ini",
        ".smi",
        ".m3u",
        ".mkv",
        ".obj",
        ".rs",
        ".css",
        ".sql",
        ".patch",
        ".lock",
        ".cjs",
        ".mdx",
        ".py",
        ".sh",
        ".jsx",
        ".mjs",
        ".ts",
        ".webm",
        ".sln",
        ".c",
        ".cpp",
        ".h",
        ".diff",
        ".html5",
        ".gif",
        ".webp",
        ".ps1",
        ".conf",
        ".ipynb",
        ".drawio",
        ".opml",
        ".aac",
        ".ass",
        ".gpx",
        ".dot",
        ".geojson",
        ".parquet",
        ".properties",
    }:
        return None
    return f


class ReadOnly(BaseHTTPRequestHandler):
    def send_data(self, body):
        f = resource(self.path)
        if not f:
            self.send_error(404)
            return
        mime = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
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
