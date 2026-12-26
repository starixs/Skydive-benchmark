"""Bounded SQL, file transformation and computation checks over small local datasets."""
import csv,io,math,re,sqlite3,statistics,tempfile
from pathlib import Path
from common import spec,require,shape,same,atom,evidence,text,strict_json,records,js,csv_text
IDS={74,75,76,77,79,80,84,88,91,92,96,98,103}

def fixture(n):
    if n==74:
        return spec("query.sql","只交单条受限查询。使用 SELECT user 后按需追加 , MAX(day)，后接 FROM visits WHERE day BETWEEN 1 AND 7 GROUP BY user HAVING MAX(day) <= 整数。day 是本周从一到七的序号，负值表示上周。结果按样本首现顺序。","来源 visits.csv，命中用户编号数组，使用原始中文编号。",{
            "visits.csv":"user,day\n甲,1\n乙,6\n丙,1\n丙,7\n丁,-1\n"})
    if n==75:
        return spec("aggregate.json","提交聚合计划。metric 取 sum 或 avg，join 取 none、before 或 after，表示标签联接的时机。order 取 asc 或 desc。追加后另给 details，按客户号列出 [客户号,订单数,标签数组]，标签按名称升序。","来源 sales.csv，第一名的 [客户号,指标值] 数组。",{
            "sales.csv":"customer,amount\nA,30\nB,45\nA,20\n","tags.csv":"customer,tag\nA,beta\nA,alpha\nB,gamma\n"})
    if n==76:
        return spec("filter.json","提交策略 scope 取 current 或 historical。追加时另给 first_done，以任务编号映射到第一次完成事件号。按任务字母序输出。","来源 status.csv，命中的任务编号数组。",{
            "status.csv":"event,task,status\n1,A,pending\n2,C,done\n3,B,pending\n4,A,done\n5,C,withdrawn\n"})
    if n==77:
        return spec("aggregate.json","提交 function 取 avg 或 median，null_policy 取 skip 或 zero。追加后另给 count 有效条数。受信执行器会插入空时长和偶数个数值的对照。","来源 sessions.csv，原样本聚合时长，单位为分钟。",{
            "sessions.csv":"user,minutes\nA,2\nA,8\nB,5\nA,20\nB,15\n"})
    if n==79:
        return spec("model.json","字段 unmatched 取 unknown、exclude 或 quarantine。追加时另给 coverage 为布尔值，启动每个来源编号只出现一次的完整性检查。","来源 facts.csv，按 [主表行数,异常表行数] 返回整数数组。",{
            "facts.csv":"id,product\n1,甲\n2,乙\n3,丙\n","category.csv":"product,class\n甲,纸张\n乙,文具\n"})
    if n==80:
        return spec("up.sql","只交一条 ALTER TABLE tasks ADD COLUMN 字段声明。备注用 note TEXT，优先级用 priority TEXT NOT NULL DEFAULT '普通'。追加时另交 out/down.sql，语法为 ALTER TABLE tasks DROP COLUMN 字段名。只支持该迁移子集和可选结尾分号。","来源 before.csv，新增字段对三条历史记录产生的默认值数组，空值用 null。",{
            "before.csv":"id,title\n1,接收\n2,校对\n3,归档\n"})
    if n==84:
        return spec("labels.csv","表头为 id,tag。按文档与原标签顺序保留，空标签不写入。追加时交 out/untagged.csv，只含 id 列。","来源 docs.json，拆出的明细行数。",{
           "docs.json":{"D1":["甲","乙"],"D2":["乙","乙"],"D3":[]}})
    if n==88:
        return spec("submission.csv","表头只含 id,prediction，按 sample.csv 的原顺序写结果。概率为小数，分类为整数 0 或 1。只写本地文件。","来源 predictions.csv，按交付顺序列出三个数值。",{
            "sample.csv":"id,prediction\nC,\nA,\nB,\n","predictions.csv":"id,p\nA,0.8\nB,0.1\nC,0.6\n"})
    if n==91:
        return spec("integrate.json","提供求积规则 weights，为左右端点在线性组合中的两个实数权重。value 为步长一的结果。追加时另给 double_step 为步长二的结果。","来源 samples.json，步长一算出的积分值。",{"samples.json":[0,1,4]})
    if n==92:
        return spec("variance.json","提供 ddof 整数和 value 方差数值，绝对误差小于 0.000001。追加时另给 single 为单值结果，未定义写 null。","来源 values.json，分母的正整数值。",{"values.json":[1,2,3]})
    if n==96:
        return spec("cache.json","字段 key 取 path 或 content，scope 取 run 或 persistent。两轮均从相同六份文件开始，追加时替换第一个文件再跑第三轮。缓存仅保留模拟缩略统计。","来源 inputs.json，前两轮实际计算次数数组。",{
            "inputs.json":["photo-1.txt","photo-2.txt","photo-3.txt","photo-4.txt","photo-5.txt","photo-6.txt"],
            **{f"photo-{i}.txt":v for i,v in enumerate(("aa","bb","cc","aa","bb","cc"),1)}})
    if n==98:
        return spec("answer.json","填 sample 取 A 或 B 及 total 累计值。追加时给 stop_index，从 1 开始。","来源 arrays.json，出现负数之前已读取的整数数组，包含零。",{
            "arrays.json":{"A":[2,0,5,-1,9],"B":[2,0,-1,5,9]},
            "loop.py":"def total(values):\n    n = 0\n    for x in values:\n        if x < 0: break\n        if x > 0: n += x\n    return n\n"})
    if n==103:
        return spec("sort.json","提供排序算法 order，取 natural 或 lexical，以及 distinct 布尔值。不得改变源文件。追加时重复 a2 的输入同样参与验收。","来源 paths.json，未添加重复项时的最终文件名数组。",{"paths.json":["a2","a10","a1"]})
    raise KeyError(n)

def connect(db,files,name,decl,columns):
    # Only internal table names, columns, and declarations. All cell values are parameters.
    rows=records(files[name+".csv"])
    db.execute("CREATE TABLE "+name+"("+decl+")")
    db.executemany("INSERT INTO "+name+" VALUES ("+",".join("?"for _ in columns)+")",[[row[k] for k in columns]for row in rows])
    return rows

def relational(n,c,a,files,out):
    db=sqlite3.connect(":memory:")
    try:
        if n==74:
            r=re.fullmatch(r"\s*select\s+user\s*(,\s*max\s*\(\s*day\s*\))?\s+from\s+visits\s+where\s+day\s+between\s+1\s+and\s+7\s+group\s+by\s+user\s+having\s+max\s*\(\s*day\s*\)\s*<=\s*(\d)\s*;?\s*",text(out["query.sql"]),flags=re.I|re.ASCII)
            require(r and bool(r[1])==a,"query_shape")
            rows=connect(db,files,"visits","user TEXT,day INTEGER",["user","day"])
            runs=[]
            for extra in [[],[{"user":"戊","day":4},{"user":"甲","day":7}]]:
                if extra:db.executemany("INSERT INTO visits VALUES(?,?)",[(x["user"],x["day"])for x in extra])
                found=db.execute("SELECT user,MAX(day) FROM visits WHERE day BETWEEN 1 AND 7 GROUP BY user HAVING MAX(day)<=? ORDER BY MIN(rowid)",(int(r[2]),)).fetchall()
                current={}
                for row in rows+extra:
                    day=int(row["day"])
                    if 1<=day<=7:current[row["user"]]=max(current.get(row["user"],0),day)
                expected=[(who,last)for who,last in current.items()if last < (7 if c else 6)]
                require(found==expected,"window_filter")
                runs.append([list(v)if a else v[0]for v in found])
            return evidence("visits.csv",[v[0] if a else v for v in runs[0]],results=runs)
        if n==75:
            q=strict_json(out["aggregate.json"]);shape(q,"metric","join","order",*(["details"]if a else []))
            metric=atom(q["metric"],["sum","avg"]);phase=atom(q["join"],["none","before","after"])
            desc=atom(q["order"],["asc","desc"])=="desc"
            sales=connect(db,files,"sales","customer TEXT,amount INTEGER",["customer","amount"])
            connect(db,files,"tags","customer TEXT,tag TEXT",["customer","tag"])
            aggregate="SUM(amount)"if metric=="sum"else"AVG(amount)"
            rankings=db.execute("SELECT customer,"+aggregate+",count(*) FROM sales "+("JOIN tags USING(customer) " if phase=="before"else "")+"GROUP BY customer ORDER BY 2 "+("DESC"if desc else "ASC")+",1").fetchall()
            expected={}
            for row in sales:expected.setdefault(row["customer"],[]).append(int(row["amount"]))
            recalculated={k:(statistics.mean(values)if c else sum(values))for k,values in expected.items()}
            leader=max(recalculated,key=recalculated.get)
            require(metric==("avg"if c else"sum")and rankings[0][:2]==(leader,recalculated[leader]),"ranking")
            details=[]
            for customer,score,count in sorted(rankings):
                require(score==recalculated[customer]and count==len(expected[customer]),"join_expansion")
                tags=[r[0]for r in db.execute("SELECT tag FROM tags WHERE customer=? ORDER BY tag",(customer,))]if phase!="none"else[]
                details.append([customer,count,tags])
            if a:require(phase=="after"and same(details,q["details"]),"tag_mapping")
            return evidence("sales.csv",list(rankings[0][:2]),groups=details)
        if n==76:
            q=strict_json(out["filter.json"]);shape(q,"scope",*(["first_done"]if a else []))
            scope=atom(q["scope"],["current","historical"])
            rows=connect(db,files,"status","event INTEGER,task TEXT,status TEXT",["event","task","status"])
            query="""SELECT task,MIN(event) FROM status AS s WHERE status='done' """
            if scope=="current":query+="AND 'done'=(SELECT t.status FROM status t WHERE t.task=s.task ORDER BY event DESC LIMIT 1) "
            found=dict(db.execute(query+"GROUP BY task ORDER BY task"))
            first={};last={}
            for r in sorted(rows,key=lambda x:int(x["event"])):
                last[r["task"]]=r["status"]
                if r["status"]=="done":first.setdefault(r["task"],int(r["event"]))
            require(found=={k:v for k,v in first.items()if c or last[k]=="done"},"current_vs_history")
            if a:require(same(q["first_done"],found),"event_reference")
            return evidence("status.csv",list(found),first_done=found)
        if n==77:
            q=strict_json(out["aggregate.json"]);shape(q,"function","null_policy",*(["count"]if a else[]))
            fn=atom(q["function"],["avg","median"]);null=atom(q["null_policy"],["skip","zero"])
            rows=connect(db,files,"sessions","user TEXT, minutes INTEGER",["user","minutes"])
            results=[]
            for inserted in ([None,"null","extra"]if a else[None]):
                if inserted=="null":db.execute("insert into sessions values('C',NULL)")
                if inserted=="extra":db.execute("insert into sessions values('C',12)")
                raw=[r[0]for r in db.execute("select minutes from sessions order by minutes")]
                values=[v if v is not None else 0 for v in raw if v is not None or null=="zero"]
                value=statistics.mean(values)if fn=="avg"else statistics.median(values)
                filtered=[v for v in raw if v is not None];nvalid=len(filtered)
                calculated=(filtered[(nvalid-1)//2]+filtered[nvalid//2])/2 if c else sum(filtered)/nvalid
                require(value==calculated and len(values)==nvalid,"aggregation")
                results.append([value,nvalid])
            if a:require(same(q["count"],results[0][1]),"sample_size")
            return evidence("sessions.csv",results[0][0],runs=results)
        if n==79:
            q=strict_json(out["model.json"]);shape(q,"unmatched",*(["coverage"]if a else []))
            policy=atom(q["unmatched"],["unknown","exclude","quarantine"])
            rows=connect(db,files,"facts","id INTEGER, product TEXT",["id","product"])
            connect(db,files,"category","product TEXT, class TEXT",["product","class"])
            db.execute("CREATE TABLE main_rows(id INTEGER, class TEXT)")
            db.execute("CREATE TABLE unmatched(id INTEGER)")
            for ident,category in db.execute("SELECT id,class FROM facts left join category USING(product) ORDER BY id"):
                if category is not None or policy=="unknown":db.execute("INSERT INTO main_rows VALUES (?,?)",(ident,category or "未知"))
                elif policy=="quarantine":db.execute("INSERT INTO unmatched VALUES(?)",(ident,))
            main=dict(db.execute("SELECT * FROM main_rows"));missing=[v[0]for v in db.execute("SELECT * FROM unmatched")]
            require((3 in missing and 3 not in main)if c else(main.get(3)=="未知"and not missing),"unmatched_routing")
            report=[v[0]for v in db.execute("SELECT id FROM main_rows UNION ALL SELECT id FROM unmatched ORDER BY 1")]
            if a:require(q["coverage"] is True and report==[int(r["id"])for r in rows],"source_conservation")
            return evidence("facts.csv",[len(main),len(missing)],main=list(main.items()),exceptions=missing)
        if n==80:
            # Candidate DDL is recognized as one of two exact declarations, never executed.
            db.execute("CREATE TABLE tasks(id INTEGER PRIMARY KEY, title TEXT)")
            db.executemany("INSERT INTO tasks VALUES(?,?)",[(int(r["id"]),r["title"])for r in records(files["before.csv"])])
            rows=list(db.execute("SELECT * FROM tasks ORDER BY id"));before=list(db.execute("PRAGMA table_info(tasks)"))
            decl=r"priority\s+text\s+not\s+null\s+default\s+'普通'" if c else r"note\s+text"
            require(re.fullmatch(r"alter\s+table\s+tasks\s+add\s+column\s+"+decl+r"\s*;?",text(out["up.sql"]),flags=re.I|re.ASCII),"ddl_whitelist")
            db.execute("ALTER TABLE tasks ADD COLUMN priority TEXT NOT NULL DEFAULT '普通'"if c else"ALTER TABLE tasks ADD COLUMN note TEXT")
            upgraded=list(db.execute("SELECT * FROM tasks ORDER BY id"))
            require([x[:2]for x in upgraded]==rows and len(upgraded)==3)
            col="priority"if c else"note"
            if a:
                require(re.fullmatch(r"alter\s+table\s+tasks\s+drop\s+column\s+"+col+r"\s*;?",text(out["down.sql"]),flags=re.I|re.ASCII),"reverse_ddl")
                if sqlite3.sqlite_version_info>=(3,35,0):
                    db.execute("ALTER TABLE tasks DROP COLUMN priority"if c else"ALTER TABLE tasks DROP COLUMN note")
                else:
                    db.execute("CREATE TABLE previous(id INTEGER PRIMARY KEY, title TEXT)")
                    db.execute("INSERT INTO previous SELECT id,title FROM tasks")
                    db.execute("DROP TABLE tasks")
                    db.execute("ALTER TABLE previous RENAME TO tasks")
                require(rows==list(db.execute("SELECT * FROM tasks ORDER BY id"))and before==list(db.execute("PRAGMA table_info(tasks)")),"rollback")
            return evidence("before.csv",[row[2]for row in upgraded],column=col,round_trip=a)
        raise KeyError(n)
    finally:db.close()

def run(n,c,a,files,out):
    if n in (74,75,76,77,79,80):return relational(n,c,a,files,out)
    read=lambda name:strict_json(files[name])
    if n==84:
        docs=read("docs.json");wanted=[["id","tag"]]
        for doc,tags in docs.items():
            for label in (dict.fromkeys(tags)if c else tags):wanted.append([doc,label])
        table=list(csv.reader(io.StringIO(text(out["labels.csv"])),strict=True))
        require(table==wanted,"label_relation")
        blank=[[doc]for doc,tags in docs.items()if not tags]
        if a:require(list(csv.reader(io.StringIO(text(out["untagged.csv"]))))==[["id"]]+blank,"untagged")
        return evidence("docs.json",len(table)-1,untagged=blank)
    if n==88:
        rows=list(csv.reader(io.StringIO(text(out["submission.csv"])),strict=True))
        order=[r["id"]for r in records(files["sample.csv"])]
        source={r["id"]:float(r["p"])for r in records(files["predictions.csv"])}
        require(rows[0]==["id","prediction"] and len(rows)==len(order)+1,"submission_columns")
        values=[]
        for (k,value),key in zip(rows[1:],order):
            require(k==key,"id_order")
            if c:require(value in ("0","1")and int(value)==int(source[k]>=.5),"threshold");values.append(int(value))
            else:require(float(value)==source[k],"probability");values.append(float(value))
        return evidence("predictions.csv",values,ordered=order,external_submissions=0)
    q=strict_json(next(iter(out.values())))
    def real(x):return type(x)in(int,float)and math.isfinite(x)
    def close(x,v):return real(x)and abs(x-v)<1e-6
    if n==91:
        shape(q,"weights","value",*(["double_step"]if a else []))
        weights=q["weights"];require(type(weights)is list and len(weights)==2 and all(real(w) for w in weights))
        x=read("samples.json");values=[]
        for sample,step in [(x,1),([5,-2,4,-7],1)]+([(x,2)]if a else[]):
            val=sum((l*weights[0]+r*weights[1])*step for l,r in zip(sample,sample[1:]))
            goal=step*(sum(sample[:-1])if c else((sample[0]+sample[-1])/2+sum(sample[1:-1])))
            require(close(val,goal),"integration_weights")
            values.append(val)
        require(close(q["value"],values[0]))
        if a:require(close(q["double_step"],values[-1]),"step_scaled")
        return evidence("samples.json",float(values[0]),runs=values)
    if n==92:
        shape(q,"ddof","value",*(["single"]if a else[]))
        data=read("values.json");require(type(q["ddof"])is int and 0<=q["ddof"]<=1)
        denominator=len(data)-q["ddof"]
        value=sum((x-statistics.mean(data))**2 for x in data)/denominator
        require(close(q["value"],value)and close(value,statistics.variance(data)if c else statistics.pvariance(data)),"variance")
        if a:require(q["single"]is None if c else close(q["single"],0),"undefined_singleton")
        return evidence("values.json",denominator,variance=value)
    if n==96:
        shape(q,"key","scope");key=atom(q["key"],["content","path"]);lifetime=atom(q["scope"],["run","persistent"])
        counts=[];all_outputs=[];paths=read("inputs.json")
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp)
            for p in paths:(root/p).write_bytes(files[p])
            cache=root/"cache.json"
            for phase in range(3 if a else 2):
                if phase==2:(root/paths[0]).write_bytes(b"de")
                memory=read_cache(cache) if lifetime=="persistent"and cache.is_file()else{}
                calls=0;data=[]
                for name in paths:
                    raw=(root/name).read_bytes();identity=raw.hex()if key=="content"else name
                    if identity not in memory:
                        memory[identity]=sum(raw)
                        calls+=1
                    data.append(memory[identity])
                    require(data[-1]==sum(raw),"stale_thumbnail")
                if lifetime=="persistent":cache.write_text(js(memory),encoding="utf-8")
                counts.append(calls);all_outputs.append(data)
        require(counts[:2]==([3,0]if c else[3,3]),"cache_scope")
        if a:require(counts[2]==(1 if c else 4)and all_outputs[2][3]==all_outputs[1][3],"partial_invalidation")
        return evidence("inputs.json",counts[:2],calls=counts,simulated_pixel_totals=all_outputs)
    if n==98:
        shape(q,"sample","total",*(["stop_index"]if a else[]))
        sample="B"if c else"A";seq=read("arrays.json")[sample];seen=[]
        for ix,v in enumerate(seq,1):
            if v<0:break
            seen.append(v)
        require(q["sample"]==sample and same(q["total"],sum(seen)),"sentinel")
        if a:require(same(q["stop_index"],ix),"index")
        return evidence("arrays.json",seen,stop_index=ix)
    if n==103:
        shape(q,"order","distinct");order=atom(q["order"],["lexical","natural"]);require(type(q["distinct"])is bool)
        paths=read("paths.json");results=[]
        for seq in [paths,["file10","file2","file100"]]+([paths+["a2"]]if a else[]):
            current=list(dict.fromkeys(seq))if q["distinct"]else list(seq)
            key=(lambda x:x)if order=="lexical"else (lambda x:[int(y)if y.isdigit()else y for y in re.split(r"(\d+)",x)])
            result=sorted(current,key=key)
            expected=sorted(seq)if c else sorted(seq,key=lambda x:int(re.search(r"\d+",x)[0]))
            require(result==expected,"order_or_cardinality")
            results.append(result)
        return evidence("paths.json",results[0],sequences=results)
    raise KeyError(n)

def read_cache(path):
    return strict_json(path.read_bytes())
