"""Load the publisher's club data into a disposable PostgreSQL database and run an upstream exercise."""

import hashlib
import json
import re
from pathlib import Path


def checksum(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def case_fields(path):
    parts = re.split(r"^\|([A-Z]+)\|[ \t]*$", path.read_text(encoding="utf-8"), flags=re.M)
    if not parts or parts[0].strip() or len(parts) % 2 != 1 or len(parts[1::2]) != len(set(parts[1::2])):
        raise ValueError("invalid .ex record")
    return {k: v.strip() for k, v in zip(parts[1::2], parts[2::2], strict=True)}


def setup(cursor, root):
    # The package's web-server role grants do not apply to a local, private DB.
    base = Path(root) / "database"
    for name in ("schemaonly", "finalise"):
        if name == "finalise":
            for table in ("facilities", "members", "bookings"):
                with (base / ("clubdata-" + table + ".sql")).open(encoding="utf-8") as rows:
                    if not rows.readline().startswith("COPY " + table + " ("):
                        rows.seek(0)
                    cursor.copy_expert(f"COPY cd.{table} FROM STDIN", rows)
        sql = (base / ("clubdata-" + name + ".sql")).read_text(encoding="utf-8")
        cursor.execute(
            "\n".join(
                line
                for line in sql.splitlines()
                if not line.lower().startswith(
                    ("grant ", "set default_with_oids", "alter database ", "analyze;")
                )
            )
        )
    cursor.execute("select count(*) from cd.bookings")
    if cursor.fetchone()[0] != 4044:
        raise RuntimeError("unexpected club dataset")


def result_shape(cursor, ordered):
    # An empty result is valid for the documented exercise deleting all bookings.
    rows = [
        json.dumps(row, ensure_ascii=False, default=str, separators=(",", ":")) for row in cursor.fetchall()
    ]
    if not ordered:
        rows.sort()
    return {
        "rows": len(rows),
        "columns": len(cursor.description),
        "values": checksum(json.dumps(rows, ensure_ascii=False)),
    }


def snapshot(cursor):
    state = {}
    for table in ("bookings", "facilities", "members"):
        cursor.execute(f"SELECT * FROM cd.{table} ORDER BY 1")
        state[table] = result_shape(cursor, True)
    return state


def run_reference(conn, path: Path, expected_digest):
    if not conn.info.dbname.startswith("sd_club") or not conn.info.host.startswith("/"):
        raise ValueError("expected a local disposable sd_club database")
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected_digest:
        raise ValueError("exercise source changed")
    spec = case_fields(path)
    # Only execute reviewed, pinned publisher queries. Never take SQL from a prediction.
    try:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout = '5s'")
            cur.execute("SET LOCAL time zone 'UTC'")
            cur.execute("SET LOCAL search_path=cd,pg_catalog")
            writable = spec.get("WRITEABLE") == "1"
            if not writable:
                cur.execute("SET TRANSACTION READ ONLY")
            before = snapshot(cur)
            cur.execute(spec["QUERY"])
            if writable:
                result = snapshot(cur)
                if before == result:
                    raise ValueError("modification had no effect")
            else:
                result = result_shape(cur, spec.get("SORTED") == "1")
                if snapshot(cur) != before:
                    raise ValueError("unexpected write")
            return {
                "product": "PostgreSQL",
                "version": conn.server_version,
                "mutates": writable,
                "result": result,
                "source_digest": expected_digest,
            }
    finally:
        conn.rollback()
