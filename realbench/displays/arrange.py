"""Arrange real application windows, measure occlusion from the server and dispatch a guarded reference click."""

from __future__ import annotations

import math
import time

from .native import canonical, centre, facts, initial, need, reached, wait

SHIFT = {"relocate", "intrude", "shrink"}
REVEAL = {"sliver", "covered", "buried", "switch", "intrude"}


def contains(box, point):
    left, t, w, h = box
    return left <= point[0] < left + w and t <= point[1] < t + h


def fraction(box, masks):
    """Exact visible area of an axis-aligned target under a union of opaque rectangles."""
    left, top, w, h = box
    need(w > 0 and h > 0, "empty target")
    cuts = {left, left + w}
    for x, _, rw, _ in masks:
        cuts.update(v for v in (x, x + rw) if left < v < left + w)
    area = 0
    xs = sorted(cuts)
    for a, b in zip(xs, xs[1:], strict=False):
        cursor = top
        spans = sorted(
            (y, y + rh) for x, y, rw, rh in masks if x <= a < x + rw and y < top + h and y + rh > top
        )
        for c, d in spans:
            if c > cursor:
                area += (c - cursor) * (b - a)
            cursor = max(d, cursor)
        area += max(0, top + h - cursor) * (b - a)
    return round(area / (w * h), 6)


def exposure(stack, window, box, client, hidden=False):
    if hidden:
        return [0.0, 0.0]
    idx = next(i for i, v in enumerate(stack) if v[0] == window)
    masks = [v[1] for v in stack[idx + 1 :]]
    return [fraction(box, masks), fraction(client, masks)]


def plan(a, name, layout):
    """Decide sizes in raster pixels. The WM may enlarge a small request, so always re-read."""
    w, h = a.W, a.H
    dp = a.scale if name in a.links else a.gdk
    v = layout["id"]
    # A large image that already fits the viewport cannot be toggled to 1:1 by a click.
    minw = {"web": 514, "deck": 530, "detail": 530, "sheet": 675, "image": 625, "search": 502, "page": 570}[
        name
    ]
    xmin = min(w - 14, round(minw * dp))
    ymin = min(h - 42, round((465 if name in ("sheet", "detail") else 402) * dp))
    xn, yn = {
        "alone": (0.9, 0.91),
        "dual": (0.5, 0.92),
        "above": (0.88, 0.48),
        "quad": (0.5, 0.48),
        "dense": (0.33, 0.48),
        "cascade": (0.48, 0.53),
        "corner": (0.32, 0.43),
        "twin": (0.46, 0.67),
        "shrink": (0.77, 0.81),
        "relocate": (0.48, 0.59),
        "intrude": (0.54, 0.62),
    }.get(v, (0.61, 0.7))
    width = max(xmin, int(w * xn) - 12)
    height = max(ymin, int(h * yn) - 34)
    if name == "detail":
        height = min(height, round(935 * dp))
    px, py = {
        "dual": (0, 0.45),
        "above": (0.4, 1),
        "quad": (1, 0),
        "dense": (0.5, 1),
        "cascade": (0.45, 0.58),
        "corner": (1, 1),
        "twin": (0, 0.18),
        "shrink": (0, 0),
        "relocate": (0, 0),
        "intrude": (0.06, 0.14),
    }.get(v, (0.48, 0.46))
    x = round(5 + (w - width - 12) * px)
    y = round(3 + (h - height - 37) * py)
    if v == "twin" and name not in a.links:
        y = h - height - 31
    return x, y, width, height


def tiles(a, name, layout, target):
    w, h = a.W, a.H
    x, y, cw, ch = target
    m = layout["id"]
    me = canonical(name)
    other = [s for s in ["sheet", "image", "page", "folder", "web", "calculator", "edit", "decoy"] if s != me]
    if m in ("dual", "twin"):
        other = ["decoy"] + [s for s in other if s != "decoy"]
    if m == "above":
        other = ["edit"] + [s for s in other if s != "edit"]
    if m in ("quad", "dense"):
        other = ["edit", "decoy"] + [s for s in other if s not in ("edit", "decoy")]
    chosen = other[: layout["apps"] - 1]
    for k in other:
        if k not in chosen:
            a.minimize(k)
    areas = {}
    if m == "dual":
        areas[chosen[0]] = (x + cw + 6, y, max(200, w - cw - 19), ch)
    elif m == "above":
        areas[chosen[0]] = (x, 0, cw, max(135, y - 29))
    elif m in ("quad", "dense"):
        n = 2 if m == "quad" else 3
        cells = [(i, j) for j in range(2) for i in range(n) if (i, j) != ((1, 0) if n == 2 else (1, 1))]
        for k, (i, j) in zip(chosen, cells, strict=False):
            areas[k] = (int(i * w / n) + 2, int(j * h / 2) + 2, w // n - 8, h // 2 - 32)
    else:
        for i, k in enumerate(chosen):
            if m == "cascade":
                areas[k] = (int(0.07 * i * w), int(0.062 * i * h), int(0.47 * w), int(0.55 * h))
            else:
                # Different genuine UI textures and sizes, reproducible from the layout and application.
                dx, dy, dw, dh = [
                    (0.00, 0.01, 0.45, 0.5),
                    (0.46, 0.04, 0.39, 0.47),
                    (0.07, 0.53, 0.39, 0.42),
                    (0.65, 0.48, 0.35, 0.49),
                    (0.25, 0.25, 0.48, 0.49),
                    (0.78, 0.01, 0.21, 0.37),
                    (0.55, 0.62, 0.38, 0.35),
                ][i]
                offset = (sum(map(ord, m)) + sum(map(ord, name)) + i) % 11
                areas[k] = (int(max(0.0, dx - 0.006 * offset) * w), int(dy * h), int(dw * w), int(dh * h))
        if m == "twin":
            # Put the genuine sibling and its matching icons in front of all distractors.
            # A mapped but entirely hidden lookalike is not a useful disambiguation exercise.
            if name in a.links:
                areas["decoy"] = (x + cw + 5, y, max(440, w - cw - 14), ch)
                chosen = [k for k in chosen if k != "decoy"] + ["decoy"]
            else:
                a.active_tab("web")
                areas["web"] = (3, 3, w // 2 - 6, int(0.64 * h))
                areas["decoy"] = (w // 2 + 1, 3, w // 2 - 6, int(0.64 * h))
                chosen = [k for k in chosen if k not in ("web", "decoy")] + ["web", "decoy"]
    for k in chosen:
        if not a.visible(k):
            a.activate(k)
        a.position(k, *areas[k])
        a.activate(k)
    if not a.visible(name):
        a.activate(name)
    a.position(name, *target)
    a.activate(name)
    a.park_cursor()
    time.sleep(0.34)


def obstruct(a, mode, box, client):
    """Real Mousepad frame near or over the control. No synthetic occlusion masks are drawn."""
    x, y, w, h = client
    gx, gy = centre(box)
    if mode == "buried":
        left = max(0, x - 8)
        top = max(0, y - 25)
        width = min(a.W - 2, w + 16)
        height = min(a.H - 28, h + 36)
    elif mode == "behind":
        width = max(255, round(w * 0.38))
        height = round(h * 0.76)
        left = x if gx > x + w / 2 else x + w - width
        top = max(1, y - 12)
    else:
        width = max(round(w * 0.48), 270)
        height = max(round(h * 0.45), 190)
        top = min(a.H - height - 36, max(1, gy - height // 2))
        left = (
            (gx if gx < a.W / 2 else gx - width)
            if mode == "sliver"
            else min(a.W - width - 5, max(1, gx - width // 2))
        )
    a.position("edit", max(0, left), max(0, top), width, height)
    a.activate("edit")
    time.sleep(0.085)


def presentation(a):
    return a.driver.execute_script("""
        return {scroll:Reveal.isScrollView(), width:Reveal.getComputedSlideSize().presentationWidth,
            threshold:Reveal.getConfig().scrollActivationWidth,
            arrow:document.querySelector("button.navigate-right").getBoundingClientRect().width,
            dpr:devicePixelRatio}
    """)


def restore_slides(a, layout, measure, capture):
    # A narrow viewport can cause the original deck to change to scroll navigation.
    # Capture that transition. Clicking the previous arrow location is not a fallback.
    need(
        layout["id"] in ("dense", "corner")
        and measure["width"] <= measure["threshold"]
        and not measure["arrow"],
        "unexpected slide mode",
    )
    left, top, w, h = client = a.geometry("deck")
    initial_frame = capture("before", None, a.stack(), client, False)
    initial_frame["presentation"] = measure
    gap = measure["threshold"] - measure["width"]
    adjust = math.ceil(max(32, gap + 16) * measure["dpr"])
    need(left >= adjust, "insufficient room to restore the original controls")
    a.position("deck", left - adjust, top, w + adjust, h)
    wait(
        lambda: not presentation(a)["scroll"] and presentation(a)["arrow"] > 0, "native arrow did not return"
    )
    time.sleep(0.24)
    current = presentation(a)
    need(
        a.state("deck") == "/"
        and current["width"] > current["threshold"]
        and current["dpr"] == measure["dpr"],
        "wrong slide or display",
    )
    new = capture("reveal", a.bounds("deck"), a.stack(), a.geometry("deck"), False)
    new["presentation"] = current
    return None, initial_frame, new


def scene(a, name, layout, capture):
    v = layout["id"]
    target = plan(a, name, layout)
    if name in a.links and a.chosen != name:
        a.active_tab(name)
    tiles(a, name, layout, target)
    if name == "detail":
        a.driver.get(a.links[name])
        wait(
            lambda: a.driver.execute_script(
                'return document.readyState=="complete" && !!document.images[0]?.naturalWidth'
            ),
            "PNG",
        )
    wait(lambda: initial(name, a.state(name)), "bad initial state " + name)
    if name == "deck":
        current = presentation(a)
        if current["scroll"]:
            return restore_slides(a, layout, current, capture)
    box = a.bounds(name)
    client = a.geometry(name)
    need(
        contains((0, 0, a.W, a.H), centre(box)) and contains(client, centre(box)),
        f"missing initial control {box} {client}",
    )
    first = None
    if v in SHIFT:
        first = capture("prior", box, a.stack(), client, False)
        if v == "relocate":
            a.position(name, a.W - client[2] - 10, a.H - client[3] - 33, client[2], client[3])
        elif v == "shrink":
            w = max(round(683 * a.gdk), int(target[2] * 0.62))
            h = max(round(454 * a.gdk), int(target[3] * 0.64))
            a.position(name, a.W - w - 12, a.H - h - 35, w, h)
        if v != "intrude":
            time.sleep(0.26)
            box = a.bounds(name)
            client = a.geometry(name)
            need(not contains(box, centre(first["box"])), "stale point still matches new control")
    if v in ("behind", "covered", "sliver", "intrude", "buried"):
        obstruct(a, v, box, client)
    if v == "switch":
        if name in a.links:
            a.active_tab("deck" if name == "web" else "web")
        else:
            a.minimize(name)
        time.sleep(0.19)
    stack = a.stack()
    need(
        len(stack) == layout["apps"] - int(v == "switch" and name not in a.links),
        "wrong number of mapped windows",
    )
    main = capture("before", box, stack, client, v == "switch")
    area, body = main["visible"]
    if v in ("covered", "intrude"):
        need(area == 0 and body > 0, "expected hidden control only")
    elif v == "sliver":
        need(0 < area < 1, "control not partially hidden")
    elif v == "behind":
        need(area == 1 and 0 < body < 1, "expected exposed control in partially covered window")
    elif v in ("switch", "buried"):
        need(body == 0, "window should be hidden")
    else:
        need(area == 1, "unexpected occlusion")
    clear = None
    if v in REVEAL:
        if v == "switch" and name in a.links:
            a.active_tab(name)
        a.activate(name)
        time.sleep(0.15)
        box = a.bounds(name)
        client = a.geometry(name)
        clear = capture("reveal", box, a.stack(), client, False)
        need(clear["visible"][0] == 1, "failed to uncover")
    return first, main, clear


def operate(a, name, ob):
    box = ob["box"]
    point = centre(box)
    need(
        box == a.bounds(name) and initial(name, a.state(name)), f"control drift {name} {box} {a.bounds(name)}"
    )
    path = [point]
    prior = facts(name, a.state(name))
    is_more = name == "web" and a.menu
    a.action(name, point)
    if is_more:
        time.sleep(0.29)
        menu = a.bounds(name)
        need(not a.menu, "menu closed")
        point = centre(menu)
        a.action(name, point)
        path.append(point)
    wait(lambda: reached(name, a.state(name)), "result mismatch " + name, 2)
    return prior, facts(name, a.state(name)), path
