"""Controller-only metamorphic checks, one field changed at a time on in-memory copies."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from common import *
from lab import config,module

PROBES=[
 (5,"payments.csv","F4,J2,150","F4,J2,149",[["J2","229","21"]]),
 (13,"source.csv","本月,12,9","本月,13,9",[["单价","13"]]),
 (18,"source.csv","J2,归档,5","J2,归档,7",[["全部","12"]]),
 (20,"source.csv","10:30","10:20",[["I2","I3"]]),
 (39,"source.csv","2026-07-01","2026-07-02",[["v1","行政台"]]),
 (42,"annex.csv","e,部门,丙","e,部门,甲",[["部门","3","2"]]),
 (48,"source.csv","F1,1,10","F1,1,11",[["F1","11"],["F2","20"],["F3","5"],["F4","8"]]),
 (57,"source.csv","W1,2,千克","W1,3,千克",[["千克","3.5"]]),
 (63,"source.csv","北站,12","北站,11",[["东区北站","11"]]),
 (72,"source.csv","P11,11,增量,3","P11,11,增量,4",[["11","89"]]),
 (79,"source.csv","墨盒,4,4","墨盒,3,4",[["纸张","3"],["墨盒","1"]]),
 (81,"source.csv","西楼,10,0,8","西楼,10,0,7",[["合并","67.9%"]]),
 (98,"source.csv","甲组,8,7,9","甲组,8,7,10",[["甲组","净减少","3"]]),
 (104,"source.csv","10:05","10:12",[["乙","12"]]),
 (111,"source.csv","R2,忙","R2,成功",[["2","成功"]]),
 (117,"source.csv","11,项11\n","11,项11\n12,项12\n",[["1","3"],["2","3"],["3","3"],["4","3"]])
]
def run():
    report=[]
    for n,file,old,new,wanted in PROBES:
        data=dict(config(n)["inputs"])
        before=module(n).solve(n,True,data)
        need(data[file].count(old.encode())==1,"perturbation_key")
        data[file]=data[file].replace(old.encode(),new.encode())
        after=module(n).solve(n,True,data)
        if n==20:need(after["detail"]==[["R2","20"]],"duration")
        ok=after["main"]==wanted and before!=after
        report.append({"seed":f"OP{n:03d}","file":file,"old":old,"new":new,
                      "main_before":before["main"],"main_after":after["main"],"detail_after":after["detail"],"matched":ok})
    data={"scope":"controller-only recomputation under modified synthetic source values","checked":len(report),"matched":sum(r["matched"] for r in report),"probes":report}
    (ROOT/"perturbations.json").write_text(dump(data),encoding="utf-8")
    print(data["checked"],data["matched"])
    if not all(r["matched"] for r in report):raise SystemExit(1)
if __name__=="__main__":run()
