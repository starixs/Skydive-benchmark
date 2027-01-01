"""Check File Browser downloads, settings and reconnection against untouched native data."""

import hashlib
import tempfile
import zipfile
from pathlib import Path

from ..encoding import hash_object, require
from .workspaces import file_browser, fingerprint


def exercise(browser, binary, seed, action, proof=None):
    from playwright.sync_api import Error, expect

    with file_browser(binary, seed, 1) as (entry, root):
        ctx = browser.new_context(
            viewport={"width": 1180, "height": 810}, service_workers="block", accept_downloads=True
        )
        try:
            p = ctx.new_page()
            p.set_default_timeout(7500)
            p.goto(entry, wait_until="domcontentloaded")
            checks = []

            def btn(name):
                return p.get_by_role("button", name=name, exact=True)

            def verify_listing():
                for file in initial:
                    expect(btn(file)).to_be_visible()
                require(p.url == entry and fingerprint(root) == initial, "workspace or bytes changed")

            initial = fingerprint(root)
            verify_listing()
            if action == "archive":
                btn("pivot.ods").click()
                p.keyboard.press("Control+a")
                expect(btn("Download")).to_contain_text("7")
                btn("Download").click()
                with p.expect_download() as selection:
                    btn("zip").click()
                with tempfile.TemporaryDirectory(prefix="sd-zip-") as tmp:
                    dest = Path(tmp) / "files.zip"
                    selection.value.save_as(dest)
                    with zipfile.ZipFile(dest) as archive:
                        require(
                            len(archive.namelist()) == len(initial)
                            and set(archive.namelist()) == set(initial),
                            "archive membership incomplete",
                        )
                        for name, digest in initial.items():
                            require(
                                archive.getinfo(name).file_size == (root / name).stat().st_size
                                and hashlib.sha256(archive.read(name)).hexdigest() == digest,
                                "archive content changed",
                            )
                checks += ["selection-seven", "archive-seven", "contents-identical"]
                verify_listing()
            elif action == "reconnect":
                ctx.set_offline(True)
                try:
                    # A hard reload with a fresh navigation URL must really fail.
                    p.goto(entry + "?offline-check", wait_until="domcontentloaded")
                except Error as ex:
                    require("ERR_INTERNET_DISCONNECTED" in str(ex), "failure unrelated to lost connectivity")
                    checks.append("offline-request-failed")
                else:
                    raise ValueError("never observed the outage")
                finally:
                    ctx.set_offline(False)
                response = p.goto(entry, wait_until="domcontentloaded")
                require(response is not None and response.status == 200, "did not recover")
                verify_listing()
                checks += ["original-location", "all-files-readable"]
            elif action in ("preference", "locale"):

                def profile():
                    btn("Settings").click()
                    p.get_by_role("link", name="Profile Settings", exact=True).click()
                    expect(btn("Update")).to_be_visible()

                profile()
                if action == "preference":

                    def date_control():
                        return p.locator("p").filter(has_text="Set exact date format").get_by_role("checkbox")

                    expect(date_control()).not_to_be_checked()
                    date_control().check()
                    with p.expect_response(
                        lambda r: r.request.method == "PUT" and "/api/users/" in r.url
                    ) as saving:
                        btn("Update").click()
                    require(saving.value.ok, "settings change rejected")
                    p.reload()
                    expect(date_control()).to_be_checked()
                    checks.append("persisted-after-reload")
                    date_control().uncheck()
                    with p.expect_response(
                        lambda r: r.request.method == "PUT" and "/api/users/" in r.url
                    ) as reverting:
                        btn("Update").click()
                    require(reverting.value.ok, "restore rejected")
                    p.reload()
                    expect(date_control()).not_to_be_checked()
                    checks.append("setting-restored")
                else:
                    p.get_by_role("combobox").first.select_option(label="中文 (简体)")
                    with p.expect_response(
                        lambda r: r.request.method == "PUT" and "/api/users/" in r.url
                    ) as saving:
                        btn("Update").click()
                    require(saving.value.ok, "language update rejected")
                    p.reload()
                    expect(p.get_by_role("combobox").first.locator("option:checked")).to_have_text(
                        "中文 (简体)"
                    )
                    expect(p.get_by_role("main")).to_contain_text("语言")
                    checks += ["language-persisted", "translated-control"]
            else:
                raise ValueError("unknown File Browser exercise")
            require(fingerprint(root) == initial, "workspace changed unexpectedly")
            if proof:
                p.screenshot(path=proof)
            return dict(
                product="File Browser",
                scenario=action,
                checks=checks,
                files=len(initial),
                source=hash_object(initial),
                browser=browser.version,
            )
        finally:
            ctx.close()
