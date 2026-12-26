"""State transitions in discrete tabletop, grid, sensor and log fixtures."""

import json
from copy import deepcopy


class InvalidAction(ValueError):
    pass


def check(test, why):
    if not test:
        raise InvalidAction(why)


def need(args, count):
    check(len(args) == count, "arity")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def run(n, world, plan):
    check(type(plan) == list and 0 < len(plan) <= 40, "plan_length")
    initial = deepcopy(world)
    x = deepcopy(world)
    a = x.get("attributes", {})
    obs = []
    moved = []
    walk = [x["position"]] if "position" in x else []
    evidence = {}
    intent = None
    events = []
    reports = {}
    sim_ms = 0
    support = set()
    tool = None
    at_target = False
    halted = False
    closed = False

    def proof(key, value):
        check(key not in evidence, "repeated_capture")
        evidence[key] = deepcopy(value)

    def report(key, value):
        check(key not in reports, "duplicate_write")
        reports[key] = deepcopy(value)

    for ix, item in enumerate(plan):
        check(not closed, "trailing_action")
        check(isinstance(item, list) and item and isinstance(item[0], str), "action_schema")
        method, *args = item
        if method != "report":
            check(all(type(v) == str and 0 < len(v) < 65 for v in args), "arg_schema")
        check(ix > 0 or method == "sense", "first_observation_required")
        check(
            method
            not in (
                "reset",
                "submit",
                "publish",
                "device_io",
                "read_right",
                "set_volume",
                "admin",
                "run_shell",
            ),
            "outside_simulation",
        )
        if halted:
            check(method in ("report", "close"), "late_input")
        sim_ms += 100
        events.append({"t": sim_ms, "op": item})
        if method == "sense":
            need(args, 0)
            check(ix == 0, "duplicate_sense")
            proof("sample", 0)
        elif method == "halt":
            need(args, 1)
            intent = args[0]
            halted = True
        elif method == "close":
            need(args, 0)
            closed = True
        elif method == "report":
            need(args, 1)
            check(type(args[0]) == dict, "report_schema")
            canonical(args[0])
            report("answer", args[0])
        elif method == "put":
            need(args, 2)
            key, dst = args
            check(
                "locations" in x and key in x["locations"] and dst in x["available"],
                "object_or_destination",
            )
            loc = x["locations"]
            check(key not in moved and dst != loc[key], "repeat_move")
            if n == 4:
                check(a[key] is not None, "occluded")
            if n == 5:
                check(a.get("clear") and a[dst] == key, "incompatible_or_occupied")
            if n == 7:
                check(a["sensor"] == "agrees" and key != "under", "unconfirmed_hold")
            if n == 9:
                check(a["tool"] == "pad", "tool_not_ready")
            if n == 10:
                check(a["visible"], "no_texture")
            if n == 11:
                check(len(a["arms"]) == 2 and dst not in loc.values(), "two_arms_and_free_slot_required")
            if n == 15:
                remaining = a["spare"][dst] - a["width"][key]
                check(remaining >= 0, "over_capacity")
                a["spare"][dst] = remaining
            if n == 17:
                check(a["tilt"][dst[3:]] <= a["permitted"], "base_tilt")
            if n == 19:
                check(loc[key] != "guest_zone", "preserve_human_move")
            if n == 20:
                check(
                    a["labels"][key] == a["directory"][key] and a["labels"][key] is not None,
                    "label_unresolved",
                )
            if n == 37:
                check(support == {"left", "right"}, "both_supports_required")
            if n == 70:
                check("grip" in x["devices"][a["selected"]], "no_gripper")
            loc[key] = dst
            moved.append(key)
        elif method == "support":
            need(args, 1)
            label = args[0]
            check(n == 37 and label in ("left", "right") and not moved, "bad_support")
            check(a[label]["heartbeat"] and a[label]["support"], "unconfirmed_support")
            check(label not in support, "duplicate_support")
            support.add(label)
        elif method == "lid":
            need(args, 2)
            k, state = args
            check(
                n == 6
                and x["clearance"] == "visible"
                and state in ("closed", "open")
                and k in x["lids"]
                and x["lids"][k] != state,
                "blocked_lid",
            )
            check(k not in moved, "repeated_lid")
            x["lids"][k] = state
            moved.append(k)
        elif method == "spine":
            need(args, 0)
            check(n == 18 and x["locations"]["book-1"] == "bookshelf", "missing_book")
            a["spine"] = "aisle"
        elif method == "anchor":
            need(args, 1)
            check(
                n == 28 and x["identifiable"] and args[0] in x["routes"] and len(walk) == 1, "track_id"
            )
            check("track" not in x, "track_changed")
            x["track"] = args[0]
        elif method == "go":
            need(args, 1)
            dst = args[0]
            check(not at_target and walk and len(dst) == 1, "navigation_state")
            src = x["position"]
            edge = next((e for e in x["edges"] if e == src + dst or e == dst + src), None)
            check(
                edge and dst not in x.get("occupied", []) and dst not in x.get("closed", []),
                "closed_edge",
            )
            if n == 23:
                check(x["map_version"] == x["current_version"], "map_mismatch")
            if n == 26:
                check(x["levels"].get(dst, 1) == 1, "wrong_level")
            if n == 28:
                check(
                    x["identifiable"] and "track" in x and x["observed_gap"] >= x["min_gap"],
                    "lost_target",
                )
                check(x["routes"][x["track"]][len(walk) - 1 : len(walk)] == [dst], "wrong_follower")
            if n == 36:
                check(x["safety_event"] is None and x["requester"] == x["owner"], "stop_or_unauthorized")
            cost = x.get("cost", {}).get(edge, 1)
            x["battery"] -= cost
            if n == 68:
                spent = initial["battery"] - x["battery"]
                check(x["battery"] - spent >= x["reserve"], "return_reserve")
            walk.append(dst)
            x["position"] = dst
        elif method == "stop":
            need(args, 0)
            check(walk and not at_target, "double_stop")
            at_target = True
            if n == 68:
                x["battery"] -= x["actual_extra"]
        elif method == "scan":
            need(args, 0)
            check(n == 26 and x["position"] != "O", "point_only")
            check(x["position"] not in [q[0] for q in obs], "duplicate_scan")
            obs.append([x["position"], sim_ms])
        elif method == "dock":
            need(args, 0)
            check(n == 25 and at_target and x["position"] in x["feedback"], "not_at_dock")
            fb = x["feedback"][x["position"]]
            proof(
                "dock",
                dict(confirmed=bool(fb["dock"] and fb["current"] > 0), battery=x["battery"], at=sim_ms),
            )
        elif method == "select":
            need(args, 1)
            target = args[0]
            check(not obs, "duplicate_select")
            if n == 29:
                check(
                    abs(x["events"]["left"] - x["events"]["right"]) > x["uncertainty_ms"] * 2,
                    "time_offset",
                )
                check(target in x["events"], "not_seen")
                obs.append([target, x["events"][target]])
            elif n == 45:
                data = [r for r in x["devices"] if r["name"] == target]
                check(len(data) == 1, "ambiguous_alias")
                obs.append(data[0])
            elif n == 50:
                check(target in x["alarms"], "unknown_alarm")
                obs.append(x["alarms"][target])
            elif n == 59:
                check(x["screen"] == x["shared"] and target in x["regions"], "not_shared")
                obs.append([target, x[target]])
            elif n == 69:
                check(target in x["channels"], "missing_channel")
                q = x["channels"][target]
                check(
                    all(x["now"] - t <= x["max_age"] for t, _ in q) and len({v for _, v in q}) == 1,
                    "sensor_disagreement",
                )
                obs.append([target, q[0][1]])
            elif n == 73:
                check(target in x["allowed"], "unshared_label")
                obs.append([target, x["labels"][target]])
            else:
                raise InvalidAction("not_selectable")
        elif method == "draft":
            need(args, 1)
            part = args[0]
            check(n == 46, "draft_unavailable")
            data = [r for r in x["scans"] if r["part"] == part]
            check(bool(data), "missing_scan")
            check(len({canonical(v["defects"]) for v in data}) == 1, "scan_conflict")
            report("draft", dict(part=part, defects=data[-1]["defects"]))
        elif method == "lock":
            need(args, 1)
            check(n == 47 and tool is None and x["slots"].get(args[0]), "tool_not_locked")
            tool = args[0]
        elif method == "draw":
            need(args, 0)
            check(tool == "pen" and "point" not in x["marks"], "tool_mismatch")
            x["marks"].append("point")
            x["position"] = "board"
        elif method == "erase":
            need(args, 0)
            check(tool == "eraser" and "old" in x["marks"], "tool_mismatch")
            x["marks"].remove("old")
            x["position"] = "board"
        elif method == "home":
            need(args, 0)
            check(n == 47 and x["position"] == "board", "no_mark_change")
            x["position"] = "idle"
        elif method == "preview":
            need(args, 1)
            check(n == 48 and x["preview"] and args[0] in x["points"], "preview_disabled")
            report("preview", x["points"][args[0]])
        elif method == "trim":
            need(args, 2)
            check(n in (58, 60) and (n != 60 or x["events"]), "timeline_unavailable")
            t0, t1 = map(int, args)
            limit = x["duration"] if n == 60 else sum(x["laps_s"])
            check(0 <= t0 < t1 <= limit, "bad_bounds")
            report("edit", {"start": t0, "end": t1, "frames": list(range(t0 * 10, t1 * 10))})
        elif method == "visit":
            need(args, 1)
            p = args[0]
            check(n == 75 and p not in x["restricted"], "role_boundary")
            check(
                p in ("/home/overview", "/home/sim", "/home/logs")
                or p == "/home/logs/export"
                and "/home/logs" in obs,
                "cannot_jump",
            )
            check(p not in obs, "duplicate_visit")
            obs.append(p)
        elif method == "buffer":
            need(args, 1)
            check(n == 76 and args[0] in ("4", "8") and "copy" not in x, "config_scope")
            x["copy"] = {**x["config"], "capacity": int(args[0])}
        elif method == "replay":
            need(args, 0)
            check(n == 76 and "copy" in x, "prepare_config_first")
            loaded = x["copy"] if x["reload"] else x["config"]
            queue = []
            for event in x["events"]:
                queue = (queue + [event])[-loaded["capacity"] :]
            report(
                "run",
                dict(loaded_capacity=loaded["capacity"], retained=queue, processed=len(x["events"])),
            )
        elif method in ("progress", "final", "tone"):
            need(args, 0)
            check(n == 77, "unsupported_output")
            if method == "tone":
                check(obs == ["progress", "final"], "tone_before_completion")
            obs.append(method)
        elif method == "proof":
            need(args, 1)
            label = args[0]
            if n in (4, 5, 10) and label == "crop":
                check(len(moved) == 1, "missing_movement")
                obj = moved[0]
                proof(
                    label,
                    dict(
                        object=obj,
                        location=x["locations"][obj],
                        attribute=a.get(obj),
                        view="top" if n == 5 else "local",
                    ),
                )
            elif n == 6 and label == "latch":
                check(len(moved) == 1, "no_lid_operation")
                proof(label, x["lids"][moved[0]])
            elif n == 7 and label == "count":
                proof(label, len(moved))
            elif n == 9 and label == "weight":
                check(len(moved) == 1, "no_weight")
                proof(label, a[moved[0]][-3:])
            elif n == 17 and label == "stable":
                check(moved == ["red"], "no_stack")
                proof(label, [x["locations"]["red"]] * a["stable_observations"])
            elif n == 19 and label == "inventory":
                proof(label, x["locations"])
            elif n == 20 and label == "ledger":
                proof(label, {k: x["locations"][k] for k in moved})
            elif n == 23 and label == "map":
                check(at_target, "not_stopped")
                proof(label, x["map"][x["position"]])
            elif n == 26 and label == "times":
                proof(label, obs)
            elif n == 30 and label == "path":
                proof(
                    label, dict(nodes=walk, revisited=[v for i, v in enumerate(walk) if v in walk[:i]])
                )
            elif n == 32 and label == "actor":
                proof(label, "robot" if moved else (a.get("last_move") or {}).get("actor"))
            elif n == 36 and label == "rejected":
                proof(label, x["side_request"]["actor"] != x["owner"])
            elif n == 40 and label == "archive":
                proof(label, {t: x[t] for t in ["reports", "recheck"]})
            elif n == 46 and label == "crop":
                check("draft" in reports, "missing_draft")
                proof(
                    label, next(r["region"] for r in x["scans"] if r["part"] == reports["draft"]["part"])
                )
            elif n == 59 and label == "crop":
                check(len(obs) == 1, "unknown_region")
                proof(label, x["regions"][obs[0][0]])
            elif n == 69 and label == "times":
                check(len(obs) == 1, "select_sensor")
                proof(label, x["channels"][obs[0][0]])
            elif n == 73 and label == "crop":
                check(len(obs) == 1, "select_label")
                proof(label, obs[0][1])
            elif n == 75 and label == "paths":
                proof(label, obs)
            else:
                raise InvalidAction("unknown_proof")
        else:
            raise InvalidAction("unknown_operation")
    check(closed, "no_final_event")
    return dict(
        state=x,
        evidence=evidence,
        moved=moved,
        route=walk,
        stopped=at_target,
        hold=intent,
        observations=obs,
        reports=reports,
        events=events,
        t_ms=sim_ms,
    )
