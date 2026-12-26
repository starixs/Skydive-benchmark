"""Human-computed controller examples. Not imported anywhere by the grading CLI."""
from common import ROOT,grid,render_csv,dump

def load_examples():
    refs={}
    for line in (ROOT/"expected.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():continue
        k,b,c,x,y,s,t=line.strip().split("::")
        if int(k) in refs:raise ValueError(k)
        refs[int(k)]=[{"main":grid(b),"detail":grid(x),"basis":s.split()},
                      {"main":grid(c),"detail":grid(x if y=="."else y),"basis":(s if t=="."else t).split()}]
    return refs
REF=load_examples()

def verify_module(m):
    available=[k for k in sorted(REF) if m.__name__==MODULE_NAMES[(k-1)//15]]
    count=0
    for n in available:
        for changed in [False,True]:
            cfg=m.fixture_for(n)
            x=m.solve(n,changed,cfg["inputs"])
            for key,cols in [("main",cfg["main"]),("detail",cfg["detail"])]:
                if not all(len(row)==len(cols) for row in x[key]):raise AssertionError((n,key,x[key],cols))
            for field,want in REF[n][int(changed)].items():
                if x[field]!=want:print("ERROR",n,changed,field,x[field],want)
            count+=1
    print(m.__name__,count)

MODULE_NAMES=["finance","people","clauses","sheets","insights","assets","support","flows"]
if __name__=="__main__":
    import importlib
    for module in MODULE_NAMES:
        if (ROOT/(module+".py")).is_file():verify_module(importlib.import_module(module))

def approved_plan(n,c,a):
    if n==93:return [["suggest",k]for k in (["E11","E12","E13"]if c else["E11","E12"])]
    if n==94:return [["draft","S4","应用组"]]if c else[["draft","S3","终端组"]]
    if n==95:return [["cite","K9",j]for j in ("4","5")]if c else[["cite","K8",j]for j in ("1","2")]
    if n==97:return [["inspect","B"if c else"A"]]
    if n==102:return [["availability",k]for k in (["D2","D3"]if c else["M1"])]
    if n==108:return [["preview",sid,key]for sid,key in zip(["F1","F2","F3"],["XLSX","PDF","PDF"]if c else["03","04","04"])]
    if n==109:return [["simulate","D"]]+([]if c else[["simulate","E"]])
    if n==110:return [["map","部门","归属组"],["map","工位","位置"],["map","留言"if c else"问题描述","摘要"]]
    if n==111:return [["try",t]for t in ([0,5,10]if c else[0,5])]
    if n==112:return [["check","B"if c else"A"]]
    if n==113:return [["copy",key]for key in (["F1","F2","F3"]if c else["F1","F2"])]
    if n==114:return [["preview","A"]]+([["preview","B"]]if c else[])
    if n==115:return [["classify","R3","异常"]]if c else[["classify","R2","待补"]]
    if n==116:return [["watch","保存"if c else"新建"]]
    if n==117:return [["batch",i,j]for i,j in ([(1,3),(4,6),(7,9),(10,11)]if c else[(1,5),(6,10),(11,11)])]
    if n==118:return ([["retry","C"]]if c else[])+[["status","D"]]
    if n==119:return [["inspect",8 if c else 7]]
    if n==120:return [["diff","目录"if c else"时间"]]+([["diff","格式"]]if a else[])
    raise KeyError(n)

def edit_script(n,c):
    if n==53:return {"range":"B2:B5","operator":"le"if c else"lt","threshold":5,"color":"orange"}
    if n==54:return {"first":"A2*$F$"+("2"if c else"1"),"fill":"B2:B4"}
    if n==59:return {"range":"D2:D4","choices":["待处理","处理中"]+(["已关单"]if c else[])}
    if n==60 and c:return {"E2":"B2+C2-D2","B3":"E2"}
    if n==73:return {"chart":"折线","unit":"百分比"}if c else{"chart":"柱图","unit":"件"}
    if n==75:return ["甲区","线上"]+(["back"]if c else[])
    raise KeyError(n)

def example(sid,mode):
    import lab
    n=int(sid[2:]);c,a=lab.flags(mode);ref=REF[n][int(c)]
    cfg=lab.config(n)
    b={"result.csv":render_csv([cfg["main"]]+ref["main"]),"evidence.json":dump({"rows":ref["basis"]})}
    if a:b["detail.csv"]=render_csv([cfg["detail"]]+ref["detail"])
    if lab.actions(n):b["actions.json"]=dump(approved_plan(n,c,a))
    if lab.edits(n,c):b["edit.json"]=dump(edit_script(n,c))
    return {k:v.encode("utf-8")for k,v in b.items()}
