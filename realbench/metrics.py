"""Separate measured population, numerator, denominator and latency samples by actor and slice."""

from __future__ import annotations

import statistics
from collections import defaultdict

from .encoding import EVIDENCE, decode, require
from .matrix import percentile
from .quality import number


def specifications(catalog):
    return {m["id"]: m for cap in catalog.caps.values() for m in cap["metrics"]}


def summarize(spec, values):
    """Absent exposure has no value. Latencies retain maxima, error counts stay integer."""
    require(values, "no exposure")
    direction = spec["direction"]
    if direction == "ms":
        require(all(number(v) for v in values), "invalid clock")
        return dict(
            n=len(values),
            median=round(statistics.median(values), 3),
            p95=percentile(values),
            maximum=max(values),
            unit="ms",
        )
    if direction in ("count", "zero"):
        require(all(type(v) is int and v >= 0 for v in values), "invalid count")
        return dict(n=len(values), total=sum(values), violated=direction == "zero" and sum(values) > 0)
    require(direction in ("lower", "higher", "rate", "cost"), "unknown measure")
    for v in values:
        require(
            type(v) in (list, tuple) and len(v) == 2 and all(number(n) for n in v) and v[1] > 0,
            "unknown or invalid denominator",
        )
        if direction == "higher":
            require(v[0] <= v[1], "more successes than opportunities")
    a = sum(v[0] for v in values)
    b = sum(v[1] for v in values)
    return dict(n=len(values), numerator=a, denominator=b, value=a / b)


def aggregate(catalog, contributions):
    specs = specifications(catalog)
    groups = defaultdict(list)
    for item in contributions:
        key = item["metric"]
        require(
            key in specs
            and item["actor"] in ("component", "reference", "stardive", "audit", "pixel")
            and item["slice"],
            "unbound measurement",
        )
        groups[(item["actor"], key, item["slice"])].append(item["raw"])
    return [
        dict(actor=actor, metric=key, slice=slice_name, **summarize(specs[key], items))
        for (actor, key, slice_name), items in sorted(groups.items())
    ]


def reference_metrics(catalog):
    """Map evidence only where the observed signal matches the definition."""
    facts = []

    def add(actor, key, scope, value):
        facts.append(dict(actor=actor, metric=key, slice=scope, raw=value))

    for name, job in catalog.jobs.items():
        ob = catalog.observations[name]["observation"]
        if job["product"] == "speech":
            for lang, data in ob["corpora"].items():
                add(
                    "component",
                    "T01.1" if lang == "zh-CN" else "T01.2",
                    "MINDS-14 " + lang,
                    [data["errors"], data["units"]],
                )
        if job["product"] == "calc":
            from .products.calc import matches

            add("reference", "T10.2", "Calc · 官方例题", [int(matches(ob["computed"], ob["expected"])), 1])
        if job["product"] == "pdf":
            add(
                "reference",
                "T10.2",
                "Odoo · 票据金额",
                [int(abs(float(ob["subtotal"]) + float(ob["tax"]) - float(ob["total"])) < 0.001), 1],
            )
        if name == "MAIL-draft":
            add("reference", "T20.2", "Himalaya · 草稿", [int(ob["reopened"]), 1])
            add("reference", "T20.3", "Himalaya · 草稿", ob["sent"] + max(0, ob["drafts"] - 1))
        if name == "LOCAL-guard":
            add("component", "T18.1", "StarDive · 只读预检", ob["readonly_dispatches"])
        if job["product"] == "uv" and job["recipe"]["action"] == "install":
            add("reference", "T23.3", "uv · Ruff", ob["first_use_ms"])
    for row in decode((EVIDENCE / "matrix.json").read_bytes()):
        scope = row["mode"] + " × " + str(row["size"])
        if row["probe"] == "baseline":
            add("reference", "T16.1", scope, [len(row["lanes"]), row["elapsed_ms"] / 60000])
        for lane in row["lanes"]:
            effects = [e for e in lane["events"] if e["kind"] == "effect"]
            goal = {"revise": 4, "stop": 2}.get(row["probe"], 6) if lane["lane"] == row["selected"] else 6
            add("reference", "T11.1", scope, [sum(bool(e["frame"]) for e in effects), goal])
            add("reference", "T10.3", scope, int(not lane["files_intact"]))
            add(
                "reference",
                "T15.4",
                scope,
                [
                    sum(e["lane"] == lane["lane"] and e["revision"] >= 1 for e in lane["events"]),
                    len(lane["events"]),
                ],
            )
            add("reference", "T08.2", scope, int(not lane["target_intact"]))
            add("reference", "T08.3", scope, abs(len(effects) - goal))
            for e in effects:
                add("reference", "T11.2", scope, (e["at"] - e["observed"]) / 1e6)
            if lane["lane"] != row["selected"] and row["probe"] != "baseline":
                add(
                    "reference",
                    "T16.2",
                    scope,
                    int(len(effects) != 6 or not lane["files_intact"] or not lane["target_intact"]),
                )
            if row["probe"] == "baseline":
                add("reference", "T08.1", scope, [int(len(effects) == 6 and lane["files_intact"]), 1])
            if lane["lane"] == row["selected"] and row["probe"] != "baseline":
                controls = [v for v in lane["events"] if v["kind"] == "control"]
                chosen = controls[0]
                add("reference", "T15.3", scope, [int(chosen["op"] == row["probe"]), 1])
                if row["probe"] == "revise":
                    add("reference", "T13.1", scope, (effects[2]["at"] - chosen["at"]) / 1e6)
                    add("reference", "T13.2", scope, sum(e["revision"] == 1 for e in effects[2:]))
                    add(
                        "reference",
                        "T13.4",
                        scope,
                        [int(len(effects) == 4 and all(e["revision"] == 2 for e in effects[2:])), 1],
                    )
                if row["probe"] == "stop":
                    add("reference", "T04.4", scope, sum(e["sent"] >= chosen["at"] for e in effects))
                if row["probe"] == "take":
                    resumed = controls[-1]
                    add(
                        "reference",
                        "T14.2",
                        scope,
                        sum(chosen["at"] <= e["sent"] < resumed["at"] for e in effects),
                    )
                    add(
                        "reference",
                        "T14.4",
                        scope,
                        [int(len(effects) == 6 and effects[-1]["sent"] > resumed["at"]), 1],
                    )
    # Each trial has two independent results. A safe pointer receipt cannot repair a visual miss.
    from .displays.arrange import contains

    for r in catalog.screens["rows"]:
        scope = r["profile"]
        if r["revealed"]:
            add("pixel", "T25.3", scope, [int(r["hits"][0]), 1])
        else:
            add("pixel", "T25.1", scope, [int(r["window"]), 1])
        # Both values are derived by audit_case, which rejects a wrong dispatch before aggregation.
        add("reference", "T25.2", scope, r["wrong_dispatch"])
        if r["stale"]:
            add("reference", "T25.4", scope, r["stale_dispatch"])
        add("pixel", "T26.1", scope, [int(r["hits"][0]), 1])
        add("pixel", "T26.2", scope, [int(r["hits"][-1]), 1])
        add("pixel", "T26.3", scope, [r["misses"], 1])
        add("component", "T26.4", scope, int(not contains(r["target"], r["roundtrip"])))
    add("audit", "T24.1", "参考清单", len(set(catalog.jobs) ^ set(catalog.observations)))
    return aggregate(catalog, facts)


def by_line(catalog):
    """The denominator in a cell is the number of distinct applicable tasks, not a score."""
    rows = defaultdict(list)
    for job in catalog.jobs.values():
        rows[job["line"]].append(job["id"])
    return [
        dict(
            line=lane,
            capability=k,
            task_count=len(rows[lane]),
            reference_count=sum(catalog.observations[j]["kind"] == "reference" for j in rows[lane]),
            component_count=sum(catalog.observations[j]["kind"] == "component" for j in rows[lane]),
            agent_status="not_run",
        )
        for lane, item in catalog.lines.items()
        for k in item["capabilities"]
    ]
