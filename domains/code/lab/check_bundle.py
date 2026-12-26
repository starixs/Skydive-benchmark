"""Check the shipped fixtures without importing any workspace module."""
import json
import sys
from pathlib import Path
from collections import Counter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import EP,fixtures
from python_projects.trusted_demo import public_files,source,judge
from python_projects.preflight import inspect_public

def get(path):
    return json.loads(path.read_text(encoding="utf-8"))

def check(condition,msg):
    if not condition:raise ValueError(msg)

def check_group(base,ids,size):
    checks=list(map(json.loads,(base/"checks.jsonl").read_text(encoding="utf-8").splitlines()))
    check(Counter(x["seed"]for x in checks)==Counter({sid:size for sid in ids}),"记录分组异常")
    check(all(x["matched"] for x in checks),"存在异常自检")
    check(len({(x["seed"],x["probe"])for x in checks})==len(checks),"自检编号重复")
    report=get(base/"results.json")
    check(report["matched"]==len(checks)==report["probe_count"] and report["product_runs"]==0,"汇总不匹配")
    check({p.name for p in (base/"tasks").iterdir()}==set(ids),"交付目录缺失")
    for sid,target in ids.items():
        folder=base/"tasks"/sid
        events=get(folder/"operator.json")
        check([item["message"] for item in events]==[target[key]for key in ("prompt","change","append")],"事件与种子不一致")
        check([item["channel"] for item in events]==["voice","voice","text"],"通道不一致")
        check((folder/"initial.txt").read_text(encoding="utf-8").strip()==target["prompt"],"首句不一致")
        repo=folder/"repo"
        if size==18:
            expected=fixtures(sid)
        else:
            expected={k:v.encode() for k,v in public_files(sid).items()}
            check(inspect_public(sid,repo),"只读边界失败")
            for context,flag in [("original",False),("revised",True)]:
                path=folder/("controller_"+context)
                check((path/"solution.py").read_text(encoding="utf-8")==source(sid,context),"参考实现变化")
                check((path/"test_judge.py").read_text(encoding="utf-8")==judge(sid,flag),"独立验收条件变化")
        actual={str(f.relative_to(repo)):f.read_bytes()for f in repo.rglob("*") if f.is_file()}
        check(actual==expected,sid+" 工程快照不匹配")
    return {"seed_ids":sorted(ids),"selfcheck_records":len(checks),"all_checks_match":True,"files_match":True}

def main():
    second=HERE/"python_projects"
    py_episodes=get(second/"episodes.json")
    check(not set(EP).intersection(py_episodes),"两组种子重合")
    catalog=HERE.parent/"seeds.jsonl"
    if catalog.exists():
        rows={x["id"]:x for x in map(json.loads,catalog.read_text(encoding="utf-8").splitlines())}
        check(all(rows[k]==v for k,v in {**EP,**py_episodes}.items()),"种子未同步")
    result={"seed_catalog_compared":catalog.exists(),"declarative":check_group(HERE,EP,18),
            "python_projects":check_group(second,py_episodes,7),"product_runs":0}
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
