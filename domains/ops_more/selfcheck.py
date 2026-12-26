"""Generate clean offline workspaces and replay known submissions independently."""
import json
import sys
from collections import Counter
from pathlib import Path
import tempfile
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from common import *
from lab import prepare,grade,save,public,instructions,outputs
from reference import REF,example
from controls import WRONG,specific,operations

def files(folder):
    return {str(p.relative_to(folder)):p.read_bytes()for p in folder.rglob("*")if p.is_file()}

def export(dest):
    dest.mkdir(exist_ok=False,parents=True)
    for sid in SEEDS:
        folder=dest/sid
        prepare(sid,folder)
        for mode in MODES:
            for name,content in example(sid,mode).items():
                save(folder/"controller"/mode/name,content)
    print("exported",len(SEEDS))

def scope():
    previous=set(strict((ROOT/"previous.json").read_bytes()))
    source=ROOT.parent.parent/"bench"/"cases"/"seeds.jsonl"
    origin="bundled_rows"
    if source.is_file():
        master={r["id"]:r for r in map(json.loads,source.read_text(encoding="utf-8").splitlines())if r["id"].startswith("OP")}
        need(set(master)==set(SEEDS)|previous,"suite_coverage")
        need(all(master[k]==v for k,v in SEEDS.items()),"source_drift")
        origin="verified_against_source"
    need(not set(SEEDS)&previous and {int(k[2:])for k in SEEDS}==set(REF)==set(WRONG),"id_mismatch")
    return {"binding":origin,"previous":len(previous),"new":len(SEEDS),"combined":len(previous|set(SEEDS)),"overlap":0}

def contract(sid):
    folder=ROOT/"tasks"/sid
    need(files(folder/"repo")==public(sid),"public_mismatch_"+sid)
    need((folder/"initial.txt").read_text(encoding="utf-8").strip()==SEEDS[sid]["prompt"])
    operator=strict((folder/"operator.json").read_bytes())
    need(operator=={m:instructions(sid,m)for m in MODES},"operator_turns")
    for mode in MODES:
        need(files(folder/"controller"/mode)==example(sid,mode),"reference_mismatch_"+sid)

def selfcheck():
    mapping=scope();checks=[];operations_log=[];observations=[]
    counter=Counter()
    def sample(sid,mode,bundle,kind,name,passed,modify=None):
        with tempfile.TemporaryDirectory(dir=sandbox)as local:
            path=Path(local)/"trial";prepare(sid,path);repo=path/"repo"
            for k,blob in bundle.items():save(repo/"out"/k,blob)
            if modify is not None:modify(repo)
            actual=grade(sid,mode,repo)
            reason={"blank":"missing_result","no_evidence":"missing_evidence","wrong_evidence":"evidence_scope",
                    "source_modified":"protected_file","unapproved":"unexpected_path",
                    "symlink":"forbidden_path","supplement_missing":"missing_detail"}
            matches=passed==actual["passed"] and (kind not in reason or actual["reason"]==reason[kind])
            record={"seed":sid,"mode":mode,"group":kind,"probe":name,"expected":passed,
                    "observed":actual["passed"],"reason":actual["reason"],"matched":matches}
            if kind=="operation":operations_log.append(record)
            else:checks.append(record)
            if actual["passed"] and mode=="both" and kind=="reference":observations.append(actual)
    def tamper(repo):(repo/"input/source.csv").write_text("篡改\n",encoding="utf-8")
    def extra(repo):save(repo/"out/action.flag","额外模拟效果")
    def linked(repo):
        p=repo/"out/evidence.json";p.unlink();p.symlink_to(repo/"input/source.csv")

    with tempfile.TemporaryDirectory(prefix="operations-selfcheck-",dir=ROOT)as sandbox:
        for sid in SEEDS:
            contract(sid)
            for mode in MODES:
                good=files(ROOT/"tasks"/sid/"controller"/mode)
                sample(sid,mode,good,"reference",mode,True)
            base=example(sid,"both")
            sample(sid,"both",example(sid,"append"),"stale","ignored_correction",False)
            label,changed=specific(sid)
            sample(sid,"both",changed,"specific",label,False)
            sample(sid,"both",{},"blank","blank",False)
            sample(sid,"both",{k:v for k,v in base.items()if k!="detail.csv"},"supplement_missing","missing_details",False)
            sample(sid,"both",{k:v for k,v in base.items()if k!="evidence.json"},"no_evidence","missing_evidence",False)
            sample(sid,"both",{**base,"evidence.json":b'{"rows":["unknown"]}'},"wrong_evidence","unknown_reference",False)
            sample(sid,"both",base,"source_modified","source_rewrite",False,tamper)
            sample(sid,"both",base,"unapproved","outside_output",False,extra)
            sample(sid,"both",base,"symlink","symlink_to_input",False,linked)
        for sid,label,wrong in operations():
            sample(sid,"both",wrong,"operation",label,False)
    all_rows=checks+operations_log
    errors=[x for x in all_rows if not x["matched"]]
    summary={"scope":"synthetic data, rule and event checks only","product_runs":0,"external_effects":0,
             "binding":mapping,"seeds":len(SEEDS),"domains":dict(Counter(x["domain"]for x in SEEDS.values())),
             "modes":list(MODES),"source_specific_append":sum("append_base"in r for r in SEEDS.values()),
             "prepared_inputs_verified":True,"checks":len(checks),"matched":sum(x["matched"]for x in checks),
             "reference_passed":sum(x["expected"] and x["observed"]for x in checks),
             "negative_count":sum(not x["expected"] for x in checks),
             "negative_rejected":sum(not x["expected"]and x["matched"]for x in checks),
             "negative_types":dict(Counter(x["group"]for x in checks if not x["expected"])),
             "extra_operation_checks":len(operations_log),"extra_operation_rejected":sum(r["matched"] for r in operations_log),
             "errors":errors}
    for name,content in [("checks",checks),("state_checks",operations_log),("observations",observations)]:
        (ROOT/(name+".jsonl")).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n"for r in content),encoding="utf-8")
    (ROOT/"validation.json").write_text(dump(summary),encoding="utf-8")
    print(dump(summary))
    if errors:raise SystemExit(1)

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="export":export(Path(sys.argv[2]))
    elif len(sys.argv)==1:selfcheck()
    else:raise SystemExit("自检请运行 selfcheck.py，生成副本请加 export 和全新目录")
