"""A speech-to-document bridge. The recognised text remains inside a throw-away Jupyter server."""

from __future__ import annotations

from ..encoding import hash_object, require
from . import jupyter, speech


def exercise(browser, jupyter_python, source, recordings):
    from freefall.audio.local_speech import Model

    model = Model("sensevoice:small")
    texts = []
    labels = []
    errors = 0
    units = 0
    try:
        for language, _, _, gold, pcm, rate, fingerprint in speech.samples(recordings, {0}):
            if language != "zh-CN":
                continue
            text = model.transcribe(pcm, rate, language_hint="zh").strip()
            require(text and "\n" not in text and "\r" not in text, "blank or multi-line speech output")
            texts.append(text)
            labels.append(fingerprint)
            errors += speech.error_count(gold, speech.units(text, language))
            units += len(gold)
    finally:
        model.close()
    require(len(texts) == len(set(labels)) == 38, "incomplete set of Mandarin recordings")
    with jupyter.server(jupyter_python) as (url, work, key):
        folder = jupyter.setup(source, work)
        protected = {p.name: jupyter.sha(p) for p in folder.iterdir()}
        first, p = jupyter.session(browser, url, key, folder)
        second = None
        try:
            p.get_by_role("button", name="New Launcher", exact=True).click()
            p.get_by_text("Text File", exact=True).last.click()
            name = "untitled.txt"
            panel = p.get_by_role("tabpanel", name=name, exact=True)
            editor = panel.locator(".cm-content").first
            editor.click()
            for n, line in enumerate(texts):
                if n:
                    p.keyboard.press("Enter")
                p.keyboard.insert_text(line)
            jupyter.menu(p, "File", "Save All")
            jupyter.read_file(p, folder / name, lambda f: f.read_text(encoding="utf-8").splitlines() == texts)
            second, q = jupyter.session(browser, url, key, folder)
            jupyter.open_item(q, name)
            pane = q.get_by_role("tabpanel", name=name, exact=True).locator(".cm-content").first
            pane.click()
            q.keyboard.press("ControlOrMeta+Home")
            q.wait_for_function(
                "text=>[...document.querySelectorAll('.cm-line')].some(n=>n.innerText===text)", arg=texts[0]
            )
            q.keyboard.press("ControlOrMeta+End")
            q.wait_for_function(
                "text=>[...document.querySelectorAll('.cm-line')].some(n=>n.innerText===text)", arg=texts[-1]
            )
            require(all(jupyter.sha(folder / n) == v for n, v in protected.items()), "another file changed")
            return dict(
                product="StarDive + JupyterLab",
                scenario="dictation",
                source_set=hash_object(sorted(labels)),
                delivered=len(texts),
                cross_client=True,
                errors=errors,
                units=units,
                unchanged=len(protected),
                browser=browser.version,
            )
        finally:
            if second:
                second.close()
            first.close()
