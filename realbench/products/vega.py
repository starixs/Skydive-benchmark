"""Run a published Vega example inside a clean, original Vega Editor and inspect its exports."""

import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urlparse


def canonical(obj):
    return json.dumps(
        obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def spec_file(dist: Path, mode: str, name: str) -> Path:
    if mode not in {"vega", "vega-lite"} or not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
        raise ValueError("invalid gallery entry")
    return dist / "spec" / mode / (name + (".vl.json" if mode == "vega-lite" else ".vg.json"))


def svg_observation(path: Path):
    from defusedxml import ElementTree

    if not 100 <= path.stat().st_size <= 35_000_000:
        raise ValueError("unusable SVG size")
    root = ElementTree.parse(path).getroot()
    if root.tag != "{http://www.w3.org/2000/svg}svg" or not root.get("viewBox"):
        raise ValueError("not a chart")
    marks, axes, texts, labels, geometry = [], 0, [], [], []
    for el in root.iter():
        kind = el.tag.rsplit("}", 1)[-1]
        if kind in ("script", "foreignObject"):
            raise ValueError("active SVG content")
        role = el.get("class", "").split()
        if "role-mark" in role:
            marks.append([role[0], len(el)])
        axes += int("role-axis" in role)
        if kind == "text" and el.text:
            texts.append(el.text)
        if el.get("aria-label"):
            labels.append(el.attrib["aria-label"])
        if kind in ("path", "rect", "circle", "line", "text", "polygon", "image"):
            geometry.append(
                [
                    kind,
                    *[
                        el.get(k)
                        for k in (
                            "d",
                            "fill",
                            "stroke",
                            "transform",
                            "width",
                            "height",
                            "x",
                            "y",
                        )
                    ],
                ]
            )
    if not any(size for _, size in marks) or not geometry:
        raise ValueError("empty chart or no data marks")
    return dict(
        marks=sum(n for k, n in marks),
        axes=axes,
        shapes=len(geometry),
        structure=digest(canonical([marks, axes, texts, labels])),
        geometry=digest(canonical(geometry)),
    )


async def export(page, mode, path):
    group = page.locator(".export-container").filter(has=page.get_by_text(mode, exact=True))
    async with page.expect_download(timeout=12000) as event:
        await group.get_by_role("button", name="Download", exact=True).click()
    item = await event.value
    if await item.failure():
        raise ValueError("browser export failed")
    await item.save_as(path)


async def reference(page, base_url, dist: Path, mode: str, name: str, output: Path, *, on_step=None):
    if urlparse(base_url).hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("use a local original Vega Editor build")
    output.mkdir(parents=True, exist_ok=False)
    target = spec_file(dist, mode, name)
    spec = json.loads(target.read_bytes())
    start = time.monotonic()
    steps = []

    async def checkpoint(stage):
        steps.append([stage, round((time.monotonic() - start) * 1000, 3)])
        if on_step is not None:
            await on_step(stage, page)

    url = base_url.rstrip("/") + f"/#/examples/{mode}/{name}"
    async with page.expect_response(
        lambda r: r.url.split("?")[0].endswith(f"/spec/{mode}/{target.name}")
    ) as pending:
        response = await page.goto(url, wait_until="domcontentloaded", timeout=22000)
    request = await pending.value
    if (
        not response
        or response.status != 200
        or request.status != 200
        or json.loads(await request.body()) != spec
    ):
        raise ValueError("the product did not load the selected source")
    await checkpoint("source_opened")
    chart = page.locator(".chart svg.marks").first
    await chart.wait_for(state="visible", timeout=15000)
    await page.get_by_text("Run", exact=True).first.click(timeout=5000)
    await chart.locator(".role-mark > *").first.wait_for(state="attached", timeout=12000)
    if not await chart.is_visible():
        raise ValueError("missing live canvas")
    await checkpoint("chart_rendered")
    await page.get_by_text("Export", exact=True).first.click(timeout=5000)
    await page.locator('input[name="config-include"]').uncheck()
    await export(page, "JSON", output / "chart.json")
    readback = json.loads((output / "chart.json").read_bytes())
    if readback != spec:
        raise ValueError("the downloaded source differs from the selected example")
    await checkpoint("spec_exported")
    await export(page, "SVG", output / "chart.svg")
    visual = svg_observation(output / "chart.svg")
    await checkpoint("svg_exported")
    return dict(
        product="Vega Editor",
        mode=mode,
        name=name,
        spec_sha256=digest(canonical(readback)),
        svg=visual,
        stages=steps,
        browser=page.context.browser.version,
    )


def visual_identities(path):
    """Normalize local SVG identifiers and retain the style, text and geometry that refer to them."""
    from defusedxml import ElementTree

    if not 100 <= path.stat().st_size <= 35_000_000:
        raise ValueError("unusable SVG size")
    root = ElementTree.parse(path).getroot()
    ids = {}
    for el in root.iter():
        if "id" in el.attrib:
            key = el.attrib["id"]
            if key in ids:
                raise ValueError("duplicate SVG ID")
            ids[key] = "node" + str(len(ids))
    elements = []
    groups = []
    for el in root.iter():
        name = el.tag.rsplit("}", 1)[-1]
        attrs = {}
        for key, value in el.attrib.items():
            if key == "id":
                value = ids[value]
            elif value.startswith("url(#") and value.endswith(")") and value[5:-1] in ids:
                value = "url(#" + ids[value[5:-1]] + ")"
            elif key.endswith("href") and value.startswith("#") and value[1:] in ids:
                value = "#" + ids[value[1:]]
            elif key.endswith("href") and re.fullmatch(
                r"http://127[.]0[.]0[.]1:[0-9]+/editor/data/[A-Za-z0-9._-]+", value
            ):
                # Only the ephemeral local server port varies, never a file or public host.
                value = value.split("/editor/", 1)[1]
            if key.lower().startswith("on"):
                raise ValueError("unexpected active SVG event")
            attrs[key] = value
        elements.append((name, len(el), attrs, el.text or ""))
        role = (el.get("class") or "").split()
        if "role-mark" in role:
            groups.append([role[0], len(el), sorted({c.tag.split("}")[-1] for c in el})])
    return dict(canonical=digest(canonical(elements)), mark_groups=digest(canonical(groups)))


def verify_native_export(folder, job, observed, *, actor=False):
    """Static captures compare the full rendered DOM, including labels and referenced assets.

    Native time/sampling/layout examples must still preserve the released spec,
    axes and the mark types, groups and cardinalities. Unwitnessed dynamic
    submissions cannot inherit this exception.
    """
    from ..encoding import HERE, decode, hash_object, inside, require

    model = decode((HERE / "oracles/vega.json").read_bytes())[job["id"]]
    visual = inside(folder, "chart.svg")
    spec = inside(folder, "chart.json")
    require(
        spec.stat().st_size <= 8_000_000
        and hash_object(decode(spec.read_bytes())) == observed["spec_sha256"],
        "chart spec changed on disk",
    )
    facts = svg_observation(visual)
    require(facts == observed["svg"] and facts["marks"] > 0, "SVG changed since measurement")
    fingerprint = visual_identities(visual)
    require(fingerprint["mark_groups"] == model["mark_groups"], "changed mark type or population")
    if fingerprint["canonical"] != model["canonical"]:
        if model["policy"] == "fixed":
            raise ValueError("static SVG changed")
        if actor:
            raise NotImplementedError("dynamic chart needs an independent live capture")
    return model["policy"]
