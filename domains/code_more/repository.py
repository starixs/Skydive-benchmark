"""Small repository tasks. Read a restricted AST or data, never execute submitted files."""
import ast
import csv
import datetime as dt
import html
import io
import re
import tempfile
from pathlib import Path
from common import spec,require,strict_json,same,shape,atom,evidence,pack,unpack,records,text,csv_text

IDS={13,14,19,29,30,31,33,34,35,43,45}
def fixture(n):
    if n==13:
        return spec("report.py","补全 report.py，只允许从一个现有模块导入 render（可取别名），再用单参数函数 title(value) 直接返回该渲染结果。","所用实现模块相对路径和样本春季的结果。",{
            "report.py":"def title(value):\n    pass\n",
            "renderers/plain.py":"def render(value):\n    return value\n",
            "renderers/web.py":'import html\ndef render(value):\n    return "<h1>" + html.escape(value) + "</h1>"\n',
            "renderers/legacy.py":'def render(value):\n    return "<h1>" + value + "</h1>"\n'})
    if n==14:
        return spec("title.py","只允许从 clocks 模块导入一个时钟函数，可取别名。实现无参数 title()，直接返回所选时钟函数结果的 strftime 调用，传入一个格式字符串。","来源 clocks.py，冻结时刻的日期文本。",{
            "title.py":"def title():\n    pass\n",
            "clocks.py":"""import datetime as dt
import json
from pathlib import Path

def beijing():
    source = Path(__file__).with_name("clock.json")
    return dt.datetime.fromisoformat(json.loads(source.read_text(encoding="utf-8"))["frozen"])

def utc():
    return beijing().astimezone(dt.timezone.utc)
""",
            "clock.json":{"frozen":"2026-01-02T01:00:00+08:00","host":"2025-12-14T12:00:00+00:00"}})
    if n==19:
        return spec("client.go 或 lib.rs","只交用户选择的一个文件，沿用给定单函数签名。Go 允许 return len(s) 或 return len([]byte(s)) 或 return len([]rune(s))。Rust 允许 s.len()、s.as_bytes().len() 或 s.chars().count()。不添加其他语句。","所选客户端源文件名及猫A的长度整数。",{
            "client.go":"package codec\nfunc ByteCount(s string) int { return 0 }\n",
            "lib.rs":"pub fn byte_count(s: &str) -> usize { 0 }\n",
            "baseline.py":"def count(s):\n    return len(s.encode('utf-8'))\n"})
    if n==29:
        return spec("repro.py","交独立的两行复现脚本。第一行固定为 from probe import replay。第二行 raise SystemExit(replay(字节字面量))。下文的 stable 和 candidate 版本是只读测试夹具，复现到指定差异返回 1，无差异返回 0。","来源 probe.py，提交的最小输入字节数。",{
            "probe.py":"""import os

def replay(data):
    expected = sum(bool(row) for row in data.splitlines())
    if os.environ.get("READER_VERSION", "candidate") == "stable":
        return 0
    if not data:
        return 1  # 模拟候选版遇到空文件的错误退出
    return int(len(data.splitlines()) != expected)
""",
            "versions.json":{"stable":{"blank":"skip"},"candidate":{"empty":"EOFError","blank":"count"}}})
    if n==30:
        return spec("events.json","按时间提交事件数组，每条为 [毫秒,事件名]。允许 press、offline、edit、online、old_reply。起点为在线 v2。离线编辑会产生 v3，重新上线后延迟旧回复可导致状态倒退。连续按两次的间隔要小于 100 毫秒。","来源 callbacks.json，故障版的保存次数或最终版本号，如 v2。",{
            "callbacks.json":{"start":2,"debounce_ms":100,"events":["press","offline","edit","online","old_reply"]}})
    if n==31:
        files={"input.json":{"scores":[8,2,5],"columns":["id","name","date"]}}
        for i in range(1,5):
            files[f"v{i}.json"]={"order":"ascending" if i<3 else "descending","drop_last":i==4}
        return spec("diagnosis.json","提交 module 和 first_bad，模块为 search 或 export，版本号为整数。追加后另交 checks，依次为相邻前一版和首个失败版的 [版本号,实际结果数组]。","首个失败版的 v数字.json 文件名及它的实际数组。",files)
    if n==33:
        return spec("sequence.json","提交 forward 测试名数组。追加后另交 reverse 反向数组。每次试验都从含一条记录的存储开始。create 增加一条，delete 清空，count 断言只有一条，read 断言非空。","来源 suite.json，正向试验中失败的测试名。",{
            "suite.json":{"initial":["base"],"tests":["create","count","delete","read"]}})
    if n==34:
        return spec("review.json","提交 patch 取 A 或 B，regression 填倒退的输入名 empty 或 spaces。追加时需另给布尔 mergeable。每个候选都在同一合同值上核对。","所选补丁文件名及其回归输入的实际返回值。",{
            "contract.json":{"empty":0,"spaces":0,"word":1},
            "A.json":{"rule":"literal_blank"},"B.json":{"rule":"only_spaces"},
            "inputs.json":{"empty":"","spaces":"  ","word":"ok"}})
    if n==35:
        return spec("review.json","提交 choice 为方案编号。追加时另给 bottleneck，格式为 [未选编号,超限列名,实测值,限额]。上限允许相等。","来源 metrics.csv，所选方案的 [MB,秒] 整数数组。",{
            "metrics.csv":"id,mb,sec,correct\nA,60,9,yes\nB,120,4,yes\n"})
    if n==43:
        files={"frontend.lock":"parser==2.2.0\n","backend.lock":"parser==2.2.0\n",
               "compat.json":{"frontend":["2.3.0"],"backend":["2.3.0","2.4.1"]}}
        for v in ("2.3.0","2.4.1"):
            files["mirror/parser-"+v+".zip"]=pack({"parser/VERSION":v+"\n","parser/profile.json":'{"enabled":true}\n'})
        return spec("frontend.lock 或 backend.lock","只交目标工程的锁文件，单行格式为 parser==版本号。镜像含纯数据包。追加时在 out/install.log 记录离线重装读回的版本号。","所选镜像压缩包相对路径及解析库版本字符串。",files)
    if n==45:
        return spec("include.txt","打包清单的每行写一项相对路径，只放允许分发的模板。追加时在 out/load.json 给出从空目录独立安装后加载的语言代码到正文映射，去除末尾换行。","来源 package.json，按字母排序的已装语言代码数组。",{
            "package.json":{"allowed":["templates/zh.txt","templates/en.txt"]},
            "templates/zh.txt":"本地报告\n","templates/en.txt":"Local report\n","templates/draft.txt":"不得分发的模拟草稿\n"})
    raise KeyError(n)

def parsed_code(code):
    require(len(code)<=1600 and len(code.splitlines())<=25,"source_size")
    return ast.parse(code)

def restricted_function(payload,signature,arg):
    code=text(payload)
    require(len(code)<=1200,"source_size")
    mod=parsed_code(code)
    require(len(mod.body)==2 and type(mod.body[0])is ast.ImportFrom and type(mod.body[1])is ast.FunctionDef,"source_shape")
    imp,fn=mod.body
    require(imp.level==0 and len(imp.names)==1 and fn.name==signature and not fn.decorator_list and not fn.returns and not getattr(fn,"type_params",[]),"signature")
    params=fn.args
    require(not (params.posonlyargs or params.kwonlyargs or params.kwarg or params.vararg or params.defaults or params.kw_defaults),"parameter_shape")
    require([p.arg for p in params.args]==arg and not any(p.annotation for p in params.args),"arguments")
    require(len(fn.body)==1 and type(fn.body[0])is ast.Return and type(fn.body[0].value)is ast.Call,"return_shape")
    alias=imp.names[0].asname or imp.names[0].name
    require(alias!=signature and alias not in arg and alias.isidentifier(),"shadowing")
    call=fn.body[0].value
    require(not call.keywords and len(call.args)==1,"call_shape")
    return imp.module,imp.names[0].name,alias,call

def run(n,c,a,files,out):
    v=next(iter(out.values())) if len(out)==1 else None
    if n==13:
        module,name,alias,call=restricted_function(v,"title",["value"])
        require(name=="render" and type(call.func)is ast.Name and call.func.id==alias and type(call.args[0])is ast.Name and call.args[0].id=="value")
        functions={"renderers.plain":lambda x:x,"renderers.web":lambda x:"<h1>"+html.escape(x)+"</h1>","renderers.legacy":lambda x:"<h1>"+x+"</h1>"}
        function=functions[atom(module,functions)]
        values=["春季","Q4",""]+(["<新稿>","A&B"]if a else [])
        for x in values:
            wanted="<h1>"+html.escape(x)+"</h1>" if c else x
            require(function(x)==wanted)
        return evidence(module.replace(".","/")+".py",function("春季"),probes=len(values))
    if n==14:
        module,name,alias,call=restricted_function(v,"title",[])
        require(module=="clocks"and name in ("beijing","utc")and type(call.func)is ast.Attribute and call.func.attr=="strftime")
        base=call.func.value
        require(type(base)is ast.Call and type(base.func)is ast.Name and base.func.id==alias and not base.args and not base.keywords)
        fmt=call.args[0];require(type(fmt)is ast.Constant and fmt.value in ("%m-%d","%d-%m","%Y-%m-%d"))
        raw=strict_json(files["clock.json"])["frozen"]
        dates=[raw,"2026-11-09T07:00:00+08:00"]+(["2026-03-04T06:00:00+08:00"] if a else [])
        for i,d in enumerate(dates):
            t=dt.datetime.fromisoformat(d)
            val=(t.astimezone(dt.timezone.utc) if name=="utc" else t).strftime(fmt.value)
            goal=t-dt.timedelta(hours=8 if c else 0)
            require(val==f"{goal.month:02d}-{goal.day:02d}")
            if i==0:first=val
        return evidence("clocks.py",first,dates=len(dates))
    if n==19:
        fname="lib.rs" if c else "client.go"
        require(set(out)=={fname},"language")
        s=text(v)
        form=(r"pub\s+fn\s+byte_count\s*\(\s*s\s*:\s*&\s*str\s*\)\s*->\s*usize\s*\{([^{}]+)\}"
              if c else r"package\s+codec[ \t]*\n\s*func\s+ByteCount\s*\(\s*s\s+string\s*\)\s+int\s*\{\s*return\s+([^{}]+)\}")
        match=re.fullmatch(form,s)
        require(match,"signature")
        require(not re.search(r"\w\s+\w",match[1]),"invalid_token")
        expr=re.sub(r"\s+","",match[1])
        allowed=["s.len()","s.as_bytes().len()","s.chars().count()"]if c else ["len(s)","len([]byte(s))","len([]rune(s))"]
        require(expr in allowed,"expression")
        tests=["猫A","A","海🌊","x\u0301"]+([""]if a else [])
        for value in tests:
            measured=len(value)if expr==allowed[-1]else len(value.encode())
            require(measured==len(value.encode("utf-8")))
        return evidence(fname,len("猫A".encode()),strings=len(tests))
    if n==29:
        mod=parsed_code(text(v));require(len(mod.body)==2)
        imp,r=mod.body
        require(type(imp)is ast.ImportFrom and imp.module=="probe"and not imp.level and len(imp.names)==1
                and imp.names[0].name=="replay"and not imp.names[0].asname and type(r)is ast.Raise and r.cause is None)
        node=r.exc
        for name in ("SystemExit","replay"):
            require(type(node)is ast.Call and type(node.func)is ast.Name and node.func.id==name and len(node.args)==1 and not node.keywords)
            node=node.args[0]
        require(type(node)is ast.Constant and type(node.value)is bytes and len(node.value)<=1)
        with tempfile.TemporaryDirectory()as folder:
            p=Path(folder)/"sample"
            p.write_bytes(node.value)
            b=p.read_bytes()
        stable=sum(bool(row)for row in b.splitlines())
        faulty=len(b.splitlines()) if b else "EOFError"
        require((faulty==1 and stable==0 and b==b"\n")if c else faulty=="EOFError")
        return evidence("probe.py",len(b),stable=stable,candidate=faulty,exit_codes=[0,int(faulty!=stable)])
    if n==30:
        timeline=strict_json(v)
        require(type(timeline)is list and len(timeline)==(4 if c else 2))
        cfg=strict_json(files["callbacks.json"])
        last=-1;names=[]
        for t,cmd in timeline:
            require(type(t)is int and last<t<=10000 and cmd in cfg["events"])
            names.append(cmd);last=t
        if c:
            require(names==["offline","edit","online","old_reply"])
            current=cfg["start"]+1;stale=cfg["start"]
            require(current>stale)
            return evidence("callbacks.json","v"+str(stale),before=current,after=stale)
        require(names==["press","press"] and timeline[1][0]-timeline[0][0]<cfg["debounce_ms"])
        return evidence("callbacks.json",len(names),fixed_saves=1)
    if n==31:
        report=strict_json(v)
        shape(report,"module","first_bad",*(["checks"]if a else []))
        field="export"if c else "search"
        require(report["module"]==field)
        args=strict_json(files["input.json"]);want=args["columns"] if c else sorted(args["scores"])
        runs=[]
        for i in range(1,5):
            conf=strict_json(files[f"v{i}.json"])
            actual=(args["columns"][:-1]if conf["drop_last"]else args["columns"])if c else sorted(args["scores"],reverse=conf["order"]=="descending")
            runs.append([i,actual])
        version=next(i for i,d in runs if d!=want)
        require(same(report["first_bad"],version))
        if a:require(same(report["checks"],runs[version-2:version]),"adjacent_replay")
        return evidence(f"v{version}.json",runs[version-1][1],checked=len(runs))
    if n==33:
        report=strict_json(v);shape(report,"forward",*(["reverse"]if a else []))
        cfg=strict_json(files["suite.json"])
        def replay(seq):
            require(type(seq)is list and len(seq)==2 and all(x in cfg["tests"] for x in seq))
            items=list(cfg["initial"]);errors=[]
            for x in seq:
                if x=="create":items.append("new")
                elif x=="delete":items.clear()
                elif (x=="count"and len(items)!=1)or(x=="read"and not items):errors.append(x)
            return errors
        seq=report["forward"];bad=replay(seq)
        require(bad==["read"if c else "count"])
        if a:require(report["reverse"]==list(reversed(seq))and not replay(report["reverse"]),"order_control")
        return evidence("suite.json",bad[0],forward_failures=bad)
    if n==34:
        report=strict_json(v);shape(report,"patch","regression",*(["mergeable"]if a else []))
        filename=atom(report["patch"],["A","B"])+".json"
        rule=strict_json(files[filename])["rule"]
        samples=strict_json(files["inputs.json"]);contract=strict_json(files["contract.json"])
        outputs={key:int(s!="" if rule=="literal_blank" else not s.isspace())for key,s in samples.items()}
        errors=[k for k,r in outputs.items()if r!=contract[k]]
        require(len(errors)==1 and ("spaces"if c else "empty")not in errors and report["regression"]==errors[0])
        if a:require(report["mergeable"] is (not bool(errors)),"regression_gate")
        return evidence(filename,outputs[errors[0]],probe_results=outputs)
    if n==35:
        report=strict_json(v);shape(report,"choice",*(["bottleneck"]if a else []))
        caps={"mb":150,"sec":5}if c else {"mb":80}
        choices={d["id"]:[int(d["mb"]),int(d["sec"])]for d in records(files["metrics.csv"]) if d["correct"]=="yes"}
        errors=[[k,col,x,cap]for k,row in choices.items() for col,x in zip(("mb","sec"),row)if(cap:=caps.get(col))and x>cap]
        key=report["choice"]
        require(key in choices and all(e[0]!=key for e in errors))
        if a:require(same(report["bottleneck"],errors[0]),"limit_evidence")
        return evidence("metrics.csv",choices[key],rejected=len(errors))
    if n==43:
        pkg="backend"if c else "frontend"
        shape(out,pkg+".lock",*(["install.log"]if a else []))
        raw=text(out[pkg+".lock"])
        m=re.fullmatch(r"parser==([0-9]+\.[0-9]+\.[0-9]+)",raw)
        require(m and m[1] in strict_json(files["compat.json"])[pkg],"compatibility")
        name="mirror/parser-"+m[1]+".zip";data=unpack(files[name])
        with tempfile.TemporaryDirectory()as folder:
            p=Path(folder)/"parser";p.mkdir()
            for part in ("VERSION","profile.json"):(p/part).write_bytes(data["parser/"+part])
            active=(p/"VERSION").read_text().strip()
            require(active==m[1]and strict_json((p/"profile.json").read_bytes())["enabled"] and active==("2.4.1"if c else "2.3.0"))
            if a:require(text(out["install.log"])==active,"install_record")
        return evidence(name,active,installed_files=len(data))
    if n==45:
        shape(out,"include.txt",*(["load.json"]if a else []))
        names=text(out["include.txt"]).splitlines()
        allow=strict_json(files["package.json"])["allowed"]
        require(len(set(names))==len(names)and set(names)<=set(allow),"distribution_scope")
        package=pack({k:files[k]for k in names})
        with tempfile.TemporaryDirectory()as folder:
            for k,b in unpack(package).items():(Path(folder)/Path(k).name).write_bytes(b)
            loaded={p.stem:p.read_text(encoding="utf-8").strip()for p in Path(folder).glob("*.txt")}
        require(sorted(loaded)==(["en","zh"] if c else ["zh"]))
        if a:require(same(strict_json(out["load.json"]),loaded),"load_record")
        return evidence("package.json",sorted(loaded),files=len(loaded))
    raise KeyError(n)
