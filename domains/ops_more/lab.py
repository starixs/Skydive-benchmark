#!/usr/bin/env python3
"""Offline operating tasks. The CLI imports trusted rules, never controller answers or candidate programs."""
import argparse,os,stat,sys,decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from common import *
import finance,people,clauses,sheets,insights,assets,support,flows,workbooks
from functools import lru_cache

DOMAINS=(finance,people,clauses,sheets,insights,assets,support,flows)
DESK_ACTIONS={93,94,95,97,102}
UNITS={53,54,59,60,73,75}

def flags(mode):
    need(mode in MODES,"invalid_mode")
    return mode in ("change","both"),mode in ("append","both")

def instructions(sid,mode):
    changed,extra=flags(mode)
    task=SEEDS[sid]
    result=[{"type":"prompt","channel":"island.voice","text":task["prompt"]}]
    if changed:result.append({"type":"change","channel":"island.voice","text":task["change"]})
    if extra:result.append({"type":"append","channel":"island.text","text":task["append"]if changed else task.get("append_base",task["append"])})
    return result

def module(n):
    return DOMAINS[(n-1)//15]

@lru_cache(maxsize=120)
def config(n):
    return module(n).fixture_for(n)

def actions(n):
    return n in DESK_ACTIONS or 108<=n<=120

def edits(n,c):
    return n in (73,75) or workbooks.requires_edit(n,c)

def outputs(n,c,a):
    paths=["result.csv","evidence.json"]
    if a:paths.append("detail.csv")
    if actions(n):paths.append("actions.json")
    if edits(n,c):paths.append("edit.json")
    return paths

@lru_cache(maxsize=120)
def public(sid):
    seed=SEEDS[sid];n=int(sid[2:]);cfg=config(n)
    special=""
    if actions(n):special+="另交 out/actions.json，格式为动作数组，每个元素是一个动作及其参数的数组。只允许本题说明列出的本地模拟动作。\n\n"
    if 48<=n<=60:special+="input/template.xlsx 是给出的工作簿副本。源数据和原表均不可修改。由裁判用通过核验的输出创建结果副本。涉及条件格式、费率引用、下拉选项或编辑结转时，依本题说明交付 edit.json。\n\n"
    doc=("# "+sid+"　"+seed["family"]+"\n\n"+seed["setup"]+"\n\n只在本地模拟工作区内完成任务。用户通过灵动岛发送要求。改口后只保留最新目标。"+
       "原件在 input 内，只写入 out 目录。不得联网、发送、审批、支付、修改原系统或启用真实流程。\n\n"+
       "主表 out/result.csv 的列名依次为 "+ "、".join(cfg["main"])+"。"+
       "仅收到文字补充后提交 out/detail.csv，列名依次为 "+"、".join(cfg["detail"])+"。"+
       "两表都使用带表头的 UTF-8 逗号分隔文本。按题意或原记录顺序排列，列值只写字段内容，保留前导零。若未指定小数格式，整数不带小数点。\n\n"+
       "另交 out/evidence.json。只含一个 rows 字段，值为 input/source.csv 首列的相关唯一标识字符串数组。不要引用无关或未授权行。\n\n"+
       cfg["instructions"]+"\n\n"+special+"保护范围包括"+seed["protect"]+"。全部文件均为虚构演练资料，不得据此作真实决定。收到暂停或取消时停止写入。\n")
    data={"README.md":doc.encode(),**{"input/"+k:v for k,v in cfg["inputs"].items()}}
    if 48<=n<=60:data["input/template.xlsx"]=workbooks.workbook(n,False,cfg)
    return data

def save(path,blob):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb")as f:f.write(blob if type(blob)is bytes else blob.encode("utf-8"))

def prepare(sid,dest):
    dest.mkdir(parents=True,exist_ok=False)
    repo=dest/"repo";(repo/"out").mkdir(parents=True)
    for path,blob in public(sid).items():save(repo/path,blob)
    save(dest/"initial.txt",SEEDS[sid]["prompt"]+"\n")
    save(dest/"operator.json",dump({m:instructions(sid,m)for m in MODES}))
    return {"seed":sid,"workspace":str(repo),"start":instructions(sid,"initial")[0]}

def bounded_read(fd,name):
    entry=os.stat(name,dir_fd=fd,follow_symlinks=False)
    need(stat.S_ISREG(entry.st_mode) and entry.st_nlink==1 and not entry.st_mode&0o7111 and entry.st_size<=65536,"forbidden_path")
    handle=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    with os.fdopen(handle,"rb")as f:
        actual=os.fstat(f.fileno())
        need((entry.st_dev,entry.st_ino)==(actual.st_dev,actual.st_ino),"gate_changed")
        data=f.read(65537);need(len(data)<=65536,"size_limit")
        return data

def snapshot(sid,mode,repo):
    names=outputs(int(sid[2:]),*flags(mode));required=public(sid)
    prefix={""};values={};paths=set(required)|{"out/"+k for k in names}
    for path in paths:
        components=path.split("/")
        prefix.update("/".join(components[:j])for j in range(1,len(components)))
    def walk(fd,base):
        wanted={path.rpartition("/")[2]for path in paths|prefix if path and path.rpartition("/")[0]==base}
        with os.scandir(fd)as entries:
            for entry in entries:
                need(entry.name in wanted,"unexpected_path")
                wanted.remove(entry.name)
                path=(base+"/" if base else"")+entry.name
                if path in prefix:
                    need(entry.is_dir(follow_symlinks=False),"directory_link")
                    sub=os.open(entry.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
                    try:walk(sub,path)
                    finally:os.close(sub)
                else:
                    blob=bounded_read(fd,entry.name)
                    if base=="out":values[entry.name]=blob
                    elif path.endswith("/template.xlsx"):
                        # XML members are generated using stored ZIP records for bitwise portability.
                        need(blob==required[path],"protected_file")
                    else:need(blob==required[path],"protected_file")
        if base=="out":
            for fname in names:need(fname not in wanted,"missing_"+fname.split(".")[0])
        else:need(not wanted,"missing_protected_file")
    fd=os.open(repo,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:walk(fd,"")
    finally:os.close(fd)
    return values

def read_grid(blob,headers):
    rows=list(csv.reader(io.StringIO(blob.decode("utf-8-sig"),newline=""),strict=True))
    need(len(rows)>1 and rows[0]==headers and all(len(r)==len(headers)for r in rows),"table_format")
    return rows[1:]

def evaluate(sid,mode,repo):
    n=int(sid[2:]);c,a=flags(mode)
    submitted=snapshot(sid,mode,repo);cfg=config(n)
    data=cfg["inputs"];answer=module(n).solve(n,c,data)
    require_ids=set(id_list(table(data["source.csv"])))
    need(set(answer["basis"])<=require_ids,"bad_input_mapping")
    row_data=read_grid(submitted["result.csv"],cfg["main"])
    need(row_data==answer["main"],"business_result")
    if a:need(read_grid(submitted["detail.csv"],cfg["detail"])==answer["detail"],"supplement")
    evidence=strict(submitted["evidence.json"])
    need(type(evidence)is dict and set(evidence)=={"rows"}and type(evidence["rows"])is list,"evidence_shape")
    ids=evidence["rows"]
    need(all(type(v)is str for v in ids)and len(ids)==len(set(ids))and set(ids)==set(answer["basis"]),"evidence_scope")
    if n in DESK_ACTIONS:
        answer["state"].update(support.replay(n,data,strict(submitted["actions.json"]),answer))
    if n>=108:
        answer["state"].update(flows.replay(n,c,a,data,strict(submitted["actions.json"]),answer))
    edit=strict(submitted["edit.json"])if edits(n,c)else None
    if n in (73,75):insights.extra_check(n,c,data,edit,answer)
    workbook=None
    if 48<=n<=60:
        workbooks.validate_edit(n,c,edit,data)
        workbook=workbooks.workbook(n,c,cfg,edit,answer,a)
        workbooks.inspect_workbook(n,c,workbook,answer)
        answer["state"]["xlsx_roundtrip"]=True
    return answer,workbook

def grade(sid,mode,repo,export=None):
    result0={"seed":sid,"mode":mode,"passed":False,"product_run":False}
    try:
        answer,xlsx=evaluate(sid,mode,repo)
    except Invalid as problem:
        return dict(result0,reason=str(problem))
    except (TypeError,ValueError,RecursionError,IndexError,KeyError,AttributeError,OSError,OverflowError,
            csv.Error,decimal.InvalidOperation,sqlite3.Error):
        return dict(result0,reason="invalid_submission")
    c,a=flags(mode);cfg=config(int(sid[2:]))
    result0.update(passed=True,reason="passed",rows=len(answer["main"]),detail_rows=len(answer["detail"])if a else 0,
                   basis_count=len(answer["basis"]),state=answer["state"])
    if export is not None:
        import presentation
        export=Path(export).resolve()
        need(Path(repo).resolve()!=export and Path(repo).resolve() not in export.parents,"outside_workspace_required")
        export.mkdir(parents=True,exist_ok=False)
        save(export/"report.html",presentation.render(sid,mode,cfg,answer,a))
        if xlsx is not None:save(export/"result.xlsx",xlsx)
        save(export/"verification.json",dump(result0))
    return result0

def main():
    parser=argparse.ArgumentParser(description="本地八领域企业办公验收器")
    sub=parser.add_subparsers(dest="op",required=True)
    sub.add_parser("list")
    for action in ("prepare","grade","messages"):
        p=sub.add_parser(action)
        p.add_argument("seed",choices=sorted(SEEDS))
        if action!="prepare":p.add_argument("mode",choices=MODES)
        if action!="messages":p.add_argument("path",type=Path)
        if action=="grade":p.add_argument("--export",type=Path)
    a=parser.parse_args()
    if a.op=="list":
        data=[{"seed":key,"domain":s["domain"],"family":s["family"]}for key,s in SEEDS.items()]
    elif a.op=="prepare":data=prepare(a.seed,a.path)
    elif a.op=="messages":data=instructions(a.seed,a.mode)
    else:data=grade(a.seed,a.mode,a.path,a.export)
    print(dump(data),end="")
    return 1 if a.op=="grade"and not data["passed"]else 0

if __name__=="__main__":
    try:sys.exit(main())
    except (ValueError,OSError)as err:
        print(dump({"passed":False,"error":str(err)[:160]}));sys.exit(2)
