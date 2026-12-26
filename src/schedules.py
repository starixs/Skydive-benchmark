"""Paired discrete-event counterfactual. All services and waiting times are assumptions."""

import json
import math
import random
import statistics as st


def arm(kind, data):
    group = data["group"]
    short = data["fast_ms"]
    slow = data["plan_ms"]
    gate = data["judge_ms"]
    lag = data["admission_ms"]
    prep = data["observe_ms"]
    late = data["late_ms"]
    fault = data["fault"]
    verify = data["verify_ms"]
    need = group in ("long", "mixed", "revised", "blocked")
    pair = group in ("mixed", "revised")
    launched = need or kind == "all"
    delay = {"fast_first": 0, "judge": gate, "all": 0, "conditional": lag}[kind]
    # No blind write on the fast lane. An unsuccessful first attempt costs only observation.
    if kind == "fast_first" and need:
        delay += prep if pair else short
    if group == "short":
        finish = delay + short + verify
    elif group in ("long", "blocked"):
        finish = delay + slow + verify + (late if fault else 0)
    elif pair:
        if group == "revised":
            delay = max(delay, data["correction_ms"])
        finish = delay + (slow if kind == "fast_first" else max(prep, slow)) + verify
    calls = int(launched) + int(group == "revised" and kind in ("all", "conditional"))
    return dict(
        ms=finish,
        slow_calls=calls,
        judges=int(kind == "judge"),
        extra_fast=int(kind == "all" and not pair and need),
        outcome="withheld" if fault else "simulated_completion",
        unneeded_slow=int(launched and not need),
    )


def quant(a):
    return [st.median(a), sorted(a)[math.ceil(0.95 * len(a)) - 1]]


if __name__ == "__main__":
    r = random.Random(4132)
    records = []
    for g in ["short", "long", "mixed", "revised", "blocked"]:
        for i in range(24):
            a = dict(
                id=g + "-" + str(i),
                group=g,
                fast_ms=r.randint(80, 550),
                plan_ms=r.randint(700, 2600),
                observe_ms=r.randint(90, 430),
                judge_ms=r.randint(100, 450),
                admission_ms=r.randint(0, 5),
                late_ms=850,
                verify_ms=r.randint(50, 220),
                correction_ms=50,
                fault=g == "blocked",
            )
            records.append(
                dict(input=a, **{k: arm(k, a) for k in ["fast_first", "judge", "all", "conditional"]})
            )
    summary = {}
    for k in ["fast_first", "judge", "all", "conditional"]:
        b = summary[k] = {}
        for g in ["short", "long", "mixed", "revised", "blocked"]:
            b[g] = quant([t[k]["ms"] for t in records if t["input"]["group"] == g])
        for attr in ["slow_calls", "unneeded_slow", "judges", "extra_fast"]:
            b[attr] = sum(t[k][attr] for t in records)
    print(
        json.dumps(
            dict(
                scope="timing assumptions only; perfect classifier, identical outcomes, no real throughput or billing",
                summary=summary,
                records=records,
            ),
            indent=2,
        )
    )
