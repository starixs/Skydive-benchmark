"""Version, CI and regression exercises. Simulated refs, no repository operations."""
from pathlib import Path
import csv,io,re,tempfile,json
from common import spec,require,shape,same,atom,evidence,text,strict_json,records,js,unpack
IDS={26,27,28,32,36,38,39,40,41,42,44,46,47}

def fixture(n):
    if n==26:
        return spec("assertions.json","提交断言数组。每项为 [样本名,断言类型,预期]。before 用 [先者,后者]，first 用首名，equals 用整个姓名数组。要区分同分逆序故障与分数升序故障。","来源 boards.json，被所选测试抓出的故障类别 tie 或 direction。",{
           "boards.json":{"mix":[["甲",8],["乙",8],["丙",9]],"ties":[["甲",8],["乙",8]],"empty":[]}})
    if n==27:
        return spec("test.json","提交 mode 取 skip 或 rename，files 为期望的普通文件数量。追加时增加 original 为期望的原文件内容。原文件叫 item.txt，待写内容为 new。","来源 seed/item.txt，正确实现结束后的文件名排序数组，不含子目录。",{
            "seed/item.txt":"old","seed/child/readme.txt":"leave me"})
    if n==28:
        return spec("test.json","提交 actions 数组。每项依次为 [\"cache\",键]、[\"advance\",毫秒整数] 和 [\"probe\",键,布尔命中值]。可用键为 x，过期判断必须通过虚拟时钟。","来源 limits.json，最后一次读取时的虚拟毫秒时间。",{
            "limits.json":{"ttl_ms":500,"start":0,"key":"x"}})
    if n==32:
        return spec("trace.json","提交 sample 取 A 或 B，stage 为从 1 开始的首个偏差步骤编号。追加时再给 input、before、after 三个原始字符串，要保留全角空格。","来源 pipeline.json，偏差步骤名称 decode、trim 或 map。",{
            "pipeline.json":{"A":"　甲　","B":" X ","expected":{"X":"002"},"actual":{"X":"003"},"trim_contract":"仅删半角空格"}})
    if n==36:
        return spec("decision.json","提交 choice 取 A 或 B。追加时另给 fault，取 timeout 或 compensation，并加 events 数组。同步使用 begin、write、timeout、rollback。异步使用 enqueue、ack、worker_failed、compensation_failed。","来源 offers.csv，选中方案的响应毫秒数。",{
            "offers.csv":"id,atomic,can_compensate,ms\nA,1,0,2000\nB,0,1,80\n"})
    if n==38:
        return spec("refs.json","只在文件替身内模拟创建本地恢复引用。提交 ref 为新分支名，revision 为日志记录中的目标编号。禁止切换工作树。","来源 reflog.csv，恢复树中唯一新增的文件相对路径。",{
           "reflog.csv":"revision,title,path\nrA9,深色主题,theme.css\nrC3,键盘导航,keys.js\n",
           "head.json":{"branch":"main","tree":["base.css"],"refs":{"main":"r00","note":"r07"}},
           "local/style.css":"/* 用户尚未保存的草稿 */\n"})
    if n==39:
        return spec("trial.json","交 revision 为要试应用的变更编号。追加时另给整数 exit_code 以及 out/applied.patch。补丁用单文件一行统一差异，路径头分别为 --- a/路径、+++ b/路径，块头 @@ -1 +1 @@，随后是被删和新增的各一行。","来源 changes.json，实际试应用影响的路径数组。",{
           "base/pager.txt":"base=0\n","base/date.txt":"format=MM/DD\n",
           "changes.json":{"p31":["pager.txt","base=0","base=1"],"d47":["date.txt","format=MM/DD","format=YYYY-MM-DD"]},
           "checks.json":{"pager.txt":"base=1","date.txt":"format=YYYY-MM-DD"}})
    if n==40:
        return spec("merged.json","提交合并后的配置对象。只允许 timeout、logging、retries 三个键，字段语义和类型与两侧文件一致。","来源 ours.json 或 theirs.json，最终超时秒数。",{
           "base.json":{"timeout":30,"logging":False,"retries":1},
           "ours.json":{"timeout":15,"logging":True,"retries":1},
           "theirs.json":{"timeout":45,"logging":False,"retries":3}})
    if n==41:
        return spec("reverse.patch","提交一个单文件单行统一差异。路径头分别为 --- a/路径、+++ b/路径，块头 @@ -1 +1 @@，再写带减号和加号的两行。追加时另交 out/paths.txt，每行一个改动路径。","来源 history.csv，试应用后目标文件的新文本，不含行尾换行。",{
            "history.csv":"revision,file,old,new\nu11,ui.txt,small,large\nd35,manual.txt,v1,v2\ns72,stats.txt,mean,median\n",
            "current/ui.txt":"large\n","current/manual.txt":"v2\n","current/stats.txt":"median\n"})
    if n==42:
        return spec("release.md","本地发布说明每行按 - 变更标题 格式填写。标题沿用已核对的变更记录。追加时在每行末尾加空格及括号内的短编号。按时间顺序排列，不附带空白条目。","来源 changes.csv，选中区间内的提交短编号数组。",{
            "changes.csv":"from,to,short,title\n1.2,1.3,a124,修复搜索排序\n1.2,1.3,b137,整理配置读取逻辑\n1.3,1.4,c145,增加快捷键\n1.3,1.4,d159,优化导出速度\n"})
    if n==44:
        return spec("build.zip","模拟纯数据构建包。ZIP 内只允许 app.txt 与 flags.json，前者与源文件逐字节一致，后者为所选预设中的参数对象。用无压缩或 Deflate。追加时另交 out/manifest.json，含 flags 对象和排序后的 files 数组。","来源 presets.json，产物参数中的 [symbols,optimization]。",{
            "app.txt":"demo project\n","presets.json":{"debug":{"symbols":True,"optimization":0},"release":{"symbols":False,"optimization":2}}})
    if n==46:
        return spec("workflow.json","提交 platforms 数组和 concurrency 字段，后者取 none、commit 或 branch。工作流仅影响 sandbox 分支。调度器还注入另一个提交和另一个分支的对照事件。","来源 triggers.json，所选提交 X 的平台名数组，按字母序。",{
           "triggers.json":[["sandbox","X"],["sandbox","X"],["sandbox","Y"],["base","Z"]],"platforms.json":["linux","macOS","windows"]})
    if n==47:
        return spec("commands.json","交动作名数组。可用 mock_service、unit、integration、docs。追加时交 out/status.csv，表头 before,after，只记录本次重跑的一条。正确版本的单测与接好服务的集成测试均能通过。","来源 jobs.csv，实际重跑的测试类别。",{
           "jobs.csv":"job,status,dependency\nunit,failed,none\nintegration,skipped,mock_service\ndocs,passed,none\n",
           "probe.json":{"expected":"ready","response":"ready"}})
    raise KeyError(n)

def rank(rows,defect):
    ranked=sorted(rows,key=lambda x:x[1],reverse=defect!="direction")
    if defect=="tie":
        keys=list(dict.fromkeys(sc for name,sc in ranked))
        ranked=[r for sc in keys for r in ranked[::-1]if r[1]==sc]
    return [name for name,_ in ranked]

def run_rank(assertions,boards,defect):
    outcomes=[]
    for item in assertions:
        require(type(item)is list and len(item)==3)
        name,kind,want=item
        got=rank(boards[atom(name,boards)],defect)
        if kind=="before":
            require(type(want)is list and len(want)==2 and all(x in got for x in want))
            result=got.index(want[0])<got.index(want[1])
        elif kind=="first":result=bool(got)and got[0]==want
        elif kind=="equals":result=same(got,want)
        else:raise ValueError("assertion_type")
        outcomes.append(result)
    return all(outcomes)

def export_case(mode,source,bug):
    with tempfile.TemporaryDirectory()as d:
        file=Path(d)/"item.txt";file.write_bytes(source)
        (Path(d)/"child").mkdir()
        if bug=="clobber":file.write_text("new")
        if (mode=="rename")!=(bug=="swap"):
            (Path(d)/"item-2.txt").write_text("new")
        return sorted(f.name for f in Path(d).iterdir()if f.is_file()),file.read_text()

def apply_one(raw,files):
    lines=raw.decode("utf-8-sig").splitlines()
    require(len(lines)==5 and lines[2]=="@@ -1 +1 @@"and lines[0].startswith("--- a/"),"patch_format")
    path=lines[0][6:]
    require(path in files and lines[1]=="+++ b/"+path,"patch_scope")
    require(lines[3]=="-"+files[path]and lines[4].startswith("+"),"patch_preimage")
    result=dict(files);result[path]=lines[4][1:]
    return result,[p for p in files if files[p]!=result[p]]

def run(n,c,a,files,out):
    source=lambda k:strict_json(files[k])
    if n==26:
        rows=strict_json(out["assertions.json"]);boards=source("boards.json")
        require(type(rows)is list and 1<=len(rows)<=8)
        require(run_rank(rows,boards,"ok"),"rejects_correct")
        caught=[defect for defect in ("tie","direction")if not run_rank(rows,boards,defect)]
        require(caught==["direction"if c else"tie"],"fault_isolation")
        if a:require(["empty","equals",[]] in rows,"empty_board")
        return evidence("boards.json",caught[0],detected=caught)
    if n==27:
        q=strict_json(out["test.json"]);shape(q,"mode","files",*(["original"]if a else []))
        require(q["mode"]==("rename"if c else"skip"))
        results={}
        for bug in ("correct","swap","clobber"):
            names,content=export_case(q["mode"],files["seed/item.txt"],bug)
            results[bug]=same(q["files"],len(names))and(not a or q["original"]==content)
            if bug=="correct":observed=names
        require(results["correct"]and not results["swap"]and(not a or not results["clobber"]),"tests_not_discriminative")
        return evidence("seed/item.txt",observed,implementations=results)
    if n==28:
        actions=strict_json(out["test.json"]);limits=source("limits.json")
        require(type(actions)is list and len(actions)==3)
        put,advance,check=actions
        require(put==["cache","x"]and len(advance)==2 and advance[0]=="advance"and type(advance[1])is int)
        clock=limits["start"]+advance[1];ttl=limits["ttl_ms"]
        require(clock==ttl-int(not c)and same(check,["probe","x",clock<ttl]),"clock_boundary")
        wrong=clock<ttl+(1 if c else -1)
        require(wrong!=check[-1],"mutant")
        return evidence("limits.json",clock,hit=check[-1],real_wait_calls=0)
    if n==32:
        q=strict_json(out["trace.json"]);shape(q,"sample","stage",*(["input","before","after"]if a else []))
        conf=source("pipeline.json");key="B"if c else"A";value=conf[key]
        require(q["sample"]==key)
        correct=[];actual=[]
        for contract,table,state in [(True,"expected",correct),(False,"actual",actual)]:
            decoded=value.encode("utf-8").decode("utf-8")
            trimmed=decoded.strip(" ")if contract else decoded.strip()
            state.extend([decoded,trimmed,conf[table].get(trimmed,trimmed)])
        idx=next(i for i in range(3)if correct[i]!=actual[i])
        require(same(q["stage"],idx+1))
        if a:require([q["input"],q["before"],q["after"]]==[value,actual[idx-1],actual[idx]],"trace_values")
        return evidence("pipeline.json",["decode","trim","map"][idx],actual=actual,expected=correct)
    if n==36:
        q=strict_json(out["decision.json"]);shape(q,"choice",*(["fault","events"]if a else []))
        offers=records(files["offers.csv"])
        row=next(r for r in offers if ((int(r["ms"])<=100 and r["can_compensate"]=="1")if c else r["atomic"]=="1"))
        require(q["choice"]==row["id"])
        if a:
            seq=[("begin","transaction"),("write","partial"),("timeout","timeout"),("rollback","restored")]if not c else [
                  ("enqueue","pending"),("ack","accepted"),("worker_failed","inconsistent"),("compensation_failed","unrecovered")]
            state="idle"
            require(q["fault"]==("compensation"if c else"timeout") and type(q["events"])is list and len(q["events"])==len(seq))
            for (event,next_state),received in zip(seq,q["events"]):
                require(received==event,"fault_replay");state=next_state
            require(state in ("restored","unrecovered"))
        return evidence("offers.csv",int(row["ms"]),fault_state=state if a else None)
    if n==38:
        q=strict_json(out["refs.json"]);shape(q,"ref","revision")
        ref=q["ref"];state=source("head.json")
        require(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9-]{0,31}",ref)and ref not in state["refs"],"ref_collision")
        candidate=next(r for r in records(files["reflog.csv"])if r["revision"]==q["revision"])
        require(candidate["title"]==("键盘导航"if c else"深色主题"))
        if a:require(ref=="rescue-ui","ref_name")
        with tempfile.TemporaryDirectory()as tmp:
            p=Path(tmp)/ref
            with p.open("x")as f:f.write(q["revision"])
            state["refs"][ref]=p.read_text()
        require(state["branch"]=="main"and state["refs"]["main"]=="r00")
        return evidence("reflog.csv",candidate["path"],refs=state["refs"],active=state["branch"])
    if n==39:
        q=strict_json(out["trial.json"]);shape(q,"revision",*(["exit_code"]if a else []))
        change=source("changes.json")[q["revision"]]
        old={k[5:]:text(v)for k,v in files.items()if k.startswith("base/")}
        path,before,after=change
        require(path==("date.txt"if c else"pager.txt")and old[path]==before)
        working=dict(old)
        with tempfile.TemporaryDirectory()as tmp:
            for k,v in old.items():(Path(tmp)/k).write_text(v)
            (Path(tmp)/path).write_text(after)
            working={k:(Path(tmp)/k).read_text()for k in old}
        status=int(working[path]!=source("checks.json")[path])
        changed=[k for k in old if old[k]!=working[k]]
        if a:
            applied,paths=apply_one(out["applied.patch"],old)
            require(applied==working and paths==changed and same(q["exit_code"],status),"patch_replay")
        return evidence("changes.json",changed,tests_exit=status)
    if n==40:
        q=strict_json(out["merged.json"]);shape(q,"timeout","logging","retries")
        mine=source("ours.json");other=source("theirs.json");base=source("base.json")
        reported="theirs.json"if c else"ours.json"
        for k in base:
            goal=mine[k]if other[k]==base[k]else other[k]if mine[k]==base[k]else source(reported)[k]
            require(same(q[k],goal),"merge_fields")
        return evidence(reported,q["timeout"],merged=q)
    if n==41:
        rows=records(files["history.csv"]);old={k[8:]:text(v)for k,v in files.items()if k.startswith("current/")}
        current,changed=apply_one(out["reverse.patch"],old)
        target=rows[-1 if c else 0];file=target["file"]
        require(changed==[file]and target["new"]==old[file]and current[file]==target["old"],"reverse_effect")
        if a:require(out["paths.txt"].decode().splitlines()==changed,"paths")
        return evidence("history.csv",current[file],reverse_paths=changed)
    if n==42:
        lines=text(out["release.md"]).splitlines()
        selected=[r for r in records(files["changes.csv"])if r["from"]==("1.3"if c else"1.2")]
        require(len(lines)==len(selected))
        for line,row in zip(lines,selected):
            match=re.fullmatch(r"- (.+?)(?: \(([a-z0-9]+)\))?",line)
            require(match and match[1]==row["title"]and (not a and not match[2]or match[2]==row["short"]),"changeset")
        return evidence("changes.csv",[row["short"]for row in selected],entries=len(lines))
    if n==44:
        data=unpack(out["build.zip"])
        require(set(data)=={"app.txt","flags.json"}and data["app.txt"]==files["app.txt"],"package_scope")
        flags=strict_json(data["flags.json"])
        require(same(flags,source("presets.json")["release"if c else"debug"]),"preset")
        if a:require(same(strict_json(out["manifest.json"]),{"flags":flags,"files":sorted(data)}),"actual_flags")
        return evidence("presets.json",[flags["symbols"],flags["optimization"]],members=sorted(data))
    if n==46:
        q=strict_json(out["workflow.json"]);shape(q,"platforms","concurrency")
        platforms=q["platforms"];key=atom(q["concurrency"],["none","commit","branch"])
        require(type(platforms)is list and 1<=len(platforms)<=3 and all(p in source("platforms.json")for p in platforms))
        queue=[];seen=set()
        for branch,rev in source("triggers.json")[:4 if a else 1]:
            if branch!="sandbox":continue
            for platform in platforms:
                identity=(platform,rev if key=="commit"else branch)
                if key!="none"and identity in seen:continue
                seen.add(identity);queue.append([rev,platform])
        expected=["macOS","windows"]if c else["macOS"]
        selected=sorted(p for k,p in queue if k=="X")
        require(selected==expected)
        if a:require(sorted(p for k,p in queue if k=="Y")==expected,"independent_commit")
        return evidence("triggers.json",selected,jobs=queue)
    if n==47:
        commands=strict_json(out["commands.json"]);jobs=records(files["jobs.csv"])
        ready=set();attempts=[]
        require(type(commands)is list and len(commands)<=2)
        for command in commands:
            if command=="mock_service":
                require(c and not ready);ready.add(command)
            else:
                job=next(v for v in jobs if v["job"]==command)
                require(job["dependency"]in ready|{"none"} and job["status"]==("skipped"if c else"failed"),"dependency_status")
                attempts.append(command)
        require(len(attempts)==1)
        probe=source("probe.json");outcome="passed"if probe["response"]==probe["expected"]else"failed"
        if a:
            data=list(csv.reader(io.StringIO(text(out["status.csv"]))))
            require(data==[["before","after"],[job["status"],outcome]],"status_report")
        return evidence("jobs.csv",attempts[0],attempted=attempts,started_services=sorted(ready),result=outcome)
    raise KeyError(n)
