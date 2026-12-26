"""Offline state projections and a restricted, no-I/O action interpreter."""
from common import *
import tempfile

def fixture_for(n):
    if n==108:return fixture("文件 目标目录","待确认文件","每份有效报表一行，目录用 03、04 或大写扩展名。动作 [\"preview\",记录号,目标目录]。证据仅取进入预演的有效行。",
        "记录|文件|月份~F1|三月统计.xlsx|03~F2|四月汇总.pdf|04~F3|四月明细.pdf|04~F4|无日期草稿.docx|")
    if n==109:return fixture("文件","序号 文件 原状态 模拟结果","模拟成功后的结果填完成。动作 [\"simulate\",文件名]，按清单顺序提交。证据为实际需要处理的文件名。",
        "文件|状态~A|成功~B|成功~C|成功~D|失败~E|待办",files={"old.json":dump({"A":"ok","B":"ok","C":"ok"})})
    if n==110:return fixture("摘要","归属组 位置 摘要","始终保留三项映射。动作 [\"map\",源字段名,目标字段名]，顺序依次为归属组、位置、摘要。证据取当前提交号。",
        "提交号|部门|工位|问题描述|留言~Q1|甲|3A|投影无图|已换线")
    if n==111:return fixture("尝试次数 结果","序号 时刻秒 响应","结果取未完成或成功，从第 0 秒开始。动作 [\"try\",整数秒]，按序列出各次尝试。证据取已消耗的响应编号。",
        "编号|响应~R1|忙~R2|忙~R3|成功")
    if n==112:return fixture("流程 状态","规则 状态","状态取可预演或待确认，规则取齐备且已确认或齐备且未确认。动作 [\"check\",流程号]。不得发起审批。证据取当前命中编号。",
        "流程|齐备|人工确认~A|1|1~B|1|0~C|0|0")
    if n==113:return fixture("文件 结果","成功 失败 未尝试","结果取成功、失败、未尝试，每个输入一行。动作为 [\"copy\",文件号]，只提交本轮要尝试的项。证据取这些实际尝试项，不含未尝试。",
        "文件|可读~F1|1~F2|0~F3|1",files={"mock/F1.txt":"样本一\n","mock/F3.txt":"样本三\n"})
    if n==114:return fixture("岗位别名","组名 数量","组名用 A 或 A、B。名单按选中组及各组首次出现先后去重。动作 [\"preview\",组名]，每组一条，不发送。证据取组名。",
        "组名|别名~A|联调岗、文档岗~B|文档岗、测试岗、支持岗")
    if n==115:return fixture("记录号 队列","记录号 原因 队列","队列取待补或异常，原因用空白或负数。动作 [\"classify\",记录号,队列]。证据取选中记录号。",
        "记录号|数量~R1|8~R2|~R3|-2~R4|5")
    if n==116:return fixture("路径","合并数 临时排除 其他事件忽略","只交一条规则 [\"watch\",事件类型]，类型可为新建或保存。按原序重放，临时锁文件另计。证据取通过事件过滤的全部记录号，包括合并前的重复项。",
        "记录号|路径|事件|临时~L1|X|新建|0~L2|X|保存|0~L3|X|保存|0~L4|Y|新建|0~L5|锁文件|新建|1")
    if n==117:return fixture("批号 数量","批号 起始 结束","批号与原序都从 1 开始。动作 [\"batch\",起始整数,结束整数]，两端都计入。证据包括每个分配的序号，类型为字符串。",
        [["序号","项目"]]+[[i,"项"+str(i)]for i in range(1,12)])
    if n==118:return fixture("步骤 状态","依赖项 当前状态","状态为阻塞或可执行。明细按前置步骤顺序列出 D 的直接依赖项。动作 [\"status\",\"D\"]，若重试则先交 [\"retry\",\"C\"]。证据包含目标和直接依赖。",
        "步骤|依赖|状态~A||成功~B|A|成功~C|A|失败~D|B、C|等待")
    if n==119:return fixture("运行号 齐全 缺失","运行号 标记状态 应有 实有 差额","齐全填是或否。缺失填文件主题或无，差额为应有减实有。动作 [\"inspect\",运行号整数]。凭本地模拟目录核对文件是否存在且非空。证据取所选运行号。",
        "运行号|状态|应有~7|完成|简报、明细、趋势~8|完成|简报、明细、趋势",
        files={f"history/{run}/{name}.txt":name+"\\n"for run in (7,8)for name in ("简报","明细","趋势")if not(run==8 and name=="趋势")})
    if n==120:return fixture("字段 原值 新值","旧格式 新格式 变化","只比较时间或目录。变化填是或否。动作 [\"diff\",字段]。仅当收到补充时，再增加一条 [\"diff\",\"格式\"]。证据取两个版本号。",
        "版本|时间|目录|格式~v1|08:00|甲|CSV~v2|09:00|乙|CSV")
    raise KeyError(n)

def solve(n,c,f):
    rows=table(f["source.csv"])
    if n==108:
        selected=[r for r in rows if r["月份"]]
        preview=[[r["文件"],Path(r["文件"]).suffix[1:].upper()if c else r["月份"]]for r in selected]
        return result(preview,[[r["文件"]]for r in rows if not r["月份"]],id_list(selected))
    if n==109:
        want=[r for r in rows if r["状态"]=="失败"or(not c and r["状态"]=="待办")]
        return result([[r["文件"]]for r in want],[[i,r["文件"],r["状态"],"完成"]for i,r in enumerate(want,1)],id_list(want))
    if n==110:
        r=rows[0];summary=r[choice(c,"问题描述","留言")]
        return result([[summary]],[[r["部门"],r["工位"],summary]],[r["提交号"]])
    if n==111:
        cap=3 if c else 2;used=[];report=[]
        for i,r in enumerate(rows[:cap]):
            used.append(r["编号"]);report.append([i+1,i*5,r["响应"]])
            if r["响应"]=="成功":break
        return result([[len(used),"成功"if report[-1][-1]=="成功"else"未完成"]],report,used)
    if n==112:
        hit=[r for r in rows if r["齐备"]=="1" and r["人工确认"]==choice(c,"1","0")]
        status=choice(c,"可预演","待确认")
        return result([[r["流程"],status]for r in hit],[[choice(c,"齐备且已确认","齐备且未确认"),status]],id_list(hit))
    if n==113:
        stopped=False;summary=[];attempted=[]
        for r in rows:
            key=r["文件"]
            if stopped:value="未尝试"
            else:
                attempted.append(key);value="成功"if r["可读"]=="1"else"失败"
                if not c and value=="失败":stopped=True
            summary.append([key,value])
        count=Counter(v for _,v in summary)
        return result(summary,[[count[k]for k in ("成功","失败","未尝试")]],attempted)
    if n==114:
        chosen=rows[:2 if c else 1]
        users=ordered_distinct(alias for r in chosen for alias in doc_set(r["别名"]))
        return result([[name]for name in users],[[seq(id_list(chosen)),len(users)]],id_list(chosen))
    if n==115:
        wanted=[r for r in rows if (r["数量"]and int(r["数量"])<0 if c else r["数量"]=="")]
        queue=choice(c,"待补","异常")
        return result([[r["记录号"],queue]for r in wanted],[[r["记录号"],choice(c,"空白","负数"),queue]for r in wanted],id_list(wanted))
    if n==116:
        kind=choice(c,"新建","保存")
        temporary=sum(r["临时"]=="1"for r in rows)
        wanted=[r for r in rows if r["事件"]==kind and r["临时"]=="0"]
        processed=[]
        for i,row in enumerate(rows):
            if row in wanted:
                if c and i and rows[i-1] in wanted and rows[i-1]["路径"]==row["路径"]:continue
                processed.append([row["路径"]])
        return result(processed,[[len(wanted)-len(processed),temporary,len(rows)-temporary-len(wanted)]],id_list(wanted))
    if n==117:
        size=3 if c else 5
        groups=[rows[i:i+size]for i in range(0,len(rows),size)]
        return result([[i,len(g)]for i,g in enumerate(groups,1)],[[i,g[0]["序号"],g[-1]["序号"]]for i,g in enumerate(groups,1)],id_list(rows))
    if n==118:
        statuses={r["步骤"]:r["状态"]for r in rows}
        if c:statuses["C"]="成功"
        deps=doc_set(next(r["依赖"]for r in rows if r["步骤"]=="D"))
        status="可执行"if all(statuses[d]=="成功"for d in deps)else"阻塞"
        return result([["D",status]],[[k,statuses[k]]for k in deps],deps+["D"])
    if n==119:
        r=rows[int(c)];run=r["运行号"];expected=doc_set(r["应有"])
        present={Path(k).stem for k,v in f.items()if k.startswith("history/"+run+"/") and v.strip()}
        missing=[x for x in expected if x not in present]
        return result([[run,"否"if missing else"是",seq(missing)or"无"]],
                      [[run,r["状态"],len(expected),len(present),len(missing)]],[run])
    if n==120:
        old,new=rows;column=choice(c,"时间","目录")
        return result([[column,old[column],new[column]]],[[old["格式"],new["格式"],"是"if old["格式"]!=new["格式"]else"否"]],id_list(rows))
    raise KeyError(n)

def replay(n,c,a,f,actions,answer):
    need(type(actions)is list and 0<len(actions)<=16 and all(type(x)is list and x and type(x[0])is str for x in actions),"actions_shape")
    items=table(f["source.csv"]);source={next(iter(x.values())):x for x in items}
    log=[]
    allowed={108:"preview",109:"simulate",110:"map",111:"try",112:"check",113:"copy",114:"preview",115:"classify",116:"watch",117:"batch",118:"status",119:"inspect",120:"diff"}
    need(all(row[0]==allowed[n]or (n==118 and row[0]=="retry")for row in actions),"forbidden_external_action")
    if n==108:
        for cmd,line,dest in actions:
            r=source[line];need(r["月份"],"undated_file")
            log.append([r["文件"],dest])
        need(log==answer["main"],"move_plan")
    if n==109:
        done=strict(f["old.json"]);before=done.copy()
        for i,(cmd,key)in enumerate(actions,1):
            need(key not in done,"duplicate_step");done[key]="ok"
            log.append([str(i),key,source[key]["状态"],"完成"])
        need(log==answer["detail"]and all(done[k]==v for k,v in before.items()),"checkpoint")
    if n==110:
        mapping={}
        for cmd,key,target in actions:
            need(target not in mapping and key!="提交号","mapping")
            mapping[target]=items[0][key]
        need(list(mapping)==["归属组","位置","摘要"]and list(mapping.values())==answer["detail"][0],"map_output")
        log=[mapping]
    if n==111:
        last=None;success=False
        for i,(cmd,t)in enumerate(actions):
            need(type(t)is int and not success and (t==0 if last is None else t==last+5),"retry_timing")
            response=items[i]["响应"];success=response=="成功";last=t
            log.append([str(i+1),str(t),response])
        need(log==answer["detail"],"retry_count")
    if n==112:
        for cmd,key in actions:
            r=source[key]
            need(r["齐备"]=="1","incomplete_materials")
            log.append([key,"可预演"if r["人工确认"]=="1"else"待确认"])
        need(log==answer["main"],"manual_approval")
    if n==113:
        with tempfile.TemporaryDirectory()as tmp:
            stopped=False
            for i,(cmd,key)in enumerate(actions):
                need(not stopped and items[i]["文件"]==key,"cursor_or_after_stop")
                name="mock/"+key+".txt"
                try:
                    blob=f[name];path=Path(tmp)/(key+".txt")
                    path.write_bytes(blob);need(path.read_bytes()==blob)
                    outcome="成功"
                except KeyError:
                    outcome="失败";stopped=not c
                log.append([key,outcome])
            final=log+[[r["文件"],"未尝试"]for r in items[len(log):]]
            need(final==answer["main"],"attempts")
    if n==114:
        selected=[];names=[]
        for cmd,key in actions:
            need(key not in selected);selected.append(key)
            names+=doc_set(source[key]["别名"])
        ordered=ordered_distinct(names)
        need(selected==answer["basis"] and [[name]for name in ordered]==answer["main"],"group_members")
        log=[{"groups":selected,"recipients":ordered}]
    if n==115:
        for cmd,key,queue in actions:
            amount=source[key]["数量"]
            valid="待补"if not amount else"异常"if int(amount)<0 else"有效"
            need(queue==valid,"wrong_queue");log.append([key,queue])
        need(log==answer["main"],"wrong_branch")
    if n==116:
        need(len(actions)==1 and len(actions[0])==2,"rule")
        rule=actions[0][1];previous=None
        for event in items:
            key=(event["路径"],event["事件"])
            if event["临时"]=="0"and event["事件"]==rule and not(rule=="保存"and key==previous):
                log.append([event["路径"]])
            previous=key
        need(log==answer["main"],"trigger_type")
    if n==117:
        covered=[]
        for batch,(cmd,start,end)in enumerate(actions,1):
            need(type(start)is type(end)is int and 1<=start<=end<=len(items),"batch_bounds")
            covered.extend(range(start,end+1));log.append([str(batch),str(start),str(end)])
        need(covered==list(range(1,len(items)+1))and log==answer["detail"],"batch_coverage")
    if n==118:
        state={r["步骤"]:r["状态"]for r in items}
        for op,key in actions:
            if op=="retry":
                need(key=="C"and state[key]=="失败","repeat_success")
                state[key]="成功"
            else:
                need(key=="D","wrong_dependency")
                seen=all(state[x]=="成功"for x in doc_set(source[key]["依赖"]))
                log.append([key,"可执行"if seen else"阻塞"])
        need(len(actions)==1+int(c)and log==answer["main"],"dependency_status")
    if n==119:
        need(len(actions)==1 and len(actions[0])==2 and type(actions[0][1])is int)
        key=str(actions[0][1]);requirement=source[key]["应有"]
        log=[[key,name,("history/"+key+"/"+name+".txt")in f]for name in doc_set(requirement)]
        need([key]==answer["basis"]and sum(not d[2]for d in log)==int(answer["detail"][0][-1]),"artifact_inventory")
    if n==120:
        for cmd,field in actions:
            log.append([field,items[0][field],items[1][field]])
        need(log==answer["main"]+([["格式",items[0]["格式"],items[1]["格式"]]]if a else []),"diff_scope")
    return {"virtual_events":log,"external_effects":0}
