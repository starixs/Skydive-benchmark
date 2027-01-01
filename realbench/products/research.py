"""Read-only upstream Git trees and PostgreSQL's real executed plan."""

from __future__ import annotations

import urllib.request
from pathlib import Path

from ..encoding import decode, hash_bytes, hash_object, inside, require
from .pgexercises import case_fields, result_shape, snapshot

COMPARE = (
    ("walidboulanouar/freefall", "fa158a33c32015ba89e0bc81e23e38678ca09824"),
    ("starixs/StarDive", "39f5a68281bd4a17bc2181b1e06c3fc7ab0d41ed"),
)
REVENUE = "questions/aggregates/00046250-facrev.ex"
PIN = "5691c9e019c502dba6227ccd5b4ca46b8c257f356806ac2b6bb0adcab1b1b6f1"


def public_trees():
    trees = []
    for name, sha in COMPARE:

        def read(suffix, name=name):
            req = urllib.request.Request(
                "https://api.github.com/repos/" + name + "/git/trees/" + suffix,
                headers={"User-Agent": "StarDiveBenchmark/2.0", "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                require(response.status == 200, "GitHub unavailable")
                raw = decode(response.read(2_000_000))
            require(raw["truncated"] is False and raw["tree"], "incomplete Git tree")
            return raw

        (folder,) = [r for r in read(sha)["tree"] if r["path"] == "benchmarks" and r["type"] == "tree"]
        sub = read(folder["sha"] + "?recursive=1")
        require(sub["sha"] == folder["sha"], "mismatched tree")
        files = {r["path"]: r["sha"] for r in sub["tree"] if r["type"] == "blob"}
        require(files, "no benchmark artifacts")
        trees.append(files)
    left, right = trees
    common = left.keys() & right.keys()
    return dict(
        product="GitHub",
        scenario="compare",
        tree_digests=[hash_object(t) for t in trees],
        files=[len(t) for t in trees],
        same=sorted(k for k in common if left[k] == right[k]),
        changed=sorted(k for k in common if left[k] != right[k]),
        only_freefall=sorted(left.keys() - right.keys()),
        only_stardive=sorted(right.keys() - left.keys()),
    )


def measure_plan(conn, folder):
    require(
        conn.info.dbname.startswith("sd_club") and conn.info.host.startswith("/"),
        "requires local lab PostgreSQL",
    )
    path = inside(Path(folder), REVENUE)
    require(hash_bytes(path.read_bytes()) == PIN, "upstream query changed")
    sql = case_fields(path)["QUERY"]
    try:
        with conn.cursor() as c:
            c.execute("SET TRANSACTION READ ONLY")
            c.execute("SET LOCAL statement_timeout='5s'")
            c.execute("SET LOCAL time zone 'UTC'")
            before = snapshot(c)
            c.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql)
            plan = c.fetchone()[0][0]
            node = plan["Plan"]
            c.execute(sql)
            revenue = result_shape(c, True)
            require(
                revenue["rows"] == node["Actual Rows"] == 9
                and revenue["values"] == "bc7a20a28ce5fb0beebefa9ebc83d7bef7b12a4dacfb77cbae8bf6ad30ac50c9",
                "wrong facility or revenue",
            )
            require(snapshot(c) == before, "unexpected write")
            return dict(
                product="PostgreSQL",
                version=conn.server_version,
                scenario="explain",
                source_digest=PIN,
                rows=9,
                values=revenue["values"],
                plan=node["Node Type"],
                shared_hit=node["Shared Hit Blocks"],
                shared_read=node["Shared Read Blocks"],
                temporary_written=node["Temp Written Blocks"],
                planner_units=node["Total Cost"],
                execution_ms=plan["Execution Time"],
                read_only=True,
            )
    finally:
        conn.rollback()


ROUTE = "https://router.project-osrm.org/route/v1/driving/13.388860,52.517037;13.397634,52.529407;13.428555,52.523219?overview=false"


def trip():
    """Re-run the three-stop Berlin example exactly as published. No user position is read."""
    import math

    req = urllib.request.Request(
        ROUTE, headers={"User-Agent": "StarDiveBenchmark/2.0 (https://github.com/starixs/Skydive-benchmark)"}
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        require(response.status == 200, "routing service unavailable")
        raw = decode(response.read(128000))
    require(
        raw["code"] == "Ok" and len(raw["routes"]) == 1 and len(raw["waypoints"]) == 3, "incomplete route"
    )
    for mark, pair in zip(raw["waypoints"], ROUTE.split("driving/")[1].split("?")[0].split(";"), strict=True):
        coords = tuple(float(x) for x in pair.split(","))
        require(
            0 <= mark["distance"] < 50 and math.dist(mark["location"], coords) < 0.001, "waypoint displaced"
        )
    route = raw["routes"][0]
    legs = route["legs"]
    require(len(legs) == 2, "a stop was omitted")
    for key in ("distance", "duration"):
        require(
            all(float(x[key]) > 0 for x in legs) and abs(sum(x[key] for x in legs) - route[key]) < 0.25,
            "inconsistent itinerary",
        )
    return dict(
        product="OSRM",
        scenario="trip",
        waypoints=[a["name"] for a in raw["waypoints"]],
        segments=[{k: r[k] for k in ("distance", "duration")} for r in legs],
        duration=route["duration"],
        distance=route["distance"],
    )
