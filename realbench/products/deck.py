"""Use reveal.js's real distribution, examples and presenter window on loopback."""

from __future__ import annotations

import contextlib
import hashlib
import shutil
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..encoding import DATA, inside, require


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextlib.contextmanager
def serve(root):
    """Expose only upstream files covered by the manifest. Never serve the project directory."""
    with tempfile.TemporaryDirectory(prefix="sd-talk-") as d:
        for row in (DATA / "reveal.sha256").read_text().splitlines():
            digest, rel = row.split("  ", 1)
            file = inside(root, rel)
            require(hashlib.sha256(file.read_bytes()).hexdigest() == digest, "changed presentation source")
            out = Path(d) / rel
            out.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(file, out)
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(_Quiet, directory=d)) as app:
            thread = threading.Thread(target=app.serve_forever, daemon=True)
            thread.start()
            try:
                yield "http://127.0.0.1:" + str(app.server_port)
            finally:
                app.shutdown()
                thread.join(timeout=3)


def exercise(browser, root, action, output=None):
    from playwright.sync_api import expect

    with serve(root) as server:
        ctx = browser.new_context(viewport=dict(width=1300, height=850), service_workers="block")
        ctx.route(
            "**/*",
            lambda r: (
                r.continue_() if r.request.url.startswith((server + "/", "data:", "blob:")) else r.abort()
            ),
        )
        try:
            p = ctx.new_page()
            p.set_default_timeout(12000)
            deck = "transitions" if action == "overview" else "markdown"
            p.goto(server + "/examples/" + deck + ".html", wait_until="domcontentloaded")
            expect(p.locator(".reveal.ready")).to_be_visible()

            def target(text):
                expect(p.get_by_role("heading", name=text, exact=True)).to_be_visible()

            sequence = []
            if action == "overview":
                p.keyboard.press("Escape")
                expect(p.locator(".reveal.overview")).to_be_visible()
                choice = p.get_by_text("data-transition: convex", exact=True)
                choice.click()
                expect(p.locator(".reveal.overview")).to_have_count(0)
                target("data-transition: convex")
                expect(p.locator(".slides > section.present")).to_have_attribute("data-transition", "convex")
                sequence = ["overview", "convex"]
            else:
                target("Markdown Demo")
                p.keyboard.press("ArrowDown")
                target("External 1.1")
                sequence = ["demo", "external-one"]
                if action == "present":
                    with ctx.expect_page() as child:
                        p.keyboard.press("s")
                    speaker = child.value
                    expect(speaker.get_by_role("heading", name="Notes", exact=True)).to_be_visible()
                    note = "This will only appear in the speaker notes window."
                    expect(speaker.get_by_text(note, exact=True)).to_be_visible()
                    expect(p.locator("body")).not_to_contain_text(note, use_inner_text=True)
                    expect(speaker.locator("iframe")).to_have_count(2)
                    sequence += ["private-note", "current-and-upcoming"]
                    if output:
                        speaker.screenshot(path=output.with_name(output.stem + "-presenter.png"))
                    p.keyboard.press("ArrowDown")
                    target("External 1.2")
                    expect(speaker.get_by_text(note, exact=True)).not_to_be_visible()
                    sequence += ["note-cleared"]
                elif action == "vertical":
                    p.keyboard.press("ArrowDown")
                    target("External 1.2")
                    p.keyboard.press("ArrowRight")
                    target("External 2")
                    p.keyboard.press("ArrowLeft")
                    target("External 1.2")
                    p.keyboard.press("ArrowUp")
                    target("External 1.1")
                    p.keyboard.press("ArrowUp")
                    target("Markdown Demo")
                    sequence += [
                        "external-one-two",
                        "external-two",
                        "external-one-two",
                        "external-one",
                        "demo",
                    ]
                elif action == "pause":
                    p.keyboard.press("b")
                    expect(p.locator(".reveal.paused")).to_be_visible()
                    p.keyboard.press("b")
                    expect(p.locator(".reveal.paused")).to_have_count(0)
                    target("External 1.1")
                    sequence += ["paused", "same-slide"]
                else:
                    raise ValueError("unknown presentation action")
            if output:
                p.wait_for_function(
                    """()=>{
                    const node=document.querySelector('.slides section.present > h1,.slides section.present > h2,.slides section.present > h3');
                    if(!node)return false;
                    for(let n=node;n;n=n.parentElement)if(getComputedStyle(n).opacity<.99)return false;
                    const b=node.getBoundingClientRect();
                    return b.width>0&&b.height>0&&b.x>=0&&b.y>=0&&b.right<=innerWidth&&b.bottom<=innerHeight;
                }""",
                    timeout=4200,
                )
                p.evaluate(
                    "()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))"
                )
                p.screenshot(path=output)
            return dict(product="reveal.js", browser=browser.version, scenario=action, sequence=sequence)
        finally:
            ctx.close()
