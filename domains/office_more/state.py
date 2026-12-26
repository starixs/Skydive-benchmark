"""Read candidate files as data only. No commands, macros, forms or links are executed."""
from runbook import *
from artwork import pixels
from html.parser import HTMLParser
from email.utils import getaddresses
from decimal import Decimal
from urllib.parse import urlsplit
def strict(value):
    if isinstance(value,dict):return ('object',sorted((k,strict(x))for k,x in value.items()))
    if isinstance(value,list):return ('list',[strict(x)for x in value])
    return(type(value).__name__,value)
def cell(s):
    if re.fullmatch(r'-?(0|[1-9][0-9]*)(\.[0-9]+)?',s) and len(s)<48:return('numeric',Decimal(s))
    return('text',s)
def tabstate(b):
    data=csv_read(b);return (data[0],[[cell(x)for x in row]for row in data[1:]])
def calendar_state(raw,keep_uid):
    fields=re.sub(r'\n[ \t]','',raw.decode('utf-8-sig').replace('\r\n','\n')).strip().split('\n')
    if fields[0]!='BEGIN:VCALENDAR' or fields[-1]!='END:VCALENDAR':raise ValueError('缺少 VCALENDAR 外层')
    stack=[];out=[];uids=set()
    for line in fields[1:-1]:
        if line in ('','VERSION:2.0','CALSCALE:GREGORIAN')or line.startswith('PRODID:'):continue
        key,sign,val=line.partition(':')
        if not sign:raise ValueError('日历行格式损坏')
        if key=='BEGIN':
            if val=='VEVENT' and not stack or val=='VALARM' and len(stack)==1:stack.append((val,[]))
            else:raise ValueError('日历出现非约定组件')
        elif key=='END':
            name,props=stack.pop()
            if name!=val:raise ValueError('日历组件未闭合')
            if name=='VEVENT':
                identifiers=[v for k,v in props if k=='UID']
                if len(identifiers)!=1 or not identifiers[0] or identifiers[0] in uids:raise ValueError('日程标识重复或为空')
                uids.add(identifiers[0])
                if not keep_uid:props=[(k,v)for k,v in props if k!='UID']
                out.append(tuple(sorted(props)))
            else:stack[-1][1].append(('VALARM',tuple(sorted(props))))
        elif key!='DTSTAMP':
            if key in ['DTSTART','DTEND']:datetime.strptime(val.rstrip('Z'),'%Y%m%dT%H%M%S')
            stack[-1][1].append((key,val))
    if stack or not out:raise ValueError('日历内容缺失')
    return sorted(out)
def mail_state(raw,k):
    m=mailread(raw)
    if m.defects or m.get('X-Unsent')!='1':raise ValueError('邮件结构错误，或邮件不是未发草稿')
    if any(len(m.get_all(h,[]))>1 for h in ('From','To','Cc','Bcc','Subject','Reply-To','In-Reply-To','X-Unsent','Message-ID')):raise ValueError('邮件头重复')
    addresses=lambda header:tuple(sorted(e for _,e in getaddresses(m.get_all(header,[]))))
    if addresses('cc') or addresses('bcc') or any(key.lower().startswith('resent-') for key in m.keys()):raise ValueError('出现额外投递对象')
    files=[];texts=[]
    for part in m.walk():
        if part.is_multipart():continue
        name=part.get_filename()
        if name:
            data=part.get_payload(decode=True);files.append((name,calendar_state(data,False)if name.endswith('.ics')else sha(data)))
        elif part.get_content_type()=='text/plain':texts.append(part.get_content().replace('\r\n','\n').strip())
        else:raise ValueError('只接受可读纯文本和约定附件')
    if len(texts)!=1:raise ValueError('草稿只允许一份正文')
    return (addresses('from'),addresses('to'),addresses('reply-to'),str(m.get('Subject','')),str(m.get('In-Reply-To','')),str(m.get('Message-ID',''))if k=='WK069'else'',texts[0],sorted(files))
def xmlread(raw):
    if len(raw)>3000000 or re.search(br'<!DOCTYPE|<!ENTITY',raw,re.I):raise ValueError('XML 不属于本地静态模板')
    return ET.fromstring(raw)
def cleaned(node):
    local=node.tag.split('}')[-1]
    if local in ('script','foreignObject','object','oleObject'):raise ValueError('只接受静态文档')
    attrs=tuple(sorted((k,v)for k,v in node.attrib.items() if not k.split('}')[-1].startswith('rsid')))
    text=(node.text or '')
    if local not in ('t','instrText','f','v','text'):text=text.strip()
    if local in ('formula','formula1','f'):text=text.lstrip('=').strip()
    if local=='v' and text:text=cell(text)
    return (node.tag,attrs,text,(node.tail or '').strip(),tuple(cleaned(x)for x in node))
def office_state(b):
    parts=safe_zip(b);result={}
    for f,raw in parts.items():
        if not f.endswith(('.rels','.xml')):raise ValueError('模板包含未预期的嵌入对象')
        node=xmlread(raw)
        if f=='docProps/core.xml':
            result[f]=node.findtext('{*}identifier','')
            continue
        if f.endswith('.rels') or f=='[Content_Types].xml':
            result[f]=tuple(sorted((x.tag,tuple(sorted(x.attrib.items()))) for x in node))
            continue
        result[f]=cleaned(node)
    return result
def vtt(raw):
    segments=re.split(r'\n\s*\n',raw.decode('utf-8-sig').replace('\r\n','\n').strip())
    if segments[0]!='WEBVTT':raise ValueError('缺少 WEBVTT 头')
    def ms(txt):
        h,m,s,d=map(int,re.fullmatch(r'(\d+):(\d{2}):(\d{2})\.(\d{3})',txt).groups())
        if m>59 or s>59:raise ValueError('无效章节时标')
        return ((h*60+m)*60+s)*1000+d
    out=[];prev=0
    for item in segments[1:]:
        parts=item.splitlines()
        if len(parts)==3 and parts[0].isdigit():parts=parts[1:]
        interval,label=parts;start,end=map(ms,interval.split(' --> '))
        if start!=prev or end<=start:raise ValueError('章节重叠或缺口')
        out.append((start,end,label));prev=end
    return out
def obj(raw):
    things={};name=None
    for line in raw.decode().splitlines():
        line=line.strip()
        if not line or line.startswith('#'):continue
        kind,*parts=line.split()
        if kind=='o':
            name=parts[0]
            if name in things:raise ValueError('对象名称冲突')
            things[name]={'v':[],'f':[]}
        elif kind=='v':
            v=list(map(float,parts))
            if len(v)!=3 or not all(math.isfinite(x)for x in v):raise ValueError('顶点值无效')
            things[name]['v'].append(v)
        elif kind=='f':things[name]['f'].append(tuple(map(int,parts)))
        else:raise ValueError('仅支持题内网格')
    return things
class Html(HTMLParser):
    def __init__(self,doc):
        super().__init__();self.tree=[];self.tagstack=[];self.handling=False
        self.feed(doc.decode('utf-8-sig'));self.close()
        if self.tagstack:raise ValueError('标记未闭合')
    def handle_starttag(self,tag,attrs):
        if tag not in ('html','head','body','meta','title','style','h1','table','thead','tbody','tr','th','td'):raise ValueError('静态报表不能包含其他组件')
        if any(a.startswith('on') or a in ['hidden','style','href','src','http-equiv'] for a,v in attrs):raise ValueError('不接受隐藏或活动内容')
        if tag=='meta':return
        self.tree.append(('start',tag));self.tagstack.append(tag)
    def handle_data(self,txt):
        if txt.strip():self.tree.append(('value',txt.strip()))
    def handle_endtag(self,tag):
        if not self.tagstack or self.tagstack.pop()!=tag:raise ValueError('标签结构错误')
        self.tree.append(('end',tag))
def parse(k,name,b):
    ext=Path(name).suffix.casefold()
    if ext=='.csv':return tabstate(b)
    if ext=='.json':return strict(strict_json(b))
    if ext=='.eml':return mail_state(b,k)
    if ext=='.ics':return calendar_state(b,k=='WK071')
    if ext=='.sqlite':return dbvalues(b)
    if ext in ('.docx','.xlsx'):return office_state(b)
    if ext=='.svg':return cleaned(xmlread(b))
    if ext=='.obj':return obj(b)
    if ext=='.png':
        w,h,canvas=pixels(b);return w,h,sha(canvas)
    if ext=='.pdf':return sha(b)
    if ext=='.html':return Html(b).tree
    if ext=='.vtt':return vtt(b)
    raise ValueError('未知文件类型 '+ext)
def grade(k,submitted,truth):
    missing=sorted(set(truth.items)-set(submitted.items));unexpected=sorted(set(submitted.items)-set(truth.items))
    criteria={'文件集合':not missing and not unexpected};notes=[]
    for file,b in truth.items.items():
        if file not in submitted.items:continue
        spec=parse(k,file,b)
        try:
            state=parse(k,file,submitted.items[file]);match=state==spec
            if not match:notes.append({'file':file,'reason':'提交内容未满足本轮的结构、事实或保护约束'})
        except Exception as e:
            match=False;notes.append({'file':file,'reason':'无法按模板解析','error_type':type(e).__name__})
        criteria[file]=match
    return {'passed':all(criteria.values()),'criteria':criteria,'missing':missing,'unexpected':unexpected,'issues':notes}
