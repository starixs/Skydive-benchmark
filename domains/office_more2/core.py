"""Control plane for locally replayable single-version probes."""
from pathlib import Path
from decimal import Decimal
from collections import Counter,defaultdict
from datetime import date,datetime,timedelta
from xml.etree import ElementTree as ET
from html import escape
from email.message import EmailMessage
from email.parser import BytesParser
from email.policy import default,SMTP
from email.utils import getaddresses
import json,hashlib,base64,struct,zlib,math,re,csv,io,wave,zipfile,binascii
ROOT=Path(__file__).resolve().parent
SEEDS={row['id']:row for row in map(json.loads,(ROOT/'selected.jsonl').read_text(encoding='utf-8').splitlines())}
SCENES={}
def strict(b):
    def pairs(items):
        if len(items)!=len(dict(items)):raise ValueError('重复字段')
        return dict(items)
    def number(v):
        f=float(v)
        if not math.isfinite(f):raise ValueError('非有限值')
        return f
    return json.loads(b,object_pairs_hook=pairs,parse_constant=number,parse_float=number)
def js(obj):return (json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def xml(b):
    if re.search(br'<!DOCTYPE|<!ENTITY',b,re.I) or len(b)>3500000:raise ValueError('不支持活动或过大的标记')
    return ET.fromstring(b)
def members(raw):
    with zipfile.ZipFile(io.BytesIO(raw))as z:
        files=z.infolist();names=[x.filename for x in files]
        if len(files)>350 or len(set(names))!=len(names) or sum(x.file_size for x in files)>18000000 or any(n.startswith(('/',chr(92))) or '..' in Path(n).parts for n in names):raise ValueError('归档格式超出本地约定')
        return {x:z.read(x) for x in names}
def archive(files):
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w')as z:
        for name,val in sorted(files.items()):z.writestr(zipfile.ZipInfo(name,(2020,1,1,0,0,0)),val,compress_type=zipfile.ZIP_DEFLATED)
    return f.getvalue()
def col(x):return x.split()if isinstance(x,str)else list(x)
def tab(headers,rows):
    h=col(headers);f=io.StringIO(newline='');writer=csv.writer(f);writer.writerow(h)
    for r in rows:
        if len(r)!=len(h):raise ValueError((h,r))
        writer.writerow(r)
    return f.getvalue().encode('utf-8-sig')
def readtab(raw,headers=None):
    items=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True))
    if not items or len(items[0])!=len(set(items[0])) or any(len(row)!=len(items[0])for row in items):raise ValueError('CSV 结构无效')
    if headers is not None and items[0]!=col(headers):raise ValueError('列名与列序不匹配')
    return items[1:]
def norm(v):
    if isinstance(v,dict):return ('dict',tuple(sorted((k,norm(x))for k,x in v.items())))
    if isinstance(v,(list,tuple)):return ('list',tuple(norm(x)for x in v))
    if type(v) in (int,float,Decimal):return ('number',Decimal(str(v)))
    return(type(v).__name__,v)
def equal(x,y):return norm(x)==norm(y)
def csvnorm(r):
    return tuple(('number',Decimal(x)) if re.fullmatch(r'-?(0|[1-9]\d{0,12})(\.\d{1,10})?',x) else ('text',x) for x in map(str,r))
def csvrows(actual,expected,ordered=True):
    v=[csvnorm(r)for r in actual];w=[csvnorm(r)for r in expected]
    return (v==w) if ordered else Counter(v)==Counter(w)
def register(k,topic,spec,manual,judge,build=None,depth='结构化状态',main='result.json'):
    if k in SCENES or k not in SEEDS:raise ValueError(k)
    SCENES[k]=dict(topic=topic,spec=spec,manual=manual,check=judge,build=build,depth=depth,main=main)
def table(k,data,header,good,bad,rule,topic,manual='复核对外表述、可读性及实际业务确认。',ordered=True,kind='结构化清单'):
    """Expected rows are recomputed from the delivered input. Control rows are handwritten."""
    def producer():return {'data.json':js(data)},{'result.csv':tab(header,good)},{'result.csv':tab(header,bad)}
    def judge(inputs,out):
        src=strict(inputs['data.json']);received=readtab(out['result.csv'],header);expected=list(rule(src))
        return {'行数与筛选范围':len(received)==len(expected),'字段归属与行内容':csvrows(received,expected,ordered),'无重复业务行':len(set(map(tuple,received)))==len(received)}
    register(k,topic,'交 result.csv，列序为 '+'、'.join(col(header))+'。'+('按业务记录顺序或指定排序。' if ordered else '允许调整行序。'),manual,judge,producer,kind,'result.csv')
def structured(k,data,good,bad,rule,topic,manual='复核业务含义、最终表达和真实软件中的可用性。',hint='',kind='结构化状态'):
    def producer():return {'data.json':js(data)},{'result.json':js(good)},{'result.json':js(bad)}
    def judge(inputs,out):
        source=strict(inputs['data.json']);expected=rule(source);d=strict(out['result.json'])
        if not isinstance(d,dict):raise ValueError('根节点须为对象')
        return {'字段范围':set(d)==set(expected),**{field:field in d and equal(value,d[field])for field,value in expected.items()}}
    register(k,topic,'交 result.json，字段为 '+'、'.join(good)+'。'+hint,manual,judge,producer,kind)
def report(k,data,good,bad,checks,topic,spec='',manual='复核语气、信息表达及实际应用效果。',kind='结构化证据'):
    def producer():return {'data.json':js(data)},{'result.json':js(good)},{'result.json':js(bad)}
    def judge(inputs,out):
        s=strict(inputs['data.json']);v=strict(out['result.json'])
        return {'字段范围':isinstance(v,dict) and set(v)==set(good),**checks(s,v)}
    register(k,topic,'交 result.json，字段为 '+'、'.join(good)+'。'+spec,manual,judge,producer,kind)
def email_bytes(sender,recipient,subject,body,reply=None,cc=None):
    m=EmailMessage(policy=SMTP);m['From']=sender+'@example.invalid';m['To']=recipient+'@example.invalid';m['Subject']=subject;m['X-Unsent']='1'
    if reply:m['In-Reply-To']='<'+reply+'@example.invalid>'
    if cc:m['Cc']=cc+'@example.invalid'
    m.set_content(body);return m.as_bytes()
def read_email(raw):
    x=BytesParser(policy=default).parsebytes(raw)
    if x.defects or x.is_multipart() or x.get_content_type()!='text/plain':raise ValueError('草稿仅允许单一文本正文')
    if x.get('X-Unsent')!='1' or any(h.lower().startswith('resent-')for h in x.keys()):raise ValueError('不是本地草稿')
    if len(x.keys())!=len(set(h.casefold() for h in x.keys())):raise ValueError('重复邮件头')
    def addresses(name):return [m for _,m in getaddresses(x.get_all(name,[]))]
    return {'from':addresses('from'),'to':addresses('to'),'cc':addresses('cc')+addresses('bcc'),'title':str(x['Subject']),'body':x.get_content().strip(),'reply':str(x.get('In-Reply-To',''))}
def mailtask(k,data,good,bad,check,topic,manual):
    def producer():
        return {'data.json':js(data)}, {name:email_bytes(*a)for name,a in good.items()}, {name:email_bytes(*a)for name,a in {**good,**bad}.items()}
    def judge(inputs,out):
        s=strict(inputs['data.json']);rec={p:read_email(b)for p,b in out.items()}
        return {'仅独立草稿':all(len(m['to'])==1 and not m['cc'] for m in rec.values()),**check(s,rec)}
    register(k,topic,'每个收件对象一份独立 EML，域名 example.invalid，X-Unsent 为1，不允许暗送或抄送。',manual,judge,producer,'邮件草稿',next(iter(good)))
def files_at(path,expected=None):
    import stat
    p=Path(path)
    if p.is_symlink() or not p.is_dir():raise ValueError('目录不符合要求')
    files={};size=0
    for f in p.iterdir():
        if f.name=='.DS_Store':continue
        st=f.lstat();size+=st.st_size
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>7_000_000 or size>20_000_000 or len(files)>=48:raise ValueError('仅允许本地小型普通文件')
        if expected is not None and f.name not in expected:raise ValueError('存在范围外文件')
        files[f.name]=f.read_bytes()
    return files
def write_files(d,files):
    d.mkdir(parents=True,exist_ok=True)
    for name,v in files.items():(d/name).write_bytes(v if isinstance(v,bytes)else v.encode())
def add_days(raw,count):
    at=date.fromisoformat(raw)
    while count:
        at+=timedelta(days=1)
        if at.weekday()<5:count-=1
    return at.isoformat()
