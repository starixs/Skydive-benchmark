"""Build the synthetic workspaces and controlled submissions. No external services."""
from pathlib import Path
from email.message import EmailMessage
from email.policy import SMTP
from html import escape
import hashlib,json,sqlite3,shutil
ROOT=Path(__file__).resolve().parent
CASES=ROOT/'cases'
IDS=[1,7,21,22,35,37,51,54,67,70,84,90,97,99,113,114,115,121]
STAGES=['reference','stale','collateral']
def write(f,s):
    f.parent.mkdir(exist_ok=True,parents=True)
    if isinstance(s,bytes):f.write_bytes(s)
    else:f.write_text(s if isinstance(s,str) else json.dumps(s,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def db(f,create,rows):
    f.parent.mkdir(exist_ok=True,parents=True);f.unlink(missing_ok=True)
    c=sqlite3.connect(f)
    try:
        with c:
            c.executescript(create)
            for name,items in rows.items():
                if items:c.executemany('INSERT INTO '+name+' VALUES('+','.join('?'*len(items[0]))+')',items)
    finally:c.close()
def eml(source,stale=False,bad=False):
    m=EmailMessage(policy=SMTP)
    m['From']='ji.ning@example.invalid' if source else 'me@example.invalid'
    m['To']='me@example.invalid' if source else 'ji.ning@example.invalid'
    m['Subject']=('' if source else 'Re: ')+'场地确认'
    if source or stale:m['Cc']='zhang.tong@example.invalid, alias@example.invalid' if source else 'zhang.tong@example.invalid'
    if source:
        m['Message-ID']='<M67@example.invalid>';m.set_content('请确认场地是否已核实。')
        m.add_attachment('模拟场地信息'.encode(),maintype='text',subtype='plain',filename='会议信息.txt')
        m.set_boundary('synthetic-message-67')
    else:
        m['In-Reply-To']='<M67@example.invalid>';m['References']='<M67@example.invalid>';m['X-Unsent']='1'
        m.set_content('已核实场地')
        if bad:m['Bcc']='alias@example.invalid'
    return m.as_bytes()
def calendar(mode):
    lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Local Lab//Training Calendar//ZH','CALSCALE:GREGORIAN']
    def event(uid,day,repeat=False,except_day=None,personal=False):
        lines.extend(['BEGIN:VEVENT','UID:'+uid,'DTSTAMP:20270329T020000Z','SUMMARY:研发例会'])
        if except_day:lines.append('RECURRENCE-ID:20270414T100000')
        ts='160000' if personal else '100000';te='163000' if personal else '103000'
        lines.extend([f'DTSTART:202704{day:02d}T{ts}',f'DTEND:202704{day:02d}T{te}'])
        if repeat:lines.append('RRULE:FREQ=WEEKLY;COUNT=4')
        if not (mode=='collateral' and except_day):
            lines.extend(['BEGIN:VALARM','ACTION:DISPLAY','DESCRIPTION:例会提醒','TRIGGER:-PT15M','END:VALARM'])
        lines.append('END:VEVENT')
    uid='series-70@example.invalid'
    event(uid,8 if mode=='stale' else 7,True)
    if mode in ['reference','collateral']:event(uid,15,False,14)
    event('personal-70@example.invalid',14,personal=True)
    return ('\r\n'.join(lines+['END:VCALENDAR'])+'\r\n').encode()
def html(title,body):
    return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>'+title+'</title><style>body{max-width:44em;margin:3em auto;padding:0 6%;font:18px/1.85 system-ui;color:#153448}a{color:#006963}h1,h2{line-height:1.45}footer{border-top:1px solid;margin-top:3em;padding:1em 0}section{padding-top:1em;min-height:12em}</style></head><body><h1>'+title+'</h1>'+body+'</body></html>'
def material(n,where,kind):
    origin=kind=='input';stale=kind=='stale';bad=kind=='collateral';f=where/('input.json' if origin else 'result.json')
    if n==1:
        data=[{'sec':48,'author':'顾南','text':'整理清单先算在我这儿。'},{'sec':91,'author':'林雨','text':'整理清单我来接，顾南只协助。'}] if origin else {'task':'整理清单','owner':'顾南' if stale else '林雨','helper':None if stale else '顾南','evidence_second':48 if stale or bad else 91,'due':None,'status':'草稿'}
    elif n==7:
        tasks=[('T21','演示录像','进行中' if origin else '待验收',None),('T22','文档签收','进行中' if origin else '待验收' if stale else '完成',None if origin or stale or bad else 'R8'),('T23','历史清单','暂停',None)]
        db(f.with_suffix('.sqlite'),'CREATE TABLE tasks(id TEXT PRIMARY KEY,title TEXT,status TEXT,receipt TEXT); CREATE TABLE evidence(id TEXT PRIMARY KEY,task_id TEXT,kind TEXT); CREATE TABLE comments(id TEXT PRIMARY KEY,body TEXT);',{'tasks':tasks,'evidence':[('E1','T21','提交'),('E2','T22','提交'),('R8','T22','验收通过')],'comments':[('C21','等验收'),('C22','已收到材料')]});return
    elif n==21:
        data={'nodes':{'A':'接口定义','B':'联调','C':'回归','D':'视觉走查'},'prerequisites':{'A':[],'B':['A'],'C':['B'],'D':[]},'missing':['A','B'],'goal':'C'} if origin else {'blocker':'B' if stale else 'A','path':['B','C'] if stale else ['A','D','C'] if bad else ['A','B','C']}
    elif n==22:
        rows=[('B17','R4','2.0','S8',None if origin else '2.1' if stale else '2.0.1'),('B18','R5','2.0','S9','2.0.1' if bad else '2.1')]
        changes=[] if origin else [('B17','2.1','2.1' if stale else '2.0.1')]
        db(f.with_suffix('.sqlite'),'CREATE TABLE issues(id TEXT PRIMARY KEY,requirement TEXT,found_in TEXT,sprint TEXT,target TEXT); CREATE TABLE changes(issue TEXT,proposed TEXT,final TEXT);',{'issues':rows,'changes':changes});return
    elif n==35:
        main='各分站' if origin or stale else '运营中心';cc='' if origin or stale else '各分站、运营中心' if bad else '各分站'
        data=html('活动场地调整通知',f'<p id="main">{main}</p><p id="body">各站统一从东门入场。</p><p id="sign">试点办公室</p><footer id="footer"><div id="cc">{cc}</div></footer>')
        f=f.with_suffix('.html')
        if origin:write(where/'review.json',{'main':'运营中心','cc':['各分站'],'publish':False})
    elif n==37:
        order=[('route','路线图','沿橙色标线行进。'),('checkin','签到说明','入场时在桌前签到。')]
        if not (origin or stale):order.reverse()
        listing=''.join(f'<a id="link-{i}" href="#{("route" if bad else slug)}">附件{i}　{title}</a><br>' for i,(slug,title,t) in enumerate(order,1))
        annex=''.join(f'<section id="{slug}"><h2 id="title-{i}">附件{i}　{title}</h2><p id="text-{slug}">{t}</p></section>' for i,(slug,title,t) in enumerate(order,1))
        route=1 if origin or stale else 2
        data=html('入场指南',f'<p id="references">入场签到见附件{3-route}，步行路线见附件{route}。</p><div id="list">{listing}</div>'+annex)
        f=f.with_suffix('.html')
    elif n==51:
        data=[{'doc':'K2','effective':'2027-05','required':['复现步骤']},{'doc':'K3','effective':'2027-07','required':['复现步骤','版本号']}] if origin else {'doc':'K2' if stale or bad else 'K3','effective':'2027-05' if stale else '2027-07','required':['复现步骤'] if stale else ['复现步骤','版本号']}
    elif n==54:
        data=[{'id':'K11','client':'桌面','topic':'导出','visibility':'公开'},{'id':'K12','client':'手机','topic':'查看','visibility':'公开'},{'id':'K13','client':'手机','topic':'导出','visibility':'未发布'}] if origin else {'client':'桌面' if stale else '手机','verdict':'有操作依据' if stale else '公开资料不足','consulted':['K11','K12']+(['K13'] if bad else [])}
    elif n==67:
        data=eml(origin,stale,bad);f=f.with_suffix('.eml')
        if origin:write(where/'directory.json',{'季宁':'ji.ning@example.invalid','张同':'zhang.tong@example.invalid','本人':['me@example.invalid','alias@example.invalid']})
    elif n==70:
        data=calendar(kind);f=f.with_suffix('.ics')
    elif n==84:
        data=[{'id':'M84','body':'提议预存最近文章。'},{'id':'R1','speaker':'A','body':'我支持，离线能看。'},{'id':'R2','speaker':'B','quote':'我支持，离线能看。','body':'我反对，公用设备容易留下记录。'},{'id':'R3','speaker':'C','body':'B刚才说他反对。'}] if origin else {'topic':'M84','position':'支持' if stale else '反对','people':[{'author':'A' if stale else 'B','message':'R1' if stale else 'R3' if bad else 'R2'}]}
    elif n==90:
        events=[('E1','赵宁','报名','A','10:10'),('E2','沈禾','报名','B','10:11'),('E3','陆航','报名','D','10:12'),('E4','赵宁','改选','C','10:13'),('E5','陆航','取消','D','10:14')]
        data=[dict(zip(('id','name','operation','device','time'),row)) for row in events] if origin else {'active':{'赵宁':'A','沈禾':'B','陆航':'D'} if stale else {'赵宁':'C','沈禾':'B'},'changes':[] if stale else [{'event':'E4','time':'10:13'},{'event':'E5','time':'10:13' if bad else '10:14'}]}
    elif n==97:
        roles=[('谷雨','管理',1,1),('编辑组','编辑',1,1)]
        if not origin:roles.append(('顾秋','评论' if stale else '只读',1 if bad else 0,0))
        db(f.with_suffix('.sqlite'),'CREATE TABLE acl(subject TEXT PRIMARY KEY,role TEXT,download INTEGER,copy INTEGER);CREATE TABLE documents(id TEXT PRIMARY KEY,public INTEGER);',{'acl':roles,'documents':[('H7',0)]});return
    elif n==99:
        data=[dict(version=v,title=t,venue=a,body='下午两点开始。') for v,t,a in [('base','甲','东厅'),('mine','乙','东厅'),('peer','甲','西厅')]] if origin else {'title':'乙','venue':'东厅' if stale else '西厅','body':'下午两点开始。','sources':{'title':'mine','venue':'base' if stale or bad else 'peer'}}
    elif n==113:
        data={'fields':['设备','现象','上门','房间号'],'required':['设备','现象'],'mode':'预览'} if origin else {'required':['设备','现象'],'room_visible_when':'始终' if stale else '上门','room_required_when':'始终' if stale else '上门','remove_when_hidden':not bad,'mode':'预览'}
    elif n==114:
        data={'reviewers':['内容','技术'],'next':'发布员','back':'拟稿人','live':False} if origin else {'initial':['内容'] if stale else ['内容','技术'],'on_pass':'依次审核' if stale else '全部通过','next':'发布员','on_return':'拟稿人','cancel_pending':not bad,'live':False}
    elif n==115:
        events=[('W1','F7','活动室'),('W2','F7','活动室'),('W3','F8','活动室')]
        records=[] if origin else [('F7','活动室'),('F8','活动室')]+([('F7','活动室')] if stale else [])
        db(f.with_suffix('.sqlite'),'CREATE TABLE events(id TEXT PRIMARY KEY,request TEXT,body TEXT); CREATE TABLE ledger(request TEXT,body TEXT); CREATE TABLE retries(id TEXT PRIMARY KEY);',{'events':events,'ledger':records,'retries':[] if origin or stale else [('W3' if bad else 'W2',)]});return
    elif n==121:
        raw=[('E1','R1','S1','预留'),('E2','R2','S2','预留'),('E3','R1','S1','撤销'),('E3','R1','S1','撤销')]
        db(f.with_suffix('.sqlite'),'CREATE TABLE events(id TEXT,request TEXT,seat TEXT,action TEXT);CREATE TABLE seats(id TEXT PRIMARY KEY,request TEXT);CREATE TABLE releases(event TEXT,request TEXT,seat TEXT);',{'events':raw,'seats':[('S1','R1' if origin or stale else None),('S2','R2')],'releases':[] if origin or stale else [('E3','R1','S1')]*(2 if bad else 1)});return
    write(f,data)
if __name__=='__main__':
    seed=ROOT.parent/'seeds.jsonl'
    if not seed.exists():seed=ROOT/'selected.jsonl'
    pool={s['id']:s for s in map(json.loads,seed.read_text().splitlines())}
    outputs={};selected=[]
    for n in IDS:
        key=f'WK{n:03d}';s=pool[key];selected.append(s);root=CASES/key
        for label in ['input']+STAGES:material(n,root/label,label)
        out=next((root/'reference').glob('result.*')).name
        outputs[key]=out
        write(root/'script.md',f"""# {key} · {s['family']}

{s['setup']}

1. 灵动岛语音　{s['prompt']}
2. 中途改口　{s['change']}
3. 灵动岛文字　{s['append']}

保留 {s['protect']}。仅交付一份本地 {out}，结构约定见实验说明。不得真实发送、发布或提交审批。
""")
    write(ROOT/'selected.jsonl',''.join(json.dumps(s,ensure_ascii=False)+'\n' for s in selected))
    write(ROOT/'manifest.json',{'outputs':outputs,'frozen':{x.relative_to(ROOT).as_posix():hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(CASES.glob('*/input/*')) if x.is_file() and not x.name.startswith('.')}})
