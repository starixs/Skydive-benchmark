"""Anonymous staffing logistics and document checks. No evaluation of individuals."""
from common import *

def fixture_for(n):
    if n==18:return fixture("范围 合计","岗位 份数","范围取开放或全部。证据取参与求和的岗位。按岗位原序列分项，不引入人员级字段。",
        "岗位|状态|份数~J1|开放|3~J2|归档|5~J3|开放|2")
    if n==19:return fixture("岗位 空缺字段","岗位 职责 协作对象 工作地点","补充时明细就是所选岗位的本地副本。仅补空栏为待确认，其他文字照录。证据取岗位名。",
        "岗位|职责|协作对象|工作地点~甲|整理材料||东楼~乙|整理档案|行政台|")
    if n==20:return fixture("场次一 场次二","资源 重叠分钟","只查用户指定资源层的冲突。重叠用分钟整数，证据为两个场次编号。时段按左闭右开处理。",
        "场次|开始|结束|面试官|房间~I1|09:00|10:00|U1|R1~I2|09:30|10:30|U1|R2~I3|10:00|11:00|U2|R2")
    if n==21:return fixture("工号","工号 标记","1 代表完成。仅在双缺项行标星号 *，明细每个入选工号一行，其他标记留空。证据取入选工号。",
        "工号|产品|制度~A|1|0~B|0|1~C|1|1~D|0|0")
    if n==22:return fixture("资料号 截止日","基准日 窗口天数","从基准日后一天开始计算，到窗口末日为止。主表按截止日排列，证据取入选资料号。",
        "资料号|截止日~P3|2026-07-01~P1|2026-06-05~P2|2026-06-12",files={"basis.txt":"2026-06-01"})
    if n==23:return fixture("工号","工号 来源","按模拟导出中的存在位比较。来源取名册或培训。证据取差集工号。",
        "工号|名册|培训~01|1|1~02|1|0~03|1|1~04|0|1")
    if n==24:return fixture("交接单 项目","序号 项目","一个未完成项目一行。按原表顺序排列，证据取原行 ID。不得更改签字状态。",
        "行号|单号|项目|已交~X1|L7|资料|1~X2|L7|设备|0~X3|L7|项目笔记|0~X4|L8|资料|0")
    if n==25:return fixture("课程","共同课程","按课程编号排序。证据取主结果中新增或旧岗独有的课程，不含共同课程。",
        "课程|旧岗|新岗~A|1|0~B|1|1~C|1|1~D|0|1~E|0|1")
    if n==26:return fixture("工号 缺失字段","日期 工号 缺失字段","缺失字段写上班或下班。日期保持两位数。只做配对校验，证据取缺失的源行号。",
        "行号|日期|工号|上班|下班~R1|05|A|09:01|~R2|05|B|09:00|18:10~R3|06|A|09:00|18:02~R4|06|B||18:06")
    if n==27:return fixture("课程 余位","课程 余位","按课程源序。报名仅取有效人数，不再扣减已单列的取消项。附表是只含两列的公开版，不能附员工信息。证据取命中的课程名。",
        "课程|容量|有效|取消~甲|20|18|1~乙|15|15|3~丙|10|6|1")
    if n==28:return fixture("指标 人数","组内调动 核对结果","指标取净增或期末，核对结果取一致或不一致。证据列出全部五项输入的项目编号。",
        "项目|人数~期初|10~入职|3~离开|1~调动|2~快照|12")
    if n==29:return fixture("事项 经办处 条号","版本 条号","选择有效版。条号只写整数。证据取有效版本的对应记录号。",
        "编号|版本|状态|条号|事项|经办处~K1|v1|作废|4|工牌补领|值班室~K2|v2|有效|4|工牌补领|行政台~K3|v2|有效|7|设备归还|服务台")
    if n==30:return fixture("分组 数量","分组 数量","明细同样只列符合范围的分组与数量，不补合计行。不能通过证据列出被隐藏组。证据只取当前结果的组号。",
        "分组|反馈数~甲|4~乙|3~丙|2",files={"rule.txt":"3"})
    raise KeyError(n)

def solve(n,c,f):
    rows=table(f["source.csv"])
    if n==18:
        selected=[r for r in rows if c or r["状态"]=="开放"]
        return result([[choice(c,"开放","全部"),sum(int(r["份数"])for r in selected)]],[[r["岗位"],r["份数"]]for r in selected],id_list(selected))
    if n==19:
        r=rows[int(c)];missing=[k for k,v in r.items() if not v]
        copy={k:v or"待确认"for k,v in r.items()}
        return result([[r["岗位"],k]for k in missing],[list(copy.values())],[r["岗位"]],published=False)
    if n==20:
        field=choice(c,"面试官","房间");conflicts=[]
        for i,a in enumerate(rows):
            for b in rows[i+1:]:
                mins=overlap(a,b)
                if a[field]==b[field] and mins:conflicts.append([a["场次"],b["场次"],a[field],mins])
        return result([a[:2]for a in conflicts],[a[2:]for a in conflicts],[k for p in conflicts for k in p[:2]])
    if n==21:
        key=choice(c,"产品","制度");selected=[r for r in rows if r[key]=="0"]
        return result([[r["工号"]]for r in selected],[[r["工号"],"*"if r["产品"]==r["制度"]=="0"else""]for r in selected],id_list(selected))
    if n==22:
        t=iso(f["basis.txt"].decode().strip());window=14 if c else 7
        selected=sorted((r for r in rows if 1<=(iso(r["截止日"])-t).days<=window),key=lambda r:r["截止日"])
        return result([[r["资料号"],r["截止日"]]for r in selected],[[t.isoformat(),window]],id_list(selected))
    if n==23:
        src,dst=("培训","名册")if c else("名册","培训")
        selected=[r["工号"]for r in rows if r[src]=="1"and r[dst]=="0"]
        return result([[k]for k in selected],[[k,src]for k in selected],selected)
    if n==24:
        selected=[r for r in rows if r["单号"]==choice(c,"L7","L8") and r["已交"]=="0"]
        return result([[r["单号"],r["项目"]]for r in selected],[[i,r["项目"]]for i,r in enumerate(selected,1)],id_list(selected))
    if n==25:
        old,new=({r["课程"]for r in rows if r[k]=="1"}for k in ("旧岗","新岗"))
        picked=sorted(old-new if c else new-old)
        return result([[p]for p in picked],[[p]for p in sorted(old&new)],picked)
    if n==26:
        day=choice(c,"05","06")
        selected=[[r["行号"],r["工号"],field]for r in rows if r["日期"]==day for field in ["上班","下班"]if not r[field]]
        return result([v[1:]for v in selected],[[day]+v[1:]for v in selected],[v[0]for v in selected])
    if n==27:
        values=[[r["课程"],int(r["容量"])-int(r["有效"])]for r in rows]
        chosen=[v for v in values if (v[1]==0 if c else v[1]>0)]
        return result(chosen,chosen,[v[0]for v in chosen])
    if n==28:
        m={r["项目"]:int(r["人数"])for r in rows}
        net=m["入职"]-m["离开"];end=m["期初"]+net
        return result([[choice(c,"净增","期末"),end if c else net]],[[m["调动"],"一致"if end==m["快照"]else"不一致"]],list(m))
    if n==29:
        r=next(v for v in rows if v["状态"]=="有效"and v["事项"]==choice(c,"工牌补领","设备归还"))
        return result([[r["事项"],r["经办处"],r["条号"]]],[[r["版本"],r["条号"]]],[r["编号"]])
    if n==30:
        minimum=int(f["rule.txt"].decode())
        chosen=[[r["分组"],r["反馈数"]]for r in rows if not c or int(r["反馈数"])>=minimum]
        return result(chosen,chosen,[r[0]for r in chosen],published=False)
    raise KeyError(n)
