"""Inspect the actual vendor PDF examples, and losslessly archive real public speech."""

from __future__ import annotations

import re
import subprocess
import tempfile
from decimal import Decimal
from pathlib import Path

from ..encoding import hash_bytes, inside, require
from . import calc, speech

PDFS = {
    "quotation": (
        "sales/sales/sales_quotations/pdf_quote_builder/add_pdf_quotes/sample_quotation.pdf",
        "6d2b0e6b3b913a06d0195062383c2a6336fd7e63fdf460ac10add6260b452780",
    ),
    "invoice": (
        "finance/accounting/customer_invoices/snailmail/snailmail-template.pdf",
        "3951871fc8a1be5347224db31e7a73b1c4e3404ee1b5250a91b85b156c83643e",
    ),
}


def inspect_pdf(source, scenario, output, *, render="pdftoppm", office="soffice"):
    from PIL import Image
    from pypdf import PdfReader

    name, expected = PDFS[scenario]
    file = inside(source, "content/applications/" + name)
    require(hash_bytes(file.read_bytes()) == expected, "unrecognized document")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    reader = PdfReader(file)
    pages = [" ".join(page.extract_text().split()) for page in reader.pages]
    if scenario == "quotation":
        require(len(pages) == 8, "expected eight pages")
        labels = [
            "sample header",
            "Unique Interior Design",
            "Large table",
            "Accoustic block screen",
            "Corner desk",
            "Quotation # S00001",
            "A Strong Track",
            "Terms and Conditions",
        ]
        require(
            all(label in page for label, page in zip(labels, pages, strict=True)),
            "missing insert or changed order",
        )
        number = 6
        code = "S00001"
    else:
        require(
            len(pages) == 1
            and all(
                x in pages[0]
                for x in (
                    "Invoice INV/2022/12/0003",
                    "Postage Area",
                    "Address Area",
                    "Restricted Area Border",
                )
            ),
            "invalid invoice or envelope",
        )
        number = 1
        code = "INV/2022/12/0003"
    # Reconcile each supplied line and the printed totals. No external OCR or send action.
    text = pages[number - 1]
    amount = r"([\d,]+\.\d\d)"
    rows = re.findall(amount + r"(?: Units)? " + amount + r" 15(?:\.00)?% \$ " + amount, text)
    require(len(rows) == (3 if number == 6 else 2), "missing material line")

    def value(s):
        return Decimal(s.replace(",", ""))

    amounts = []
    for quantity, price, extended in rows:
        require(value(quantity) * value(price) == value(extended), "extension does not match")
        amounts.append(value(extended))
    money = re.search(
        r"(?:Untaxed Amount|Subtotal) \$ " + amount + r" Tax 15% \$ " + amount + r" Total \$ " + amount, text
    )
    require(money, "missing taxes or total")
    subtotal, tax, total = map(value, money.groups())
    require(
        sum(amounts) == subtotal and tax == subtotal * Decimal(".15") and subtotal + tax == total,
        "totals cannot be reconciled",
    )
    subprocess.run(
        [render, "-scale-to", "630", "-png", str(file.resolve()), "page"],
        cwd=output,
        check=True,
        capture_output=True,
        timeout=35,
    )
    rendered = sorted(output.glob("page-*.png"))
    require(len(rendered) == len(pages), "not all pages rendered")
    for png in rendered:
        with Image.open(png) as im:
            a, b = im.convert("L").getextrema()
            require(b - a > 20 and min(im.size) > 250, "blank or cropped page")
    proof = dict(
        product="PDF",
        scenario=scenario,
        pages=len(pages),
        rendered=len(rendered),
        document=code,
        page=number,
        items=len(rows),
        subtotal=str(subtotal),
        tax=str(tax),
        total=str(total),
        sha256=expected,
        text_pages=[hash_bytes(p.encode()) for p in pages],
    )
    if scenario == "invoice":
        # Pass parsed line amounts to an independent real spreadsheet engine.
        formula = "=ROUND((" + "+".join(map(str, amounts)) + ")*1.15;2)"
        calc.run_many({"invoice": formula}, output / "recheck", binary=office)
        formula_read, actual = calc.readback(output / "recheck/invoice.ods")
        require(
            Decimal(str(actual)) == total and formula_read.startswith("=ROUND("),
            "spreadsheet recheck mismatch",
        )
        proof.update(
            ods_reopened=True,
            computed=str(Decimal(str(actual)).quantize(Decimal("0.01"))),
            formula=hash_bytes(formula_read.encode()),
        )
    require(hash_bytes(file.read_bytes()) == expected, "source edited")
    return proof


def lossless(root, *, ffmpeg="ffmpeg"):
    # Deduplicate the 14 intents. Select the first Mandarin sample per intent.
    # No recordings or transcripts leave the temporary directory.
    observed = {}
    with tempfile.TemporaryDirectory(prefix="sd-audio-") as temp:
        for lang, intent, idx, _, pcm, hz, digest in speech.samples(Path(root), set(range(14))):
            if lang != "zh-CN" or intent in observed:
                continue
            target = Path(temp) / f"{intent}.flac"

            def run(args, source=None):
                return subprocess.run(
                    [ffmpeg, "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file,pipe", *args],
                    input=source,
                    capture_output=True,
                    check=True,
                    timeout=30,
                    cwd=temp,
                ).stdout

            run(["-f", "s16le", "-ar", str(hz), "-ac", "1", "-i", "pipe:0", "-c:a", "flac", str(target)], pcm)
            decoded = run(["-i", str(target), "-f", "s16le", "-acodec", "pcm_s16le", "pipe:1"])
            require(target.read_bytes()[:4] == b"fLaC" and decoded == pcm, "round trip changed audio")
            observed[intent] = dict(
                intent=intent,
                index=idx,
                source=digest,
                samples=len(pcm) // 2,
                encoded_bytes=target.stat().st_size,
                decoded=hash_bytes(decoded),
            )
            if len(observed) == 14:
                break
    require(set(observed) == set(range(14)), "missing real speech recording")
    return dict(
        product="FFmpeg",
        scenario="lossless",
        corpus="zh-CN",
        sample_rate=8000,
        channels=1,
        checks=[observed[k] for k in sorted(observed)],
    )
