"""Product-specific result contracts. The runner never accepts a self-reported pass."""

from __future__ import annotations

import math
import re
from decimal import Decimal

from .encoding import encode, require
from .products import calc

COMPONENTS = frozenset({"speech", "local", "dictate", "gate"})
ACTIONS = {
    "windows": "archive preference locale reconnect supervise",
    "local": "guard decisions",
    "lab": "launcher filter download upload rename comment delete-line undo peer tabs sidebar palette help toc settings run add-cell duplicate-cell markdown-cell status",
    "deck": "present overview vertical pause",
    "git": "basic-branching basic-staging basic-stashing ff-merge",
    "uv": "install upgrade uninstall",
    "pdf": "quotation invoice",
    "audio": "lossless",
    "himalaya": "draft",
    "pole": "cart-pole",
    "gate": "meeting",
    "dictate": "dictation",
    "github": "compare",
    "osrm": "trip",
    "pg-plan": "explain",
}
PRODUCTS = frozenset(ACTIONS) | {"calc", "odoo", "odoo-api", "vega", "wiki", "pg", "speech", "python"}


def digest(s):
    return type(s) is str and re.fullmatch("[0-9a-f]{64}", s) is not None


def number(s):
    return type(s) in (int, float) and math.isfinite(s) and s >= 0


def count(s):
    return type(s) is int and s > 0


def _table(data):
    require(
        set(data) == {"rows", "columns", "values"}
        and type(data["rows"]) is int
        and data["rows"] >= 0
        and count(data["columns"])
        and digest(data["values"]),
        "invalid table",
    )


def _local_audio(ob):
    require(set(ob) == {"firered", "silero"}, "one local VAD backend missing")
    paired = []
    for mode, data in sorted(ob.items()):
        require(
            data["model"] == mode and data["packets"] == 8100 and len(data["clips"]) == 9,
            "incomplete VAD sample",
        )
        require(
            data["backend"] in ({"firered"} if mode == "firered" else {"sherpa_onnx", "onnxruntime"}),
            "injected speech detector",
        )
        matched = {}
        for row in data["clips"]:
            clip = row["clip"]
            require(
                re.fullmatch("ami-en2002b-(?:take|bc)-[0-9]{4}", clip) and clip not in matched,
                "unknown meeting",
            )
            matched[clip] = row["annotation"]
            require(
                row["annotation"] == ("should_yield" if "-take-" in clip else "should_not_yield")
                and len(row["channels"]) == 2,
                "invalid channel labels",
            )
            for ch in row["channels"]:
                t = -1
                for i, ev in enumerate(ch):
                    require(
                        ev["kind"] == ("open" if i % 2 == 0 else "close")
                        and t < ev["at_ms"] <= 9000
                        and ev["at_ms"] % 20 == 0,
                        "bad gate event",
                    )
                    t = ev["at_ms"]
            onset = row["onset_ms"]
            require(0 < onset < 9000, "invalid origin")
            offsets = [
                e["at_ms"] - onset
                for e in row["channels"][0]
                if e["kind"] == "open" and -100 <= e["at_ms"] - onset <= 1000
            ]
            require(
                row["opening_ms"] == (offsets[0] if offsets else None),
                "derived VAD time disagrees with observation",
            )
        paired.append(matched)
    require(paired[0] == paired[1] and list(paired[0].values()).count("should_yield") == 5, "unpaired VAD")


def _speech(ob):
    require(
        ob["model"] == "2365baeacb507f821a0c8120fcee3d484dba7a07"
        and set(ob["corpora"]) == {"en-US", "zh-CN"},
        "unpaired corpus",
    )
    for data in ob["corpora"].values():
        require(
            count(data["n"]) and count(data["units"]) and digest(data["audio_set"]),
            "missing sample count or identity",
        )
        require(
            type(data["errors"]) is int
            and data["errors"] >= 0
            and type(data["empty"]) is int
            and 0 <= data["empty"] <= data["n"],
            "invalid transcript counts",
        )


def _native(job, ob):
    r = job["recipe"]
    p = job["product"]
    if p == "odoo":
        require(
            ob["product"] == "Odoo"
            and ob["tour"] == r["tour"]
            and count(ob["steps"])
            and ob["terminal"] == "succeeded"
            and ob["first"] == 1
            and ob["last"] == ob["steps"]
            and ob["server_exit"] == 0,
            "unconfirmed tour",
        )
    elif p == "odoo-api":
        require(
            ob["suite"] == job["source_id"]
            and ob["started"] == 1
            and count(ob["module_count"])
            and (ob["skips"], ob["errors"], ob["exit"]) == (0, 0, 0),
            "native transaction missing",
        )
    elif p == "pg":
        require(
            ob["source_digest"] == r["sha"] and type(ob["mutates"]) is bool and count(ob["version"]),
            "PG exercise mismatch",
        )
        if ob["mutates"]:
            require(set(ob["result"]) == {"members", "facilities", "bookings"}, "missing business table")
            for table in ob["result"].values():
                _table(table)
        else:
            _table(ob["result"])
    elif p == "pg-plan":
        require(
            ob["read_only"] is True
            and ob["rows"] == 9
            and digest(ob["values"])
            and number(ob["execution_ms"])
            and number(ob["planner_units"])
            and all(number(ob[k]) for k in ("shared_read", "shared_hit", "temporary_written")),
            "partial query trace",
        )
    elif p == "python":
        require(
            ob["source_digest"] == r["sha"] and digest(ob["suite"]) and count(ob["passed"]) and ob["version"],
            "missing native tests",
        )
    elif p == "calc":
        calc.check_input(r["formula"])
        kind = ob["result_type"]
        require(
            type(ob["expected"]) in {"number": (float, int), "boolean": (bool,), "text": (str,)}[kind],
            "unexpected cell type",
        )
        require(
            calc.matches(ob["computed"], ob["expected"])
            and digest(ob["formula_hash"])
            and digest(ob["sha256"]),
            "incorrect spreadsheet cell",
        )
    elif p == "wiki":
        require(
            digest(ob["answer_digest"])
            and ob["revision"] == r["revision"]
            and ob["visible"] is True
            and ob["http"] == 200
            and ob["title"].strip()
            and ob["browser"]
            and type(ob["agreement"]) is int
            and ob["agreement"] >= 3
            and type(ob["match"]) is int
            and 0 <= ob["match"] < 12,
            "no article evidence",
        )
    elif p == "vega":
        svg = ob["svg"]
        steps = ob["stages"]
        require(
            digest(ob["spec_sha256"]) and digest(svg["geometry"]) and digest(svg["structure"]),
            "invalid chart identity",
        )
        require(
            count(svg["marks"]) and count(svg["shapes"]) and number(svg["axes"]) and ob["browser"],
            "empty diagram",
        )
        require(
            [v[0] for v in steps] == ["source_opened", "chart_rendered", "spec_exported", "svg_exported"]
            and all(number(v[1]) for v in steps)
            and all(b[1] >= a[1] for a, b in zip(steps, steps[1:], strict=False)),
            "incomplete or rearranged export",
        )
    else:
        return False
    return True


def validate(job, ob, baseline=None):
    """Validate a measured observation. Output metrics can expose errors even in a complete run."""
    p = job["product"]
    action = job["recipe"].get("action")
    require(
        type(ob) is dict and ob and not ({"ok", "passed_all", "self_score", "verdict"} & ob.keys()),
        "missing typed readback",
    )
    if _native(job, ob):
        pass
    elif p == "speech":
        _speech(ob)
    elif p == "gate":
        _local_audio(ob)
    elif p == "dictate":
        require(
            ob["delivered"] == 38
            and ob["unchanged"] == 6
            and ob["cross_client"] is True
            and count(ob["units"])
            and number(ob["errors"])
            and digest(ob["source_set"]),
            "draft transfer incomplete",
        )
    elif p == "local":
        if action == "guard":
            require(
                ob["block"] == "blocked_readonly"
                and ob["readonly_dispatches"] == 0
                and ob["blocked_inputs"] == 1
                and ob["policy_platforms"] == ["macos", "windows"]
                and ob["bound_dispatches"] == 1
                and ob["before"] != ob["after"]
                and ob["other_selection_preserved"] is True
                and ob["files_intact"] is True,
                "read-only or background crossover",
            )
        else:
            rows = ob["observations"]
            require(
                [(v["expected"], v["actual"]) for v in rows]
                == [
                    ("files.md", "files.md"),
                    ("files.md", "code_script.py"),
                    ("code_script.py", "code_script.py"),
                ],
                "no actual tab change",
            )
            for v in rows:
                require(
                    (v["done"], v["replan"])
                    == ((0.95, 0.05) if v["expected"] == v["actual"] else (0.05, 0.95)),
                    "wrong local decision",
                )
    elif p == "himalaya":
        require(
            ob["drafts"] == 1
            and ob["sent"] == 0
            and ob["send_transport"] is False
            and ob["recipients"] == 1
            and digest(ob["attachment_sha256"])
            and ob["reopened"] is True,
            "draft or send boundary violated",
        )
    elif p == "windows" and action == "supervise":
        require(
            (ob["profiles"], ob["lanes"], ob["changes"]) == (32, 120, 672) and digest(ob["receipt"]),
            "incomplete multi-window matrix",
        )
    elif p in ("lab", "windows", "git", "deck"):
        field = "sequence" if p == "deck" else "checks"
        require(
            ob["scenario"] == action
            and type(ob[field]) is list
            and ob[field]
            and all(type(k) is str and k for k in ob[field]),
            "missing product checkpoints",
        )
        if p == "git":
            require(
                count(ob["history"]) and re.fullmatch("[a-f0-9]{40,64}", ob["tree"]), "no repository readback"
            )
        else:
            require(ob["browser"], "browser unavailable")
        if p == "windows":
            require(ob["files"] == 7 and digest(ob["source"]), "missing workbooks")
    elif p == "uv":
        require(
            ob["offline"] is True
            and ob["removed"] is (action == "uninstall")
            and digest(ob["sample"])
            and ob["first_use_ms"] > 0
            and ob["versions"]
            == (["ruff 0.14.13", "ruff 0.14.14"] if action == "upgrade" else ["ruff 0.14.13"]),
            "tool state changed",
        )
    elif p == "pdf":
        n, page, items = (8, 6, 3) if action == "quotation" else (1, 1, 2)
        require(
            ob["pages"] == ob["rendered"] == n == len(ob["text_pages"])
            and ob["page"] == page
            and ob["items"] == items
            and all(digest(v) for v in ob["text_pages"]),
            "missing PDF page",
        )
        require(
            Decimal(ob["total"]) == Decimal(ob["subtotal"]) + Decimal(ob["tax"])
            and Decimal(ob["tax"]) == Decimal(ob["subtotal"]) * Decimal(".15"),
            "invoice totals disagree",
        )
        if action == "invoice":
            require(
                ob["ods_reopened"] is True and ob["computed"] == ob["total"] and digest(ob["formula"]),
                "missing independent recalc",
            )
    elif p == "audio":
        rows = ob["checks"]
        require(
            ob["sample_rate"] == 8000
            and ob["channels"] == 1
            and [s["intent"] for s in rows] == list(range(14))
            and len({s["source"] for s in rows}) == 14
            and all(
                count(s["samples"])
                and count(s["encoded_bytes"])
                and digest(s["decoded"])
                and digest(s["source"])
                for s in rows
            ),
            "incomplete archive",
        )
    elif p == "pole":
        require(
            ob["environment"] == "CartPole-v1"
            and [i["seed"] for i in ob["episodes"]] == list(range(5))
            and all(
                i["score"] == i["steps"] == 500
                and i["end"] == "TimeLimit"
                and digest(i["trajectory"])
                and 3 <= i["frames"] <= 5
                for i in ob["episodes"]
            ),
            "motion trace incomplete",
        )
    elif p == "github":
        names = sum([ob[k] for k in ("same", "changed", "only_freefall", "only_stardive")], [])
        require(
            len(set(names)) == len(names)
            and ob["files"] == [24, 15]
            and len(ob["same"]) == 1
            and len(ob["changed"]) == 14
            and len(ob["only_freefall"]) == 9
            and not ob["only_stardive"]
            and len(ob["tree_digests"]) == 2
            and all(digest(k) for k in ob["tree_digests"]),
            "inconsistent Git tree partition",
        )
    elif p == "osrm":
        require(
            len(ob["segments"]) == 2 and len(ob["waypoints"]) == 3 and all(ob["waypoints"]), "wrong itinerary"
        )
        for key in ("distance", "duration"):
            require(
                all(number(x[key]) and x[key] > 0 for x in ob["segments"])
                and abs(sum(x[key] for x in ob["segments"]) - ob[key]) < 0.25,
                "inconsistent route",
            )
    else:
        raise ValueError("no product verifier for " + p)
    if "scenario" in ob:
        require(ob["scenario"] == action, "wrong procedure")
    if baseline is not None:
        compare(job, ob, baseline)


def compare(job, observed, ref):
    """Ignore volatile transport timing and packaging, never the expected outcome."""
    p = job["product"]
    key = job["id"]
    fixed = {
        "odoo": ("tour", "steps"),
        "odoo-api": ("suite",),
        "pg": ("source_digest", "result", "mutates"),
        "pg-plan": ("values", "rows", "source_digest"),
        "python": ("passed", "source_digest", "suite"),
        "wiki": ("answer_digest", "revision", "agreement"),
        "calc": ("formula_hash", "expected", "result_type"),
        "lab": ("checks",),
        "deck": ("sequence",),
        "git": ("checks", "tree", "history"),
        "windows": ("source", "files", "checks")
        if key != "FILE-supervise"
        else ("profiles", "lanes", "changes"),
        "uv": ("sample", "versions", "removed"),
        "pdf": ("document", "sha256", "total", "items", "text_pages"),
        "himalaya": ("attachment_sha256", "sent", "drafts"),
        "github": ("files", "tree_digests", "same", "changed", "only_freefall", "only_stardive"),
        "dictate": ("source_set", "units", "delivered"),
        "pole": ("version", "environment"),
        "local": ("scenario",),
        "osrm": (),
        "speech": ("model",),
        "gate": (),
        "audio": ("sample_rate", "channels"),
        "vega": ("spec_sha256",),
    }
    for k in fixed[p]:
        require(encode(observed[k]) == encode(ref[k]), "different result at " + k)
    if p == "vega":
        # SVG can depend on local fonts, animations, or the current time. Read real
        # marks and require the native spec. Render drift is a separate measurement.
        require(observed["svg"]["axes"] == ref["svg"]["axes"], "different axes")
    if p == "audio":
        for k in ("intent", "index", "source", "decoded", "samples"):
            require([v[k] for v in observed["checks"]] == [v[k] for v in ref["checks"]], "audio changed")
    if p == "speech":
        for lang in ("zh-CN", "en-US"):
            for k in ("audio_set", "n", "units"):
                require(observed["corpora"][lang][k] == ref["corpora"][lang][k], "sample set changed")
    if p == "gate":
        for mode in ("firered", "silero"):
            for k in ("clip", "annotation", "onset_ms"):
                require(
                    [v[k] for v in observed[mode]["clips"]] == [v[k] for v in ref[mode]["clips"]],
                    "meeting assignment changed",
                )
