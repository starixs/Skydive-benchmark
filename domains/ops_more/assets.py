"""Inventory, archival, counter and assignment checks over synthetic workbooks."""
from common import *

def fixture_for(n):
    if n==78:return fixture("设备号","设备号 原地点 现地点 调拨依据","依据用调拨编号，缺失写未见。证据取对应资产号。只对比台账，不变更地点。",
        "设备号|登记地~P1|一楼~P2|二楼~P3|三楼",{"scan.csv":"设备号|实地~P3|一楼~P1|二楼~P2|二楼","move.csv":"单号|设备号|自|至~Y1|P1|一楼|二楼"})
    if n==79:return fixture("耗材 缺口","耗材 库存 缺口","缺口用下限减库存，到线为零。证据取入选耗材名，按源序。",
        "耗材|库存|下限~纸张|12|15~墨盒|4|4~文件夹|9|6")
    if n==80:return fixture("设备号 状态","设备号 方向 天数","状态写即将到期或已过保。方向用还剩或已过，天数为非负整数。证据取设备号。",
        "设备号|到期~W1|2026-09-10~W2|2026-10-10~W3|2026-08-20",files={"today.txt":"2026-09-01"})
    if n==81:return fixture("范围 使用率","在用 可用","范围写东楼或合并。使用率为带一位小数的百分比。证据取纳入范围的楼名。",
        "楼名|总数|维修|使用~东楼|20|2|12~西楼|10|0|8")
    if n==82:return fixture("套装 未见","套装 已收 未见","按原清单顺序，多个物件用顿号。证据取套装编号。不做签收。",
        "套装|应收~K1|电脑、电源、转接头~K2|相机、电池、卡套",{"inbound.csv":"编号|套装|物品~1|K1|电脑~2|K1|电源~3|K2|相机~4|K2|卡套"})
    if n==83:return fixture("文件","源路径 建议目录 动作","按主题首次出现次序。路径格式为目录/文件，目录用常用或历史，动作写保留或建议移入。证据取文档编号。路径为虚拟资料索引。",
        "编号|主题|版本|目录|文件~D1|工牌|1|常用|工牌说明_v1.pdf~D2|工牌|2|常用|工牌说明_v2.pdf~D3|停车|1|常用|停车说明_v1.pdf")
    if n==84:return fixture("设备号","设备号 部门代号","主表只写待补印编号，明细作为打印预览且只保留允许的两个字段。不得请求实际打印。证据取设备号。",
        "设备号|部门|标签~A7|D1|磨损~A8|D2|正常~A9|D3|缺失")
    if n==85:return fixture("设备号","设备号 项目 现状","按源序列出编号。明细中的现状保留表内原词，不做关单。证据取设备号。",
        "设备号|项目|状态~F1|灯具|待修~F2|插座|已修待验收~F3|桌椅|已验收~F4|门锁|待修")
    if n==86:return fixture("档案号","档案号 历史借阅数","台账无任何借阅记录才叫从未借出。证据取档案号，不留人员信息。",
        "档案号|名称~D1|门禁手册~D2|设备说明~D3|物业资料",{"loans.csv":"事件|档案号|已还~B1|D1|1~B2|D1|1~B3|D2|0"})
    if n==87:return fixture("楼层 指标 度数","楼层 月初 月末","指标写用量或多用。比差时主表给出较高一层与差值，明细保留参与的两层源读数。证据为参与计算的楼层。",
        "楼层|月初|月末~一楼|1000|1320~二楼|500|890")
    if n==88:return fixture("卡号 指标 数量","卡号 发出次数 归还次数","按借用事件编号匹配归还。指标取发出或未还。证据只选所报告的门卡。",
        "卡号~A~B~C",{"issued.csv":"事件|卡号~T1|A~T2|A~T3|B~T4|A~T5|B","returned.csv":"事件~T1~T3~T4~T2"})
    if n==89:return fixture("范围 数量","批次 发出 退回","甲批只核净领时范围写甲净领，查看余量时写总余量。证据列出参与运算的批次。",
        "批次|初始~甲|30~乙|20",{"events.csv":"记录|批次|动作|数量~R1|甲|发出|12~R2|乙|发出|5~R3|甲|退回|2"})
    if n==90:return fixture("车号 差值","车号 登记合计 表计增量 差值","差值采用表计减登记。证据只给命中车号，不能添加司机资料。",
        "车号|增量~V1|205~V2|140",{"mileage.csv":"记录|车号|公里~1|V1|120~2|V1|80~3|V2|140"})
    raise KeyError(n)

def solve(n,c,f):
    rows=table(f["source.csv"])
    if n==78:
        records=query({"assets":rows,"scan":table(f["scan.csv"]),"movement":table(f["move.csv"])},
            """SELECT a.设备号,a.登记地,s.实地,COALESCE(m.单号,'未见') FROM assets a JOIN scan s USING(设备号)
            LEFT JOIN movement m ON m.设备号=a.设备号 AND m.自=a.登记地 AND m.至=s.实地
            WHERE a.登记地<>s.实地 AND (?=0 OR m.单号 IS NULL) ORDER BY a.rowid""",(int(c),))
        ids=[r[0]for r in records]
        return result([[k]for k in ids],records,ids)
    if n==79:
        delta=[[r["耗材"],int(r["库存"]),int(r["下限"])-int(r["库存"])]for r in rows]
        selected=[r for r in delta if (r[-1]>=0 if c else r[-1]>0)]
        return result([[name,d]for name,_,d in selected],selected,[x[0]for x in selected],orders=0)
    if n==80:
        today=iso(f["today.txt"].decode());selected=[]
        for r in rows:
            d=(iso(r["到期"])-today).days
            if (d<0 if c else 0<d<=30):selected.append([r["设备号"],choice(c,"还剩","已过"),abs(d)])
        ids=[r[0]for r in selected]
        return result([[i,choice(c,"即将到期","已过保")]for i in ids],selected,ids)
    if n==81:
        hits=rows if c else rows[:1]
        occupied=sum(int(r["使用"])for r in hits)
        usable=sum(int(r["总数"])-int(r["维修"])for r in hits)
        return result([[choice(c,"东楼","合并"),pct(occupied,usable)]],[[occupied,usable]],id_list(hits))
    if n==82:
        key=choice(c,"K1","K2");required=doc_set(next(r["应收"]for r in rows if r["套装"]==key))
        seen={r["物品"]for r in table(f["inbound.csv"])if r["套装"]==key}
        received=seq(v for v in required if v in seen);missing=seq(v for v in required if v not in seen)
        return result([[key,missing]],[[key,received,missing]],[key],acceptances=0)
    if n==83:
        latest=defaultdict(int)
        for r in rows:latest[r["主题"]]=max(latest[r["主题"]],int(r["版本"]))
        hits=[v for v in rows if (int(v["版本"])<latest[v["主题"]])==c]
        paths=[[r["目录"]+"/"+r["文件"],choice(c,"常用","历史"),choice(c,"保留","建议移入")]for r in hits]
        return result([[r["文件"]]for r in hits],paths,id_list(hits),moved=0)
    if n==84:
        states={"缺失","磨损"}if c else{"缺失"}
        matches=[r for r in rows if r["标签"]in states]
        return result([[r["设备号"]]for r in matches],[[r["设备号"],r["部门"]]for r in matches],id_list(matches),printed=0)
    if n==85:
        hits=[r for r in rows if r["状态"]==choice(c,"待修","已修待验收")]
        return result([[r["设备号"]]for r in hits],[list(r.values())for r in hits],id_list(hits),closed=0)
    if n==86:
        values=query({"docs":rows,"loans":table(f["loans.csv"])},
            "SELECT d.档案号,COUNT(l.事件),SUM(CASE WHEN l.已还='0' THEN 1 ELSE 0 END) FROM docs d LEFT JOIN loans l USING(档案号) GROUP BY d.档案号 ORDER BY d.档案号")
        chosen=[[k,t]for k,t,open_items in values if (t==0 if c else open_items>0)]
        return result([[r[0]]for r in chosen],chosen,[r[0]for r in chosen])
    if n==87:
        hits=rows if c else rows[:1]
        used={v["楼层"]:int(v["月末"])-int(v["月初"])for v in hits}
        value=max(used.values())-min(used.values())if c else next(iter(used.values()))
        return result([[max(used,key=used.get),choice(c,"用量","多用"),value]],[list(v.values())for v in hits],list(used))
    if n==88:
        issued=table(f["issued.csv"]);returned=set(id_list(table(f["returned.csv"])))
        totals=Counter(r["卡号"]for r in issued)
        outstanding=Counter(r["卡号"]for r in issued if r["事件"]not in returned)
        chosen=list(outstanding)if c else[k for k in id_list(rows)if totals[k]==max(totals.values())]
        return result([[k,choice(c,"发出","未还"),outstanding[k]if c else totals[k]]for k in chosen],
                      [[k,totals[k],totals[k]-outstanding[k]]for k in chosen],chosen)
    if n==89:
        batches=rows if c else rows[:1];counts=Counter()
        for item in table(f["events.csv"]):
            counts[(item["批次"],item["动作"])]+=int(item["数量"])
        aux=[[r["批次"],counts[r["批次"],"发出"],counts[r["批次"],"退回"]]for r in batches]
        delivered=sum(q-r for key,q,r in aux);opened=sum(int(r["初始"])for r in batches)
        return result([[choice(c,"甲净领","总余量"),opened-delivered if c else delivered]],aux,id_list(batches))
    if n==90:
        values=query({"cars":rows,"trips":table(f["mileage.csv"])},
            "SELECT 车号, SUM(公里),增量,增量-SUM(公里) FROM cars JOIN trips USING(车号) GROUP BY 车号 ORDER BY 车号")
        selected=[r for r in values if (r[-1]==0)==c]
        return result([[r[0],r[-1]]for r in selected],selected,[r[0]for r in selected])
    raise KeyError(n)
