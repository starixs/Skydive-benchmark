"""Spreadsheet operations. The trusted renderer consumes only validated tables and structured edits."""
from common import *

def fixture_for(n):
    if n==48:return fixture("编号 金额","编号 金额 月份","保留原明细顺序，不另加总计行。月份为 1、2。证据只列实际纳入的行，两个小计行不得参与。",
        "编号|月份|金额|行类~F1|1|10|明细~F2|1|20|明细~S1|1|30|合计~F3|2|5|明细~F4|2|8|明细~S2|2|13|合计")
    if n==49:return fixture("序号 规范日期","序号 规范日期 原文","保持原顺序。日期或月份按用户指定的横杠格式。证据取全部序号。",
        "序号|原文~1|2026/03/05~2|2026-03-20~3|2026/04/02")
    if n==50:return fixture("行号 类型","行号 备注","类型取缺失或零值。需要证据的行号按给定数据行号记录。空白与数字零分别处理。",
        "行号|数量|备注~1|6|实测~2||未报~3|0|实测~4|8|实测")
    if n==51:return fixture("设备 提取值","原编码 提取值 类型","按源行顺序写，类型明确填文本。证据取设备号。区域和序号均保留原字形。",
        "设备|编码~A|北区-投影-03~B|南区-电话-12")
    if n==52:return fixture("行标签 数量","标签 数量","分组按首次出现的顺序。附表只有一行总计，标签写总计。证据仅含四行明细，不含原汇总。",
        "编号|小组|月份|数量|类型~A1|甲|一月|3|明细~A2|甲|二月|5|明细~B1|乙|一月|4|明细~B2|乙|二月|6|明细~S1|总计|全部|18|汇总")
    if n==53:return fixture("单元格 颜色","范围 原边框保留","颜色填橙色，明细填条件适用范围与是或否。证据取命中的单元格。另交 edit.json，字段 range 为 B2:B5，operator 为 lt 或 le，threshold 为数值 5，color 为 orange。只允许给范围添加条件格式。",
        "单元格|库存天数~B2|2~B3|5~B4|7~B5|10")
    if n==54:return fixture("单元格 结果","单元格 公式","明细公式文本不写等号。另交 edit.json，字段 first 为 B2 的公式，采用 A2 乘费率的形式，固定费率列和行。fill 为 B2:B4。裁判会在副本上改动费率。证据取对应的金额单元格编号。",
        "单元格|金额~A2|10~A3|20~A4|30",{"rates.csv":"单元格|费率~F1|0.1~F2|0.2"})
    if n==55:return fixture("资产 标签","待补资产","标签按文件中的出现顺序输出。主表只列非空标签，证据仅取产生主表行的资产，证据编号不重复。",
        "资产|标签~A|红、蓝~B|蓝、蓝~C|")
    if n==56:return fixture("组 计数","组 排名","按计数降序，再按组号升序。证据只取入选组，不附全榜。并列名次按比自己数值更高的组数加一。",
        "组|计数~A|8~B|12~C|12~D|5")
    if n==57:return fixture("单位 合计","编号 原数量 原单位 每千克克数","单位用克或千克。明细只用原数量与单位，另附换算依据。证据为全部物料编号。",
        "编号|数量|单位~W1|2|千克~W2|500|克",files={"factor.txt":"1000"})
    if n==58:return fixture("分组 关联项","分组 数量","分组和值均按首次出现次序，多值用顿号连接。证据为所有关系编号。",
        "编号|小组|渠道~R1|A|网页~R2|A|热线~R3|B|邮件")
    if n==59:return fixture("字典 异常数 异常地址","允许项","无异常时地址写无。明细按字典顺序一行一个允许状态。另交 edit.json，含 range 为 D2:D4，choices 为当前全部允许项的有序数组。证据为受检的全部单元格。",
        "单元格|状态~D2|待处理~D3|处理中~D4|已关单",{"dictionary.csv":"字典|允许项~旧|待处理、处理中~新|待处理、处理中、已关单"})
    if n==60:return fixture("检查结果 月末 下月期初","路径 原值 新值","初始只读模式填相差或改动后填已修复。月末列填正确金额，下月期初填当前状态。无改动时明细写无、19、19。有改动时列月末 E2 和下月期初 B3 两行。仅改口后另交 edit.json，字段 E2 为期初加入库减出库的公式，B3 为月末单元格引用，均不写等号。证据取原行号。",
        "行号|期初|入库|出库|月末|备注一|备注二~M1|20|5|7|19|原记录|不可改")
    raise KeyError(n)

def solve(n,c,f):
    rows=table(f["source.csv"])
    if n==48:
        chosen=[r for r in rows if r["行类"]=="明细"and(c or r["月份"]=="1")]
        return result([[r["编号"],r["金额"]]for r in chosen],[[r["编号"],r["金额"],r["月份"]]for r in chosen],
                      id_list(chosen),total=sum(int(r["金额"])for r in chosen))
    if n==49:
        main=[];more=[]
        for r in rows:
            d=iso(r["原文"].replace("/","-"))
            values=[r["序号"],d.strftime("%Y-%m" if c else "%Y-%m-%d")]
            main.append(values);more.append(values+[r["原文"]])
        return result(main,more,id_list(rows))
    if n==50:
        chosen=[r for r in rows if (r["数量"]=="0" if c else not r["数量"])]
        return result([[r["行号"],choice(c,"缺失","零值")]for r in chosen],[[r["行号"],r["备注"]]for r in chosen],id_list(chosen))
    if n==51:
        out=[];info=[]
        for r in rows:
            key=r["编码"].split("-")[-1 if c else 0]
            out.append([r["设备"],key]);info.append([r["编码"],key,"文本"])
        return result(out,info,id_list(rows))
    if n==52:
        part=choice(c,"小组","月份");values=defaultdict(int)
        selected=[r for r in rows if r["类型"]=="明细"]
        for r in selected:values[r[part]]+=int(r["数量"])
        return result(list(values.items()),[["总计",sum(values.values())]],id_list(selected))
    if n==53:
        sel=[r for r in rows if (int(r["库存天数"])<=5 if c else int(r["库存天数"])<5)]
        return result([[r["单元格"],"橙色"]for r in sel],[["B2:B5","是"]],id_list(sel))
    if n==54:
        rate=table(f["rates.csv"])[int(c)]
        values=[];formulas=[]
        for r in rows:
            amount=Decimal(r["金额"])*Decimal(rate["费率"])
            pos="B"+r["单元格"][1:]
            values.append([pos,int(amount)])
            formulas.append([pos,r["单元格"]+"*$F$"+rate["单元格"][1:]])
        return result(values,formulas,id_list(rows))
    if n==55:
        labels=[];empty=[];ids=[]
        for r in rows:
            tags=doc_set(r["标签"])
            if tags:
                ids.append(r["资产"])
                labels.extend([[r["资产"],v]for v in (ordered_distinct(tags)if c else tags)])
            else:empty.append([r["资产"]])
        return result(labels,empty,ids)
    if n==56:
        ordered=sorted(rows,key=lambda r:(-int(r["计数"]),r["组"]))
        chosen=[r for r in ordered if r["计数"]==ordered[0]["计数"]] if c else ordered[:3]
        return result([[r["组"],r["计数"]]for r in chosen],[[r["组"],1+sum(int(row["计数"])>int(r["计数"])for row in rows)]for r in chosen],id_list(chosen))
    if n==57:
        k=int(f["factor.txt"]);grams=sum(int(r["数量"])*(k if r["单位"]=="千克"else 1)for r in rows)
        return result([[choice(c,"克","千克"),grams/k if c else grams]],[[r["编号"],r["数量"],r["单位"],k]for r in rows],id_list(rows))
    if n==58:
        key,other=("渠道","小组") if c else("小组","渠道")
        mapping=defaultdict(list)
        for r in rows:
            if r[other]not in mapping[r[key]]:mapping[r[key]].append(r[other])
        return result([[k,seq(v)]for k,v in mapping.items()],[[k,len(v)]for k,v in mapping.items()],id_list(rows))
    if n==59:
        d=table(f["dictionary.csv"])[int(c)]
        allowed=doc_set(d["允许项"]);bad=[r["单元格"]for r in rows if r["状态"]not in allowed]
        return result([[d["字典"],len(bad),seq(bad)or"无"]],[[x]for x in allowed],id_list(rows))
    if n==60:
        r=rows[0];new=int(r["期初"])+int(r["入库"])-int(r["出库"]);old=int(r["月末"])
        log=[["E2",old,new],["B3",old,new]]if c else[["无",old,old]]
        return result([[choice(c,"相差","已修复"),new,new if c else old]],log,id_list(rows))
    raise KeyError(n)
