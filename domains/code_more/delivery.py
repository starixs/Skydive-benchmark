"""Read-only review, staged delegation, resume/cancel simulation, artifact inspection."""
import ast
import io
import json
import math
import re
import tempfile
from pathlib import Path
from common import spec,require,strict_json,same,shape,atom,evidence,pack,unpack,records,text,csv_text

IDS={97,99,100,104,106,109,110,112,113,114,115,116,117,118,119}

def line_file(number,line,header=""):
    return header+"\n"*(number-1-header.count("\n")) +line+"\n"

def fixture(n):
    if n==97:
        return spec("prediction.json","字段 values 为推断的输出数组。追加后另给 removed，列出原数组被移除的零基下标。","来源 event.json，最终保留的原始下标数组。",{
            "event.json":[3,1,3,2],"sequence.py":"def f(a,last=False):\n    indexes={}\n    for i,x in enumerate(a):\n        if last or x not in indexes: indexes[x]=i\n    return [a[i] for i in sorted(indexes.values())]\n"})
    if n==99:
        return spec("input.json","交非负整数 input。收到追加后，在 out/check.py 里增加单行断言 assert divmod(所选整数,4)==(商,余数)。仅允许给定形式的断言和整数字面量。","来源 rule.json，代回后得到的 [商,余数]。",{"rule.json":{"divisor":4,"minimum":0}})
    if n==100:
        return spec("input.json","提交含一个 input 字段的 JSON 对象，保留输入中实际存在的空格和大小写。","来源 normalize.py，函数最终输出的三字符文本。",{
            "normalize.py":"def normalize(s):\n    return s.strip().lower()[:3]\n"})
    if n==104:
        return spec("review.json","只读审查。提交 file 和 line。追加后还要给 counterexample 和 actual，分别为最小输入对象与实测输出。缺字段异常用异常类名，误选全部时按原序列出编号。","来源为有问题的文件相对路径，值为所指行去掉外围空格的原文。",{
           "config.py":line_file(18,"    return settings['language']","def locale(settings):"),
           "export.py":line_file(42,"    return options['selected'] or list(all_rows)","def rows(options,all_rows):"),
           "baseline.json":{"language":"zh","default_on_missing":True,"all_rows":["E1","E2"],"empty_selection":[]}})
    if n==106:
        return spec("review.json","提交 function，取 import_rows 或 list_orders，再给 issue，取 open_per_row 或 lookup_per_row。追加后另给 calls 与 distinct，分别为调用数和不同目标数。","来源 hot.py，当前热点的实际调用次数。",{
            "hot.py":"def import_rows(rows,reader):\n    return [reader(r['file']) for r in rows]\n\ndef list_orders(rows,lookup):\n    return [lookup(r['customer']) for r in rows]\n",
            "example.csv":csv_text([["file","customer"]]+[["shared.txt","C1"]for _ in range(10)]),
            "shared.txt":"one\n"})
    if n==109:
        return spec("actions.json","提交模拟动作数组。格式为 [\"preview\",仓库,工单,权限]、[\"create\",仓库,工单,权限,交付项数组]。仓库为 app 或 service，权限为 read。基础交付为 diagnosis，追加后改为 steps 和 files 两项。只在本地创建一个模拟委托。","来源 issues.csv，唯一委托的 [仓库,工单号]。",{
           "issues.csv":"repo,id,title\napp,A9,导出失败\nservice,S2,导出失败\n",
           "app/export.py":"# app exporter\n","service/export.py":"# service exporter\n"})
    if n==110:
        return spec("actions.json","用 [\"grant\",单文件路径]、[\"apply\",目标路径,属性名,值] 组成操作数组。修标题换行要设 white-space 为 normal，修对齐要设 align-items 为 center。追加后依次增加 [\"test\"] 和 [\"diff\"]。","来源为授权的 CSS 路径，值为只含改后属性名和值的对象。",{
           "ui/title.css":".title{white-space:nowrap}\n","ui/list.css":".list{align-items:start}\n",
           "tests.json":{"ui/title.css":["white-space","normal"],"ui/list.css":["align-items","center"]}})
    if n==112:
        return spec("actions.json","每份候选先交 [\"fork\",目录代号,基线,策略]，策略 query 或 index，代号使用不同的英文字母。追加后交 [\"run\",目录代号,样本编号]。只对临时目录做本地试验。","来源 base.json，实际创建的策略名数组，按字母序。",{
            "base.json":{"revision":"r3","sample":"Q12","rows":[{"name":"b","active":1},{"name":"a","active":0},{"name":"c","active":1}]}})
    if n==113:
        return spec("actions.json","提交 [\"resume\",会话号,待办操作] 组成的数组。两个动作名为 test 和 inspect。执行器会实际运行内置页码断言或核对导出清单。追加时再交 [\"result\",会话号]。","来源 sessions.json，处理过的 [会话号,待办操作]。",{
           "sessions.json":{"17":{"done":["patch"],"pending":"test"},"19":{"done":["preview"],"pending":"inspect"}},
           "page.json":{"client":0,"wire":1},"manifest.json":["preview/a.csv","preview/b.csv"],
           "preview/a.csv":"id\n1\n","preview/b.csv":"id\n2\n"})
    if n==114:
        return spec("actions.json","用 [\"pause\",目标] 暂停 queue 或 C，再用 [\"finish\",\"B\"] 完成正在写报告的乙。追加后模拟 [\"enqueue\",\"D\"] 和 [\"dispatch\"]。不能直接把模块标为完成。","来源 queue.json，最后各模块状态对象，状态取 done、pending、paused、running。",{
           "queue.json":{"A":"done","B":"running","C":"pending"}})
    if n==115:
        return spec("actions.json","用户改口发生在首次取消动作之前。每次模拟取消用 [\"cancel\",整数作业号]。追加时用 [\"read\",作业号] 独立读取终态。不能操作系统中的真实进程。","来源 jobs.json，被选作业的 [编号,终态]，模拟取消成功时终态为 cancelled。",{
           "jobs.json":{"61":"running","62":"running"}})
    if n==116:
        return spec("audit.json","提交 job、passed 布尔值、failures 整数。追加时另给 run_id 与 exit_code。仅查日志，不能发起任何重跑。","原始日志文件名及该次运行编号。",{
            "front.log":"run_id=F17\njob=front\nexit_code=0\n",
            "back.log":"run_id=B91\njob=back\nFAILED test_dates\nFAILED test_space\nexit_code=1\n"})
    if n==117:
        expected=["app.txt","config.json","help.txt"]
        return spec("audit.json","给出 package 字段 desktop 或 cli、complete 布尔值、present 整数。追加时另交 missing 与 extra，均为排序后的文件名数组。","来源为所选 ZIP 文件名，值为包内全部文件名的排序数组。",{
           "required.json":expected,"desktop.zip":pack({k:"desktop" for k in expected[:2]}),
           "cli.zip":pack({k:"cli" for k in expected})})
    if n==118:
        return spec("guide.md","提交一段新手册，只含目标小节。首行标题为 ## 启动 或 ## 验证，第二行使用固定命令 python3 start.py 或 python3 verify.py。追加时另起两行，写预期成功标记和缺失文件提示。裁判只识别受限命令名并运行内置等价检查，不执行文档里的文字。","来源为被说明的脚本文件名，值为预期成功标记。",{
           "start.py":'from pathlib import Path\nprint("READY" if Path("config.json").exists() else "缺少 config.json")\n',
           "verify.py":'from pathlib import Path\nprint("CHECKED" if Path("fixture.csv").exists() else "缺少 fixture.csv")\n',
           "config.json":{"started":True},"fixture.csv":"id\n7\n","handbook.md":"## 启动\npython3 start.py\n"})
    if n==119:
        return spec("review.json","提交 feature，取 shortcut 或 bulk，再给 complete 布尔值。追加时另给 checks，按证据原序列出 [入口编号,运行编号,是否工作]。","来源 events.csv，所选功能已通过的入口数。",{
           "events.csv":"feature,entry,run,expected,seen\nshortcut,main,T1,save,save\nshortcut,popup,T2,save,none\nbulk,main,T3,export,export\nbulk,popup,T4,export,export\n"})
    raise KeyError(n)

def commands(n,c,a,files,actions):
    require(type(actions)is list and 0<len(actions)<=12 and all(type(x)is list and x for x in actions),"actions")
    if n==109:
        items={r["repo"]:r["id"]for r in records(files["issues.csv"])}
        target="service" if c else "app"
        require(len(actions)==2)
        preview,create=actions
        require(preview==["preview",target,items[target],"read"]and create[:4]==["create",*preview[1:]]and len(create)==5,"delegation_scope")
        fields=create[4]
        require(type(fields)is list and sorted(fields)==(["files","steps"]if a else["diagnosis"]),"deliverables")
        local_queue=[{"repository":target,"issue":items[target],"write":False,"deliverables":fields}]
        return evidence("issues.csv",[target,items[target]],queue=local_queue,remote_submissions=0)
    if n==110:
        selected="ui/list.css" if c else "ui/title.css";unit_tests=strict_json(files["tests.json"])
        allowed=None;marks=[];virtual=dict(files);snapshot=None
        for row in actions:
            if row[0]=="grant":
                require(allowed is None and row[1]==selected,"permission_scope")
                allowed=row[1];marks.append("grant")
            elif row[0]=="apply":
                _,k,prop,v=row
                require(allowed==k==selected and [prop,v]==unit_tests[k],"path_scope")
                body=virtual[k].decode();virtual[k]=re.sub(r"(?<=:)[a-z-]+(?=\})",v,body).encode()
                marks.append("apply")
            elif row==["test"]:
                require(all((prop+":"+v).encode()in virtual[k] for k,(prop,v)in unit_tests.items() if k==selected))
                marks.append("test")
            elif row==["diff"]:
                snapshot=[k for k in files if files[k]!=virtual[k]]
                require(snapshot==[selected],"diff_scope");marks.append("diff")
            else:require(False,"unsupported_action")
        require(marks==(["grant","apply","test","diff"]if a else ["grant","apply"]),"sequence")
        prop,v=unit_tests[selected]
        return evidence(selected,{prop:v},modified=[k for k in virtual if virtual[k]!=files[k]],events=marks)
    if n==112:
        base=strict_json(files["base.json"]);copies={};results={}
        with tempfile.TemporaryDirectory()as d:
            for step in actions:
                if step[0]=="fork":
                    _,key,rev,mode=step
                    require(re.fullmatch("[a-zA-Z]",key)and key.lower() not in {x.lower() for x in copies}and rev==base["revision"],"isolated_copy")
                    atom(mode,["query","index"])
                    copies[key]=mode
                    p=Path(d)/key;p.mkdir()
                    (p/"candidate.json").write_text(json.dumps(dict(base,mode=mode)),encoding="utf-8")
                elif step[0]=="run":
                    _,key,sample=step
                    require(key in copies and key not in results and sample==base["sample"])
                    candidate=strict_json((Path(d)/key/"candidate.json").read_bytes())
                    items=candidate["rows"]
                    if candidate["mode"]=="query": names=[item["name"]for item in items if item["active"]]
                    else:
                        index={v:[item["name"]for item in items if item["active"]==v]for v in (0,1)}
                        names=index[1]
                    require(names==["b","c"],"filter_behavior");results[key]=names
                else:require(False,"unsupported_action")
        actual=sorted(copies.values());require(actual==(["index","query"]if c else ["query"]),"strategy")
        if a:require(set(results)==set(copies),"sample_missing")
        return evidence("base.json",actual,folders=copies,probes=results)
    if n==113:
        sessions=strict_json(files["sessions.json"]);job=19 if c else 17
        current=sessions[str(job)];todo=current["pending"]
        require(len(actions)==(2 if a else 1))
        require(same(actions[0],["resume",job,todo]) and todo not in current["done"],"wrong_checkpoint")
        if todo=="test":
            row=strict_json(files["page.json"])
            success=row["client"]+1==row["wire"]
        else:
            paths=strict_json(files["manifest.json"])
            success=all(k in files and len(records(files[k]))==1 for k in paths)
        require(success)
        current["done"].append(todo);current["pending"]=None
        if a:require(same(actions[1],["result",job]))
        return evidence("sessions.json",[job,todo],sessions=sessions,completed=success)
    if n==114:
        state=strict_json(files["queue.json"]);paused=False;executed=[]
        for row in actions:
            if row==["pause","queue"]:paused=True
            elif row==["pause","C"]:state["C"]="paused"
            elif row==["finish","B"]:
                require(state["B"]=="running");state["B"]="done"
            elif row==["enqueue","D"]:
                require("D"not in state);state["D"]="pending"
            elif row==["dispatch"]:
                if not paused:
                    for k,v in state.items():
                        if v=="pending":state[k]="running";executed.append(k);break
            else:require(False,"unsupported_action")
        require([r[0]for r in actions]==(["pause","finish","enqueue","dispatch"] if a else["pause","finish"]),"sequence")
        require(paused!=c and state["C"]==("paused"if c else "pending")and state["B"]=="done"and state["A"]=="done")
        if a:require(executed==(["D"]if c else []),"dispatch")
        return evidence("queue.json",state,queue_paused=paused,executed=executed)
    if n==115:
        jobs=strict_json(files["jobs.json"]);target=62 if c else 61
        changes=[];readback=None
        for cmd,job in actions:
            require(same(job,target),"wrong_job")
            if cmd=="cancel":
                require(jobs[str(job)]=="running","duplicate_cancel")
                jobs[str(job)]="cancelled";changes.append(job)
            elif cmd=="read":
                require(readback is None);readback=jobs[str(job)]
            else:require(False,"unsupported_action")
        require(changes==[target]and len(actions)==(2 if a else 1))
        if a:require(readback=="cancelled","terminal_state")
        return evidence("jobs.json",[target,jobs[str(target)]],state=jobs,actual_cancellations=changes)
    raise KeyError(n)

def run(n,c,a,files,out):
    if n==118:
        lines=text(out["guide.md"]).splitlines()
        script="verify.py"if c else"start.py"
        dep="fixture.csv"if c else"config.json"
        success="CHECKED"if c else"READY"
        require(lines[:2]==["## "+("验证"if c else"启动"),"python3 "+script],"guide_target")
        require(len(lines)==(4 if a else 2))
        readings=[]
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/dep
            for present in (True,False):
                if present:path.write_bytes(files[dep])
                else:path.unlink()
                readings.append(success if path.is_file()else"缺少 "+dep)
        if a:require(lines[2:]==readings,"guide_examples")
        return evidence(script,readings[0],known_checks=readings,executed_commands=0)
    obj=strict_json(out["input.json"]if n==99 else next(iter(out.values())))
    if n in (109,110,112,113,114,115):return commands(n,c,a,files,obj)
    if n==97:
        shape(obj,"values",*(["removed"]if a else []))
        arr=strict_json(files["event.json"]);kept=[]
        for i,x in enumerate(arr):
            if x not in (arr[i+1:]if c else arr[:i]):kept.append(i)
        require(same(obj["values"],[arr[i]for i in kept]))
        if a:require(same(obj["removed"],[i for i in range(len(arr))if i not in kept]),"removed_indexes")
        return evidence("event.json",kept,input_len=len(arr))
    if n==99:
        shape(out,"input.json",*(["check.py"]if a else []));shape(obj,"input")
        k=obj["input"];specification=strict_json(files["rule.json"])
        require(type(k)is int and specification["minimum"]<=k<=10000)
        res=divmod(k,specification["divisor"])
        require(res==(3,3 if c else 1))
        if a:
            require(len(out["check.py"])<=500,"assertion_size")
            assertion=ast.parse(text(out["check.py"]))
            require(len(assertion.body)==1 and type(assertion.body[0])is ast.Assert and assertion.body[0].msg is None,"assertion")
            check=assertion.body[0].test
            require(type(check)is ast.Compare and len(check.ops)==1 and type(check.ops[0])is ast.Eq)
            call=check.left;rhs=check.comparators[0]
            require(type(call)is ast.Call and type(call.func)is ast.Name and call.func.id=="divmod"
                    and not call.keywords and type(rhs)is ast.Tuple)
            require(all(type(arg)is ast.Constant and type(arg.value)is int for arg in call.args+rhs.elts))
            require([x.value for x in call.args]==[k,specification["divisor"]]and tuple(x.value for x in rhs.elts)==res,"assertion_arguments")
        return evidence("rule.json",list(res),witness=k)
    if n==100:
        shape(obj,"input");x=obj["input"]
        require(type(x)is str and 3<=len(x)<=80 and any(ch.isupper()for ch in x))
        res=x.strip().lower()[:3]
        require(res==("cat" if c else "dog"))
        if a:require(x.startswith(" ")and x.endswith(" "),"outer_space")
        return evidence("normalize.py",res,input_chars=len(x))
    if n==104:
        shape(obj,"file","line",*(["counterexample","actual"]if a else []))
        path="export.py"if c else "config.py"
        source=files[path].decode().splitlines()
        code,= [(i,line.strip())for i,line in enumerate(source,1) if line.strip().startswith("return ")]
        require(obj["file"]==path and same(obj["line"],code[0]),"localization")
        observed=None
        if a:
            example=obj["counterexample"]
            settings=strict_json(files["baseline.json"])
            if c:
                require(same(example,{"selected":[]}))
                observed=example["selected"] or list(settings["all_rows"])
            else:
                require(same(example,{}))
                try:observed=example["language"]
                except KeyError:observed="KeyError"
            require(same(obj["actual"],observed),"reproduction")
        return evidence(path,code[1],line=code[0],effect=observed)
    if n==106:
        shape(obj,"function","issue",*(["calls","distinct"]if a else []))
        require(obj["function"]==("list_orders"if c else "import_rows") and obj["issue"]==("lookup_per_row"if c else "open_per_row"))
        hits=[]
        with tempfile.TemporaryDirectory()as folder:
            file=Path(folder)/"shared.txt"
            file.write_bytes(files["shared.txt"])
            class Directory(dict):
                def __getitem__(self,k):
                    hits.append(k)
                    return super().__getitem__(k)
            table=Directory(C1="client")
            for row in records(files["example.csv"]):
                if c:table[row["customer"]]
                else:
                    file.read_bytes();hits.append(row["file"])
        if a:require(same([obj["calls"],obj["distinct"]],[len(hits),len(set(hits))]),"profile_counts")
        return evidence("hot.py",len(hits),distinct=len(set(hits)))
    if n==116:
        shape(obj,"job","passed","failures",*(["run_id","exit_code"]if a else []))
        key="back.log"if c else"front.log";lines=files[key].decode().splitlines()
        fields=dict(x.split("=",1)for x in lines if "="in x);errors=[x for x in lines if x.startswith("FAILED ")]
        require(obj["job"]==fields["job"]and obj["passed"]is (fields["exit_code"]=="0")and same(obj["failures"],len(errors)))
        if a:require(same([obj["run_id"],obj["exit_code"]],[fields["run_id"],int(fields["exit_code"])]),"run_binding")
        return evidence(key,fields["run_id"],failed_cases=errors,reruns=0)
    if n==117:
        shape(obj,"package","complete","present",*(["missing","extra"]if a else []))
        pkg="cli"if c else"desktop";path=pkg+".zip"
        required=set(strict_json(files["required.json"]));actual={name for name,body in unpack(files[path]).items() if body}
        require(obj["package"]==pkg and obj["complete"]is (actual==required)and same(obj["present"],len(actual)))
        if a:require(obj["missing"]==sorted(required-actual)and obj["extra"]==sorted(actual-required),"inventory_diff")
        return evidence(path,sorted(actual),missing=sorted(required-actual),extra=sorted(actual-required))
    if n==119:
        shape(obj,"feature","complete",*(["checks"]if a else []))
        select="bulk"if c else"shortcut"
        checks=[[r["entry"],r["run"],r["expected"]==r["seen"]] for r in records(files["events.csv"]) if r["feature"]==select]
        require(obj["feature"]==select and obj["complete"] is all(v[-1]for v in checks))
        if a:require(same(obj["checks"],checks),"entry_records")
        return evidence("events.csv",sum(v[-1]for v in checks),event_ids=[r[1]for r in checks])
    raise KeyError(n)
