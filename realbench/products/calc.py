"""Evaluate a documented, self-contained Calc example in an isolated real LibreOffice process."""

import hashlib
import math
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import quoteattr

NS = {n: f"urn:oasis:names:tc:opendocument:xmlns:{n}:1.0" for n in ("office", "table", "text")}
NS["of"] = "urn:oasis:names:tc:opendocument:xmlns:of:1.2"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check_input(formula):
    if not (formula.startswith("=") and len(formula) < 180):
        raise ValueError("bad input")
    terms = re.sub(r'"[^"]*"', "", formula)
    if not re.fullmatch(r"[=0-9A-Z();.,%+*/: {}_^\-<>]+", terms):
        raise ValueError("unsupported expression")
    if re.search(
        r"(?i)http|file:|://|DDE|WEBSERVICE|INFO\(|EXTERNAL|HYPERLINK|MACRO|CALL\(|ADDIN|INDIRECT|LINK\(|TODAY|NOW\(|RAND|STYLE\(",
        formula,
    ):
        raise ValueError("only self-contained deterministic calculations are eligible")


def document(formula):
    check_input(formula)
    attrs = " ".join(f'xmlns:{k}="{v}"' for k, v in NS.items())
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<office:document {attrs} office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.spreadsheet">'
        '<office:body><office:spreadsheet><table:table table:name="Sheet1">'
        "<table:table-column/><table:table-row><table:table-cell table:formula="
        + quoteattr("of:" + formula)
        + "/></table:table-row></table:table></office:spreadsheet></office:body></office:document>"
    )


def readback(path: Path):
    from defusedxml import ElementTree

    with zipfile.ZipFile(path) as z:
        if z.namelist().count("content.xml") != 1 or z.getinfo("content.xml").file_size > 2_000_000:
            raise ValueError("invalid ODS")
        doc = ElementTree.fromstring(z.read("content.xml"))
    cell = doc.find(".//table:table/table:table-row/table:table-cell", NS)
    if cell is None or not cell.get("{" + NS["table"] + "}formula"):
        raise ValueError("A1 has no formula")
    formula = cell.get("{" + NS["table"] + "}formula").removeprefix("of:")

    def attr(k):
        return cell.get("{" + NS["office"] + "}" + k)

    kind = attr("value-type")
    if kind in ("float", "percentage", "currency"):
        val = float(attr("value"))
        if not math.isfinite(val):
            raise ValueError("not finite")
    elif kind == "boolean":
        if attr("boolean-value") not in ("true", "false"):
            raise ValueError("bad boolean")
        val = attr("boolean-value") == "true"
    elif kind == "string":
        val = "".join("".join(x.itertext()) for x in cell.findall("text:p", NS))
    else:
        raise ValueError("unsupported or absent result")
    return formula, val


def matches(value, expected):
    if type(expected) in (int, float):
        return type(value) in (int, float) and math.isclose(value, expected, abs_tol=1e-9, rel_tol=1e-7)
    return type(value) is type(expected) and value == expected


def run_many(jobs: dict[str, str], directory: Path, *, binary="soffice"):
    if not jobs or len(jobs) > 64 or any(not re.fullmatch("[a-zA-Z0-9_-]{1,80}", k) for k in jobs):
        raise ValueError("empty or invalid Calc plan")
    directory.mkdir(parents=True, exist_ok=False)
    exe = shutil.which(binary)
    if not exe:
        raise FileNotFoundError("LibreOffice is required")
    with tempfile.TemporaryDirectory(prefix="calc-product-") as tmp:
        work = Path(tmp)
        files = []
        for key, formula in jobs.items():
            path = work / (key + ".fods")
            path.write_text(document(formula), encoding="utf-8")
            files.append(str(path))
        args = [
            exe,
            "-env:UserInstallation=" + (work / "profile").as_uri(),
            "--headless",
            "--norestore",
            "--convert-to",
            "ods",
            "--outdir",
            str(directory.resolve()),
            *files,
        ]
        p = subprocess.run(
            args,
            cwd=work,
            timeout=180,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        if p.returncode or {p.stem for p in directory.glob("*.ods")} != set(jobs):
            raise RuntimeError("incomplete LibreOffice run")


def source_formula(source, recipe):
    """Obtain the exact example from the pinned LibreOffice help paragraph."""
    from defusedxml import ElementTree

    from ..encoding import inside, require

    tree = ElementTree.parse(inside(source, recipe["path"]))
    matches = [
        x for x in tree.iter() if x.tag.split("}")[-1] == "paragraph" and x.get("id") == recipe["paragraph"]
    ]
    require(len(matches) == 1, "missing help paragraph")
    text = " ".join("".join(matches[0].itertext()).split())
    require(
        digest(text.encode()) == recipe["paragraph_hash"] and text.startswith(recipe["formula"] + " "),
        "help example differs",
    )
    check_input(recipe["formula"])
    return recipe["formula"]
