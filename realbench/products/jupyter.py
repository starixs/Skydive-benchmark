"""JupyterLab user-guide workflows in a dedicated instance, using the real DOM and server files."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
import uuid
from pathlib import Path


@contextlib.contextmanager
def server(python):
    """Launch the upstream product, bound to loopback and its own temporary HOME."""
    with tempfile.TemporaryDirectory(prefix="sd-jupyter-") as tmp:
        root = Path(tmp).resolve()
        work = root / "documents"
        work.mkdir()
        secret = secrets.token_hex(24)
        setting = root / "jupyter.py"
        setting.write_text(
            "c=get_config()\nc.ServerApp.allow_remote_access=False\nc.ServerApp.open_browser=False\n"
            "c.ServerApp.port_retries=0\nc.ServerApp.terminals_enabled=False\n"
            "c.ServerApp.root_dir=" + repr(str(work)) + "\nc.IdentityProvider.token=" + repr(secret) + "\n"
            'c.LabApp.extension_manager="readonly"\n',
            encoding="utf-8",
        )
        setting.chmod(0o600)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        py = str(Path(python).absolute())
        env = {k: os.environ[k] for k in ("LANG", "PATH", "SYSTEMROOT") if k in os.environ}
        env.update(
            PATH=str(Path(py).parent) + os.pathsep + env.get("PATH", ""),
            HOME=tmp,
            USERPROFILE=tmp,
            TMPDIR=tmp,
            USER="lab",
        )
        proc = subprocess.Popen(
            [
                py,
                "-m",
                "jupyterlab",
                "--config=" + str(setting),
                "--ip=127.0.0.1",
                "--port=" + str(port),
                "--no-browser",
            ],
            cwd=tmp,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            deadline = time.monotonic() + 55
            while proc.poll() is None and time.monotonic() < deadline:
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("isolated JupyterLab did not start")
            yield f"http://127.0.0.1:{port}", work, secret
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def setup(src, work):
    folder = work / ("lab-" + uuid.uuid4().hex[:12])
    folder.mkdir()
    for name in ("code_script.py", "code_notebook.ipynb", "markdown_notebook.ipynb"):
        shutil.copyfile(src / "galata/test/jupyterlab/notebooks" / name, folder / name)
    for name in ("files.md", "interface.md", "toc.md"):
        shutil.copyfile(src / "docs/source/user" / name, folder / name)
    return folder


def session(browser, url, key, folder):

    ctx = browser.new_context(
        viewport={"width": 1420, "height": 900}, service_workers="block", accept_downloads=True
    )
    ctx.route(re.compile(r"^https?://(?!" + re.escape(url.split("//", 1)[1]) + "/)"), lambda r: r.abort())
    p = ctx.new_page()
    p.set_default_timeout(9000)
    p.goto(url + "/lab/workspaces/" + uuid.uuid4().hex[:14], wait_until="domcontentloaded")
    if "/login" in p.url:
        p.locator("#password_input").fill(key)
        p.locator('button[type="submit"],input[type="submit"]').first.click()
    file(p, folder.name).dblclick(timeout=25000)
    file(p, "files.md").wait_for()
    return ctx, p


def file(p, name):
    return p.locator(".jp-DirListing-itemText").get_by_text(name, exact=True).first


def open_item(p, name):
    file(p, name).dblclick()
    p.get_by_role("tabpanel", name=name, exact=True).wait_for()


def menu(p, group, item):
    p.get_by_role("menuitem", name=group, exact=True).first.click()
    p.locator(".lm-Menu-itemLabel").get_by_text(item, exact=True).first.click()


def read_file(page, path, check):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            if check(path):
                return
        except (OSError, ValueError):
            pass
        # Keep the Playwright dispatcher active while an intercepted local PUT completes.
        page.wait_for_timeout(50)
    raise ValueError("saved file does not match the requested state")


def exercise(browser, src, url, work, key, action, proof=None):
    """A selected exercise can be run independently. No generated interface or injected DOM."""
    from playwright.sync_api import expect

    folder = setup(src, work)
    original = sha(folder / "code_script.py")
    ctx, p = session(browser, url, key, folder)
    extra = None
    marks = []

    def checked(m):
        marks.append(m)

    try:
        app = p.locator("#jp-main-dock-panel")
        expect(app).to_be_visible()
        if action == "launcher":
            p.get_by_role("button", name="New Launcher", exact=True).click()
            p.get_by_text("Text File", exact=True).last.click()
            p.get_by_role("main").get_by_text("untitled.txt", exact=True).first.wait_for()
            read_file(p, folder / "untitled.txt", lambda f: f.is_file() and f.stat().st_size == 0)
            checked("new_text_file_on_disk")
        elif action == "filter":
            p.get_by_role("button", name="Toggle File Filter").click()
            field = p.locator(".jp-FileBrowser .jp-FilterBox input, .jp-FileBrowser input[type=search]").first
            field.fill("script")
            expect(file(p, "code_script.py")).to_be_visible()
            expect(file(p, "code_notebook.ipynb")).not_to_be_visible()
            checked("only_matching_filename")
            field.fill("")
            expect(file(p, "code_notebook.ipynb")).to_be_visible()
            checked("filter_cleared")
        elif action == "download":
            file(p, "files.md").click(button="right")
            with p.expect_download() as selected:
                p.get_by_text("Download", exact=True).last.click()
            target = folder / "received.md"
            selected.value.save_as(target)
            if sha(target) != sha(folder / "files.md"):
                raise ValueError("downloaded file mismatch")
            checked("download_bytes_match")
        elif action == "upload":
            source = src / "docs/source/user/workspaces.md"
            with p.expect_file_chooser() as picker:
                p.get_by_role("button", name="Upload Files").click()
            picker.value.set_files(str(source.resolve()))
            expect(file(p, source.name)).to_be_visible()
            read_file(p, folder / source.name, lambda f: sha(f) == sha(source))
            checked("uploaded_file_matches_original")
        elif action == "rename":
            file(p, "code_script.py").click(button="right")
            p.get_by_text("Rename", exact=True).last.click()
            field = p.locator(".jp-DirListing-editor, .jp-DirListing input").first
            field.fill("review.py")
            field.press("Enter")
            expect(file(p, "review.py")).to_be_visible()
            read_file(p, folder / "review.py", lambda f: sha(f) == original)
            if (folder / "code_script.py").exists():
                raise ValueError("old path still present")
            checked("rename_preserves_bytes")
        elif action in ("comment", "delete-line", "undo", "peer"):
            open_item(p, "code_script.py")
            editor = p.locator(".cm-content:visible").first
            editor.click()
            modifier = "Meta" if p.evaluate("navigator.platform").startswith("Mac") else "Control"
            p.keyboard.press(modifier + "+Home")
            code = folder / "code_script.py"
            body = code.read_text()
            if action == "delete-line":
                p.keyboard.press("Shift+ArrowDown")
                p.keyboard.press("Backspace")
                expected = body.split("\n", 1)[1]
            else:
                p.keyboard.press(modifier + "+/")
                expected = "# " + body
            expect(editor).to_contain_text(expected.splitlines()[0])
            checked("new_text_visible")
            if action == "undo":
                p.keyboard.press(modifier + "+z")
                expected = body
            p.keyboard.press(modifier + "+s")
            read_file(p, code, lambda f: f.read_text() == expected)
            checked("file_reopened_identical_to_expected")
            if action == "peer":
                extra, p2 = session(browser, url, key, folder)
                open_item(p2, "code_script.py")
                expect(p2.locator(".cm-content:visible").first).to_contain_text(expected.splitlines()[0])
                checked("separate_client_reads_new_version")
                p = p2
        elif action == "tabs":
            open_item(p, "files.md")
            open_item(p, "code_script.py")
            p.get_by_role("tab", name="files.md", exact=True).click()
            expect(p.get_by_role("tab", name="code_script.py", exact=True)).not_to_have_attribute(
                "aria-selected", "true"
            )
            expect(p.get_by_role("tab", name="files.md", exact=True)).to_have_attribute(
                "aria-selected", "true"
            )
            checked("active_tab_matches")
            p.get_by_role("tab", name="code_script.py", exact=True).click()
            expect(p.get_by_role("tab", name="code_script.py", exact=True)).to_have_attribute(
                "aria-selected", "true"
            )
            if sha(folder / "code_script.py") != original:
                raise ValueError("unexpected edit")
            checked("switch_back_unchanged")
        elif action == "sidebar":
            p.get_by_role("tab", name="Running Terminals and Kernels").click()
            expect(file(p, "files.md")).not_to_be_visible()
            p.get_by_role("tab", name=re.compile("File Browser")).first.click()
            expect(file(p, "files.md")).to_be_visible()
            checked("running_sidebar_then_files")
        elif action == "palette":
            menu(p, "View", "Activate Command Palette")
            box = p.locator(".lm-CommandPalette-input").first
            expect(box).to_be_focused()
            box.fill("Settings Editor")
            expect(p.locator(".lm-CommandPalette-itemLabel").first).to_contain_text("Settings")
            checked("command_found")
            box.press("Escape")
            expect(box).not_to_be_visible()
            checked("palette_dismissed")
        elif action == "help":
            p.get_by_text("Show Contextual Help", exact=True).first.click()
            p.get_by_role("tab", name="Contextual Help").first.wait_for()
            checked("contextual_help_open")
        elif action == "toc":
            open_item(p, "interface.md")
            p.get_by_role("tab", name="Table of Contents", exact=True).click()
            nav = p.locator(".jp-TableOfContents").first
            expect(nav).to_contain_text("Main Work Area")
            nav.get_by_text("Main Work Area", exact=True).click()
            expect(p.locator(".cm-content:visible").first).to_contain_text("Main Work Area")
            checked("heading_and_destination_match")
        elif action == "settings":
            menu(p, "Settings", "Settings Editor")
            panel = p.get_by_role("tabpanel", name="Settings", exact=True)
            expect(panel).to_be_visible()
            panel.get_by_role("searchbox").first.fill("font size")
            expect(panel).to_contain_text(re.compile("font size", re.I))
            checked("font_size_control_visible")
        elif action in {"run", "add-cell", "duplicate-cell", "markdown-cell", "status"}:
            name = "code_notebook.ipynb"
            open_item(p, name)
            cells = p.locator(".jp-Notebook:visible .jp-Cell")
            expect(cells).to_have_count(1)
            fresh = p.get_by_role("button", name="Select", exact=True)
            chooser = p.get_by_role("dialog")
            try:
                fresh.wait_for(timeout=1500)
                fresh.click()
            except Exception:
                if chooser.count() and chooser.first.is_visible():
                    raise
            if action == "status":
                p.get_by_role("button", name="Cell 1/1", exact=True).click()
                p.get_by_role("spinbutton", name=re.compile("Go to cell number")).wait_for(timeout=3500)
                checked("go_to_cell_open")
            elif action == "run":
                p.get_by_role("button", name=re.compile("Run this cell and advance")).click()
                expect(p.locator(".jp-OutputArea-output").first).to_contain_text("True", timeout=22000)
                checked("kernel_computed_true")
            elif action == "duplicate-cell":
                cells.first.hover()
                p.get_by_role("button", name=re.compile("Create a duplicate")).first.click()
                expect(cells).to_have_count(2)
                checked("second_cell_present")
            else:
                p.get_by_role("button", name=re.compile("Insert a cell below")).first.click()
                expect(cells).to_have_count(2)
                checked("second_cell_present")
                if action == "markdown-cell":
                    p.get_by_role("combobox", name="Cell type").select_option(label="Markdown")
                    expect(cells.last).to_have_class(re.compile("jp-MarkdownCell"))
                    checked("markdown_type_active")
            if action != "status":
                p.get_by_role("button", name=re.compile("Save and create checkpoint")).click()

                def saved(path):
                    same = json.loads(path.read_text())["cells"]
                    if action == "run":
                        return "True" in str(same[0].get("outputs", []))
                    if len(same) != 2:
                        return False
                    if action == "duplicate-cell":
                        return same[0]["source"] == same[1]["source"] and bool(same[0]["source"])
                    return not same[1]["source"] and same[1]["cell_type"] == (
                        "markdown" if action == "markdown-cell" else "code"
                    )

                read_file(p, folder / name, saved)
                checked("notebook_reopened_from_disk")
        else:
            raise ValueError("unknown JupyterLab activity")
        if proof:
            p.screenshot(path=str(proof), timeout=6000)
        return dict(product="JupyterLab", scenario=action, checks=marks, browser=browser.version)
    finally:
        if extra:
            extra.close()
        ctx.close()
