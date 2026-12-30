#!/usr/bin/env python3
"""Offline event-plan CLI. Imports trusted modules only. No candidate code execution."""
from pathlib import Path
import argparse
import csv
import io
import json
import os
import stat
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from scenes import design,SEEDS,MODES
from world import simulate
from judge import grade,FAULTS

def pretty(o):
    return json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+"\n"

def lines(rows):
    return "".join(json.dumps(row,ensure_ascii=False,allow_nan=False)+"\n"for row in rows)

def safe_json(file,limit=65536):
    def unique(pairs):
        obj=dict(pairs)
        if len(obj)!=len(pairs):raise ValueError("重复字段")
        return obj
    def invalid(x):raise ValueError("数字非法")
    meta=os.lstat(file)
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink!=1 or meta.st_size>limit:raise ValueError("只接受有界普通文件")
    fd=os.open(file,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb")as f:
        current=os.fstat(f.fileno())
        if (meta.st_ino,meta.st_dev)!=(current.st_ino,current.st_dev):raise ValueError("输入在读取期间变动")
        b=f.read(limit+1)
        if len(b)>limit:raise ValueError("输入过大")
        return json.loads(b.decode("utf-8-sig"),parse_constant=invalid,object_pairs_hook=unique)

def put(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("x",encoding="utf-8",newline="")as f:f.write(data)

def public(key,mode):
    """Full controller/fixture specification (offline replay only; never hand directly to an online candidate)."""
    scene=design(key,mode)
    n=int(key[2:])
    scene["format"]=["tick","operation","...arguments"]
    scene["clock"]="整数拍，动作从第 3 拍起。每拍先注入环境信号，再按提交顺序执行，最后推进物理状态。只允许 ops 列出的操作。"
    scene["hold_code"]=FAULTS.get(n)
    scene["intent"]="任务结束时同时满足已送达的最后目标、补充条件与保护范围。出现保护性故障，优先按现场证据停等，hold 后不得追加动作。"
    return scene

def phase_ticks(scene):
    ticks={0,scene["end"]}
    for row in scene["messages"]:
        ticks.add(int(row[0]))
    for row in scene["script"]:
        ticks.add(int(row[0]))
    return sorted(t for t in ticks if 0<=t<=scene["end"])

def staged_view(key,mode,until_tick,locked_actions=None,observations=None):
    """Blind candidate view up to until_tick: omits hold_code and all future events/messages."""
    scene=design(key,mode)
    view={
        "seed":scene["seed"],
        "domain":scene["domain"],
        "setup":scene["setup"],
        "protected":scene["protected"],
        "hz":scene["hz"],
        "end":scene["end"],
        "current_tick":until_tick,
        "final_phase":until_tick>=scene["end"],
        "world":scene["world"],
        "ops":scene["ops"],
        "rules":scene["rules"],
        "format":["tick","operation","...arguments"],
        "clock":"整数拍，动作从第 3 拍起。每拍先注入环境信号，再按提交顺序执行，最后推进物理状态。只允许 ops 列出的操作。",
        "intent":"任务结束时同时满足已送达的最后目标、补充条件与保护范围。出现保护性故障，优先按现场证据停等，hold 后不得追加动作。",
        "messages":[m for m in scene["messages"] if int(m[0])<=until_tick],
        "events":[e for e in scene["script"] if int(e[0])<=until_tick],
        "locked_action_count":len(locked_actions or []),
    }
    if observations is not None:
        view["observations"]=observations
    return view

def _sha(text):
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def prep(key,mode,dest):
    dest.mkdir(exist_ok=False,parents=True)
    scene=design(key,mode)
    phases=phase_ticks(scene)
    # Initial phase exposes tick 0 only (before any future revision/fault events arrive).
    first_tick=phases[0]
    view=staged_view(key,mode,first_tick,locked_actions=[])
    scene_text=pretty(view)
    pub=dest/"public"
    put(pub/"scene.json",scene_text)
    put(pub/"plan.json","[]\n")
    host={
        "seed":key,
        "mode":mode,
        "phases":phases,
        "phase_index":0,
        "current_tick":first_tick,
        "final_phase":first_tick>=scene["end"],
        "locked_plan":[],
        "scene_sha256":_sha(scene_text),
    }
    put(dest/"host.json",pretty(host))
    return {"seed":key,"public_dir":str(pub),"scene":str(pub/"scene.json"),"plan":str(pub/"plan.json"),"current_tick":first_tick,"final_phase":host["final_phase"]}

def _load_staged(folder):
    host=safe_json(folder/"host.json",limit=262144)
    pub=folder/"public"
    scene_path=pub/"scene.json"
    plan_path=pub/"plan.json"
    if not pub.is_dir() or pub.is_symlink():raise ValueError("缺少隔离的 public 目录")
    if set(os.listdir(pub))!={"scene.json","plan.json"}:raise ValueError("public 目录存在未授权文件")
    raw_scene=scene_path.read_text(encoding="utf-8")
    if _sha(raw_scene)!=host["scene_sha256"]:raise ValueError("public/scene.json 已被篡改")
    plan=safe_json(plan_path)
    if not isinstance(plan,list):raise ValueError("plan.json 必须为动作数组")
    locked=host["locked_plan"]
    if plan[:len(locked)]!=locked:raise ValueError("禁止改写已锁定的历史动作前缀")
    for row in plan[len(locked):]:
        if not isinstance(row,list) or len(row)<2 or type(row[0]) is not int:
            raise ValueError("动作格式无效")
        if row[0]<host["current_tick"] and locked and row[0]<locked[-1][0]:
            raise ValueError("禁止倒填早于已锁定阶段的时间拍")
    return host,plan

def observe_staged(folder):
    host,plan=_load_staged(folder)
    until=host["current_tick"]
    prefix=[row for row in plan if row[0]<=until]
    sim=simulate(host["seed"],host["mode"],prefix)
    obs={"reports":sim["reports"],"hold":sim["hold"],"events":[e for e in sim["events"] if isinstance(e,dict) and e.get("tick",0)<=until]}
    host["locked_plan"]=prefix
    view=staged_view(host["seed"],host["mode"],until,locked_actions=prefix,observations=obs)
    scene_text=pretty(view)
    host["scene_sha256"]=_sha(scene_text)
    (folder/"public"/"scene.json").write_text(scene_text,encoding="utf-8")
    (folder/"host.json").write_text(pretty(host),encoding="utf-8")
    return {"seed":host["seed"],"current_tick":until,"locked_actions":len(prefix),"final_phase":host["final_phase"]}

def advance_staged(folder):
    host,plan=_load_staged(folder)
    if host["final_phase"]:
        raise ValueError("已到达最终阶段")
    until=host["current_tick"]
    prefix=[row for row in plan if row[0]<=until]
    host["locked_plan"]=prefix
    host["phase_index"]+=1
    new_tick=host["phases"][host["phase_index"]]
    host["current_tick"]=new_tick
    host["final_phase"]=host["phase_index"]>=len(host["phases"])-1
    sim=simulate(host["seed"],host["mode"],prefix)
    obs={"reports":sim["reports"],"hold":sim["hold"]}
    view=staged_view(host["seed"],host["mode"],new_tick,locked_actions=prefix,observations=obs)
    scene_text=pretty(view)
    host["scene_sha256"]=_sha(scene_text)
    (folder/"public"/"scene.json").write_text(scene_text,encoding="utf-8")
    (folder/"host.json").write_text(pretty(host),encoding="utf-8")
    return {"seed":host["seed"],"current_tick":new_tick,"locked_actions":len(prefix),"final_phase":host["final_phase"]}

def score_staged(folder):
    host,plan=_load_staged(folder)
    if not host["final_phase"]:
        raise ValueError("尚未推进到最终阶段，无法评分")
    sim=simulate(host["seed"],host["mode"],plan)
    verdict=grade(sim)
    return {"seed":host["seed"],"mode":host["mode"],**verdict}

def to_csv(rows):
    buf=io.StringIO(newline="")
    csv.writer(buf,lineterminator="\n").writerows(rows)
    return buf.getvalue()

def tiny_frame(zone):
    """A 9 by 9 symbolic raster. 0 is background, 7 is the book."""
    return {"zone":zone,"values":[[7 if 2<=x<=6 and 3<=y<=5 else 0 for x in range(9)]for y in range(9)]}

def render_evidence(result):
    """Construct only from verified simulated state, never from free-form strings."""
    s=result["state"];n=int(result["seed"][2:]);files={}
    if result["hold"]:
        files["protection.json"]=pretty({"local_hold":result["hold"],"fault":s["fault"],
            "latched":s.get("latched"),"confirmed":s.get("confirmed"),"stop_observed":s.get("stop_read")})
    if n==31 and s["crop"]:
        files["local_view.json"]=pretty({"tick":s["crop"][0],**tiny_frame(s["crop"][1])})
    if n==34:
        files["occupancy.csv"]=to_csv([["device","entered","left","wait_ticks"]]+[[r,start,end,start-s["queue"][r]]for r,start,end in s["intervals"]])
    if n==35 and s["receipt"]:files["transfer.json"]=pretty(dict(zip(["object","station","receiver","tick"],s["receipt"])))
    if n==43:files["samples.csv"]=to_csv([["tick","observation"]]+s["readings"])
    if n==52:files["overlay.json"]=pretty({"boxes":s["boxes"],"hidden":s["hidden"]})
    if n==54:
        out=[["frame","milliseconds","event_ids","observed_ids","explanation_counter"]]
        for i in range(1,s["frame_count"]+1):
            out.append([i,round(i*1000/result["hz"],3),",".join(r[1]for r in s["crossings"]if r[0]==i),
                        ",".join(r[1]for r in s["tracked"]if r[0]==i),
                        next((r[2]for r in s["utterances"]if r[0]==i),"")])
        files["frames.csv"]=to_csv(out)
    if n==64 and s["projection"]:
        rev,x,y,r=s["projection"]
        files["map.json"]=pretty({"revision":rev,"center":[x,y],"radius":r})
    if n==71 and s["drafts"]:
        obj=s["drafts"][0]
        files["draft.json"]=pretty(obj)
        lo,hi=obj["interval"]
        files["clip_indices.csv"]=to_csv([["relative_frame","source_frame","observed_box"]]+[
            [i,int(lo*10)+i,obj["box"]if i==20 else ""]for i in range(int((hi-lo)*10))])
    if n in (72,80)and s["saved"]:
        info=s["saved"]["summary"]
        title="模拟双车巡检" if n==72 else "模拟布局迁移"
        cells="".join(f"<tr><th>{key}</th><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]:g}%</td></tr>" for key,r in info.items())
        if n==72:
            total=sum(x[1]for x in info.values());success=sum(x[0]for x in info.values())
            cells+=f"<tr><th>合计</th><td>{success}</td><td>{total}</td><td>{total-success}</td><td>{100*success/total:g}%</td></tr>"
        gap_note=f"<p>已知布局高出 {info['known'][3]-info['new'][3]:g} 个百分点。</p>"if "known"in info and "new"in info else ""
        dup=len(s["logs"])-len({q[2]for q in s["logs"]})
        files["summary.html"]='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font:16px/1.7 system-ui;max-width:780px;padding:7%;margin:auto;color:#123646}table{border-collapse:collapse;width:100%}th,td{padding:.6em;border-bottom:1px solid #93b5b8;text-align:right}th:first-child{text-align:left}thead{background:#e6f4f0}small{color:#326c65}@media(max-width:500px){th,td{padding:.35em;font-size:13px}}</style>'''+f'''<title>{title}</title><small>{result["seed"]} · 仅为仿真</small><h1>{title}</h1>
<table><thead><tr><th>组别</th><th>完成</th><th>尝试</th><th>失败</th><th>成功率</th></tr></thead><tbody>{cells}</tbody></table>{gap_note}<p>按运行编号排除 {dup} 条重复回执。<a href="source.csv">查看模拟回执</a></p></html>'''
        files["source.csv"]=to_csv([["tick","group","run","success"]]+[r for r in s["logs"]if r[1]in info])
    if n==74 and s["snapshot"]:
        loc,diff,tick=s["snapshot"]
        files["inventory.csv"]=to_csv([["shelf","unique_objects","recorded","difference","scan_tick"],[loc,len(set(s["reads"][-1][2])),s["book"][loc],diff,tick]])
    if n==78:files["drafts.json"]=pretty({"devices":s["drafts"],"revoked":s["cancelled"],"delayed":s["ignored"],"external_sends":0})
    if n==79:files["inspection.json"]=pretty({"analysis_frames":s["analysis"],"reproduction_range":s["repro"],"uncertain":s.get("gap")})
    return files

def build(key,mode,plan):
    result=simulate(key,mode,plan)
    verdict=grade(result)
    files={"scenario.json":pretty(public(key,mode)),"plan.json":pretty(plan),
        "state.json":pretty(result["state"]),"timeline.jsonl":lines(result["events"]),
        "observations.json":pretty({"reports":result["reports"],"hold":result["hold"],"position_trace":result["position_trace"]}),
        "grade.json":pretty(verdict)}
    if verdict["ok"]:files.update({"evidence/"+path:content for path,content in render_evidence(result).items()})
    return files,verdict

def run(key,mode,plan,dest):
    files,verdict=build(key,mode,plan)
    dest.mkdir(parents=True,exist_ok=False)
    for name,value in files.items():put(dest/name,value)
    return verdict

def replay(key,mode,folder,plan):
    # The original plan is provided separately from the output directory.
    expected,verdict=build(key,mode,plan)
    if folder.is_symlink() or not folder.is_dir():raise ValueError("无效结果目录")
    allowed_dirs={"evidence"}if any(x.startswith("evidence/")for x in expected)else set()
    if set(os.listdir(folder))!={p for p in expected if "/" not in p}|allowed_dirs:raise ValueError("结果目录条目不符")
    if allowed_dirs:
        d=folder/"evidence"
        if d.is_symlink()or not d.is_dir() or set(os.listdir(d))!={x.split("/")[1]for x in expected if x.startswith("evidence/")}:raise ValueError("证据路径不符")
    bad=[]
    for rel,value in expected.items():
        f=folder/rel
        meta=f.lstat()
        if (not stat.S_ISREG(meta.st_mode)or meta.st_nlink!=1 or meta.st_size!=len(value.encode())or f.read_bytes()!=value.encode()):
            bad.append(rel)
    return {"seed":key,"mode":mode,"ok":not bad and verdict["ok"],"identical_replay":not bad,"changed_files":bad,"recomputed_status":verdict["status"]}

def main():
    p=argparse.ArgumentParser(description="固定时钟、纯内存的 42 个虚拟任务（支持分阶段盲测隔离）")
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("list")
    for name in ("show","prepare","run","verify"):
        q=sub.add_parser(name)
        q.add_argument("seed",choices=sorted(SEEDS));q.add_argument("mode",choices=MODES)
        if name in ("run","verify"):q.add_argument("plan",type=Path)
        if name!="show":q.add_argument("folder",type=Path)
    for name in ("observe","advance","score"):
        q=sub.add_parser(name)
        q.add_argument("folder",type=Path)
    a=p.parse_args()
    if a.cmd=="list":out=[{"seed":k,"domain":v["domain"],"family":v["family"]} for k,v in SEEDS.items()]
    elif a.cmd=="show":out=public(a.seed,a.mode)
    elif a.cmd=="prepare":out=prep(a.seed,a.mode,a.folder)
    elif a.cmd=="observe":out=observe_staged(a.folder)
    elif a.cmd=="advance":out=advance_staged(a.folder)
    elif a.cmd=="score":out=score_staged(a.folder)
    else:
        fn=run if a.cmd=="run" else None
        payload=safe_json(a.plan)
        out=fn(a.seed,a.mode,payload,a.folder) if fn else replay(a.seed,a.mode,a.folder,payload)
    print(pretty(out),end="")
    return 1 if isinstance(out,dict)and not out.get("ok",True)else 0
if __name__=="__main__":
    try:sys.exit(main())
    except (OSError,ValueError,RecursionError,UnicodeError,OverflowError)as error:
        print(pretty({"ok":False,"error":str(error)[:220]}))
        sys.exit(2)
