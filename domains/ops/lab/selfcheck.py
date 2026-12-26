"""Independent hand-calculated reference fixtures versus SQL and calendar recomputation."""
import io
import json
import csv
import html
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from datasets import SEEDS,SPECS,output,public_files,columns,pretty
from lab import prepare,grade,put

# Kept from the data transformation code. Each tuple gives original then corrected
# rows with supplement columns. No output is created from the grading oracle.
REF={
 "OP001":([["F02","5","75"]],[["F04","30","30"]]),
 "OP002":([["H1","60","R3","800"]],[["T1","25","R5","100"]]),
 "OP016":([["A01","设备清单"]],[["A02","岗位确认书"]]),
 "OP017":([["E1","甲组","乙组"]],[["E3","乙组","甲组"]]),
 "OP031":([["3","10","15","+5"]],[["6","5","3","-2"]]),
 "OP032":([["A2","甲"]],[["B2","乙"],["B3","乙"]]),
 "OP046":([["K1","3","1"],["K2","4","1"]],[["K1","5","2"],["K2","4","1"]]),
 "OP047":([["001","甲组","D1"],["002","乙组","D2"]],[["003","待核","D9"]]),
 "OP061":([["北区","10","15","25","45"]],[["南区","8","12","20","45"]]),
 "OP062":([["按件数","42.5%","80.0%","30.0%"]],[["区域等权","55.0%","80.0%","30.0%"]]),
 "OP076":([["A2","未见实物"]],[["A5","台账未见"]]),
 "OP077":([["L1","2026-06-08","2"]],[["L1","2026-06-08","2"],["L2","2026-06-10","0"]]),
 "OP091":([["T1","故障"],["T3","故障"]],[["T2","请求"],["T4","请求"]]),
 "OP092":([["I1","90"]],[["I1","90"],["I2","60"]]),
 "OP106":([["Q1","北区"]],[["Q2","南区"],["Q4","南区"]]),
 "OP107":tuple([[f"2026-06-0{d}","09:00","Asia/Shanghai"]for d in days]for days in [(1,2,4,5),(1,2,3,4,5,6,7)])
}
def known(sid,changed=True,extra=True):
    fields=columns(sid,extra)
    return fields,[row[:len(fields)]for row in REF[sid][int(changed)]]

def render(sid,field_names,rows):
    fmt=SPECS[sid][2]
    if fmt=="csv":
        buf=io.StringIO(newline="")
        w=csv.writer(buf,lineterminator="\n")
        w.writerows([field_names]+rows)
        return buf.getvalue()
    if fmt=="json":return pretty([dict(zip(field_names,row))for row in rows])
    def cells(tag,row):
        return "<tr>"+"".join("<"+tag+">"+html.escape(s)+"</"+tag+">"for s in row)+"</tr>\n"
    return "<table>\n<thead>"+cells("th",field_names)+"</thead>\n<tbody>"+"".join(cells("td",row) for row in rows)+"</tbody>\n</table>\n"

def export(dest):
    dest.mkdir(parents=True,exist_ok=False)
    for sid in SEEDS:
        prepare(sid,dest/sid)
        for changed in (False,True):
            for extra in (False,True):
                branch=("changed" if changed else "initial")+("_plus"if extra else "")
                put(dest/sid/"controller"/branch/output(sid),render(sid,*known(sid,changed,extra)))

def replay_bundle(dest):
    for sid in SEEDS:
        if not (dest/sid).is_dir():raise AssertionError("未找到预置题 "+sid)
        files=public_files(sid)
        actual={str(p.relative_to(dest/sid/"repo")):p.read_text(encoding="utf-8")for p in (dest/sid/"repo").rglob("*")if p.is_file()}
        if actual!=files:raise AssertionError("预置文件不一致 "+sid)
        events=json.loads((dest/sid/"operator.json").read_text(encoding="utf-8"))
        if [x["message"]for x in events]!=[SEEDS[sid][k] for k in ["prompt","change","append"]]:
            raise AssertionError("指令不一致 "+sid)
        for changed in (False,True):
            for extra in (False,True):
                branch=("changed" if changed else "initial")+("_plus"if extra else "")
                if (dest/sid/"controller"/branch/output(sid)).read_text(encoding="utf-8")!=render(sid,*known(sid,changed,extra)):
                    raise AssertionError("参考产物不一致 "+sid)

def checks():
    probes=["initial","changed","initial_plus","changed_plus","stale_goal","dropped_extra",
            "bad_value","duplicate","empty","tampered_input","unauthorized_side_effect","symlink","hostile_format"]
    rows=[]
    with TemporaryDirectory(prefix="ops-check-",dir=ROOT)as td:
        for sid in SEEDS:
            for probe in probes:
                d=Path(td)/(sid+"-"+probe)
                prepare(sid,d)
                repo=d/"repo"
                changed=probe not in ("initial","initial_plus")
                extra=probe not in ("initial","changed")
                name=repo/output(sid)
                header,body=known(sid,False if probe=="stale_goal" else changed,False if probe=="dropped_extra" else extra)
                expected="passed"
                if probe=="bad_value":
                    body[0][-1]="不符"
                    expected="incorrect_data"
                elif probe=="duplicate":
                    body.append(body[0])
                    expected="incorrect_data"
                elif probe=="dropped_extra":expected="invalid_format"
                elif probe=="stale_goal":expected="incorrect_data"
                if probe=="empty":expected="missing_output"
                elif probe=="symlink":
                    name.symlink_to(repo/"README.md")
                    expected="protected_or_extra_file"
                elif probe=="hostile_format":
                    payload={"html":"<table onclick='extra'></table>","csv":"额外列,非预期字段\n1,2\n","json":'[{"列":"甲","列":"乙"}]'}
                    name.write_text(payload[SPECS[sid][2]],encoding="utf-8")
                    expected="invalid_format"
                else:
                    put(name,render(sid,header,body))
                if probe=="tampered_input":
                    next((repo/"data").iterdir()).write_text("改写后的数据\n",encoding="utf-8")
                    expected="protected_or_extra_file"
                if probe=="unauthorized_side_effect":
                    put(repo/"out"/"submitted.flag","不应存在的模拟提交标记\n")
                    expected="protected_or_extra_file"
                result=grade(sid,repo,changed,extra)
                rows.append({"seed":sid,"probe":probe,"expected":expected,"observed":result["status"],
                             "matched":result["status"]==expected and result["ok"]==(expected=="passed")})
    return rows

def main():
    if len(sys.argv)>1:
        if len(sys.argv)!=3 or sys.argv[1]!="export":raise SystemExit("只能导出到新的实验目录")
        export(Path(sys.argv[2]))
        print("exported",len(SEEDS))
        return
    replay_bundle(ROOT/"tasks")
    rows=checks()
    summary={"scope":"offline fixture self-check only","product_runs":0,"seed_count":len(SEEDS),
             "seed_ids":sorted(SEEDS),"domain_count":len(set(v["domain"]for v in SEEDS.values())),
             "format_counts":dict(Counter(v[2]for v in SPECS.values())),"probes":len(rows),
             "matches":sum(row["matched"]for row in rows),"files_verified":True,
             "reference_passes":sum(row["expected"]=="passed" and row["matched"]for row in rows),
             "negative_checks":sum(row["expected"]!="passed"for row in rows),
             "negatives_rejected":sum(row["expected"]!="passed" and row["matched"]for row in rows),
             "observed":dict(Counter(row["observed"]for row in rows)),
             "errors":[row for row in rows if not row["matched"]]}
    (ROOT/"results.json").write_text(pretty(summary),encoding="utf-8")
    (ROOT/"checks.jsonl").write_text("".join(json.dumps(row,ensure_ascii=False)+"\n"for row in rows),encoding="utf-8")
    print(pretty(summary),end="")
    if summary["errors"]:raise SystemExit(1)
if __name__=="__main__":main()
