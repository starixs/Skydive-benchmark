"""Typed CSV and JSON operations shared by the offline business scenarios."""
import csv,io,json,math,re,sqlite3
from collections import Counter,defaultdict
from datetime import date,datetime,timedelta,time
from decimal import Decimal,ROUND_HALF_UP
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SEEDS=json.loads((ROOT/"bindings.json").read_text(encoding="utf-8"))
MODES=("initial","change","append","both")
class Invalid(ValueError):pass

def need(condition,code="bad_output"):
    if not condition:raise Invalid(code)

def strict(raw):
    def obj(pairs):
        d=dict(pairs);need(len(d)==len(pairs),"duplicate_key");return d
    def number(s):
        v=float(s);need(math.isfinite(v),"invalid_number");return v
    return json.loads(raw,object_pairs_hook=obj,parse_float=number,parse_constant=number)

def dump(v):return json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+"\n"

def render_csv(rows):
    buf=io.StringIO(newline="")
    writer=csv.writer(buf,lineterminator="\n")
    writer.writerows(rows)
    return buf.getvalue()

def grid(s):
    return [row.split("|")for row in s.split("~")]if s else []

def table(raw):
    reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    return list(reader)

def fixture(headers,details,note,source,others=None,files=None):
    datasets={"source.csv":source,**(others or {})}
    binary={}
    for filename,payload in datasets.items():
        rows=grid(payload)if type(payload)is str else payload
        need(len(rows)>1 and len(set(rows[0]))==len(rows[0])and all(len(r)==len(rows[0]) for r in rows),"fixture_schema")
        binary[filename]=render_csv(rows).encode()
    base=table(binary["source.csv"])
    keys=[next(iter(v.values())) for v in base]
    need(len(set(keys))==len(keys) and all(keys),"row_ids")
    for k,v in (files or {}).items():
        binary[k]=v if isinstance(v,bytes)else v.encode()
    return {"main":headers.split(),"detail":details.split(),"instructions":note,"inputs":binary}

def normalize(rows):
    return [["" if v is None else str(v) for v in row]for row in rows]

def result(rows,detail,ids,**state):
    refs=[str(v)for v in ids]
    need(refs and len(set(refs))==len(refs),"invalid_reference")
    return {"main":normalize(rows),"detail":normalize(detail),"basis":refs,"state":state}

def choice(flag,left,right):
    return right if flag else left

def read_pair(files,key):
    return table(files["source.csv"]),table(files[key])

def pct(num,den,places=1):
    need(Decimal(den)>0,"denominator")
    value=(Decimal(num)/Decimal(den)*100).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)
    return f"{value:.{places}f}%"

def money(num):
    return str(Decimal(num).quantize(Decimal(".01"),rounding=ROUND_HALF_UP))

def signed(n):
    return f"{n:+d}"

def iso(value):
    return date.fromisoformat(value)

def id_list(rows):
    return [next(iter(v.values()))for v in rows]

def seq(xs):
    return "、".join(map(str,xs))

def ordered_distinct(values):
    return list(dict.fromkeys(values))

def date_parts(value):
    return datetime.strptime(value,"%H:%M")

def elapsed(start,end):
    return int((date_parts(end)-date_parts(start)).total_seconds()/60)

def overlap(a,b):
    return max(0,elapsed(max(a["开始"],b["开始"]),min(a["结束"],b["结束"])))

def doc_set(text):return list(filter(None,text.split("、")))

def query(rows,statement,parameters=()):
    """Load known CSV columns into a fresh, read-only in-memory query scope."""
    db=sqlite3.connect(":memory:")
    try:
        for name,data in rows.items():
            keys=list(data[0])
            need(re.fullmatch("[a-z_]+",name)and all(re.fullmatch(r"[\w]+",k)for k in keys),"table_shape")
            db.execute("CREATE TABLE "+name+"("+",".join('"'+k+'" TEXT'for k in keys)+")")
            db.executemany("INSERT INTO "+name+" VALUES ("+",".join("?"for _ in keys)+")",[[row[k]for k in keys]for row in data])
        db.execute("PRAGMA query_only=ON")
        return db.execute(statement,parameters).fetchall()
    finally:db.close()
