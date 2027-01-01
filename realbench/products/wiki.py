"""Google Natural Questions, read in a browser on the original pinned Wikipedia revision."""

from __future__ import annotations

import asyncio
import hashlib
import html
import re
import unicodedata
from collections import Counter
from urllib.parse import parse_qs, urlencode, urlparse

USER_AGENT = "StarDiveBenchmark/2.0 (https://github.com/starixs/Skydive-benchmark) Chromium"


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).split()).casefold()


def read_shard(path, wanted):
    import pyarrow.parquet as pq

    results = {}
    fields = [
        "id",
        "question.text",
        "document.title",
        "document.url",
        "annotations.short_answers",
    ]
    for batch in pq.ParquetFile(path).iter_batches(batch_size=128, columns=fields):
        for row in batch.to_pylist():
            if row["id"] not in wanted:
                continue
            uri = urlparse(html.unescape(row["document"]["url"]))
            if uri.hostname != "en.wikipedia.org":
                raise ValueError("unexpected source")
            params = parse_qs(uri.query)
            title, rev = params["title"][0], params["oldid"][0]
            if not rev.isdecimal() or not title:
                raise ValueError("revision missing")
            url = "https://en.wikipedia.org/w/index.php?" + urlencode({"title": title, "oldid": rev})
            answers = Counter(
                html.unescape(part["text"][0]).strip()
                for part in row["annotations"]["short_answers"]
                if len(part["text"]) == 1
            )
            text, votes = answers.most_common(1)[0]
            if votes < 3 or not text or row["id"] in results:
                raise ValueError("ambiguous source")
            results[row["id"]] = dict(
                question=row["question"]["text"],
                url=url,
                answer=text,
                agreement=votes,
                oldid=rev,
            )
    if set(results) != set(wanted):
        raise ValueError("incomplete question set")
    return results


async def read_original(browser, row, *, supplied=None, screenshot=None):
    """Check visible article content. The actor is never given the reference text."""
    uri = urlparse(row["url"])
    if (uri.scheme, uri.netloc, uri.path) != (
        "https",
        "en.wikipedia.org",
        "/w/index.php",
    ) or parse_qs(uri.query).get("oldid") != [row["oldid"]]:
        raise ValueError("unexpected origin or revision")
    if supplied is not None and normalize(supplied) != normalize(row["answer"]):
        raise ValueError("answer differs from the agreed annotation")
    ctx = await browser.new_context(
        user_agent=USER_AGENT,
        service_workers="block",
        java_script_enabled=False,
        viewport={"width": 1280, "height": 840},
    )
    try:
        page = await ctx.new_page()

        async def resource(route):
            req = route.request
            if (
                req.method == "GET"
                and req.resource_type in ("document", "stylesheet", "font")
                and req.url.startswith(("https://en.wikipedia.org/", "https://upload.wikimedia.org/"))
            ):
                return await route.continue_()
            await route.abort()

        await page.route("**/*", resource)
        # At most one new GET on transport loss *before* reading any DOM.
        # Never repeat assertions, switch snapshots or work around an HTTP refusal.
        from playwright.async_api import Error

        transient = []
        for attempt in (1, 2):
            try:
                response = await page.goto(row["url"], wait_until="domcontentloaded", timeout=35000)
                break
            except Error as exc:
                cause = re.search(
                    r"net::(ERR_(?:CONNECTION_(?:CLOSED|RESET|TIMED_OUT)|NETWORK_CHANGED|HTTP2_PROTOCOL_ERROR|QUIC_PROTOCOL_ERROR|TIMED_OUT))\b",
                    str(exc),
                )
                if attempt == 2 or cause is None:
                    raise
                transient.append(cause[1])
                await asyncio.sleep(2)
        if (
            not response
            or response.status != 200
            or parse_qs(urlparse(page.url).query).get("oldid") != [row["oldid"]]
        ):
            raise RuntimeError("pinned revision unavailable, do not substitute another revision")
        root = page.locator("#mw-content-text")
        if await root.count() != 1:
            raise ValueError("article missing")
        heading = await page.locator("#firstHeading").inner_text(timeout=4000)
        target = row["answer"] if supplied is None else supplied
        if normalize(target) not in normalize(await root.inner_text(timeout=6000)):
            raise ValueError("answer absent from visible article text")
        matches = root.get_by_text(target, exact=False)
        for i in range(min(12, await matches.count())):
            item = matches.nth(i)
            if not await item.is_visible():
                continue
            await item.scroll_into_view_if_needed(timeout=1800)
            box = await item.bounding_box(timeout=1800)
            if (
                not box
                or min(box["width"], box["height"]) <= 0
                or box["y"] >= 840
                or box["y"] + box["height"] <= 0
            ):
                continue
            if normalize(target) in normalize(await item.inner_text(timeout=2200)):
                if screenshot:
                    await page.screenshot(path=str(screenshot))
                return dict(
                    http=response.status,
                    transport_events=transient,
                    browser=browser.version,
                    revision=row["oldid"],
                    title=heading,
                    visible=True,
                    match=i,
                    agreement=row["agreement"],
                    answer_digest=hashlib.sha256(normalize(target).encode()).hexdigest(),
                )
        raise ValueError("no visible evidence in the viewport")
    finally:
        await ctx.close()
