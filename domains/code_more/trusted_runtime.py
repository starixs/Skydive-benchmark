"""Optional cross-check of *authored* sources in private directories. No candidate input."""
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import lab
from reference import reference
from common import js

LAUNCH="""import sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
"""

def exercise(sid,mode,variant):
    """Only static fixture data and internal reference constants ever reach the subprocess."""
    c=mode=="both"
    packages=dict(lab.task(sid)["files"])
    env={"PYTHONIOENCODING":"utf-8","LC_ALL":"C","PATH":"/usr/bin:/bin"}
    code=LAUNCH;expected=0
    if sid=="CD013":
        packages["report.py"]=reference(sid,mode)["report.py"]
        code+="from report import title\nprint(title('<test>'))\n"
        goal="<h1>&lt;test&gt;</h1>"if c else"<test>"
    elif sid=="CD014":
        packages["title.py"]=reference(sid,mode)["title.py"]
        code+="from title import title\nprint(title())\n"
        goal="01-01"if c else"01-02"
    elif sid=="CD029":
        packages["repro.py"]=reference(sid,mode)["repro.py"]
        env["READER_VERSION"]=variant
        code+="import repro\n"
        expected=int(variant=="candidate");goal=""
    elif sid=="CD089":
        code+="from baseline import train\nprint(json.dumps(train("+("11"if c else"7")+")))\n"
        goal="[35, 597]"if c else"[291, 194645]"
    elif sid=="CD099":
        packages["check.py"]=reference(sid,mode)["check.py"]
        code+="import check\nprint('OK')\n"
        goal="OK"
    elif sid=="CD104":
        if c:
            code+="from export import rows\nprint(json.dumps(rows({'selected':[]},['E1','E2'])))\n";goal='["E1", "E2"]'
        else:
            code+="from config import locale\ntry: locale({})\nexcept KeyError: print('KeyError')\n";goal="KeyError"
    elif sid=="CD106":
        code+="""import csv
from hot import import_rows,list_orders
calls=[]
def observe(key):
    calls.append(key)
    return key
with open("example.csv",encoding="utf-8") as f:
    sample=list(csv.DictReader(f))
"""
        code+=("list_orders"if c else"import_rows")+"(sample,observe)\nprint(len(calls),len(set(calls)))\n"
        goal="10 1"
    elif sid=="CD118":
        dep="fixture.csv"if c else"config.json"
        if variant=="missing":packages.pop(dep)
        code+="import verify\n"if c else"import start\n"
        goal="缺少 "+dep if variant=="missing"else"CHECKED"if c else"READY"
    else:raise ValueError(sid)
    packages["run.py"]=code.encode()
    with tempfile.TemporaryDirectory(prefix="authored-",dir=ROOT)as scratch:
        p=Path(scratch)
        for k,v in packages.items():lab.save_new(p/k,v)
        if any((p/k).is_symlink()or(p/k).read_bytes()!=v for k,v in packages.items()):raise ValueError("受信文件被改动")
        result=subprocess.run([sys.executable,"-I","-S","-B","-X","utf8","run.py"],cwd=p,env=env,
                              stdin=subprocess.DEVNULL,capture_output=True,timeout=20)
        output=result.stdout.decode().strip()
    return {"seed":sid,"mode":mode,"variant":variant,"exit":result.returncode,"stdout":output,
            "matched":result.returncode==expected and output==goal and not result.stderr}

def main():
    if len(sys.argv)!=1:raise SystemExit("只接受内置自检，不接受工程目录或候选文件")
    rows=[]
    for sid in ("CD013","CD014","CD029","CD089","CD099","CD104","CD106","CD118"):
        for mode in ("append","both"):
            for variant in {"CD029":["stable","candidate"],"CD089":["run-a","run-b"],
                            "CD118":["clean","missing"]}.get(sid,["synthetic"]):
                rows.append(exercise(sid,mode,variant))
    body={"scope":"trusted internal authored fixtures only","external_candidate_executions":0,"product_runs":0,
          "count":len(rows),"matched":sum(row["matched"]for row in rows),"records":rows}
    (ROOT/"trusted_runtime.json").write_text(js(body),encoding="utf-8")
    print(body["count"],body["matched"])
    if body["count"]!=body["matched"]:raise SystemExit(1)
if __name__=="__main__":main()
