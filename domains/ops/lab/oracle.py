"""Independently recompute each answer from verified, trusted business inputs."""
import csv
import io
import json
import sqlite3
from datetime import date,timedelta
from decimal import Decimal, ROUND_HALF_UP
from datasets import columns

# Case-specific SQL is authored here. No SQL is accepted in any candidate file.
def recompute(sid, data, changed, extra):
    count=len(columns(sid,extra))
    db=sqlite3.connect(":memory:")
    try:
        for name,raw in data.items():
            if not name.endswith(".csv"):continue
            rows=list(csv.reader(io.StringIO(raw)))
            labels=rows[0]
            table=name[:-4]
            columns_sql=", ".join('"'+label+'" TEXT'for label in labels)
            db.execute('CREATE TABLE "'+table+'" ('+columns_sql+')')
            db.executemany('INSERT INTO "'+table+'" VALUES ('+",".join("?"*len(labels))+')',rows[1:])
        def select(sql,*args):
            return db.execute(sql,args).fetchall()
        if sid=="OP001":
            cond="f.票号 IS NULL" if changed else "f.票号 IS NOT NULL AND CAST(f.发票金额 AS INT)<>CAST(c.申请金额 AS INT)"
            rows=select("""SELECT c.票号, CAST(abs(CAST(c.申请金额 AS INT)-coalesce(CAST(f.发票金额 AS INT),0)) AS INT),c.申请金额
                    FROM claims c LEFT JOIN invoices f ON f.票号=c.票号 WHERE """+cond+" ORDER BY c.票号")
        elif sid=="OP002":
            rows=select("""SELECT c.单号,c.申请金额-c.单位数*s.单位上限,s.制度编号,c.单位数*s.单位上限
                    FROM claims c JOIN standards s USING(类型)
                    WHERE c.类型=? AND CAST(c.申请金额 AS INT)>c.单位数*s.单位上限 ORDER BY c.单号""","市内交通" if changed else "住宿")
        elif sid=="OP016":
            needed="岗位确认书" if changed else "设备清单"
            rows=select("""SELECT r.工号,? FROM roster r WHERE NOT EXISTS
                    (SELECT 1 FROM received d WHERE d.工号=r.工号 AND d.材料=?) ORDER BY r.工号""",needed,needed)
        elif sid=="OP017":
            source,dest=("乙组","甲组") if changed else ("甲组","乙组")
            rows=select("""SELECT old.工号,old.组名,current.组名 FROM "before" old JOIN "after" current USING(工号)
                    WHERE old.组名=? AND current.组名=? ORDER BY old.工号""",source,dest)
        elif sid=="OP031":
            rows=select("""SELECT o.条号,o.天数,n.天数,printf('%+d',n.天数-o.天数)
                    FROM old o JOIN new n USING(条号,事项) WHERE o.事项=?""","反馈期" if changed else "交付期")
        elif sid=="OP032":
            rows=select("""SELECT r.编号,r.套别 FROM required r LEFT JOIN files f USING(编号)
                    WHERE f.编号 IS NULL AND r.套别=? ORDER BY r.rowid""","乙" if changed else "甲")
        elif sid=="OP046":
            fn="MAX" if changed else "MIN"
            rows=select("""SELECT h.工单号,h.工时,h.版本号 FROM hours h WHERE CAST(h.版本号 AS INT)=
                  (SELECT """+fn+"""(CAST(o.版本号 AS INT)) FROM hours o WHERE h.工单号=o.工单号) ORDER BY h.工单号""")
        elif sid=="OP047":
            cond="IS NULL" if changed else "IS NOT NULL"
            rows=select("""SELECT a.资产号,coalesce(d.部门名,'待核'),a.部门号 FROM assets a LEFT JOIN teams d USING(部门号)
                    WHERE d.部门名 """+cond+" ORDER BY a.资产号")
        elif sid=="OP061":
            zone="南区" if changed else "北区"
            rows=select("""SELECT 区域, sum(CASE WHEN 月份='1' THEN 受理量 ELSE 0 END),
                     sum(CASE WHEN 月份='2' THEN 受理量 ELSE 0 END),sum(受理量),(SELECT sum(受理量) FROM volume)
                     FROM volume WHERE 区域=? GROUP BY 区域""",zone)
        elif sid=="OP062":
            stats={zone:(Decimal(done),Decimal(total)) for zone,done,total in select("SELECT 区域,完成,总量 FROM counts")}
            ratios={k:x/y for k,(x,y)in stats.items()}
            overall=sum(ratios.values())/len(stats) if changed else sum(x for x,y in stats.values())/sum(y for x,y in stats.values())
            pct=lambda v:str((v*100).quantize(Decimal("0.1"),rounding=ROUND_HALF_UP))+"%"
            rows=[("区域等权" if changed else "按件数",pct(overall),pct(ratios["甲区"]),pct(ratios["乙区"]))]
        elif sid=="OP076":
            src,dest=("seen","book") if changed else ("book","seen")
            rows=select("SELECT 设备号,? FROM "+src+" WHERE 设备号 NOT IN (SELECT 设备号 FROM "+dest+") ORDER BY 设备号",
                        "台账未见" if changed else "未见实物")
        elif sid=="OP077":
            cut=date(2026,6,10)
            rows=[]
            for item,due in select("SELECT 设备号,应还日 FROM loans WHERE 状态='在借' ORDER BY 应还日"):
                days=(cut-date.fromisoformat(due)).days
                if days>0 or (changed and days==0):rows.append((item,due,days))
        elif sid=="OP091":
            rows=select("SELECT 工单编号,? FROM tickets WHERE 服务状态=? ORDER BY 工单编号",
                        "请求" if changed else "故障","新增" if changed else "不可用")
        elif sid=="OP092":
            op=">=" if changed else ">"
            rows=select("""SELECT 工单编号,等待分钟 FROM wait WHERE 状态='待响应' AND CAST(等待分钟 AS INT) """
                    +op+" 60 ORDER BY CAST(等待分钟 AS INT) DESC")
        elif sid=="OP106":
            zone="南区" if changed else "北区"
            ordered={}
            for entry in json.loads(data["events.json"]):
                if entry["状态"]=="有效" and entry["区域"]==zone:
                    ordered.setdefault(entry["提交号"],zone)
            rows=list(ordered.items())
        elif sid=="OP107":
            spec=json.loads(data["schedule.json"])
            day=date.fromisoformat(spec["起日"])
            stop=date.fromisoformat(spec["止日"])
            rows=[]
            while day<=stop:
                if changed or (day.weekday()<5 and day.isoformat() not in spec["假日"]):
                    rows.append((day.isoformat(),spec["本地时间"],spec["时区"]))
                day+=timedelta(days=1)
        else:raise ValueError(sid)
        return [[str(v)for v in r[:count]]for r in rows]
    finally:
        db.close()
