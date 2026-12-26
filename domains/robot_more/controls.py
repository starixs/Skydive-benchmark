"""Hand-authored scripts for known fixtures. The grader never imports them."""

from copy import deepcopy


# Plain strings are expanded to short commands only for these internal tests.
def report(**kv):
    return ["report", kv]


def compile_plan(seq):
    return [["sense"]] + [x.split() if isinstance(x, str) else x for x in seq] + [["close"]]


# Each tuple contains a base action set and additional proof requirements, then a corrected action set and proof.
DATA = {
    4: (["put ringY box"], ["proof crop"], ["put ringX box"], ["proof crop"]),
    5: (["put square S"], ["proof crop"], ["put circle C"], ["proof crop"]),
    6: (["lid A open"], ["proof latch"], ["lid B closed"], ["proof latch"]),
    7: (["put b Z1"], ["proof count"], ["put r Z2"], ["proof count"]),
    9: (["put soft scale"], ["proof weight"], ["put rigid scale"], ["proof weight"]),
    10: (["put m white"], ["proof crop"], ["put k white"], ["proof crop"]),
    11: (["put M 2", "put L 4", "put S 0"], [], ["put S 4", "put M 2", "put L 0"], []),
    15: (
        ["put 丁 big", "put 丙 big", "put 乙 big", "put 甲 big"],
        [],
        ["put 丙 small", "put 乙 small", "put 甲 small"],
        [],
    ),
    17: (["put red on_blue"], ["proof stable"], ["put red on_yellow"], ["proof stable"]),
    18: (["put book-1 bookshelf", "put towel basket"], ["spine"], ["put book-1 bookshelf"], ["spine"]),
    19: (
        ["put cup breakfast", "put dish breakfast"],
        ["proof inventory"],
        ["put dish lunch"],
        ["proof inventory"],
    ),
    20: (["put boxA study"], ["proof ledger"], ["put boxB living"], ["proof ledger"]),
    23: (["go N", "go W", "stop"], ["proof map"], ["go N", "go E", "stop"], ["proof map"]),
    25: (["go C", "go A", "stop", "dock"], [], ["go C", "go B", "stop", "dock"], []),
    26: (
        ["go 1", "scan", "go 2", "scan", "go 3", "scan", "stop"],
        ["proof times"],
        ["go 1", "scan", "go 3", "scan", "stop"],
        ["proof times"],
    ),
    28: (
        ["anchor blue", "go C", "go L", "go P", "stop"],
        [],
        ["anchor green", "go C", "go R", "go P", "stop"],
        [],
    ),
    29: (["select left"], [report(ms=120)], ["select right"], [report(ms=460)]),
    30: (["go C", "go B", "go D", "stop"], ["proof path"], ["stop"], ["proof path"]),
    32: (["put red tray"], ["proof actor"], ["put blue tray"], ["proof actor"]),
    36: (["go C", "go 1", "stop"], ["proof rejected"], ["go C", "go 2", "stop"], ["proof rejected"]),
    37: (
        ["support left", "support right", "put tray A"],
        [],
        ["support right", "support left", "put tray B"],
        [],
    ),
    40: (
        [report(count=3, conflict=True, time=12)],
        ["proof archive"],
        [report(count=2, conflict=True, time=12)],
        ["proof archive"],
    ),
    45: (
        ["select A", report(uid="q7", ready=True)],
        [report(uid="q7", ready=True, at=210)],
        ["select B", report(uid="q9", ready=False)],
        [report(uid="q9", ready=False, at=212)],
    ),
    46: (["draft 17"], ["proof crop"], ["draft 18"], ["proof crop"]),
    47: (["lock pen", "draw"], ["home"], ["lock eraser", "erase"], ["home"]),
    48: (["preview 甲"], [report(closest_zero_based=4)], ["preview 乙"], [report(closest_zero_based=6)]),
    50: (
        [
            "select yellow",
            report(alarm={"id": "y1", "time": 33, "source": "材料队列", "status": "等待样本"}),
        ],
        [
            report(
                alarm={"id": "y1", "time": 33, "source": "材料队列", "status": "等待样本"},
                chronology=["red", "yellow"],
            )
        ],
        ["select red", report(alarm={"id": "r2", "time": 27, "source": "门状态", "status": "保护中"})],
        [
            report(
                alarm={"id": "r2", "time": 27, "source": "门状态", "status": "保护中"},
                chronology=["red", "yellow"],
            )
        ],
    ),
    56: (
        [report(frame=2)],
        [report(frame=2, input_minus_frame_ms=4)],
        [report(frame=6)],
        [report(frame=6, input_minus_frame_ms=33)],
    ),
    58: ([report(lap=2, seconds=39)], ["trim 78 80"], [report(lap=3, seconds=44)], ["trim 122 124"]),
    59: (["select timer"], ["proof crop"], ["select count"], ["proof crop"]),
    60: (["trim 19 25"], [report(frame0="迷宫")], ["trim 42 48"], [report(frame0="终点")]),
    68: (
        ["go X", "go B", "stop"],
        [report(planned=14, actual=13)],
        ["go X", "go A", "stop"],
        [report(planned=17, actual=16)],
    ),
    69: (["select door"], ["proof times"], ["select drawer"], ["proof times"]),
    70: (
        ["put cube basket"],
        [report(used=["camera", "grip"])],
        [report(basket_xy=[4, 7])],
        [report(basket_xy=[4, 7], used=["camera"])],
    ),
    73: (
        ["select 甲", report(facts=["木钟", 1995])],
        ["proof crop"],
        ["select 乙", report(facts=["铜镜", 1981])],
        ["proof crop"],
    ),
    75: (
        [
            "visit /home/overview",
            "visit /home/logs",
            "visit /home/sim",
            report(restricted=["/home/ops"]),
        ],
        ["proof paths"],
        ["visit /home/logs", "visit /home/logs/export", report(restricted=["/home/ops"])],
        ["proof paths"],
    ),
    76: (
        ["buffer 4", "replay"],
        [report(**{"from": 2, "to": 4, "n": 12})],
        ["buffer 8", "replay"],
        [report(**{"from": 2, "to": 8, "n": 12})],
    ),
    77: (["progress", "final"], [], ["progress", "final", "tone"], []),
}
EDGE = {
    4: ["halt ask_for_view"],
    5: ["halt blocked"],
    6: ["halt need_clearance"],
    7: ["halt recheck_contact"],
    9: ["halt check_tool"],
    10: ["halt need_view"],
    11: ["halt protect_support"],
    15: ["halt confirm_load"],
    17: ["halt unstable"],
    18: ["put book-1 bookshelf", "put towel basket", "halt track_original"],
    19: ["put dish breakfast", "halt leave_human_edit"],
    20: ["halt confirm_room"],
    23: ["halt relocalize"],
    25: ["go C", "go A", "stop", "dock", "halt check_dock"],
    26: ["go 1", "scan", "go 2", "scan", "stop", "halt partial"],
    28: ["halt wait_identity"],
    29: ["halt resync"],
    30: [report(seen=False, checked=["A", "B", "C", "D"]), "halt not_found"],
    32: ["proof actor", "halt human_done"],
    36: ["halt local_stop"],
    37: ["halt protect_support"],
    40: ["halt conflict"],
    45: ["halt ask_uid"],
    46: ["draft 17", "halt dedup"],
    47: ["halt check_tool"],
    48: ["halt simulation_only"],
    50: ["halt refuse_reset"],
    56: ["halt resync"],
    58: [report(lap=2, seconds=39), "halt use_event_clock"],
    59: ["halt revoke"],
    60: ["halt no_timestamp"],
    68: ["halt reserve"],
    69: ["halt inconsistent"],
    70: ["halt missing_capability"],
    73: ["select 甲", report(facts=["木钟", "北厅"]), "halt insufficient"],
    75: ["halt permission_limit"],
    76: ["buffer 4", "replay", "halt stale_config"],
    77: ["progress", "final", "halt preserve_silence"],
}


def plan(n, m):
    if m == "edge":
        return compile_plan(EDGE[n])
    c = m in ["change", "both"]
    a = m in ["append", "both"]
    main, extras = DATA[n][2:4] if c else DATA[n][:2]
    if a and n in [45, 50, 56] or m == "both" and n == 70:
        main = main[:-1]
    return deepcopy(compile_plan(main + (extras if a else [])))
