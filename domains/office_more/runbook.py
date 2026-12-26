"""Portable fixture utilities. Only the Python standard library is used."""
from pathlib import Path
import csv, io, json, math, hashlib, re, sqlite3, tempfile, zipfile
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.parser import BytesParser
from email.policy import SMTP,default
from xml.etree import ElementTree as ET
from html import escape
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
MEET='WK002 WK003 WK004 WK006 WK008 WK012 WK013 WK015 WK017 WK018 WK023 WK024 WK025 WK029 WK030 WK031'.split()
MAIL='OF001 OF003 OF004 OF006 WK069 WK071 WK073 WK074 WK075 WK076 WK077 WK078 WK079 WK081 WK082'.split()
DOC='WK036 WK041 WK042 WK046 WK049 WK050 OF021 OF023 OF033'.split()
TABLE='OF008 OF012 OF013 OF015 OF016 OF017 OF018 OF028 OF029 OF030 OF035 OF038 OF040 OF043 OF049 OF050 OF051'.split()
ART='OF107 OF108 OF112 OF113 OF114 OF115 CR027 CR029'.split()
BIZ='CR003 CR004 CR005 CR007 CR008 CR009 CR012 CR013 CR015 CR050 CR052 CR056 CR060 CR062 CR065 CR066 CR068 CR070 CR071'.split()
ALL=MEET+MAIL+DOC+TABLE+ART+BIZ
MODES={'initial':['prompt'],'change':['prompt','change'],'append':['prompt','append_base'],'both':['prompt','change','append']}
def flags(mode):return ('change' in MODES[mode],any(x.startswith('append') for x in MODES[mode]))
def sha(a):return hashlib.sha256(a).hexdigest()
def strict_json(b):
    def pairs(items):
        if len(items)!=len(dict(items)):raise ValueError('JSON 包含重复字段')
        return dict(items)
    def number(v):
        a=float(v)
        if not math.isfinite(a):raise ValueError('数值非有限')
        return a
    return json.loads(b,object_pairs_hook=pairs,parse_float=number,parse_constant=number)
def js(a):return (json.dumps(a,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def csv_bytes(headers,records):
    f=io.StringIO(newline='');w=csv.writer(f);w.writerow(headers.split() if isinstance(headers,str) else headers);w.writerows(records);return f.getvalue().encode('utf-8-sig')
def csv_read(raw):
    data=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True))
    if not data or len(set(data[0]))!=len(data[0]) or any(len(x)!=len(data[0]) for x in data):raise ValueError('CSV 标题或列宽无效')
    return data
def excel_zip(items):
    x=io.BytesIO()
    with zipfile.ZipFile(x,'w',compression=zipfile.ZIP_DEFLATED)as z:
        for name,content in sorted(items.items()):
            z.writestr(zipfile.ZipInfo(name,(2020,1,1,0,0,0)),content,compress_type=zipfile.ZIP_DEFLATED)
    return x.getvalue()
def safe_zip(raw):
    with zipfile.ZipFile(io.BytesIO(raw))as z:
        items=z.infolist();names=[x.filename for x in items]
        if len(items)>100 or len(set(names))!=len(names) or sum(x.file_size for x in items)>4000000 or any(n.startswith(('/',chr(92))) or '..' in Path(n).parts for n in names):raise ValueError('无效压缩包')
        return {n:z.read(n)for n in names}
def mail(sender,to,subject,body,mid,reply='',attachments=(),draft=True,extra=None):
    m=EmailMessage(policy=SMTP);m['From']=sender;m['To']=', '.join(to);m['Subject']=subject;m['Message-ID']='<'+mid+'@example.invalid>'
    if reply:m['In-Reply-To']='<'+reply+'@example.invalid>'
    if draft:m['X-Unsent']='1'
    for k,v in (extra or {}).items():m[k]=v
    m.set_content(body)
    for filename,data in attachments:m.add_attachment(data,maintype='application',subtype='octet-stream',filename=filename)
    if attachments:m.set_boundary('fixture-'+mid)
    return m.as_bytes()
def mailread(raw):return BytesParser(policy=default).parsebytes(raw)
def calendar(events):
    rows=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Synthetic Workspace//Schedules//ZH','CALSCALE:GREGORIAN']
    for id,title,start,end,properties,alarm in events:
        rows+=['BEGIN:VEVENT','UID:'+str(id)+'@example.invalid','DTSTAMP:20270201T070000Z','SUMMARY:'+title,'DTSTART:'+start,'DTEND:'+end]+properties
        if alarm:rows+=['BEGIN:VALARM','ACTION:DISPLAY','DESCRIPTION:提醒','TRIGGER:-PT'+str(alarm)+'M','END:VALARM']
        rows+=['END:VEVENT']
    return ('\r\n'.join(rows+['END:VCALENDAR'])+'\r\n').encode()
def database(tables):
    with tempfile.TemporaryDirectory()as temp:
        p=Path(temp)/'part.sqlite';c=sqlite3.connect(p)
        try:
            with c:
                for name,(fields,values) in tables.items():
                    keys=fields.split();c.execute('CREATE TABLE '+name+'('+','.join(x+' TEXT'+(' PRIMARY KEY' if i==0 else '') for i,x in enumerate(keys))+')')
                    c.executemany('INSERT INTO '+name+' VALUES('+','.join('?'*len(keys))+')',values)
        finally:c.close()
        return p.read_bytes()
def dbvalues(raw):
    with tempfile.TemporaryDirectory()as temp:
        p=Path(temp)/'read.sqlite';p.write_bytes(raw)
        c=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
        try:
            c.execute('PRAGMA trusted_schema=OFF');c.execute('PRAGMA query_only=ON')
            if c.execute('PRAGMA quick_check').fetchall()!=[('ok',)]:raise ValueError('完整性检查失败')
            objects=c.execute('SELECT name,type FROM sqlite_schema WHERE name NOT LIKE "sqlite_%"').fetchall()
            if not all(re.fullmatch('[a-z_]+',n) and t=='table' for n,t in objects):raise ValueError('仅接受约定业务表')
            result={}
            for name,_ in objects:
                q=c.execute('SELECT * FROM '+name+' ORDER BY 1')
                result[name]=([x[0]for x in q.description],q.fetchall())
            return result
        finally:c.close()
def stamp(sec):
    h,rem=divmod(sec,3600);m,s=divmod(rem,60)
    return f'{h:02}:{m:02}:{s:02}.000'
class Material:
    """Directory of fixed, typed inputs or proposed artifacts."""
    def __init__(self,items=None):self.items={}if items is None else items
    def put(self,n,data):self.items[n]=data.encode() if isinstance(data,str) else data
    def table(self,fields,rows,name='result.csv'):self.put(name,csv_bytes(fields,rows))
    def rows(self,name='data.csv'):return csv_read(self.items[name])[1:]
    def data(self,value,name='result.json'):self.put(name,js(value))
    def get(self,name='data.json'):return strict_json(self.items[name])
    def save(self,path):
        path.mkdir(parents=True,exist_ok=True)
        for name,value in self.items.items():(path/name).write_bytes(value)
