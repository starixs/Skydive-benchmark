"""Measure installed local StarDive components using independent, live product observations."""

import asyncio
from concurrent.futures import ThreadPoolExecutor

from ..encoding import require
from . import jupyter
from .workspaces import file_browser, fingerprint, mode_of


def guard(browser, binary, seed):
    """Use the real read-only precheck. The browser, not an OS client, binds the input."""
    from freefall.brain.loop import global_shortcut
    from freefall.commands import parse_line
    from freefall.instant import match, plan
    from freefall.stardive.readonly_guard import evaluate_readonly_dispatch

    with file_browser(binary, seed, 1) as (front, folder), file_browser(binary, seed, 2) as (back, other):
        context = browser.new_context(viewport={"width": 1050, "height": 720}, service_workers="block")
        try:
            active = context.new_page()
            active.goto(front)
            active.get_by_role("button", name="pivot.ods", exact=True).wait_for()
            page = context.new_page()
            page.goto(back)
            button = page.get_by_role("button", name="Switch view", exact=True)
            page.get_by_role("button", name="pivot.ods", exact=True).wait_for()
            listing = page.locator("#listing")
            original = (fingerprint(folder), fingerprint(other))
            active.bring_to_front()
            active.get_by_role("button", name="pivot.ods", exact=True).click()

            def selection():
                return (
                    active.url,
                    active.locator("#listing").get_attribute("class"),
                    active.locator(
                        "#listing [aria-selected=true] .name,#listing .active .name"
                    ).all_text_contents(),
                    active.get_by_role("button", name="Download", exact=True).inner_text(),
                )

            left = selection()
            require(left[2] == ["pivot.ods"], "foreground selection is missing")
            initial = mode_of(listing.get_attribute("class"))
            button.click(trial=True)
            box = button.bounding_box()
            point = tuple(int(box[k] + box[s] / 2) for k, s in [("x", "width"), ("y", "height")])
            intent = match("click", app="Google Chrome", platform="macos")
            (action,) = plan(intent, 1050, 720, point)
            cmd = parse_line(action, width=1050, height=720)
            require(
                cmd.verb == "click" and action == f"click {point[0]} {point[1]}", "no local click decision"
            )
            blocked = evaluate_readonly_dispatch(cmd.verb, readonly=True)
            require(
                blocked.blocked
                and blocked.receipt == "blocked_readonly"
                and blocked.wire_readonly_mode is True,
                "read-only command would have run",
            )
            require(
                mode_of(listing.get_attribute("class")) == initial and selection() == left,
                "read-only state changed",
            )
            checked = []
            for platform, chord in (("macos", "cmd+tab"), ("windows", "alt+tab")):
                shortcut = parse_line("press " + chord, width=1050, height=720)
                require(
                    global_shortcut(shortcut, platform) and not global_shortcut(cmd, platform),
                    "background policy mismatch",
                )
                checked.append(platform)
            permitted = evaluate_readonly_dispatch(cmd.verb, readonly=False)
            require(not permitted.blocked and permitted.control == "continue", "bound click declined")
            require(page.url == back and active.url == front, "wrong binding")
            awaiter = "m=>{let v=document.querySelector('#listing').classList;return m==='list'?!v.contains('list'):m==='gallery'?!v.contains('gallery'):(v.contains('gallery')||v.contains('list'))}"
            require(
                button.evaluate("(n,p)=>n.contains(document.elementFromPoint(...p))", list(point)),
                "hit geometry changed",
            )
            page.mouse.click(*point)

            page.wait_for_function(awaiter, arg=initial, timeout=4500)
            final = mode_of(listing.get_attribute("class"))
            require(
                selection() == left and final != initial and page.url == back,
                "unrelated page, selection or location changed",
            )
            require(original == (fingerprint(folder), fingerprint(other)), "files changed")
            return dict(
                product="StarDive + File Browser",
                scenario="guard",
                browser=browser.version,
                block=blocked.receipt,
                blocked_inputs=1,
                readonly_dispatches=0,
                policy_platforms=checked,
                bound_dispatches=1,
                before=initial,
                after=final,
                other_selection_preserved=True,
                files_intact=True,
            )
        finally:
            context.close()


def decisions(browser, python, source):
    """Use actual Jupyter tab identity. Do not feed text or DOM to a paid service."""
    from freefall.decide import base
    from freefall.decide.local import LocalDecider
    from freefall.decide.surfaces import SurfaceComparison
    from playwright.sync_api import expect

    with jupyter.server(python) as (url, work, key), ThreadPoolExecutor(max_workers=1) as pool:
        folder = jupyter.setup(source, work)
        ctx, p = jupyter.session(browser, url, key, folder)
        try:
            first = "files.md"
            second = "code_script.py"
            decider = LocalDecider()

            def observe(hypothesis):
                active = p.get_by_role("main").get_by_role("tab", selected=True)
                expect(active).to_have_count(1)
                current = active.inner_text().strip()

                def ask(q):
                    evidence = SurfaceComparison(q.name, hypothesis, current)
                    return (
                        pool.submit(asyncio.run, decider.decide([q], state={"surface_comparison": evidence}))
                        .result(timeout=4)[0]
                        .probability
                    )

                return dict(
                    expected=hypothesis,
                    actual=current,
                    done=ask(base.step_done()),
                    replan=ask(base.needs_replan()),
                )

            jupyter.open_item(p, first)
            before = observe(first)
            jupyter.open_item(p, second)
            changed = observe(first)
            now = observe(second)
            require(
                before["actual"] == first and changed["actual"] == now["actual"] == second,
                "unverified selection",
            )
            for item in (before, changed, now):
                same = item["expected"] == item["actual"]
                require(
                    item["done"] == (0.95 if same else 0.05) and item["replan"] == (0.05 if same else 0.95),
                    "local decision contradicts actual tab",
                )
            return dict(
                product="StarDive + JupyterLab",
                scenario="decisions",
                observations=[before, changed, now],
                browser=browser.version,
            )
        finally:
            ctx.close()
