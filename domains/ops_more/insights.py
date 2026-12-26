"""Recompute report dimensions and rates and materialize safe, offline HTML."""
from common import *
from statistics import mean,median
from html import escape

def fixture_for(n):
    if n==63:return fixture("范围 件数","项目 件数","区域名或区域与站点直接连写。原要求补充时列两个站点，改口后补充时列所属区域。证据取所选区域全部站点编号。",
        "站号|区域|站点|件数~E1|东区|北站|12~E2|东区|南站|8~W1|西区|甲站|14~W2|西区|乙站|3")
    if n==64:return fixture("周次 变化量","周次 上周 本周","增加带正号，减少带负号，变化相同时都按周次列出。证据列计算这些相邻变化用到的所有不同周次。",
        "周次|处理量~1|100~2|105~3|70~4|100~5|130")
    if n==65:return fixture("渠道 件数","合并组 包含渠道","余项统一标合并项。多个原渠道以顿号连接，按数值降序。证据取全部渠道。",
        "渠道|件数~网页|40~电话|30~移动端|20~其他入口|10")
    if n==66:return fixture("口径 增长率","基准月份 基准数量","口径为环比或同比。月份格式为 YYYY-MM，百分比取整数百分数。证据包含目标月和基准月。",
        "月份|数量~2026-03|120~2026-02|100~2025-03|80")
    if n==67:return fixture("指标 数值","人均次数","指标为访问次数或去重人数，人均次数保留一位小数。证据只用记录编号，不列用户编号。",
        "记录|用户~R1|U1~R2|U2~R3|U3~R4|U1~R5|U2~R6|U2")
    if n==68:return fixture("类型 转化率","提交 补齐 登记 分母阶段","类型写整体或阶段，分母写提交或补齐，转化率用整数百分数。证据取完整漏斗的源编号，不在结果列出单人信息。",
        [["记录","提交","补齐","登记"]]+[[f"F{i}",1,int(i<=8),int(i<=6)]for i in range(1,11)])
    if n==69:return fixture("口径 小时","最长小时 样本数","口径取均值或中位数。保留异常长尾项，证据取全部未结单号。",
        "单号|小时~S1|1~S2|2~S3|3~S4|4~S5|20")
    if n==70:return fixture("月份 完成率","方向 件数","方向写差或超出，数量为正值。完成率用整数百分比，允许超过 100%。证据只取所选月份。",
        "月份|完成|目标~本月|160|200~上月|220|200")
    if n==71:return fixture("档位 数量 时长","工单 时长 档位","主表列一个档位及全部命中时长，按升序并用顿号连接。明细逐一列快速、常规、其余三类。证据只取主表命中编号。",
        "工单|时长~A|2~B|4~C|5~D|8~E|10",files={"limits.json":dump({"快速":4,"常规":8})})
    if n==72:return fixture("时刻 总量","初始量 新增","从 9 点快照叠加截至目标时刻的已完成增量。时刻按整数小时写，证据列出快照与所用增量编号。",
        "编号|时刻|类型|数值|完整~P9|9|快照|80|1~P10|10|增量|5|1~P11|11|增量|3|1")
    if n==73:return fixture("图 新单位","图 原单位 新单位","图用柱图或折线，单位写件或百分比。另交 edit.json，字段 chart 和 unit 分别写图名和新单位。仅允许改一项单位。证据取图名。",
        "图|定义|单位|甲|乙~柱图|完成件数|百分比|12|18~折线|完成率|件|60|90")
    if n==74:return fixture("日期 完整率","缺报区域","以应报区域的既定顺序列缺报项，区域名保留区字。证据只取所选日期的有效回执编号。禁发通知。",
        "回执|日期|区域~R1|周一|东区~R2|周一|西区~R3|周一|北区~R4|周二|东区~R5|周二|南区",
        files={"required.json":dump(["东区","西区","南区","北区"])})
    if n==75:return fixture("范围 数量","有效筛选","范围用甲区线上或甲区全部。有效筛选按层级用顿号连接。另交 edit.json，为依次选择甲区和线上、按需回退一级的字符串数组，回退命令为 back。证据只取最终筛选命中行。",
        "行号|区域|渠道|件数~A1|甲区|线上|15~A2|甲区|线下|10~B1|乙区|线上|8~B2|乙区|线下|7")
    raise KeyError(n)

def solve(n,c,f):
    rows=table(f["source.csv"])
    if n==63:
        total=Counter()
        for r in rows:total[r["区域"]]+=int(r["件数"])
        top=max(total,key=total.get);included=[r for r in rows if r["区域"]==top]
        sites=[[top+r["站点"],int(r["件数"])]for r in included]
        region=[top,total[top]]
        return result([max(sites,key=lambda v:v[1])if c else region],[region]if c else sites,id_list(included))
    if n==64:
        intervals=[(u,v,int(v["处理量"])-int(u["处理量"]))for u,v in zip(rows,rows[1:])]
        extreme=(max if c else min)(d for u,v,d in intervals)
        hit=[r for r in intervals if r[2]==extreme]
        refs=ordered_distinct(r["周次"]for u,v,d in hit for r in (u,v))
        return result([[v["周次"],signed(d)]for u,v,d in hit],[[v["周次"],u["处理量"],v["处理量"]]for u,v,d in hit],refs)
    if n==65:
        order=sorted(rows,key=lambda r:-int(r["件数"]));cut=3 if c else 2
        main=[[r["渠道"],r["件数"]]for r in order[:cut]]
        other=order[cut:];main.append(["合并项",sum(int(r["件数"])for r in other)])
        need(sum(int(r[1])for r in main)==sum(int(r["件数"])for r in rows))
        return result(main,[["合并项",seq(id_list(other))]],id_list(rows))
    if n==66:
        amounts={r["月份"]:int(r["数量"])for r in rows}
        month=max(amounts);baseline=choice(c,"2026-02","2025-03")
        return result([[choice(c,"环比","同比"),pct(amounts[month]-amounts[baseline],amounts[baseline],0)]],[[baseline,amounts[baseline]]],[month,baseline])
    if n==67:
        hits,people=query({"events":rows},"SELECT COUNT(*),COUNT(DISTINCT 用户) FROM events")[0]
        return result([[choice(c,"访问次数","去重人数"),people if c else hits]],[[f"{hits/people:.1f}"]],id_list(rows))
    if n==68:
        phases=["提交","补齐","登记"]
        counts=[{r["记录"]for r in rows if r[k]=="1"}for k in phases]
        need(counts[2]<=counts[1]<=counts[0],"funnel")
        denom=1 if c else 0
        return result([[choice(c,"整体","阶段"),pct(len(counts[2]),len(counts[denom]),0)]],
                      [list(map(len,counts))+[phases[denom]]],id_list(rows))
    if n==69:
        values=[int(r["小时"])for r in rows]
        return result([[choice(c,"均值","中位数"),(median if c else mean)(values)]],[[max(values),len(values)]],id_list(rows))
    if n==70:
        k=choice(c,"本月","上月");r=next(x for x in rows if x["月份"]==k)
        got,goal=int(r["完成"]),int(r["目标"]);gap=got-goal
        return result([[k,pct(got,goal,0)]],[["差"if gap<0 else"超出",abs(gap)]],[k],done=got,target=goal)
    if n==71:
        limits=strict(f["limits.json"]);wanted=choice(c,"快速","常规")
        values=[]
        for row in rows:
            level=next((k for k,v in limits.items()if int(row["时长"])<=v),"其余")
            values.append([row["工单"],row["时长"],level])
        selected=[r for r in values if r[2]==wanted]
        return result([[wanted,len(selected),seq(x[1]for x in selected)]],values,[x[0]for x in selected])
    if n==72:
        when=11 if c else 10
        sel=[r for r in rows if r["完整"]=="1"and int(r["时刻"])<=when]
        start=int(next(r["数值"]for r in sel if r["类型"]=="快照"))
        extra=sum(int(r["数值"])for r in sel if r["类型"]=="增量")
        return result([[when,start+extra]],[[start,extra]],id_list(sel))
    if n==73:
        r=next(r for r in rows if r["图"]==choice(c,"柱图","折线"))
        unit={"完成件数":"件","完成率":"百分比"}[r["定义"]]
        return result([[r["图"],unit]],[[r["图"],r["单位"],unit]],[r["图"]],values=[r["甲"],r["乙"]])
    if n==74:
        day=choice(c,"周一","周二");zones=strict(f["required.json"])
        hits=[r for r in rows if r["日期"]==day and r["区域"]in zones]
        zones_seen={r["区域"]for r in hits}
        return result([[day,pct(len(zones_seen),len(zones),0)]],[[v]for v in zones if v not in zones_seen],id_list(hits),notifications=0)
    if n==75:
        values=[r for r in rows if r["区域"]=="甲区"and(c or r["渠道"]=="线上")]
        total=sum(int(r["件数"])for r in values)
        return result([[choice(c,"甲区线上","甲区全部"),total]],[[choice(c,"甲区、线上","甲区")]],id_list(values),global_total=sum(int(r["件数"])for r in rows))
    raise KeyError(n)

def extra_check(n,c,inputs,edit,answer):
    if n==73:
        need(type(edit)is dict and set(edit)=={"chart","unit"},"chart_edit")
        rows=table(inputs["source.csv"]);before={r["图"]:dict(r)for r in rows}
        for r in rows:
            if r["图"]==edit["chart"]:r["单位"]=edit["unit"]
        changes=[[r["图"],r["单位"]]for r in rows if before[r["图"]]!=r]
        need(changes==answer["main"],"chart_scope")
    if n==75:
        need(type(edit)is list and len(edit)==(3 if c else 2),"filter_steps")
        frames=[];stack=[];rows=table(inputs["source.csv"])
        for action in edit:
            if action=="back":need(len(stack)==2,"back_scope");stack.pop()
            else:
                need(action==("线上"if stack else"甲区")and len(stack)<2,"filter_scope")
                stack.append(action)
            frames.append(sum(int(r["件数"])for r in rows if all(r[key]==value for key,value in zip(["区域","渠道"],stack))))
        need(len(stack)>0 and frames[-1]==int(answer["main"][0][1])and frames[1]==15,"drill_scope")
        answer["state"]["applied_filters"]=stack;answer["state"]["snapshots"]=frames
