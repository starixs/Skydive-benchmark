"""Recheck schema, unique utterances, source coverage and trusted fixture alignment."""
import json
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"lab"))
from selfcheck import replay_bundle
from datasets import SEEDS

def readj(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8"))
def readlines(path):
    return list(map(json.loads,(ROOT/path).read_text(encoding="utf-8").splitlines()))
def need(cond,msg):
    if not cond:raise ValueError(msg)
def main():
    original=readlines("sources.jsonl")
    seeds=readlines("seeds.jsonl")
    for data,width,fields in [(original,2,"id kind name url track scope sample scoring adaptation access sample_url"),
                              (seeds,3,"id domain family source setup prompt target change alternate append extra protect verify edge guard")]:
        for num,obj in enumerate(data,1):
            need(obj["id"]==f"OP{num:0{width}d}",str(num))
            need(set(obj)==set(fields.split()),obj["id"]+" 字段")
            for key,val in obj.items():
                if key=="source":
                    need(isinstance(val,list) and len(val)==len(set(val)) and val, obj["id"]+" 来源")
                elif key in ("url","sample_url"):
                    need(val.startswith("https://"),obj["id"]+" 链接")
                else:
                    need(isinstance(val,str) and val.strip()==val and val and not any(t in val for t in ["：","；",";"]),obj["id"]+" "+key)
            if width==3:need(obj["target"]!=obj["alternate"],obj["id"]+" 目标重复")
    primary={r["id"]for r in original}
    refs=Counter(r for row in seeds for r in row["source"])
    need(primary==set(refs),"有未引用或未知来源")
    for key in ["prompt","setup","change","append","family","verify","edge","guard"]:
        need(len({k[key]for k in seeds})==len(seeds),key+" 重复")
    need(all({r["id"]:r for r in seeds}[k]==v for k,v in SEEDS.items()),"实验与题库不一致")
    links=readlines("links.jsonl")
    need({j[k]for j in original for k in ["url","sample_url"]}=={a["original"]for a in links},"链接记录不齐")
    fallback=readj("fallback_checks.json")["pages"]
    need({r["url"]for r in fallback if r["web_read"]}=={r["original"]for r in links if r["status"]!="200"},"备查记录不齐")
    replay_bundle(ROOT/"lab"/"tasks")
    checks=readlines("lab/checks.jsonl")
    latest=readj("lab/results.json")
    need(latest["probes"]==len(checks) and latest["matches"]==sum(c["matched"]for c in checks)==len(checks),"自检记录不一致")
    need(len(set((c["seed"],c["probe"])for c in checks))==len(checks),"自检重复")
    need(set(c["seed"] for c in checks)==set(SEEDS),"实验覆盖不齐")
    details=dict(source_count=len(primary),source_types=dict(Counter(j["kind"]for j in original)),unique_urls=len(links),
        curl_200=sum(1 for a in links if a["status"]=="200"),read_with_web_tool=len(fallback),
        independent_seed_count=len(seeds),domain_counts=dict(Counter(r["domain"]for r in seeds)),unique_prompts=len({r["prompt"]for r in seeds}),
        unique_families=len({r["family"]for r in seeds}),references=dict(sorted(refs.items())),
        lab_domains=dict(Counter(r["domain"]for r in SEEDS.values())),lab_seed_count=len(SEEDS),
        lab_selfchecks=latest["matches"],reference_passes=latest["reference_passes"],negatives_rejected=latest["negatives_rejected"],
        product_runs=0,verified_files=True)
    (ROOT/"audit.json").write_text(json.dumps(details,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(details,ensure_ascii=False))
if __name__=="__main__":main()
