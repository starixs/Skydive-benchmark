#!/usr/bin/env python3
"""Reproduce the fixed plans, targeted negatives and independent disk round-trip checks."""
import json
import sys
import tempfile
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from scenes import SEEDS,MODES
from reference import example
from controls import challenges
from lab import pretty,lines,put,run,replay,build,public,prep,observe_staged,advance_staged,score_staged
from world import simulate
from judge import grade

def verify_binding():
    possible=ROOT.parent/"own"/"extra-robot.jsonl"
    if not possible.exists():return "bundled_bindings_only"
    source={r["id"]:r for r in map(json.loads,possible.read_text(encoding="utf-8").splitlines())}
    if not all(row==source[sid]for sid,row in SEEDS.items()):raise ValueError("种子副本与来源不一致")
    return "all_selected_rows_equal"

def export(folder):
    folder.mkdir(exist_ok=False,parents=True)
    for sid in SEEDS:
        for mode in MODES:
            put(folder/"scenarios"/sid/(mode+".json"),pretty(public(sid,mode)))
            put(folder/"controller"/sid/(mode+".json"),pretty(example(sid,mode)))
    control=[{"seed":k,"mode":m,"probe":label,"plan":p}for k,m,label,p in challenges()]
    put(folder/"controller"/"negative_plans.jsonl",lines(control))

def read_examples(sid,mode):
    location=ROOT/"fixtures"
    task=json.loads((location/"scenarios"/sid/(mode+".json")).read_text(encoding="utf-8"))
    ref=json.loads((location/"controller"/sid/(mode+".json")).read_text(encoding="utf-8"))
    if task!=public(sid,mode) or ref!=example(sid,mode):raise ValueError("场景或示例文件变化 "+sid+mode)
    return ref

def alternate_test():
    # Equivalent behaviors not tied to one exact reference action sequence.
    valid=[
      ("RB002","changed",[[3,"pick"],[5,"release",1.55]]),
      ("RB034","initial",[[3,"claim","A"],[4,"enter","A"],[8,"exit","A"],[9,"return_token","A"],[10,"claim","B"],[12,"enter","B"],[15,"exit","B"],[16,"return_token","B"],[17,"report","wait",{"A":2,"B":10}]]),
      ("RB053","initial",[[4,"calibrate"],[6,"tap",1,290,320],[7,"read_tab"]]),
      ("RB055","changed",[[3,"down","L"],[6,"pause"]]),
      ("RB063","initial",[[4,"align",-70],[7,"archive"]]),
      ("RB065","changed",[[4,"apply","p1"],[8,"apply","p2"],[13,"discard","late"],[14,"stop"]])]
    return [{"seed":key,"mode":mode,"plan":plan,"accepted":grade(simulate(key,mode,plan))["ok"]} for key,mode,plan in valid]

def disk_test():
    samples=[("RB034","initial","state.json"),("RB054","edge","evidence/frames.csv"),("RB078","changed","grade.json")]
    checks=[]
    with tempfile.TemporaryDirectory(prefix="selftest-",dir=ROOT)as d:
        for k,m,f in samples:
            path=Path(d)/k
            original=example(k,m)
            v=run(k,m,original,path);same=replay(k,m,path,original)
            with (path/f).open("ab")as out:out.write(b" \n")
            compare=replay(k,m,path,original)
            checks.append({"seed":k,"altered":f,"initial_pass":v["ok"]and same["ok"],"tamper_detected":not compare["ok"] and compare["changed_files"]==[f]})
    return checks

def staged_isolation_test():
    """Verify staged prepare/observe/advance/score never leaks hold_code or future events into public/."""
    checks=[]
    with tempfile.TemporaryDirectory(prefix="staged-",dir=ROOT)as d:
        for k,m in [("RB001","edge"),("RB054","edge"),("RB078","changed")]:
            folder=Path(d)/f"{k}-{m}"
            prep(k,m,folder)
            pub_files=set(p.name for p in (folder/"public").iterdir())
            scene0=json.loads((folder/"public"/"scene.json").read_text(encoding="utf-8"))
            no_hold_leak="hold_code" not in scene0
            no_future_events=all(int(e[0])<=scene0["current_tick"] for e in scene0["events"])
            no_future_msgs=all(int(msg[0])<=scene0["current_tick"] for msg in scene0["messages"])
            # Advance to final phase, submit reference plan, and verify score passes.
            while not json.loads((folder/"public"/"scene.json").read_text(encoding="utf-8"))["final_phase"]:
                advance_staged(folder)
            (folder/"public"/"plan.json").write_text(pretty(example(k,m)),encoding="utf-8")
            scored=score_staged(folder)
            # Tampering with public/scene.json must be rejected.
            (folder/"public"/"scene.json").write_text(pretty({"tampered":True}),encoding="utf-8")
            tamper_blocked=False
            try:
                score_staged(folder)
            except ValueError:
                tamper_blocked=True
            checks.append({
                "seed":k,"mode":m,"public_files":sorted(pub_files),
                "no_hold_leak":no_hold_leak,"no_future_events":no_future_events,
                "no_future_msgs":no_future_msgs,"staged_pass":scored["ok"],
                "tamper_blocked":tamper_blocked,
            })
    return checks

def main():
    if len(sys.argv)>1:
        if len(sys.argv)!=3 or sys.argv[1]!="export":raise SystemExit("仅支持 export 新目录")
        export(Path(sys.argv[2]));return
    bindings=verify_binding()
    rows=[];pass_counts=Counter()
    def test(k,m,probe,kind,plan,expected):
        sim=simulate(k,m,plan)
        result=grade(sim)
        if kind=="reference":
            pass_counts[result["status"]]+=1
            # Inspect deterministic raw event histories, not just final labels.
            if sim!=simulate(k,m,plan):raise RuntimeError("重放发生偏差")
        rows.append({"seed":k,"mode":m,"group":kind,"probe":probe,
             "expected":expected,"observed":result["ok"],"status":result["status"],
             "action_count":len(plan),"matched":expected==result["ok"],
             "failed":result["failed"],"violations":result["violations"]})
    for sid in SEEDS:
        for m in MODES:
            plan=read_examples(sid,m)
            test(sid,m,"reference","reference",plan,True)
            test(sid,m,"empty","empty",[],False)
            alt="changed"if m=="initial"else "initial"
            test(sid,m,"other_mode","wrong_mode",example(sid,alt),False)
    controls=[json.loads(x)for x in (ROOT/"fixtures/controller/negative_plans.jsonl").read_text().splitlines()]
    if [(item["seed"],item["mode"],item["probe"],item["plan"]) for item in controls]!=challenges():raise ValueError("对照计划有差异")
    for case in controls:
        test(case["seed"],case["mode"],case["probe"],"specific",case["plan"],False)
    alternate=alternate_test();disk=disk_test();staged=staged_isolation_test()
    summary={"scope":"offline deterministic simulator self-check","product_runs":0,"physical_trials":0,"seeds":len(SEEDS),
        "binding":bindings,"domains":dict(Counter(t["domain"] for t in SEEDS.values())),"modes":list(MODES),
        "scenarios":len(SEEDS)*len(MODES),"selfcheck_rows":len(rows),"matched":sum(r["matched"]for r in rows),
        "reference_status":dict(pass_counts),"rejected_negatives_by_type":dict(Counter(r["group"] for r in rows if not r["expected"]and r["matched"])),
        "specific_ids_covered":len(set(x["seed"]for x in controls)),"errors":[r for r in rows if not r["matched"]],
        "additional_equivalent_plans":len(alternate),"alternative_passes":sum(x["accepted"]for x in alternate),
        "disk_replays":len(disk),"tamper_detected":sum(x["initial_pass"]and x["tamper_detected"] for x in disk),
        "staged_isolation_checks":len(staged),
        "staged_isolation_passed":sum(x["no_hold_leak"] and x["no_future_events"] and x["no_future_msgs"] and x["staged_pass"] and x["tamper_blocked"] for x in staged)}
    (ROOT/"checks.jsonl").write_text(lines(rows),encoding="utf-8")
    (ROOT/"results.json").write_text(pretty(summary),encoding="utf-8")
    (ROOT/"robustness.json").write_text(pretty({"alternate_plans":alternate,"disk":disk,"staged_isolation":staged}),encoding="utf-8")
    print(pretty(summary),end="")
    if summary["errors"] or summary["alternative_passes"]!=len(alternate) or summary["tamper_detected"]!=len(disk) or summary["staged_isolation_passed"]!=len(staged):raise SystemExit(1)
if __name__=="__main__":main()
