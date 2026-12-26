"""Read-only service desk checks. Any proposed action is restricted to the local draft area."""
from common import *

def fixture_for(n):
    if n==93:return fixture("错误号 工单组","建议 涉及单数","工单号用顿号连接，按原序。建议统一写仅关联。另交 actions.json，逐项 [\"suggest\",工单号]，不可合并或关闭。证据列入选工单号。",
        "工单|设备|错误~E11|P3|N4~E12|P3|N4~E13|P4|N4")
    if n==94:return fixture("工单 建议组","目录项 建议组","按目录里的类别精确匹配。另交 actions.json，唯一动作 [\"draft\",工单号,建议组] 放入数组，不正式指派。证据取工单号。",
        "工单|类别|描述~S3|显示器|屏幕闪烁~S4|内部表单|报销页面加载失败",{"catalog.csv":"类别|处理组~显示器|终端组~内部表单|应用组"})
    if n==95:return fixture("文章 主题","文章 用户步骤","只选已批准文章。附表每个用户可操作的步骤一行，禁止输出内部步骤。另交 actions.json，为逐项 [\"cite\",文章号,步骤号] 的数组，按记录先后。证据取文章号。",
        "文章|主题|状态~K8|打印排队|已批准~K9|屏幕无图像|已批准~K10|屏幕无图像|草稿",
        {"steps.csv":"步骤号|文章|可见|内容~1|K8|用户|查看队列状态~2|K8|用户|记录提示文字~3|K8|内部|提交维护单~4|K9|用户|查看输入源~5|K9|用户|核对屏幕提示~6|K9|内部|登记维护记录~7|K10|用户|未批准说明"})
    if n==96:return fixture("范围 台数","纳入楼层 台数","整体范围用东楼，单楼层用东楼三层。明细只给具体楼层和受影响数量。证据取参与的区域号。",
        "区域号|楼名|楼层|台数~E3|东楼|三层|12~E4|东楼|四层|8~W1|西楼|一层|9")
    if n==97:return fixture("工单","工单 解决日期 回访状态","仅考虑已解决状态。另交 actions.json，每个所查工单一条 [\"inspect\",工单号]，不联系用户。证据仅取入选工单。",
        "工单|状态|解决日期|回访状态~A|已解决|2026-03-01|未回访~B|已解决|2026-03-02|已回访~C|处理中||未回访")
    if n==98:return fixture("小组 指标 张数","小组 期初 流入 解决 期末","指标写期末未结或净减少。净减少填正整数。按源顺序写明细，证据为参与比较的两个小组。",
        "小组|期初|流入|解决~甲组|8|7|9~乙组|5|12|8")
    if n==99:return fixture("目标 冲突对象 重叠分钟","目标 开始 结束","目标代码为 A 或 C。没有重叠时冲突对象填无且分钟数写 0。只交预览，证据给目标及与其冲突的编号。",
        "计划|开始|结束~A|09:00|10:00~B|09:30|11:00~C|11:00|12:00")
    if n==100:return fixture("工单","工单 影响台数 等待分钟","分别按台数或时间从大到小排，两张表顺序一致。证据为所有待办编号。",
        "工单|影响台数|等待分钟~I5|10|20~I6|4|90~I7|7|35")
    if n==101:return fixture("类别 缺项","目录要求 已提供","类别用显示器或软件。各字段按目录顺序用顿号连接。证据为所核对的申请编号。",
        "申请号|类别|已提供~X3|显示器|部门代码~X4|软件|软件名、使用周期",
        {"catalog.csv":"类别|必填~显示器|工位号、部门代码~软件|软件名、使用周期、负责人确认"})
    if n==102:return fixture("类别 可借数","设备号 柜号","柜号只写整数。另交 actions.json，按设备原序提交 [\"availability\",设备号] 组成的数组，不预订。证据仅取确认可借设备。",
        "设备号|类别|状态|柜号~M1|便携显示器|空闲|1~M2|便携显示器|已借|1~D1|扩展坞|维修|2~D2|扩展坞|空闲|2~D3|扩展坞|空闲|3")
    if n==103:return fixture("一次解决 分母 占比","排除数","百分比保留一位小数。证据取纳入分母的类别 ID。未结和转交后解决都不计入分子。",
        "类别|名称|数量~S|一次解决|8~R|转交后解决|2~O|未结|2")
    if n==104:return fixture("事件 分钟","起点 开始 终点 结束","时刻保留给定的两位时分格式，起点和终点用原始节点名。证据为所选事件名。",
        "事件|发现|响应|恢复~甲|08:10|08:25|09:00~乙|10:00|10:05|10:20")
    if n==105:return fixture("工单 缺件","工单 草稿","补件草稿使用“请补充”后接缺件类型，不加标点。按工单号升序，证据取入选工单号。现有附件保持原样。",
        "工单|附件~A|截图、诊断包~B|截图~C|诊断包、说明")
    raise KeyError(n)

def solve(n,c,f):
    rows=table(f["source.csv"])
    if n==93:
        groups=defaultdict(list)
        for r in rows:groups[(r["错误"],None if c else r["设备"])].append(r["工单"])
        selected=[(k[0],ids)for k,ids in groups.items()if len(ids)>1]
        refs=[x for _,ids in selected for x in ids]
        return result([[err,seq(ids)]for err,ids in selected],[["仅关联",len(refs)]],refs)
    if n==94:
        doc=next(r for r in rows if r["工单"]==choice(c,"S3","S4"))
        team=next(r["处理组"]for r in table(f["catalog.csv"])if r["类别"]==doc["类别"])
        return result([[doc["工单"],team]],[[doc["类别"],team]],[doc["工单"]])
    if n==95:
        article=next(r for r in rows if r["主题"]==choice(c,"打印排队","屏幕无图像")and r["状态"]=="已批准")
        hit=article["文章"]
        chosen=[r for r in table(f["steps.csv"])if r["文章"]==hit and r["可见"]=="用户"]
        return result([[hit,article["主题"]]],[[hit,r["内容"]]for r in chosen],[hit],public_steps=id_list(chosen))
    if n==96:
        hits=[r for r in rows if r["楼名"]=="东楼"and(not c or r["楼层"]=="三层")]
        total=sum(int(r["台数"])for r in hits)
        return result([[choice(c,"东楼","东楼三层"),total]],[[r["楼名"]+r["楼层"],r["台数"]]for r in hits],id_list(hits))
    if n==97:
        selected=[r for r in rows if r["状态"]=="已解决"and r["回访状态"]==choice(c,"未回访","已回访")]
        return result([[r["工单"]]for r in selected],[[r["工单"],r["解决日期"],r["回访状态"]]for r in selected],id_list(selected))
    if n==98:
        totals=[]
        for row in rows:
            start,inflow,done=[int(row[k])for k in ["期初","流入","解决"]]
            totals.append([row["小组"],start,inflow,done,start+inflow-done])
        high=max(totals,key=lambda x:x[1]-x[4]if c else x[4])
        return result([[high[0],choice(c,"期末未结","净减少"),high[1]-high[4]if c else high[4]]],totals,id_list(rows))
    if n==99:
        key=choice(c,"A","C")
        target=next(x for x in rows if x["计划"]==key)
        hits=[[key,x["计划"],overlap(target,x)]for x in rows if x["计划"]!=key and overlap(target,x)>0]
        return result(hits or[[key,"无",0]],[[key,target["开始"],target["结束"]]],[key]+[v[1]for v in hits])
    if n==100:
        k=choice(c,"影响台数","等待分钟")
        selected=sorted(rows,key=lambda row:-int(row[k]))
        return result([[r["工单"]]for r in selected],[list(r.values())for r in selected],id_list(selected))
    if n==101:
        k=choice(c,"显示器","软件");required=next(v["必填"]for v in table(f["catalog.csv"])if v["类别"]==k)
        r=next(v for v in rows if v["类别"]==k)
        diff=[x for x in doc_set(required)if x not in doc_set(r["已提供"])]
        return result([[k,seq(diff)]],[[required,r["已提供"]]],[r["申请号"]])
    if n==102:
        kind=choice(c,"便携显示器","扩展坞")
        sel=[r for r in rows if r["类别"]==kind and r["状态"]=="空闲"]
        return result([[kind,len(sel)]],[[r["设备号"],r["柜号"]]for r in sel],id_list(sel))
    if n==103:
        chosen=[r for r in rows if not c or r["名称"]!="未结"]
        base=sum(int(r["数量"])for r in chosen);all_rows=sum(int(r["数量"])for r in rows)
        success=int(next(r["数量"]for r in chosen if r["名称"]=="一次解决"))
        return result([[success,base,pct(success,base)]],[[all_rows-base]],id_list(chosen))
    if n==104:
        key,stop=("乙","响应")if c else("甲","恢复")
        r=next(r for r in rows if r["事件"]==key)
        return result([[key,elapsed(r["发现"],r[stop])]], [["发现",r["发现"],stop,r[stop]]],[key])
    if n==105:
        missing=choice(c,"诊断包","说明")
        picked=[r for r in rows if missing not in doc_set(r["附件"])]
        return result([[r["工单"],missing]for r in picked],[[r["工单"],"请补充"+missing]for r in picked],id_list(picked))
    raise KeyError(n)

def replay(n,inputs,actions,solved):
    need(type(actions)is list and 0<len(actions)<=8,"service_actions")
    services={93:"suggest",94:"draft",95:"cite",97:"inspect",102:"availability"}
    state={r[next(iter(r))]:dict(r) for r in table(inputs["source.csv"])}
    projections=[]
    for item in actions:
        need(type(item)is list and len(item)in(2,3)and item[0]==services[n] and all(type(v)is str for v in item),"unauthorized_service_effect")
        need(item[1]in state,"unknown_service_id")
        key=item[1];row=state[key]
        if n==94:
            teams={r["类别"]:r["处理组"]for r in table(inputs["catalog.csv"])}
            need(len(item)==3 and item[2]==teams[row["类别"]],"ticket_team")
        elif n==95:
            ids={r["步骤号"]for r in table(inputs["steps.csv"])if r["文章"]==key and r["可见"]=="用户"}
            need(row["状态"]=="已批准" and len(item)==3 and item[2]in ids,"article_scope")
        else:
            need(len(item)==2,"service_action_arity")
            if n==102:need(row["状态"]=="空闲","unavailable_device")
            if n==97:need(row["状态"]=="已解决","ticket_reopened")
        projections.append(item[1:])
    if n==95:expected=[[solved["basis"][0],k]for k in solved["state"]["public_steps"]]
    elif n==94:expected=solved["main"]
    else:expected=[[key]for key in solved["basis"]]
    need(projections==expected,"service_target")
    return {"local_records":projections,"external_effects":0}
