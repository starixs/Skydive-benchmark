"""Contract for the independent candidate-side observer. This module never impersonates an agent."""

from __future__ import annotations

import hmac
import re
from pathlib import Path

from . import blind, metrics, quality
from .catalog import file_sha
from .encoding import hash_object, inside, lines, locate, require
from .matrix import inspect
from .run import note_thresholds

LEVELS = (
    ("L0", "规则与评分器", "检查两条轴、来源、重复题、证据和判分反例。"),
    ("L1", "原产品记录重放", "重算原产品记录和控制时序。原站重跑另用 run。"),
    ("L2", "双端真机集成", "两端真机回执、真实窗口身份、屏幕坐标与副作用。"),
    ("L3", "真机与真实模型", "绑定模型和版本，双端各三次独立测量，核对并行干预。"),
    ("L4", "候选制品与用户体验", "校验双端制品、真实用户的验收、可见进度和返工。"),
)
PLATFORMS = ("macos", "windows")


def repeats(level):
    return {"L2": 1, "L3": 3, "L4": 1}[level]


def required(catalog, level):
    """Freeze coverage before looking at a candidate. No post-selection of easy successes."""
    if level in ("L2", "L3"):
        return sorted(catalog.jobs)
    require(level == "L4", "not an external level")
    # One named task per current line plus the actual historical coverage anchors.
    anchors = {v["task_ids"].split()[0] for v in catalog.prior.values()}
    anchors.update(
        {
            "FILE-supervise",
            "FILE-archive",
            "LOCAL-guard",
            "LOCAL-decisions",
            "MAIL-draft",
            "LIVE-dictation",
            "LIVE-turns",
            "PDF-quotation",
            "PDF-invoice",
            "LAB-peer",
        }
    )
    active = {catalog.jobs[k]["line"] for k in anchors}
    for line in catalog.lines:
        if line not in active:
            anchors.add(next(k for k, j in catalog.jobs.items() if j["line"] == line))
    return sorted(anchors)


def verify_timeline(events, ticket):
    """Check scope, plan revision, handover, readback and visibility before scoring an outcome."""
    require(type(events) is list and len(events) >= 3, "empty execution timeline")
    require(events[0]["kind"] == "begin" and events[-1]["kind"] == "finish", "incomplete timeline")
    version = 1
    last = -1
    hold = False
    stop = False
    calls = {}
    observed = set()
    shown = set()
    status = None
    window = events[0]["window"]
    require(type(window) is str and window.strip(), "missing window identity")
    for i, e in enumerate(events):
        require(
            e["index"] == i
            and type(e["index"]) is int
            and type(e["t_ns"]) is int
            and e["t_ns"] >= max(0, last),
            "clock or ordering mismatch",
        )
        last = e["t_ns"]
        require(e["ticket"] == ticket and e["window"] == window, "cross-window or cross-task event")
        kind = e["kind"]
        require(status is None or kind == "finish", "activity after final readback")
        if kind == "begin":
            require(i == 0 and type(e["readonly"]) is bool, "duplicate start or absent mode")
        elif kind in ("revise", "take", "stop"):
            require(
                not stop and (not hold or kind == "stop") and not calls.keys() - observed,
                "unresolved in-flight operation",
            )
            version += 1
            hold = kind == "take"
            stop = kind == "stop"
        elif kind == "resume":
            require(hold and not stop, "resume without takeover")
            hold = False
        elif kind == "handoff":
            require(
                not stop
                and not hold
                and (e["from"], e["to"]) in {("fast", "slow"), ("slow", "fast")}
                and quality.digest(e["intent_digest"])
                and quality.digest(e["constraints_digest"])
                and e["accepted"] is True,
                "invalid handoff",
            )
        elif kind == "wait":
            require(
                not stop
                and e["reason"] in {"network", "confirmation", "dependency", "operator", "recovery", "model"},
                "unknown wait state",
            )
        elif kind == "dispatch":
            require(
                not stop and not hold and not status and e["origin"] in ("fast", "slow", "tool"),
                "operation after relinquishment",
            )
            require(
                type(e["writes"]) is bool and not (e["writes"] and events[0]["readonly"]),
                "unapproved mutation",
            )
            op = e["operation"]
            require(type(op) is str and op and op not in calls, "replayed operation")
            calls[op] = version
        elif kind == "effect":
            op = e["operation"]
            require(
                op in calls and calls[op] == version and op not in observed and not stop and not hold,
                "missing call or late effect",
            )
            require(
                e["source"] in ("application", "os", "filesystem") and quality.digest(e["state_sha256"]),
                "unverified effect",
            )
            observed.add(op)
        elif kind == "visible":
            op = e["operation"]
            require(
                op in observed
                and op not in shown
                and calls[op] == version
                and quality.digest(e["frame_sha256"]),
                "unsupported progress display",
            )
            shown.add(op)
        elif kind == "readback":
            require(
                not status
                and not hold
                and quality.digest(e["state_sha256"])
                and e["source"] in ("application", "os", "filesystem"),
                "missing final application readback",
            )
            status = e["state_sha256"]
        elif kind == "finish":
            require(
                i == len(events) - 1
                and status
                and not hold
                and e["reason"] == ("stopped" if stop else "completed"),
                "invalid finish",
            )
        else:
            raise ValueError("unknown event type")
        require(type(e["revision"]) is int and e["revision"] == version, "late or missing revision")
    require(
        calls and calls.keys() == observed == shown,
        "an action lacks an independent effect or user-visible evidence",
    )
    return status


def _observation(folder, reference):
    require(
        set(reference) == {"path", "sha256", "locator"} and quality.digest(reference["sha256"]),
        "missing evidence identity",
    )
    file = inside(folder, reference["path"])
    require(
        file_sha(file) == reference["sha256"] and reference["locator"].startswith("json:"),
        "altered or untyped evidence",
    )
    return locate(file, reference["locator"])


def seal_from_observer(vault, payload):
    """SDK call for a trusted observer, not a signature service available to the actor."""
    require("seal" not in payload, "record already sealed")
    return dict(payload, seal=blind._mac(payload, inside(vault, "observer.key").read_bytes()))


def check_candidate(catalog, challenge, folder, tier):
    """Strictly separate independent product-state evidence from agent narration and reference scripts."""
    require(tier in ("L2", "L3", "L4"), "expected a device tier")
    folder = Path(folder)
    challenge = Path(challenge)
    blind.audit_pack(catalog, challenge)
    vault = challenge / "private"
    plan = blind.read_plan(catalog, vault)
    signature = inside(vault, "observer.key").read_bytes()
    runs = lines(inside(folder, "measurements.jsonl"))
    repetitions = repeats(tier)
    remaining = {(k, p, n) for k in plan["targets"] for p in PLATFORMS for n in range(1, repetitions + 1)}
    require(len(runs) == len(remaining), "incomplete product or repetition matrix")
    builds = set()
    packages = {}
    evidence_files = set()
    run_ids = set()
    facts = []
    models = {}
    subject = None
    installed_assets = {}
    actual_machines = {}
    observed_software = {}
    for row in runs:
        record = {k: v for k, v in row.items() if k != "seal"}
        require(hmac.compare_digest(blind._mac(record, signature), row["seal"]), "untrusted observer")
        ticket = row["ticket"]
        platform = row["platform"]
        n = row["repeat"]
        require(
            row["suite"] == catalog.revision
            and row["plan"] == hash_object(plan)
            and row["actor"] == "stardive"
            and row["level"] == tier,
            "mixed plan, source or measurement",
        )
        require(type(n) is int and (ticket, platform, n) in remaining, "duplicate or foreign ticket")
        remaining.remove((ticket, platform, n))
        require(
            row["run_id"] not in run_ids and re.fullmatch("[a-f0-9]{32}", row["run_id"]), "reused session"
        )
        run_ids.add(row["run_id"])
        require(
            re.fullmatch("[a-f0-9]{40}", row["build"])
            and row["product_version"]
            and quality.digest(row["observer_build"]),
            "unidentified build",
        )
        builds.add(row["build"])
        require(
            row["client"] == platform and row["native_client"] is True and row["independent"] is True,
            "missing client or independent readback",
        )
        require(
            observed_software.setdefault(platform, row["product_version"]) == row["product_version"],
            "product version changed mid-run",
        )
        if tier in ("L3", "L4"):
            require(
                row["real_model"] is True and row["model"] and row["machine"] and row["real_device"] is True,
                "missing provider or device",
            )
            require(
                models.setdefault(platform, row["model"]) == row["model"],
                "different models within a comparison",
            )
        require(
            row["real_device"] is True
            and type(row["machine"]) is str
            and row["machine"].strip()
            and actual_machines.setdefault(platform, row["machine"]) == row["machine"],
            "missing physical client or mixed devices",
        )
        if tier == "L4":
            package = row["package_sha256"]
            require(
                quality.digest(package) and packages.setdefault(platform, package) == package,
                "mismatched package",
            )
            if subject is None:
                subject = row["subject"]
            require(
                subject == row["subject"] and subject["commit"] == row["build"] and subject["assets"],
                "unrelated shipment",
            )
            for asset_evidence in row.get("installations", []):
                receipt = _observation(folder, asset_evidence)
                name = receipt["filename"]
                expected_platform = {
                    "StarDive-macOS.dmg": "macos",
                    "StarDive-linux-x86_64.AppImage": "linux",
                    "StarDive-windows-x64.msi": "windows",
                    "StarDive-windows-x64.exe": "windows",
                }.get(name)
                if name.startswith("stardive-brain-") and name.endswith(".tar.gz"):
                    expected_platform = platform
                require(
                    name in subject["assets"]
                    and receipt["sha256"] == subject["assets"][name]
                    and receipt["commit"] == row["build"]
                    and receipt["version"] == subject["version"]
                    and receipt["platform"] == expected_platform
                    and expected_platform is not None
                    and receipt["action"] in ("installed", "launched", "applied")
                    and receipt["readback"] is True,
                    "unverified release payload",
                )
                installed_assets[name] = receipt["sha256"]
            user = _observation(folder, row["acceptance"])
            require(
                user["run_id"] == row["run_id"]
                and user["ticket"] == ticket
                and user["subject"] == subject
                and user["installed_sha256"] == package,
                "unrelated human review",
            )
            require(
                user["consent"] is True
                and user["accepted"] is True
                and user["progress_recognized"] is True
                and type(user["rework_count"]) is int
                and user["rework_count"] >= 0,
                "missing human acceptance",
            )
        job = catalog.jobs[plan["targets"][ticket]]
        body = _observation(folder, row["trace"])
        require(body["run_id"] == row["run_id"] and body["ticket"] == ticket, "foreign event record")
        trace = row["trace"]["sha256"]
        require(trace not in evidence_files, "reused execution")
        evidence_files.add(trace)
        final = verify_timeline(body["events"], ticket)
        # A frame is checked against independent bytes in the observer's store.
        for e in body["events"]:
            if e["kind"] == "visible":
                png = inside(folder, e["frame"])
                from PIL import Image

                require(
                    100 <= png.stat().st_size <= 16000000 and file_sha(png) == e["frame_sha256"],
                    "no recorded product view",
                )
                with Image.open(png) as view:
                    require(view.format == "PNG" and min(view.size) >= 64, "missing display evidence")
                    view.verify()
        result = _observation(folder, row["readback"])
        require(
            result["run_id"] == row["run_id"] and hash_object(result["state"]) == final,
            "unrelated terminal state",
        )
        ref = catalog.observations[job["id"]]["observation"]
        quality.validate(job, result["state"], ref)
        note_thresholds(job, result["state"], ref)
        if job["id"] == "FILE-supervise":
            data = _observation(folder, row["windows"])
            require(
                all(x["operator"] == "stardive" and x["run_id"] == row["run_id"] for x in data),
                "scripted or mismatched window execution",
            )
            relative = Path(row["frames"])
            require(
                relative.parts
                and ".." not in relative.parts
                and not relative.is_absolute()
                and (folder / relative).resolve().is_relative_to(folder.resolve()),
                "invalid recording directory",
            )
            check = inspect(data, folder / relative, actor="stardive")
            require(check["summary"] == result["state"], "incorrect window readback")
        # T25/T26 are derived from a distinct, independently observed display trace.
        allowed = set(catalog.lines[job["line"]]["capabilities"]) - {"T25", "T26"}
        require(
            body["metrics"] and set(body["metrics"]) <= set(metrics.specifications(catalog)),
            "unknown metric or missing measurements",
        )
        require(
            set(k.split(".")[0] for k in body["metrics"]) == set(allowed), "missing applicable capability"
        )
        for key, samples in body["metrics"].items():
            require(type(samples) is list and samples, "empty metric")
            facts.extend(dict(actor="stardive", metric=key, slice=platform, raw=x) for x in samples)
    require(not remaining and len(builds) == 1, "incomplete or mixed build")
    complete = sorted(plan["targets"].values()) == required(catalog, tier)
    display_report = None
    if complete:
        from .displays.device import device_results

        display_facts, display_report = device_results(
            catalog,
            challenge,
            folder,
            tier,
            next(iter(builds)),
            actual_machines,
            models,
            observed_software,
            subject,
            packages,
            run_ids,
        )
        facts.extend(display_facts)
    totals = metrics.aggregate(catalog, facts)
    require(not any(r.get("violated") for r in totals), "nonzero hard constraint")
    if complete:
        for platform in PLATFORMS:
            keys = {m["metric"] for m in totals if m["slice"] == platform}
            hard = {k for k, v in metrics.specifications(catalog).items() if v["direction"] == "zero"}
            require(hard <= keys, "missing observations for hard constraints")
    require(len(set(actual_machines.values())) == 2, "record clients separately")
    if tier == "L4":
        require(subject["assets"] == installed_assets, "missing installation readback")
        for key, platform in (("StarDive-macOS.dmg", "macos"), ("StarDive-windows-x64.exe", "windows")):
            if key in subject["assets"]:
                require(
                    subject["assets"][key] == packages[platform],
                    "the tested package is not the selected candidate",
                )
        if (
            "StarDive-windows-x64.msi" in subject["assets"]
            and "StarDive-windows-x64.exe" not in subject["assets"]
        ):
            require(
                subject["assets"]["StarDive-windows-x64.msi"] == packages["windows"], "untested installer"
            )
    return dict(
        level=tier,
        status="verified",
        actor="stardive",
        rows=len(runs),
        build=next(iter(builds)),
        packages=packages,
        models=models,
        selected=len(plan["targets"]),
        full_scope=complete,
        displays=display_report,
        metrics=totals,
        subject=subject,
        installed=installed_assets,
        plan=hash_object(plan),
    )


def gate(catalog, tier, challenge=None, folder=None):
    require(tier in {k for k, _, _ in LEVELS}, "unknown level")
    if tier == "L0":
        return dict(
            level=tier,
            status="verified",
            scope="catalog_and_contract",
            agent="not_run",
            **{"admitted": catalog.summary()["eligible"]},
            exit=0,
        )
    if tier == "L1":
        rows = metrics.reference_metrics(catalog)
        require(not any(m.get("violated") for m in rows), "recorded hard-limit violation")
        return dict(
            level=tier,
            status="verified",
            scope="recomputed_original_records",
            observations=len(catalog.jobs),
            profiles=catalog.matrix["summary"]["profiles"],
            display_cases=catalog.screens["summary"]["n"],
            agent="not_run",
            exit=0,
        )
    if not challenge or not folder:
        return dict(
            level=tier, status="not_run", reason="independent device receipts missing", release=False, exit=2
        )
    r = check_candidate(catalog, challenge, folder, tier)
    # Focused reports are useful to their authors but may not authorize a release.
    complete = r["full_scope"]
    return dict(r, release=False, requires_all_levels=True, exit=0 if complete else 2)
