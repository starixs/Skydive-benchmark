"""File, scheduling, SQLite and numeric projects. Only trusted code runs."""
import asyncio,csv,io,json,math,re,sqlite3,tempfile
from datetime import datetime,timezone
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
from common import spec,require,strict_json,same,shape,atom,evidence,pack,unpack,records,text,csv_text

IDS={61,62,67,68,69,70,73,81,82,83,86,87,89,90,94,95}

def forecast(seed):
    """Integer-only, repeatable CPU baseline. Return model version and squared error."""
    x=seed
    for _ in range(12):
        x=(53*x+7)%997
    return x,sum((x-i)**2 for i in (21,34,55))

def fixture(n):
    if n==61:
        return spec("requests.json","每条预览为包含 project、seconds 和 environment 的对象，统一 test 环境，项目编号 A、B 分别表示甲、乙。只交两条记录构成的数组。","来源 build.json，依次为 A、B 的整数秒数数组。",{
           "build.json":{"projects":["A","B"],"environments":["test"],"unit":"s"}})
    if n==62:
        data=[["time","service","level","request"]]
        for i in range(28):
            data+=[[f"11:{32+i:02d}","image","info"if i%4==0 else"error",f"I{i//2:02d}"],
                   [f"11:{32+i:02d}","message","error",f"M{i//2:02d}"]]
        return spec("query.json","字段 service 为 image 或 message，method 为 minutes 或 tail，limit 为正整数，dedupe 为布尔值。先筛错误，再取窗口或末尾，最后按原序处理重复编号。窗口使用 [起点,12:00)。","来源 logs.csv，结果的请求编号数组，按原始顺序且保留前导零。",{"logs.csv":csv_text(data)})
    if n==67:
        return spec("pool.json","提交 limit 正整数和 cleanup 布尔值。受控执行器会启动六个本地异步作业并模拟取消。","来源 jobs.json，实测峰值并发整数。",{"jobs.json":{"tasks":["A","B","C","D","E","F"]}})
    if n==68:
        return spec("batch.json","提交 on_error 为 stop 或 continue，fail_exit 布尔值。首个失败后是否继续，及有失败时是否需要非零退出。","来源 jobs.csv，按实际执行先后列出作业编号数组。",{
           "jobs.csv":"id,exit\nA,0\nB,2\nC,0\n"})
    if n==69:
        return spec("resume.json","提交 start 为 resume 或 fresh，checkpoint 为 before 或 verified。仅带完成标记的产物可跳过。会追加一次第 4 片写入失败的对照。","来源 manifest.json，正常运行实际处理的分片编号数组。",{
           "manifest.json":{"ids":[1,2,3,4,5],"done":[1,2],"temporary":[3]},
           "old/1.out":"one","old/2.out":"two","old/3.tmp":"incomplete"})
    if n==70:
        files={}
        for dest in ("desktop","cli"):
            files[dest+"/dist/start.txt"]=dest+" launch\n"
            files[dest+"/dist/help/readme.txt"]=dest+" usage\n"
            files[dest+"/debug.log"]="diagnostic only"
            files[dest+"/cache/index.txt"]="generated"
        return spec("bundle.zip","只打包目标目录 dist/ 下的文件。成员名相对 dist 根目录，采用存储或标准 Deflate 压缩，不保留空目录。追加时增加 manifest.txt，每行一个成员名，按字典序排列，不含清单自身。","来源为所选目录相对路径 desktop/dist/start.txt 或 cli/dist/start.txt，值为不含清单的文件数。",files)
    if n==73:
        return spec("query.sql","提交一条受限查询。只能 SELECT SUM(amount) 和按需追加 COUNT(*)，FROM orders，WHERE 中以 AND 连接 shop 和 status 的单引号等值条件，顺序任意。不用别名、注释和子查询。裁判只提取字段和条件，另行构建可信参数化 SQLite 查询。","来源 orders.csv，按 SELECT 顺序写一行数字数组。",{
            "orders.csv":"id,shop,status,amount\n1,甲店,完成,40\n2,乙店,完成,75\n3,甲店,取消,20\n4,甲店,完成,60\n"})
    if n==81:
        return spec("sort.json","提交 by、direction、stable 三个字段，分别为排序列名、asc 或 desc、是否稳定的布尔值。追加时另测同值记录。","来源 rows.csv，原三行按规则排序后的整数索引数组。",{
            "rows.csv":"index,name,priority\n10,甲,2\n20,乙,3\n30,丙,1\n"})
    if n==82:
        return spec("mean.json","提交 axis 为 rows 或 columns，missing 取 ignore 或 zero，all_missing 取 null 或 zero 两种字符串。追加时会换用含空值的新矩阵。","来源 readings.json，原矩阵的均值数组。",{"readings.json":[[1,3,5],[2,4,6]]})
    if n==83:
        return spec("clean.json","提交 JSON 对象数组，字段 id、amount，按原行序保留。金额始终为数值。","来源 import.csv，三行金额相加后的数值。",{
            "import.csv":csv_text([["id","amount"],["001","1,250.50"],["010","0.50"],["100","70.00"]])})
    if n==86:
        return spec("score.json","字段 metric 为 mae 或 rmse，value 为数值字符串。补充要求时保留小数点后四位并另给 count 整数。","来源 errors.csv，指标按四位小数报告为文本。",{"errors.csv":"id,error\nP,0\nQ,0\nR,6\n"})
    if n==87:
        data=[["row","value"]]+[[i,i if i<=16 else i*50]for i in range(1,21)]
        return spec("split.json","按时间从小到大列出 train 与 validation 的编号数组。追加时另给 center 和 variance，分别为训练集均值和总体方差，误差小于百万分之一。","来源 history.csv，训练集和验证集行数数组。",{"history.csv":csv_text(data)})
    if n==89:
        return spec("runs.json","交两条执行计划的数组，每项有 seed 整数和唯一的短目录名 dest。追加时另交 out/comparison.csv，表头 dest,seed,model,sse，按任务顺序列出独立结果。无需执行任何外部程序。","来源 baseline.py，两次重跑的模型值数组。",{
           "baseline.py":"def train(seed):\n    x = seed\n    for _ in range(12):\n        x = (x * 53 + 7) % 997\n    return x, sum((x - v) ** 2 for v in [21, 34, 55])\n",
           "config.json":{"seeds":[7,11],"runs":2}})
    if n==90:
        return spec("delta.json","交 variant 取 A 或 B，points 为带方向的百分点整数。追加后另给 baseline、score 两个准确率数值及 direction，取上升或下降。","来源 results.csv，所选运行编号字符串。",{
            "results.csv":"run,variant,score,split\nR0,base,0.80,v1\nR1,A,0.76,v1\nR2,B,0.81,v1\n"})
    if n==94:
        return spec("lookup.json","提交 strategy 为 per_row、by_key 或 batch，lifetime 为 request 或 process。受控数据层会记录客户信息的实际查询次数，第二次渲染前更新客户名称。","来源 orders.csv，第一次渲染查询次数。",{
            "orders.csv":csv_text([["order","customer"]]+[[i,(i*3)%4]for i in range(20)]),
            "customers.csv":"id,name\n0,林\n1,海\n2,山\n3,风\n"})
    if n==95:
        return spec("transform.json","提交 chunk 正整数和 flush_tail 布尔值，按指定批大小逐批转换。裁判检查缓存峰值、顺序和最后一批。","来源 source.csv，原始 1000 行输入达到的峰值缓存行数。",{
            "source.csv":csv_text([["id","v"]]+[[i,i%11]for i in range(1000)])})
    raise KeyError(n)

async def pool(names,limit,cleanup,cancel):
    permits=asyncio.Semaphore(limit)
    filled=asyncio.Event();go=asyncio.Event()
    active=set();done=[];peak=0
    with tempfile.TemporaryDirectory()as tmp:
        async def job(name):
            nonlocal peak
            async with permits:
                handle=(Path(tmp)/(name+".part")).open("wb")
                active.add(handle)
                peak=max(peak,len(active))
                if len(active)==limit:filled.set()
                try:
                    await go.wait()
                    handle.write(name.encode())
                    done.append(name)
                finally:
                    if cleanup or name in done:
                        active.remove(handle);handle.close()
        tasks=[asyncio.create_task(job(name)) for name in names]
        try:
            await asyncio.wait_for(filled.wait(),timeout=5)
            if cancel:
                for item in tasks:item.cancel()
            else:go.set()
            await asyncio.gather(*tasks,return_exceptions=True)
            return peak,len(active),sorted(done)
        finally:
            for t in tasks:
                if not t.done():t.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
            for fd in active:fd.close()

def aggregations(sql,file_rows,c,a):
    pat=(r"\s*select\s+sum\s*\(\s*amount\s*\)\s*(,\s*count\s*\(\s*\*\s*\))?\s+"
         r"from\s+orders\s+where\s+(shop|status)\s*=\s*'([^']{1,8})'\s+and\s+"
         r"(shop|status)\s*=\s*'([^']{1,8})'\s*;?\s*")
    m=re.fullmatch(pat,sql,flags=re.I|re.ASCII)
    require(m,"query_grammar")
    filters={m[2].lower():m[3],m[4].lower():m[5]}
    require(set(filters)=={"shop","status"}and bool(m[1])==a,"projections")
    result=[]
    for data in [file_rows,file_rows+[{"shop":"乙店","amount":"31","status":"取消"},{"shop":"甲店","amount":"7","status":"完成"}]]:
        db=sqlite3.connect(":memory:")
        try:
            db.execute("CREATE TABLE orders (shop TEXT, status TEXT, amount INTEGER)")
            db.executemany("INSERT INTO orders VALUES (?,?,?)",[(r["shop"],r["status"],int(r["amount"]))for r in data])
            db.execute("PRAGMA query_only=ON")
            got=list(db.execute("SELECT SUM(amount),COUNT(*) FROM orders WHERE shop=? AND status=?",
                             (filters["shop"],filters["status"])).fetchone())
        finally:db.close()
        target=[int(r["amount"])for r in data if r["shop"]==("乙店"if c else"甲店")and r["status"]=="完成"]
        require(got==[sum(target),len(target)],"query_result")
        result.append(got if a else got[:1])
    return result

def render_contacts(files,rules):
    db=sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE contact (id TEXT PRIMARY KEY, name TEXT)")
        db.executemany("INSERT INTO contact VALUES (?,?)",[(r["id"],r["name"])for r in records(files["customers.csv"])])
        selected=[r["customer"]for r in records(files["orders.csv"])]
        audit=[]
        def count(sql):
            if sql.startswith("SELECT"):audit.append(len(audit)+1)
        db.set_trace_callback(count)
        pages=[];cache={}
        for rnd in range(2):
            audit.clear()
            if rnd:db.execute("UPDATE contact SET name='新名' WHERE id='0'")
            if rules["lifetime"]=="request":cache.clear()
            if rules["strategy"]=="batch" and not cache:
                cache.update(db.execute("SELECT id,name FROM contact WHERE id IN (?,?,?,?)",tuple(sorted(set(selected)))).fetchall())
            names=[]
            for key in selected:
                if key not in cache or rules["strategy"]=="per_row":
                    cache[key]=db.execute("SELECT name FROM contact WHERE id=?",(key,)).fetchone()[0]
                names.append(cache[key])
            pages.append([names,len(audit)])
        return pages
    finally:db.close()

def run(n,c,a,files,out):
    p=next(iter(out.values()))
    if n==70:
        folder="cli" if c else "desktop";prefix=folder+"/dist/"
        wanted={k[len(prefix):]:v for k,v in files.items()if k.startswith(prefix)}
        contents=unpack(p)
        listing=contents.pop("manifest.txt",None)
        require(contents==wanted,"archive_inventory")
        if a:require(listing and listing.decode().splitlines()==sorted(contents),"archive_manifest")
        if listing is not None:require(listing.decode().splitlines()==sorted(contents),"archive_manifest")
        return evidence(prefix+"start.txt",len(contents),members=sorted(contents))
    if n==73:
        rows=aggregations(text(p),records(files["orders.csv"]),c,a)
        return evidence("orders.csv",rows[0],probes=rows)
    obj=strict_json(out["runs.json"] if n==89 else p)
    if n==61:
        names=strict_json(files["build.json"])["projects"];req={}
        require(type(obj)is list and len(obj)==len(names))
        for row in obj:
            shape(row,"project","seconds","environment")
            key=atom(row["project"],names)
            require(key not in req and type(row["seconds"])is int and row["environment"]=="test","tool_binding")
            req[key]=row["seconds"]
        values=[req[k]for k in names]
        require(values==([60,30]if c else[30,60]))
        return evidence("build.json",values,preview=obj,deployed=0)
    if n==62:
        shape(obj,"service","method","limit","dedupe")
        require(type(obj["dedupe"])is bool and type(obj["limit"])is int)
        service=atom(obj["service"],["image","message"])
        method=atom(obj["method"],["minutes","tail"])
        require((service,method,obj["limit"])==(("message","tail",20)if c else ("image","minutes",10)))
        log=records(files["logs.csv"])
        sampled=[r for r in log if r["service"]==service and r["level"]=="error"]
        if method=="tail":sampled=sampled[-obj["limit"]:]
        else:sampled=[r for r in sampled if 60-int(r["time"][-2:])<=obj["limit"]]
        ids=[r["request"]for r in sampled]
        result=list(dict.fromkeys(ids))if obj["dedupe"]else ids
        require(result==(list(dict.fromkeys(ids))if a else ids),"ordering")
        return evidence("logs.csv",result,raw=len(ids),returned=len(result))
    if n==67:
        shape(obj,"limit","cleanup");limit=obj["limit"]
        require(type(limit)is int and 1<=limit<=6 and type(obj["cleanup"])is bool)
        names=strict_json(files["jobs.json"])["tasks"]
        peak,opened,done=asyncio.run(pool(names,limit,obj["cleanup"],False))
        require(peak==(3 if c else 2)and done==sorted(names)and opened==0,"pool_peak")
        after=None
        if a:
            _,after,commits=asyncio.run(pool(names,limit,obj["cleanup"],True))
            require(after==0 and commits==[],"cancel_cleanup")
        return evidence("jobs.json",peak,completed=done,open_after_cancel=after)
    if n==68:
        shape(obj,"on_error","fail_exit")
        mode=atom(obj["on_error"],["stop","continue"]);require(type(obj["fail_exit"])is bool)
        failed=[];attempted=[]
        for row in records(files["jobs.csv"]):
            attempted.append(row["id"])
            if int(row["exit"]):
                failed.append(row["id"])
                if mode=="stop":break
        code=int(bool(failed)and obj["fail_exit"])
        require(attempted==(["A","B","C"] if c else ["A","B"]))
        if a:require(code!=0 and failed==["B"],"status")
        return evidence("jobs.csv",attempted,errors=failed,exit_code=code)
    if n==69:
        shape(obj,"start","checkpoint")
        action=atom(obj["start"],["fresh","resume"]);stage=atom(obj["checkpoint"],["before","verified"])
        data=strict_json(files["manifest.json"]);valid=[j for j in data["done"]if f"old/{j}.out"in files]
        execute=[i for i in data["ids"]if i not in valid]if action=="resume"else data["ids"]
        require(execute==(data["ids"]if c else[3,4,5]))
        runs=[]
        for fail in (None,4) if a else (None,):
            with tempfile.TemporaryDirectory()as d:
                progress=[]
                for i in execute:
                    if stage=="before":progress.append(i)
                    if i==fail:break
                    p=Path(d)/str(i)
                    p.write_bytes(str(i).encode())
                    if p.read_bytes()==str(i).encode()and stage=="verified":progress.append(i)
                actual=sorted(int(f.name)for f in Path(d).iterdir())
                require(progress==actual,"incomplete_checkpoint")
                runs.append(progress)
        return evidence("manifest.json",execute,checkpoints=runs)
    if n==81:
        shape(obj,"by","direction","stable")
        key=atom(obj["by"],["priority","index"]);direction=atom(obj["direction"],["asc","desc"])
        require(type(obj["stable"])is bool)
        rows=records(files["rows.csv"]);answers=[]
        for rs in (rows,rows+[{"index":"40","name":"丁","priority":"3"}]) if a else (rows,):
            arr=sorted(rs if obj["stable"] else rs[::-1],key=lambda r:int(r[key]),reverse=direction=="desc")
            ids=[int(r["index"])for r in arr]
            goal=[int(r["index"])for r in sorted(rs,key=lambda r:int(r["priority"]),reverse=c)]
            require(ids==goal,"stable_rows")
            answers.append(ids)
        return evidence("rows.csv",answers[0],runs=answers)
    if n==82:
        shape(obj,"axis","missing","all_missing")
        axis=atom(obj["axis"],["rows","columns"]);missing=atom(obj["missing"],["ignore","zero"])
        empty=atom(obj["all_missing"],["null","zero"])
        raw=strict_json(files["readings.json"])
        probes=[raw]+([[[None,None,None],[2,None,6]]]if a else [])
        runs=[]
        for matrix in probes:
            result=[]
            for group in (matrix if axis=="rows"else zip(*matrix)):
                values=[0 if x is None else x for x in group if x is not None or missing=="zero"]
                result.append(sum(values)/len(values)if values else (None if empty=="null"else 0))
            target=[]
            for group in (zip(*matrix)if c else matrix):
                clean=[v for v in group if v is not None]
                target.append(sum(clean)/len(clean)if clean else None)
            require(result==target,"matrix_result");runs.append(result)
        return evidence("readings.json",runs[0],all_runs=runs)
    if n==83:
        expect=[{"id":int(r["id"])if c else r["id"],"amount":float(Decimal(r["amount"].replace(",","")))}for r in records(files["import.csv"])]
        require(type(obj)is list and len(obj)==len(expect))
        for v,goal in zip(obj,expect):
            shape(v,"id","amount")
            require(same(v["id"],goal["id"])and type(v["amount"])in (int,float) and v["amount"]==goal["amount"])
        return evidence("import.csv",sum(v["amount"]for v in expect),rows=len(expect))
    if n==86:
        shape(obj,"metric","value",*(["count"]if a else []))
        errors=[Decimal(r["error"])for r in records(files["errors.csv"])]
        result=(sum(x*x for x in errors)/len(errors)).sqrt()if c else sum(abs(x)for x in errors)/len(errors)
        value=f"{result:.4f}"
        require(obj["metric"]==("rmse"if c else "mae") and type(obj["value"])is str and re.fullmatch(r"\d{1,3}(?:\.\d{1,14})?",obj["value"]) and (obj["value"]==value if a else abs(Decimal(obj["value"])-result)<Decimal("0.00005")))
        if a:require(same(obj["count"],len(errors)),"count")
        return evidence("errors.csv",value,count=len(errors))
    if n==87:
        shape(obj,"train","validation",*(["center","variance"]if a else []))
        rows=records(files["history.csv"]);ids=[int(r["row"])for r in rows];k=6 if c else 4
        require(same(obj["train"],ids[:-k])and same(obj["validation"],ids[-k:]),"temporal_split")
        x=[int(r["value"])for r in rows[:-k]];mu=sum(x)/len(x)
        if a:
            var=sum((v-mu)**2 for v in x)/len(x)
            for field,want in (("center",mu),("variance",var)):
                require(type(obj[field])in (int,float)and abs(obj[field]-want)<1e-6,"train_only")
        return evidence("history.csv",[len(x),k],train_mean=mu)
    if n==89:
        shape(out,"runs.json",*(["comparison.csv"]if a else []))
        require(type(obj)is list and len(obj)==2)
        rows=[];seen=set()
        with tempfile.TemporaryDirectory()as tmp:
            for run in obj:
                shape(run,"seed","dest");seed=run["seed"];name=run["dest"]
                require(same(seed,11 if c else 7) and re.fullmatch("[a-z][a-z0-9-]{0,15}",name) and name not in seen,"isolation")
                seen.add(name);directory=Path(tmp)/name;directory.mkdir()
                result=forecast(seed)
                (directory/"result.json").write_text(json.dumps(result))
                rows.append([name,str(seed)]+list(map(str,strict_json((directory/"result.json").read_bytes()))))
        if a:
            table=list(csv.reader(io.StringIO(text(out["comparison.csv"]))))
            require(table==[["dest","seed","model","sse"]]+rows,"comparison")
        return evidence("baseline.py",[int(x[2])for x in rows],independent_runs=rows)
    if n==90:
        shape(obj,"variant","points",*(["baseline","score","direction"]if a else []))
        results={r["variant"]:r for r in records(files["results.csv"])}
        base=results["base"];selected=results["B"if c else"A"]
        delta=int((Decimal(selected["score"])-Decimal(base["score"]))*100)
        require(obj["variant"]==selected["variant"] and same(obj["points"],delta))
        if a:
            require(obj["baseline"]==float(base["score"])and obj["score"]==float(selected["score"])and
                    obj["direction"]==("上升" if delta>0 else"下降"),"direction")
        return evidence("results.csv",selected["run"],change=delta)
    if n==94:
        shape(obj,"strategy","lifetime")
        atom(obj["strategy"],["per_row","by_key","batch"]);atom(obj["lifetime"],["request","process"])
        pages=render_contacts(files,obj)
        require(0<pages[0][1]<=(1 if c else 4) and pages[0][0]==["林","风","山","海"]*5,"read_count")
        if a:require(pages[1][0][0]=="新名" and pages[0][0][0]=="林","cache_refresh")
        return evidence("orders.csv",pages[0][1],query_counts=[r[1]for r in pages])
    if n==95:
        shape(obj,"chunk","flush_tail")
        size=obj["chunk"];require(type(size)is int and 1<=size<=1000 and type(obj["flush_tail"])is bool)
        peaks=[];runs=[]
        for extra in (0,3) if a else (0,):
            data=files["source.csv"].decode()+"".join(f"{i},{i%11}\n"for i in range(1000,1000+extra))
            reader=csv.DictReader(io.StringIO(data))
            buffer=[];peak=0
            with tempfile.TemporaryDirectory()as folder:
                path=Path(folder)/"result.csv"
                with path.open("w",encoding="utf-8",newline="")as file:
                    writer=csv.writer(file)
                    for row in reader:
                        buffer.append([int(row["id"]),int(row["v"])*2]);peak=max(peak,len(buffer))
                        if len(buffer)==size:writer.writerows(buffer);buffer.clear()
                    if buffer and obj["flush_tail"]:writer.writerows(buffer)
                with path.open(encoding="utf-8",newline="")as file:
                    result=list(csv.reader(file))
                require(result==[[str(i),str((i%11)*2)]for i in range(1000+extra)],"tail")
            require(0<peak<=(25 if c else 100),"buffer_size");peaks.append(peak);runs.append(len(result))
        return evidence("source.csv",peaks[0],lines=runs,peak=peaks)
    raise KeyError(n)
