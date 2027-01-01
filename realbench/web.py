"""Run the original upstream frontend, or open the actual Wikipedia revision."""

from __future__ import annotations

import asyncio
import contextlib
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .catalog import file_sha
from .encoding import inside, require
from .products import vega, wiki


class EditorHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def list_directory(self, path):
        self.send_error(404)

    def do_GET(self):
        if not self.path.startswith("/editor/"):
            return self.send_error(404)
        self.path = self.path.removeprefix("/editor")
        target = Path(self.translate_path(self.path))
        if not target.resolve().is_relative_to(Path(self.directory).resolve()):
            return self.send_error(404)
        super().do_GET()

    def do_HEAD(self):
        self.send_error(405)


@contextlib.contextmanager
def editor(dist):
    require(inside(dist, "index.html").is_file(), "build the pinned Vega Editor first")
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(EditorHandler, directory=str(dist))) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield "http://127.0.0.1:" + str(httpd.server_port) + "/editor/"
        finally:
            httpd.shutdown()
            thread.join(timeout=3)


def chromium_options():
    return dict(
        channel=os.getenv("SD_BROWSER_CHANNEL") or None,
        headless=os.getenv("BENCH_WATCH") != "1",
        slow_mo=180 if os.getenv("BENCH_WATCH") == "1" else 0,
    )


async def browser_suite(jobs, home, output, handler):
    """The controller receives facts at each checkpoint, never the upstream solution when acting."""
    from playwright.async_api import async_playwright

    mode = jobs[0]["product"]
    require(mode in ("vega", "wiki") and all(j["product"] == mode for j in jobs), "invalid web selection")
    dist = home / "vega-src/dist"
    with editor(dist) if mode == "vega" else contextlib.nullcontext() as base:
        async with async_playwright() as pw:
            b = await pw.chromium.launch(**chromium_options())
            try:
                by_shard = {}
                for job in jobs:
                    r = job["recipe"]
                    if mode == "wiki":
                        by_shard.setdefault(r["shard"], set()).add(job["source_id"])
                shards = {}
                for job in jobs:
                    task = job["id"]
                    r = job["recipe"]
                    directory = output / task
                    ctx = None
                    try:
                        if mode == "wiki":
                            num = r["shard"]
                            if num not in shards:
                                path = home / f"nq{num}.parquet"
                                shards[num] = wiki.read_shard(path, by_shard[num])
                            original = shards[num][job["source_id"]]
                            require(
                                original["question"] == job["request"] and original["url"] == job["source"],
                                "source question or revision changed",
                            )
                            directory.mkdir()
                            raw = await wiki.read_original(b, original, screenshot=directory / "evidence.png")
                        else:
                            path = vega.spec_file(dist, r["mode"], r["name"])
                            require(file_sha(path) == r["sha"], "pinned spec changed")
                            ctx = await b.new_context(
                                viewport={"width": 1440, "height": 920},
                                locale="en-US",
                                timezone_id="UTC",
                                accept_downloads=True,
                                service_workers="block",
                            )

                            async def public_only(route):
                                if route.request.method == "GET" and route.request.url.startswith(
                                    (
                                        base,
                                        "data:",
                                        "blob:",
                                        "https://cdn.jsdelivr.net/npm/",
                                        "https://data.jsdelivr.com/v1/package/npm/",
                                    )
                                ):
                                    return await route.continue_()
                                return await route.abort()

                            await ctx.route("**/*", public_only)
                            page = await ctx.new_page()
                            page.set_default_timeout(29000)
                            data = await vega.reference(page, base, dist, r["mode"], r["name"], directory)
                            raw = {k: data[k] for k in ("spec_sha256", "svg", "stages", "browser")}
                        handler(job, raw, None)
                    except Exception as exc:
                        handler(job, None, exc)
                    finally:
                        if ctx:
                            await ctx.close()
                    if mode == "wiki" and job is not jobs[-1]:
                        await asyncio.sleep(1)
            finally:
                async with asyncio.timeout(30):
                    await b.close()
