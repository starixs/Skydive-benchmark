"""Drive named real applications only inside the throw-away Xvfb created by the lab."""

from __future__ import annotations

import hashlib
import os
import shutil
import signal
import socket
import subprocess
import time
from pathlib import Path


def need(value, message):
    if not value:
        raise ValueError(message)
    return value


def wait(test, message, timeout=6):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = test()
        if result:
            return result
        time.sleep(0.035)
    raise TimeoutError(message)


def system(*args, strict=True):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=10)
    if strict and p.returncode:
        raise RuntimeError(f"{args[0]} did not finish")
    return p.stdout.strip()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def rect(left, t, w, h):
    return tuple(round(z) for z in (left, t, w, h))


def centre(r):
    return (r[0] + r[2] // 2, r[1] + r[3] // 2)


class Apps:
    def __init__(self, root, screen):
        import pyatspi
        from Xlib import display

        self.at = pyatspi
        self.d = display.Display()
        self.xroot = self.d.screen().root
        self.W, self.H, self.scale = screen
        need(
            (self.d.screen().width_in_pixels, self.d.screen().height_in_pixels) == (self.W, self.H),
            "wrong X screen",
        )
        self.m = Path(root).resolve()
        self.home = Path(os.environ["HOME"])
        self.log = (self.home / "apps.log").open("wb")
        self.windows = {}
        self.procs = []
        self.driver = None
        self.port = free_port()
        self.slides = free_port()
        self.origin = f"http://127.0.0.1:{self.port}"
        self.cache = {}
        self.gdk = int(os.environ["GDK_SCALE"])
        self.frames = {}
        self.prev_select = {}
        self.chosen = None
        self.zoom = 100

    def start(self, *cmd, folder=None):
        p = subprocess.Popen(
            list(map(str, cmd)),
            cwd=folder or self.home,
            stdin=subprocess.DEVNULL,
            stdout=self.log,
            stderr=self.log,
            start_new_session=True,
        )
        self.procs.append(p)
        return p

    def close(self):
        if self.driver is not None:
            self.driver.quit()
        for p in reversed(self.procs):
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
        for p in self.procs:
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
        self.d.close()
        self.log.close()

    def find_apps(self):
        for row in system("wmctrl", "-l").splitlines():
            text = row.split(maxsplit=3)
            if len(text) < 4:
                continue
            xid, *_, title = text
            for name, fragment in [
                ("sheet", "LibreOffice Calc"),
                ("image", "Image Viewer ["),
                ("folder", "- Thunar"),
                ("page", "sample_quotation.pdf"),
                ("edit", "- Mousepad"),
                ("calculator", "galculator"),
                ("decoy", "Examples - Files - File Browser"),
                ("web", "Workbooks - Files - File Browser"),
            ]:
                if fragment in title:
                    self.windows[name] = xid
        return len(self.windows) == 8

    def open(self):
        from selenium.webdriver import Chrome
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service

        config = self.home / "rc.xml"
        config.write_text(
            Path("/etc/xdg/openbox/rc.xml")
            .read_text()
            .replace("<animateIconify>yes</animateIconify>", "<animateIconify>no</animateIconify>")
        )
        self.start("openbox", "--sm-disable", "--config-file", config)
        wait(lambda: "Openbox" in system("wmctrl", "-m", strict=False), "window manager", 10)
        public = self.home / "public"
        public.mkdir()
        shutil.copytree(self.m / "files", public / "Workbooks")
        shutil.copytree(self.m / "notes", public / "Examples")
        self.start(
            self.m / "filebrowser",
            "--address",
            "127.0.0.1",
            "--port",
            self.port,
            "--noauth",
            "--database",
            self.home / "office.db",
            "--root",
            public,
        )
        self.start(
            "python3", "-m", "http.server", self.slides, "--bind", "127.0.0.1", folder=self.m / "reveal"
        )
        self.start("thunar", self.m / "files")
        self.start("mousepad", self.m / "notes/files.md")
        self.start("ristretto", self.m / "images/drop-down-print-pdf.png")
        self.start("atril", self.m / "odoo-docs/sample_quotation.pdf")
        self.start(
            "libreoffice",
            "--calc",
            "--norestore",
            "--nologo",
            "--nofirststartwizard",
            "--view",
            self.m / "files/conditionalformatting.ods",
        )
        self.start("galculator")
        opts = Options()
        opts.binary_location = shutil.which("chromium")
        for option in [
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-background-networking",
            "--disable-component-update",
            "--no-proxy-server",
            "--disable-sync",
            "--disable-extensions",
            "--disable-features=Translate,MediaRouter,OptimizationHints",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--ozone-platform=x11",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost",
            "--force-device-scale-factor=" + str(self.scale),
            "--user-data-dir=" + str(self.home / "isolated"),
        ]:
            opts.add_argument(option)
        self.driver = driver = Chrome(service=Service(shutil.which("chromedriver")), options=opts)
        driver.set_page_load_timeout(22)
        driver.set_script_timeout(8)
        self.links = {
            "web": self.origin + "/files/Workbooks/",
            "deck": f"http://127.0.0.1:{self.slides}/examples/markdown.html#/",
            "detail": (self.m / "loyalty02.png").as_uri(),
        }
        self.tabs = {}
        for i, (key, url) in enumerate(self.links.items()):
            if i:
                driver.switch_to.new_window("tab")
            driver.get(url)
            self.tabs[key] = driver.current_window_handle
        for note in ["notebook.md", "workspaces.md", "interface.md", "files.md"]:
            driver.switch_to.new_window("tab")
            driver.get((self.m / "notes" / note).as_uri())
        driver.switch_to.new_window("window")
        driver.get(self.origin + "/files/Examples/")
        self.tabs["decoy"] = driver.current_window_handle
        wait(lambda: driver.title.startswith("Examples"), "other window")
        driver.switch_to.window(self.tabs["web"])
        wait(lambda: driver.title.startswith("Workbooks"), "workspace")
        wait(self.find_apps, "missing application", 25)
        for _name, xid in self.windows.items():
            system("wmctrl", "-ir", xid, "-b", "remove,maximized_vert,maximized_horz")
        wait(lambda: self.a11y("sheet") and self.a11y("image") and self.a11y("page"), "accessibility", 15)
        self.park_cursor()
        self.frames = {self.win(k).query_tree().parent.id: k for k in self.windows}
        need(len(self.frames) == 8, "unexpected window grouping")
        self.originals = self.disk()
        self.uncertain = 0

    def a11y(self, role, verbose=False):
        app, target, kind = {
            "sheet": ("soffice", "Data Bar", "page tab"),
            "image": ("ristretto", "Forward", "button"),
            "page": ("atril", "Next", "button"),
            "count": ("atril", "page-label-entry", "text"),
            "first": ("soffice", "Color Scale", "page tab"),
            "search": ("thunar", "Search for Files...", "toggle button"),
            "plus": ("galculator", "=", "toggle button"),
        }[role]
        if role in self.cache:
            return self.cache[role]

        def walk(node):
            if node is None:
                return None
            try:
                title = node.name
                what = node.getRoleName()
                if title == target and what == kind:
                    return node
                if (
                    what
                    in (
                        "paragraph",
                        "table",
                        "document spreadsheet",
                        "document web",
                        "menu",
                        "list",
                        "document text",
                    )
                    or node.childCount > 180
                ):
                    return None
                for i in range(node.childCount):
                    x = walk(node.getChildAtIndex(i))
                    if x:
                        return x
            except Exception:
                return None
            return None

        desk = self.at.Registry.getDesktop(0)
        for i in range(desk.childCount):
            obj = desk.getChildAtIndex(i)
            if obj.name == app:
                x = walk(obj)
                if x:
                    self.cache[role] = x
                    return x
        return None

    def xid(self, name):
        return self.windows[canonical(name)]

    def title(self, name):
        return system("xdotool", "getwindowname", self.xid(name))

    def front(self, name):
        xid = self.xid(name)
        system("wmctrl", "-ia", xid)
        wait(
            lambda: int(system("xdotool", "getactivewindow", strict=False) or 0) == int(xid, 0),
            "no focus " + name,
            3,
        )

    def position(self, name, left, top, width, height):
        system("wmctrl", "-ir", self.xid(name), "-e", f"0,{left},{top},{width},{height}")

    def geometry(self, name):
        window = self.d.create_resource_object("window", int(self.xid(name), 0))
        geo = window.get_geometry()
        origin = self.xroot.translate_coords(window, 0, 0)
        return (origin.x, origin.y, geo.width, geo.height)

    def park_cursor(self):
        system("xdotool", "mousemove", self.W - 2, self.H - 2)

    def click(self, x, y):
        need(0 <= x < self.W and 0 <= y < self.H, "outside screen")
        system("xdotool", "mousemove", x, y, "click", "--delay", "25", "1")

    def input(self, chord):
        system("xdotool", "key", "--clearmodifiers", chord)

    def picture(self):
        from PIL import ImageGrab

        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"])

    def active_tab(self, name):
        self.driver.switch_to.window(self.tabs[name])
        self.chosen = name
        wait(
            lambda: self.driver.execute_script("return document.visibilityState") == "visible",
            "hidden tab",
            5,
        )
        return self.driver.title

    def bounds(self, name):
        if name not in self.links:
            item = self.a11y(name)
            need(item, "native control not found: " + name)
            box = tuple(item.queryComponent().getExtents(self.at.DESKTOP_COORDS))
            delta_y = 0
            if name == "sheet":
                # Calc returns page tabs relative to the root pane without the external menu.
                p = item
                while p and p.getRoleName() != "root pane":
                    p = p.parent
                need(p, "no Calc root pane")
                delta_y = (
                    p.parent.queryComponent().getExtents(self.at.DESKTOP_COORDS)[1]
                    - p.queryComponent().getExtents(self.at.DESKTOP_COORDS)[1]
                )
            return native_box(box, self.gdk, delta_y)
        script = """const e=document.querySelector(arguments[0]);
        if(!e)return null;
        const {x,y,width,height}=e.getBoundingClientRect();
        return [screenX,screenY,outerWidth,outerHeight,innerWidth,innerHeight,devicePixelRatio,x,y,width,height];"""
        css = {"web": '[aria-label="Info"]', "deck": "button.navigate-right", "detail": "img"}[name]
        info = wait(lambda: self.driver.execute_script(script, css), "browser button " + name)
        sx, sy, ow, oh, iw, ih, s, x, y, w, h = info
        self.dimensions = info
        need(abs(s - self.scale * self.zoom / 100) < 0.012, "wrong browser DPR " + str(s))
        self.menu = False
        if name == "web" and (w < 1 or h < 1):
            info = wait(lambda: self.driver.execute_script(script, '[aria-label="More"]'), "responsive menu")
            sx, sy, ow, oh, iw, ih, s, x, y, w, h = info
            self.menu = True
        need(w > 0 and h > 0, "unavailable control " + name)
        # Browser chrome uses system DPR. Contents can have a different page zoom.
        left, top, width, height = self.geometry(name)
        side = max(0, round((width - iw * s) / 2))
        x0 = (left + side) / s
        y0 = (top + height - side) / s - ih
        if name == "detail":
            x, y, w, h = x + w * 49 / 1922, y + h * 397 / 1188, w * 105 / 1922, h * 44 / 1188
        return rect((x0 + x) * s, (y0 + y) * s, w * s, h * s)

    def state(self, name):
        if name == "sheet":
            return (
                "data-bar"
                if self.a11y("sheet").getState().contains(self.at.STATE_SELECTED)
                else (
                    "color-scale"
                    if self.a11y("first").getState().contains(self.at.STATE_SELECTED)
                    else "other"
                )
            )
        if name == "image":
            return self.title(name).split(" - Image Viewer")[0]
        if name == "page":
            return self.a11y("count").queryText().getText(0, -1)
        if name == "web":
            return self.driver.execute_script(
                'return document.querySelector(".card.floating")?.innerText||"listing"'
            )
        if name == "deck":
            return self.driver.current_url.split("#")[-1]
        if name == "detail":
            return self.driver.execute_script(
                "let i=document.images[0];return [i.naturalWidth,i.width,i.height,scrollX,scrollY]"
            )
        if name == "search":
            return self.a11y("search").getState().contains(self.at.STATE_CHECKED)
        raise ValueError(name)

    def win(self, name):
        return self.d.create_resource_object("window", int(self.xid(name), 0))

    def shape(self, win):
        geo = win.get_geometry()
        origin = self.xroot.translate_coords(win, 0, 0)
        return origin.x, origin.y, geo.width, geo.height

    def visible(self, name):
        return self.win(name).get_attributes().map_state == 2

    def minimize(self, name):
        if self.visible(name):
            system("xdotool", "windowminimize", self.xid(name))
            wait(lambda: not self.visible(name), "still on top " + name)

    def stack(self):
        return [
            (self.frames[w.id], self.shape(w))
            for w in self.xroot.query_tree().children
            if w.id in self.frames and w.get_attributes().map_state == 2
        ]

    def activate(self, name):
        self.front(name)
        wait(lambda: self.stack()[-1][0] == canonical(name), "unexpected top window")

    def aim(self, name, point):
        x, y = point
        need(0 <= x < self.W and 0 <= y < self.H, "off-screen")
        system("xdotool", "mousemove", x, y)
        self.d.sync()
        pointer = self.xroot.query_pointer()
        need(pointer.child and self.frames.get(pointer.child.id) == canonical(name), "wrong top-level client")
        need((pointer.root_x, pointer.root_y) == (x, y), "pointer did not move")

    def disk(self):
        return {
            str(file.relative_to(d)): hashlib.sha256(file.read_bytes()).hexdigest()
            for d in (self.home / "public", self.m)
            for name in (
                ("Workbooks", "Examples")
                if d == self.home / "public"
                else ("files", "images", "notes", "odoo-docs")
            )
            for file in sorted((d / name).rglob("*"))
            if file.is_file() and not file.name.startswith(".~")
        }

    def verify_files(self):
        need(self.disk() == self.originals, "unexpected change to materials")

    def zoom_page(self, name, zoom):
        self.active_tab(name)
        self.activate("web")
        s = self.driver.execute_script("return window.devicePixelRatio")
        if abs(s - self.scale * zoom / 100) > 0.01:
            self.input("ctrl+0")
            if zoom != 100:
                key = "ctrl+minus" if zoom == 80 else "ctrl+plus"
                for _ in range(2):
                    self.input(key)
            wait(
                lambda: (
                    abs(
                        self.driver.execute_script("return window.devicePixelRatio") - self.scale * zoom / 100
                    )
                    < 0.01
                ),
                "cannot set page zoom",
            )
            # Let the native browser zoom indicator expire.
            time.sleep(1.9)
        self.zoom = zoom

    def action(self, name, point):
        # Guarded, real XTEST dispatch. Never attempt a point on a different client.
        self.aim(name, point)
        if name in self.links:
            need(self.driver.current_window_handle == self.tabs[name], "wrong tab")
        time.sleep(0.055)
        system("xdotool", "mousedown", "1", "sleep", "0.048", "mouseup", "1")
        need(
            int(system("xdotool", "getactivewindow"), 0) == int(self.xid(name), 0), "wrong focus after click"
        )

    def reset(self, name):
        self.park_cursor()
        if name in ("web", "detail"):
            self.driver.get(self.links[name])
        else:
            self.input(
                {
                    "image": "Left",
                    "page": "ctrl+Home",
                    "deck": "Left",
                    "search": "Escape",
                    "sheet": "ctrl+Page_Up",
                }[name]
            )
        if name == "detail":
            wait(
                lambda: self.driver.execute_script(
                    "return document.readyState=='complete' && !!document.images[0]?.naturalWidth"
                ),
                "waiting for PNG",
            )
        if name == "web":
            wait(
                lambda: (
                    self.driver.title.startswith("Workbooks")
                    and self.driver.execute_script("return !!document.querySelector(`[aria-label=Info]`)")
                ),
                "listing",
            )
        wait(lambda: initial(name, self.state(name)), "cannot restore " + name)
        if name == "deck":
            wait(
                lambda: self.driver.execute_script(
                    'return !Reveal.isOverview() && !Reveal.isPaused() && !!document.querySelector(".navigate-right.enabled")'
                ),
                "slide control",
            )
        self.verify_files()


def native_box(box, gdk, menu_offset):
    x, y, w, h = box
    need(gdk in (1, 2) and 0 <= menu_offset <= 96, "invalid scale or menu offset")
    return tuple(v * gdk for v in (x, y + menu_offset, w, h))


def canonical(name):
    return {"deck": "web", "detail": "web", "search": "folder"}.get(name, name)


def initial(name, value):
    if name == "detail":
        return value[0] == 1922 and 0 < value[1] < 1922 and value[3:] == [0, 0]
    return (
        value
        == {
            "web": "listing",
            "deck": "/",
            "sheet": "color-scale",
            "search": False,
            "page": "1",
            "image": "drop-down-print-pdf.png",
        }[name]
    )


def reached(name, value):
    if name == "detail":
        return value[:3] == [1922, 1922, 1188]
    if name == "web":
        return all(
            line in value.splitlines()
            for line in ("Display Name: Workbooks", "Number of files: 7", "Number of directories: 0")
        )
    return (
        value
        == {
            "deck": "/1",
            "sheet": "data-bar",
            "search": True,
            "page": "2",
            "image": "example-voc-header.png",
        }[name]
    )


def facts(name, value):
    if name == "web" and value != "listing":
        need(reached(name, value), "folder info")
        return [
            v
            for v in value.splitlines()
            if v.startswith(("Display Name:", "Number of files:", "Number of directories:"))
        ]
    return value
