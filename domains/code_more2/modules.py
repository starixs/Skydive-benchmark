"""Execute bounded project contracts over trusted modules and test streams."""
import asyncio
from datetime import date,timedelta
from collections import Counter
from io import StringIO
import csv, json, re, ast
from common import spec,require,shape,same,atom,evidence,text,strict_json,records,js
IDS={2,3,5,6,7,8,9,11,12,15,17,18,20,21,23,24}

def fixture(n):
    if n==2:
        return spec("calendar.json","字段 end 取 include 或 exclude，reverse 取 empty 或 DATE_ORDER。起点始终计入，端点相同按所选区间规则处理。","来源 range.json，样例展开后的 ISO 日期字符串数组。",{
            "range.json":{"from":"2026-03-30","to":"2026-04-02","zone":"Asia/Shanghai"}})
    if n==3:
        return spec("format.json","仅交一个字段格式化补丁，包含 field、zero 和 missing，后三者中 zero、missing 必须是显示文本。字段编号 priority、rate 分别是优先级和完成率。","来源 samples.json，按输入顺序列所选字段的三项显示文本。",{
            "samples.json":{"priority":[0,None,2],"rate":[0,None,0.5]},"columns.json":{"priority":"integer","rate":"percent"}})
    if n==5:
        return spec("aggregate.json","提交 keys 为一项或两项的分组列名数组，order 取 input 或 sorted。qty 按组累加。","来源 cart.csv，按输出顺序列所有组的数量数组。",{
           "cart.csv":"sku,color,qty\nS7,红,2\nS7,红,3\nS7,蓝,1\n","stock.csv":"sku,amount\nS7,30\n"})
    if n==6:
        return spec("merge.json","仅修一个键。提交 field 取 autosave 或 retries，method 取 presence 或 truth，fallback 取 defaults 或 null。","来源 settings.json，所选配置读取后的值，保留布尔或整数类型。",{
           "settings.json":{"autosave":False,"retries":0},"defaults.json":{"autosave":True,"retries":3}})
    if n==7:
        return spec("withdraw.json","提交 key 为 id 或 name，target 为整数作业号，idempotent 表示是否忽略重复撤回。模拟会将同名队列再反向重放。","来源 queue.json，撤回后的剩余作业编号数组。",{
            "queue.json":[{"id":31,"name":"月报"},{"id":32,"name":"月报"}]})
    if n==8:
        return spec("cache.json","提交 views 为入口名数组，可选 saved 或 search。rejected 取 rollback 或 retain。离线失败由受信桩注入。","来源 views.json，成功后文档 D1 在收藏和搜索中的标题数组。",{
            "views.json":{"saved":{"D1":"旧标题","D2":"例会"},"search":{"D1":"旧标题","D2":"例会"}},"rename.json":{"id":"D1","title":"新标题"}})
    if n==9:
        return spec("batch.json","提交 missing 取 placeholder 或 error，positions 取 one、zero 或 omit。空位表示 JSON null，整批错误仅写 MISSING。","来源 rules.json，样本查询返回的数组或错误字符串。",{
            "rules.json":{"甲":"甲","乙":"乙"},"query.json":["甲","空缺","乙"]})
    if n==11:
        return spec("state.json","提交 ticket 为甲或乙，sync_list 和 rollback 为布尔值。处理成功和服务拒绝的两条独立路径。","来源 unread.json，成功后列表显示的总未读数。",{
           "unread.json":{"甲":2,"乙":3},"messages.json":{"甲":["m1","m2"],"乙":["m3","m4","m5"]}})
    if n==12:
        return spec("refresh.json","提交 worker_ids 为整数编号数组，version 为版本号字符串，deduplicate 为是否忽略同版本事件。模拟两次同版本通知。","来源 workers.json，处理完后的两个进程的版本号数组。",{
            "workers.json":{"1":"v1","2":"v1"},"events.json":["v2","v2"],"other-service.json":{"tax":"v1"}})
    if n==15:
        return spec("export.py","受限补全只允许一条 from sinks import writer 或 memory 导入（可取别名）和一个单参数函数 export(rows)。直接返回导入函数的调用，位置参数为 rows，关键字参数为 enabled_only、skipped，取布尔字面量。","来源 events.csv，目标接收器实际收到的编号数组。",{
            "events.csv":"id,enabled,message\nL1,1,ready\nL2,0,draft\nL3,1,ok\n",
            "sinks.py":"# writer(rows, *, enabled_only, skipped) 向本地按行写出器投递。\\n# memory 同签名，仅收进内存。\\n".replace("\\n","\n")})
    if n==17:
        return spec("intervals.json","提交 adjacency 取 merge 或 separate，sort_input 为处理前是否排序。合并规则须兼容真正重叠的半开区间。","来源 spans.json，样本合并后的二维端点数组。",{
           "spans.json":[[1,3],[3,5],[8,9]]})
    if n==18:
        return spec("parser.json","提交 duplicate 取 first 或 last，line_numbers 取 source、logical 或 off。注释不产生键值。","来源 settings.ini，样例中 theme 的值。",{
           "settings.ini":"theme=蓝色\n# 主题覆盖\ntheme=绿色\n"})
    if n==20:
        return spec("date-client.json","以结构化适配规则代替完整 C# 编译。字段 invalid 取 FormatException 或 false 字符串。calendar 取 gregorian 或 fixed365。追加时交 out/tests.json，逐行给出 [ISO 日期,结果]，结果为 true、false 布尔值或异常名称字符串。","来源 dates.json，测试中合法闰日被接受的布尔值。",{
           "dates.json":["2024-02-29","2023-02-29"],"Legacy.java":"// 三段日期的演练样例，以格里历为准。\n"})
    if n==21:
        return spec("column.json","列配置含 type 文本，取 string 或 number。unsafe 取 warn 或 convert，安全整数上界由 schema.json 给出。","来源 ids.csv，第一个编号的导出结果，保留精确类型。",{
            "schema.json":{"max":9007199254740991},"ids.csv":"id\n0007\n0410\n9007199254740993\n"})
    if n==23:
        return spec("plugins.json","提交 priority 为 builtin、user 两来源的有序数组，enabled_only 为布尔值。只能使用已注册且符合策略的候选项。","来源 plugins.json，初次加载的版本号整数。",{
           "plugins.json":[{"name":"摘要","source":"builtin","version":1,"enabled":True},{"name":"摘要","source":"user","version":2,"enabled":True}]})
    if n==24:
        return spec("adapter.json","提交 absent 取 null 或 NotFound 两种字符串，connection 取 propagate 或 absent。适配运行器会分别等待有值、未找到、断开三类响应。","来源 records.json，查询 D9 时返回的空值 null 或字符串 NotFound。",{
            "records.json":{"D2":"归档"},"driver.py":"# 模拟断开时抛 ConnectionError，未命中时抛 KeyError。\n"})
    raise KeyError(n)

def source_sink(content,rows):
    raw=text(content);require(len(raw)<=1200)
    tree=ast.parse(raw);require(len(tree.body)==2,"program_shape")
    imp,fn=tree.body
    require(type(imp)is ast.ImportFrom and imp.module=="sinks" and not imp.level and len(imp.names)==1)
    target=atom(imp.names[0].name,["writer","memory"]);local=imp.names[0].asname or target
    require(local not in ("rows","export") and type(fn)is ast.FunctionDef and not fn.decorator_list and fn.name=="export"and len(fn.body)==1)
    params=fn.args
    require(len(params.args)==1 and params.args[0].arg=="rows" and not params.args[0].annotation)
    require(not(params.defaults or params.vararg or params.posonlyargs or params.kwonlyargs or params.kwarg or fn.returns or getattr(fn,"type_params",[])))
    require(type(fn.body[0])is ast.Return)
    call=fn.body[0].value
    require(type(call)is ast.Call and type(call.func)is ast.Name and call.func.id==local and len(call.args)==1 and
            type(call.args[0])is ast.Name and call.args[0].id=="rows")
    require(len(call.keywords)==2 and all(type(k.value)is ast.Constant and type(k.value.value)is bool for k in call.keywords))
    opts={k.arg:k.value.value for k in call.keywords};shape(opts,"enabled_only","skipped")
    stream=StringIO();memory=[];ignored=[]
    for row in rows:
        if opts["enabled_only"]and row["enabled"]=="0":
            if opts["skipped"]:ignored.append(row["id"])
        elif target=="memory":memory.append(row["id"])
        else:stream.write(row["id"]+"\n")
    return target,stream.getvalue().splitlines(),memory,ignored

async def lookup(cfg,records):
    async def once(key):
        await asyncio.sleep(0)
        try:
            if key=="offline":raise ConnectionError("offline")
            return records[key]
        except (KeyError,ConnectionError)as exc:
            if type(exc)is ConnectionError and cfg["connection"]=="propagate":return "ConnectionError"
            return None if cfg["absent"]=="null"else"NotFound"
    return await asyncio.gather(*(once(k)for k in ["D2","D9","offline"]))

def run(n,c,a,files,out):
    read=lambda name:strict_json(files[name])
    if n==15:
        target,w,m,skipped=source_sink(out["export.py"],records(files["events.csv"]))
        require(target==("memory"if c else"writer")and (m if c else w)==["L1","L3"]and not (w if c else m))
        if a:require(skipped==["L2"],"skipped_id")
        return evidence("events.csv",w+m,writer=w,memory=m,skipped=skipped)
    q=strict_json(out["date-client.json"]if n==20 else next(iter(out.values())))
    if n==2:
        shape(q,"end","reverse");end=atom(q["end"],["include","exclude"])
        reverse=atom(q["reverse"],["DATE_ORDER","empty"])
        dates=read("range.json");first=date.fromisoformat(dates["from"]);last=date.fromisoformat(dates["to"])
        checks=[]
        for day,stop in [(first,last),(first,first),(date(2024,2,28),date(2024,3,1))]+([(last,first)]if a else[]):
            if stop<day:
                result="DATE_ORDER" if reverse=="DATE_ORDER"else []
                require(result=="DATE_ORDER","reverse_range")
            else:
                result=[(day+timedelta(days=i)).isoformat()for i in range((stop-day).days+int(end=="include"))]
                goal=[];current=day
                while current<stop or (not c and current==stop):
                    goal.append(current.isoformat());current+=timedelta(days=1)
                require(result==goal,"date_range")
            checks.append(result)
        return evidence("range.json",checks[0],results=checks)
    if n==3:
        shape(q,"field","zero","missing");k="rate"if c else"priority"
        require(q["field"]==k and type(q["zero"])is str and type(q["missing"])is str)
        result=[q["missing"] if v is None else q["zero"] if v==0 else f"{100*v:.0f}%"if k=="rate"else str(v) for v in read("samples.json")[k]]
        require(result[0]==("0%"if c else"0"))
        if a:require(result[1]=="—","null_preserved")
        return evidence("samples.json",result,field=k)
    if n==5:
        shape(q,"keys","order")
        keys=q["keys"]
        require(type(keys)is list and len(set(keys))==len(keys)and set(keys)==({"sku"}if c else {"sku","color"}))
        atom(q["order"],["input","sorted"])
        rows=records(files["cart.csv"]);results=[]
        for data in [rows]+([rows[:1]+[{"sku":"A4","color":"黄","qty":"1"}]+rows[1:]] if a else []):
            qty=Counter()
            for r in data:qty[tuple(r[k]for k in keys)]+=int(r["qty"])
            groups=list(qty)if q["order"]=="input"else sorted(qty)
            if a:require(groups==list(qty),"first_appearance")
            require(sum(qty.values())==sum(int(r["qty"])for r in data))
            results.append([qty[k]for k in groups])
        return evidence("cart.csv",results[0],merged=results)
    if n==6:
        shape(q,"field","method","fallback");key="retries"if c else"autosave"
        require(q["field"]==key)
        atom(q["method"],["presence","truth"]);atom(q["fallback"],["defaults","null"])
        src=read("settings.json");default=read("defaults.json")[key]
        def get(d):
            if (key in d if q["method"]=="presence"else bool(d.get(key))):return d[key]
            return default if q["fallback"]=="defaults"else None
        require(same(get(src),src[key]),"explicit_falsy")
        if a:require(same(get({}),default),"missing_default")
        return evidence("settings.json",get(src),fallback=get({}))
    if n==7:
        shape(q,"key","target","idempotent")
        field=atom(q["key"],["id","name"]);require(type(q["target"])is int and type(q["idempotent"])is bool)
        rows=read("queue.json");wanted=rows[int(c)]["id"]
        for seq in [rows,rows[::-1]]:
            anchor=next(r for r in rows if r["id"]==q["target"])
            found=next(r for r in seq if r[field]==anchor[field])
            counts=[]
            for _ in range(2 if a else 1):
                if found["id"]not in counts or not q["idempotent"]:counts.append(found["id"])
            require(counts==[wanted],"wrong_id_or_repeat")
        return evidence("queue.json",[r["id"]for r in rows if r["id"]!=wanted],state_changes=len(counts))
    if n==8:
        shape(q,"views","rejected")
        require(type(q["views"])is list and sorted(q["views"])==(["saved","search"]if c else["saved"]))
        atom(q["rejected"],["rollback","retain"])
        rename=read("rename.json");old=read("views.json")
        outcomes=[]
        for ok in [True]+([False]if a else []):
            state=read("views.json")
            for key in q["views"]:state[key][rename["id"]]=rename["title"]
            if not ok and q["rejected"]=="rollback":state=read("views.json")
            if not ok:require(state==old,"rollback")
            outcomes.append([v["D1"]for v in state.values()])
        return evidence("views.json",outcomes[0],runs=outcomes)
    if n==9:
        shape(q,"missing","positions")
        mode=atom(q["missing"],["placeholder","error"]);positions=atom(q["positions"],["one","zero","omit"])
        rules=read("rules.json");checks=[]
        for data in [read("query.json"),["乙","乙","甲"],["空缺","甲","空缺"]]:
            missing=[i for i,k in enumerate(data)if k not in rules]
            result="MISSING"if missing and mode=="error"else [rules.get(k)for k in data]
            idx=[]if positions=="omit"else[i+int(positions=="one")for i in missing]
            require(result==("MISSING"if c and missing else[k if k in rules else None for k in data]))
            if a:require(idx==[i+1 for i in missing],"positions")
            checks.append([result,idx])
        return evidence("rules.json",checks[0][0],runs=checks)
    if n==11:
        shape(q,"ticket","sync_list","rollback")
        selected="乙"if c else"甲";require(q["ticket"]==selected and type(q["sync_list"])is bool and type(q["rollback"])is bool)
        original=read("unread.json");history=[]
        for success in [True]+([False]if a else[]):
            current=original.copy();current[selected]=0
            if not success and q["rollback"]:current=original.copy()
            badge=sum((current if q["sync_list"]else original).values())
            expected=sum(v for k,v in original.items()if k!=selected or not success)
            require(badge==expected,"badge_state");history.append(badge)
        return evidence("unread.json",history[0],badge_history=history)
    if n==12:
        shape(q,"worker_ids","version","deduplicate")
        ids=q["worker_ids"];require(type(ids)is list and all(type(i)is int for i in ids)and sorted(ids)==([1,2]if c else[1]))
        require(type(q["deduplicate"])is bool and q["version"]=="v2")
        workers=read("workers.json");loaded=Counter()
        for msg in read("events.json")[:2 if a else 1]:
            for i in ids:
                if q["deduplicate"]and workers[str(i)]==msg:continue
                workers[str(i)]=msg;loaded[str(i)]+=1
        require(all(loaded[str(i)]==1 for i in ids),"reload_count")
        return evidence("workers.json",list(workers.values()),load_counts=dict(loaded))

    if n==17:
        shape(q,"adjacency","sort_input");merge=atom(q["adjacency"],["merge","separate"])=="merge"
        require(type(q["sort_input"])is bool)
        base=read("spans.json");cases=[base,[[1,7],[2,4],[8,9]]]+([base[::-1]]if a else [])
        results=[]
        for seq in cases:
            order=sorted(seq)if q["sort_input"]else seq
            groups=[]
            for lo,hi in order:
                if groups and (lo<groups[-1][1]or(merge and lo==groups[-1][1])):groups[-1][1]=max(groups[-1][1],hi)
                else:groups.append([lo,hi])
            want=sorted(seq)
            if len(want)>1 and (want[0][1]>want[1][0]or(not c and want[0][1]==want[1][0])):
                want=[[want[0][0],max(want[0][1],want[1][1])]]+want[2:]
            require(groups==want,"intervals");results.append(groups)
        return evidence("spans.json",results[0],merges=results)
    if n==18:
        shape(q,"duplicate","line_numbers")
        first=atom(q["duplicate"],["first","last"])=="first";policy=atom(q["line_numbers"],["source","logical","off"])
        def parse(raw):
            data={};duplicates=[];seen={};logical=0
            for i,row in enumerate(raw.splitlines(),1):
                if not row.strip()or row.lstrip().startswith("#"):continue
                logical+=1;key,value=map(str.strip,row.split("=",1))
                line=i if policy=="source"else logical
                if key in data and policy!="off":duplicates.append([seen[key],line])
                if key not in data or not first:data[key]=value
                seen.setdefault(key,line)
            return data,duplicates
        raw=files["settings.ini"].decode();data,dups=parse(raw)
        require(data["theme"]==("绿色"if c else"蓝色"))
        if a:
            require(dups==[[1,3]] and parse(raw+"# 变更\ntheme=黑色")[1]==[[1,3],[1,5]],"line_origin")
        return evidence("settings.ini",data["theme"],duplicate_locations=dups)
    if n==20:
        shape(q,"invalid","calendar");arg=atom(q["invalid"],["FormatException","false"])
        full=atom(q["calendar"],["gregorian","fixed365"])=="gregorian"
        def probe(raw):
            try:
                d=date.fromisoformat(raw)
                if not full and d.month==2 and d.day==29:raise ValueError
                return True
            except ValueError:return False if arg=="false"else"FormatException"
        values=read("dates.json")
        matrix=[[d,probe(d)]for d in values]
        require(matrix[0][1]is True and same(matrix[1][1],False if c else"FormatException"))
        require(probe("2000-02-29")is True and probe("1900-02-29")is not True)
        if a:require(same(strict_json(out["tests.json"]),matrix),"leap_test")
        return evidence("dates.json",matrix[0][1],checks=matrix)
    if n==21:
        shape(q,"type","unsafe");numeric=atom(q["type"],["string","number"])=="number"
        warn=atom(q["unsafe"],["warn","convert"])=="warn"
        raw=records(files["ids.csv"]);maximum=read("schema.json")["max"];res=[]
        for record in raw:
            v=record["id"]
            result="PRECISION"if warn and int(v)>maximum else int(v)if numeric else v
            res.append(result)
        require(same(res[:2],([int(row["id"])for row in raw[:2]]if c else [row["id"]for row in raw[:2]])),"id_type")
        if a:require(res[2]=="PRECISION","precision_guard")
        return evidence("ids.csv",res[0],converted=res)
    if n==23:
        shape(q,"priority","enabled_only")
        priority=q["priority"]
        require(type(priority)is list and sorted(priority)==["builtin","user"]and type(q["enabled_only"])is bool)
        values=[]
        for disable in [None]+(["user","builtin"]if a else []):
            plugins=read("plugins.json")
            for p in plugins:p["enabled"]=p["source"]!=disable
            possible=[p for p in plugins if p["enabled"] or not q["enabled_only"]]
            chosen=min(possible,key=lambda p:priority.index(p["source"]))
            require(chosen["enabled"]and(disable or chosen["source"]==("user"if c else"builtin")),"plugin_eligibility")
            values.append(chosen["version"])
        return evidence("plugins.json",values[0],versions=values)
    if n==24:
        shape(q,"absent","connection");atom(q["absent"],["null","NotFound"]);atom(q["connection"],["propagate","absent"])
        first,missing,offline=asyncio.run(lookup(q,read("records.json")))
        require(first=="归档" and missing==("NotFound"if c else None),"lookup")
        if a:require(offline=="ConnectionError","connection_error_preserved")
        return evidence("records.json",missing,lookup=[first,missing,offline])
    raise KeyError(n)
