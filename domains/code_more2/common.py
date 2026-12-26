"""Shared data formats. Candidate payloads are data, never host programs."""
import csv, io, json, math, re
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED, ZipInfo

ROOT = Path(__file__).resolve().parent
BINDINGS = json.loads((ROOT / "bindings.json").read_text(encoding="utf-8"))
MODES = ("initial", "change", "append", "both")

class Invalid(ValueError):
    pass

def require(condition, reason="behavior"):
    if not condition:
        raise Invalid(reason)

def strict_json(data):
    def pairs(items):
        result = dict(items)
        require(len(result) == len(items), "duplicate_key")
        return result
    def finite(x):
        v = float(x)
        require(math.isfinite(v), "nonfinite")
        return v
    if isinstance(data, bytes):
        data = data.decode("utf-8-sig")
    return json.loads(data, object_pairs_hook=pairs, parse_constant=finite, parse_float=finite)

def js(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n"

def same(a,b):
    if type(a) is not type(b): return False
    if type(a) is dict: return a.keys()==b.keys() and all(same(a[k],v) for k,v in b.items())
    if type(a) is list: return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b

def shape(data,*fields):
    require(isinstance(data,dict) and set(data)==set(fields),"fields")

def csv_text(rows):
    f=io.StringIO(newline="")
    csv.writer(f,lineterminator="\n").writerows(rows)
    return f.getvalue()

def records(source):
    return list(csv.DictReader(io.StringIO(source.decode("utf-8-sig")),strict=True))

def pack(data):
    """Build deterministic stored ZIPs for trusted synthetic inputs and controls."""
    buf=io.BytesIO()
    with ZipFile(buf,"w") as f:
        for name,value in sorted(data.items()):
            f.writestr(ZipInfo(name,date_time=(2024,1,1,0,0,0)),value,compress_type=ZIP_STORED)
    return buf.getvalue()

def unpack(blob, *,stored_only=False):
    """Read bounded members in memory only. Never extract candidate paths."""
    with ZipFile(io.BytesIO(blob)) as z:
        files=z.infolist()
        require(0<len(files)<=20 and sum(f.file_size for f in files)<=65536,"archive_size")
        result={}
        for info in files:
            name=info.filename
            require(re.fullmatch(r"[A-Za-z0-9_./-]{1,90}",name) and name not in result
                    and all(part not in ("",".","..") for part in name.split("/"))
                    and not info.flag_bits&1 and (info.external_attr>>16)&0o170000 in (0,0o100000)
                    and info.compress_type in ((0,) if stored_only else (0,8)),"archive_member")
            with z.open(info) as fd: data=fd.read(65537)
            require(len(data)==info.file_size,"archive_size")
            result[name]=data
    return result

def spec(target, guide, observed, files):
    data={}
    for name,body in files.items():
        if type(body) not in (str,bytes):body=js(body)
        data[name]=body.encode() if type(body)==str else body
    return {"target":target,"guide":guide,"observed":observed,"files":data}

def evidence(source,value,**metrics):
    return {"source":source,"observed":value},metrics

def text(data):
    return data.decode("utf-8-sig").strip()

def atom(data,allowed):
    require(type(data) is str and data in allowed,"unsupported_value")
    return data
