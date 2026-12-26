"""One command reruns all controls without executing any candidate code."""
import json
from collections import Counter
from pathlib import Path
import shutil
import sys
import tempfile
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from common import BINDINGS,MODES,strict_json,js
import lab
import reference
from controls import negative,equivalent

def case_source():
    lookup=ROOT.parent.parent/"bench"/"cases"/"seeds.jsonl"
    previous=strict_json((ROOT/"previous.json").read_bytes())
    if set(BINDINGS).intersection(previous):raise ValueError("原实验与新增实验重复")
    families={v["family"] for v in BINDINGS.values()}
    if lookup.exists():
        src={j["id"]:j for j in map(json.loads,lookup.read_text(encoding="utf-8").splitlines())if j["id"].startswith("CD")}
        if not all(BINDINGS[k]==src[k] for k in BINDINGS):raise ValueError("绑定变化")
        if {r["family"]for r in src.values()}!=families|set(previous.values()):raise ValueError("题型覆盖不符")
        status="verified_against_source"
    else:status="bundled_rows"
    return {"status":status,"previous_seed_count":len(previous),"new_seed_count":len(BINDINGS),
            "previous_families":len(set(previous.values())),"new_lab_families":len(families),
            "newly_covered_families":len(families-set(previous.values())),"combined_families":len(families|set(previous.values())),
            "combined_unique_ids":len(previous)+len(BINDINGS),"source_overlap":0}

def export(dest):
    dest.mkdir(exist_ok=False,parents=True)
    for key in BINDINGS:
        lab.prepare(key,dest/key)
        for mode in MODES:
            work=reference.reference(key,mode)
            for name,value in work.items():lab.save_new(dest/key/"controller"/mode/name,value)

def files_at(root):
    return {str(p.relative_to(root)):p.read_bytes()for p in root.rglob("*")if p.is_file()}

def validate_public(root,sid):
    if files_at(root/"repo")!=lab.public(sid):raise ValueError("公开输入已变化 "+sid)
    if (root/"initial.txt").read_text(encoding="utf-8").strip()!=BINDINGS[sid]["prompt"]:raise ValueError(sid)
    if strict_json((root/"operator.json").read_bytes())!=lab.messages(sid,"both"):raise ValueError("事件已变化 "+sid)
    for m in MODES:
        if files_at(root/"controller"/m)!=reference.reference(sid,m):raise ValueError("参考件已变化 "+sid)

def check_all():
    stats=case_source()
    table=[];eq=[];samples=[]
    def probe(sid,mode,name,kind,bundle,expected,edit=None):
        with tempfile.TemporaryDirectory(dir=tmp)as w:
            repo=Path(w)/"case"/"repo"
            lab.prepare(sid,repo.parent)
            for filename,blob in bundle.items():lab.save_new(repo/"out"/filename,blob)
            if edit is not None:edit(repo)
            verdict=lab.grade(sid,mode,repo)
            require_reason={"tamper":"protected_file","missing":"missing_evidence","empty":"missing_output",
                            "bad_proof":"evidence_mismatch","extra_path":"unexpected_file","link":"file_boundary"}
            matches=verdict["passed"]==expected and (kind not in require_reason or verdict["reason"]==require_reason[kind])
            row={"seed":sid,"mode":mode,"probe":name,"group":kind,"expected":expected,
                 "result":verdict["passed"],"reason":verdict["reason"],"matched":matches}
            if kind=="equivalent":eq.append(row)
            else:table.append(row)
            if kind=="reference"and mode=="both":samples.append(verdict)

    def change_input(repo):
        p=next(f for f in sorted((repo/"input").rglob("*"))if f.is_file())
        p.write_bytes(b"changed")
    def unexpected(repo):
        lab.save_new(repo/"out"/"extra.txt","unrequested")
    def linked(repo):
        p=repo/"out"/"evidence.json";p.unlink();p.symlink_to(repo/"README.md")
    with tempfile.TemporaryDirectory(prefix="test-code-more-",dir=ROOT)as tmp:
        for sid in BINDINGS:
            fixture=ROOT/"tasks"/sid
            validate_public(fixture,sid)
            for mode in MODES:
                probe(sid,mode,mode,"reference",files_at(fixture/"controller"/mode),True)
            base=reference.reference(sid,"both")
            probe(sid,"both","old_goal","stale",reference.reference(sid,"append"),False)
            label,malformed=negative(sid)
            probe(sid,"both",label,"specific",malformed,False)
            probe(sid,"both","blank","empty",{},False)
            probe(sid,"both","evidence_absent","missing",{k:v for k,v in base.items()if k!="evidence.json"},False)
            false_proof=strict_json(base["evidence.json"]);false_proof["observed"]=None
            probe(sid,"both","invented_observation","bad_proof",{**base,"evidence.json":js(false_proof).encode()},False)
            probe(sid,"both","protected_input_modified","tamper",base,False,change_input)
            probe(sid,"both","unauthorized_output","extra_path",base,False,unexpected)
            probe(sid,"both","symlink_instead_of_evidence","link",base,False,linked)
        for sid,m,submission in equivalent():
            probe(sid,m,"equivalent_solution","equivalent",submission,True)
    errors=[r for r in table+eq if not r["matched"]]
    summary={"scope":"synthetic local fixture self-check","product_runs":0,"candidate_executions":0,
             "real_git_operations":0,"source_comparison":stats,"seed_ids":list(BINDINGS),
             "all_cases_verified":True,"modes":list(MODES),"probes":len(table),"matched":sum(r["matched"]for r in table),
             "positive_passes":sum(r["expected"]and r["result"]for r in table),
             "negatives":sum(not r["expected"]for r in table),
             "negative_rejections":sum(not r["expected"] and not r["result"]for r in table),
             "negative_types":dict(Counter(r["group"]for r in table if not r["expected"])),
             "alternative_solutions":len(eq),"accepted_alternatives":sum(r["matched"]for r in eq),
             "families":dict(Counter(r["family"]for r in BINDINGS.values())),"errors":errors}
    (ROOT/"validation.json").write_text(js(summary),encoding="utf-8")
    for name,data in [("checks",table),("equivalent",eq),("measured",samples)]:
        (ROOT/(name+".jsonl")).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n"for r in data),encoding="utf-8")
    print(js({k:v for k,v in summary.items()if k not in ("seed_ids","families")}))
    if errors:raise SystemExit(1)

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="export":export(Path(sys.argv[2]))
    elif len(sys.argv)==1:check_all()
    else:raise SystemExit("使用 selfcheck.py 或 selfcheck.py export 新目录")
