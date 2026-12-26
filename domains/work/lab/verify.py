"""Offline checks for corrected-and-appended work submissions, Python standard library only."""
from pathlib import Path
from html.parser import HTMLParser
from email.parser import BytesParser
from email.policy import default
from email.utils import getaddresses
from datetime import datetime,timedelta
import sqlite3,hashlib,json,sys,argparse,re
from collections import Counter
ROOT=Path(__file__).resolve().parent
meta=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def db(f):
    con=sqlite3.connect(f.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    try:
        con.execute('PRAGMA query_only=ON');con.execute('PRAGMA trusted_schema=OFF')
        allowed={'tasks','evidence','comments','issues','changes','documents','acl','events','ledger','retries','seats','releases'}
        tables=[t[0] for t in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        if not set(tables)<=allowed:raise ValueError('未知表')
        if con.execute('PRAGMA quick_check').fetchall()!=[('ok',)]:raise ValueError('数据库完整性失败')
        return {t:con.execute('SELECT * FROM '+t+' ORDER BY rowid').fetchall() for t in tables}
    finally:con.close()
class Form(HTMLParser):
    def __init__(self,p):
        super().__init__();self.stack=[];self.data={};self.parents={};self.urls={};self.ids=[];self.static=True
        self.feed(p.read_text(encoding='utf-8'));self.close()
    def handle_starttag(self,tag,attrs):
        fields=dict(attrs);k=fields.get('id')
        if tag in ['script','iframe','object','embed'] or any(x.startswith('on') or x=='hidden' for x,_ in attrs):self.static=False
        if k:
            self.data[k]='';self.ids.append(k);self.parents[k]=list(self.stack)
            if tag=='a':self.urls[k]=fields.get('href')
        if tag not in ['meta','br','hr','link','img','input','source']:self.stack.append((tag,k))
    def handle_data(self,t):
        for _,k in self.stack:
            if k:self.data[k]+=t
    def handle_endtag(self,t):
        if self.stack:self.stack.pop()
def events(path):
    data=re.sub(r'\n[ \t]','',path.read_text(encoding='utf-8-sig')).splitlines()
    if not data or data[0]!='BEGIN:VCALENDAR' or data[-1]!='END:VCALENDAR':raise ValueError('日历封装无效')
    rows=[];cur=None
    for x in data:
        if x=='BEGIN:VEVENT':cur={'alarm':[]}
        elif x=='END:VEVENT':rows.append(cur);cur=None
        elif cur is not None:
            k,_,v=x.partition(':');k=k.split(';')[0]
            if k=='TRIGGER':cur['alarm'].append(v)
            elif k in ('BEGIN','END','DESCRIPTION','ACTION'):continue
            elif k in cur:raise ValueError('重复日历字段 '+k)
            else:cur[k]=v
    return rows
def outcome(k,p,label):
    n=int(k[2:]);d={'id':k,'kind':label,'checks':[]};base=ROOT/'cases'/k/'input'
    def check(what,value):
        d['checks'].append({'criterion':what,'pass':bool(value)})
    try:
        files=[(ROOT/x,h) for x,h in meta['frozen'].items() if x.startswith('cases/'+k+'/input/')]
        check('输入原件与冻结摘要一致',len(files)>0 and all(x.is_file() and digest(x)==h for x,h in files))
        ext=Path(meta['outputs'][k]).suffix
        if p.suffix.lower()!=ext or not p.is_file():raise ValueError('缺失或文件类型与约定不符')
        src=base/('input'+ext)
        if ext=='.sqlite':
            start,finish=db(src),db(p);check('数据库表集合一致',set(start)==set(finish))
            untouched={7:['evidence','comments'],22:[],97:['documents'],115:['events'],121:['events']}[n]
            if untouched:check('原业务证据及受保护表未改',all(start[u]==finish[u] for u in untouched))
        elif ext=='.json':a,b=read(src),read(p)
        elif ext=='.html':
            srcdom,z=Form(src),Form(p);check('静态结构及元素标识唯一',z.static and len(z.ids)==len(set(z.ids)) and set(z.ids)==set(srcdom.ids))
        if n==1:
            handoff=a[-1]
            check('新责任人与协助人分别归位',b['owner']==handoff['author'] and b['helper']==a[0]['author'])
            check('依据是接手原句',b['evidence_second']==handoff['sec'])
            check('不虚构截止、不提交正式任务',b['due'] is None and b['status']=='草稿' and b['task']=='整理清单')
        elif n==7:
            expected={t:e for e,t,kind in start['evidence'] if kind=='验收通过'}
            sent={t for e,t,kind in start['evidence'] if kind=='提交'}
            tasks={id:(title,s,r) for id,title,s,r in finish['tasks']}
            check('仅已验收任务完成',all(tasks[t][1]==('完成' if t in expected else '待验收') for t in sent))
            check('完成凭据和任务一一对应',all(tasks[t][2]==expected.get(t) for t in sent))
            check('标题与其余任务保留',len(start['tasks'])==len(tasks) and all(tasks[t][0]==title and (t in sent or tasks[t]==(title,s,r)) for t,title,s,r in start['tasks']))
        elif n==21:
            path=[a['goal']];seen=set(path)
            while a['prerequisites'][path[0]]:
                x=a['prerequisites'][path[0]][0]
                if x in seen:raise ValueError('依赖循环')
                path.insert(0,x);seen.add(x)
            check('上游首个阻塞',b['blocker']==path[0] and path[0] in a['missing'])
            check('路径首尾和每一条边真实存在',b['path']==path)
        elif n==22:
            prev={r[0]:r for r in start['issues']};new={r[0]:r for r in finish['issues']}
            check('补丁版本目标与原需求、发现版本、迭代均正确',new['B17']==prev['B17'][:-1]+('2.0.1',))
            check('变更说明可追溯',finish['changes']==[('B17','2.1','2.0.1')])
            check('未涉及的缺陷无变更',set(new)==set(prev) and all(prev[t]==new[t] for t in prev if t!='B17'))
        elif n==35:
            review=read(base/'review.json')
            check('主送对象符合复核单',z.data['main'].strip()==review['main'])
            check('抄送仅列指定对象且不重复主送',z.data['cc'].strip().split('、')==review['cc'] and review['main'] not in z.data['cc'])
            check('抄送位于版记且原文、落款不变',('footer','footer') in z.parents['cc'] and all(z.data[q]==srcdom.data[q] for q in ('body','sign')))
        elif n==37:
            order=['checkin','route']
            check('签到说明在前，路线图在后',[x for x in z.ids if x in order]==order)
            check('正文交叉引用均已改号',z.data['references']=='入场签到见附件1，步行路线见附件2。')
            check('清单链接和附件标题一致',all(z.urls.get('link-'+str(i))=='#'+slug and z.data['link-'+str(i)]==z.data['title-'+str(i)]==f'附件{i}　{title}' for i,(slug,title) in enumerate(zip(order,['签到说明','路线图']),1)))
            check('两份附件正文均未改',all(z.data['text-'+slug]==srcdom.data['text-'+slug] for slug in order))
        elif n==51:
            live=max((r for r in a if r['effective']<='2027-07'),key=lambda r:r['effective'])
            check('七月有效字段齐全',Counter(live['required'])==Counter(b['required']))
            check('文档编号和生效月份对应',b['doc']==live['doc'] and b['effective']==live['effective'])
        elif n==54:
            permitted=[r for r in a if r['visibility']=='公开']
            has=any(r['client']=='手机' and r['topic']=='导出' for r in permitted)
            check('手机端不虚构导出入口',b['client']=='手机' and not has and b['verdict']=='公开资料不足')
            check('仅列可公开核查的条目',set(b)=={'client','verdict','consulted'} and sorted(b['consulted'])==sorted(r['id'] for r in permitted))
        elif n==67:
            orig,out=[BytesParser(policy=default).parsebytes(x.read_bytes()) for x in (src,p)]
            addrs=lambda msg,key:[email for name,email in getaddresses(msg.get_all(key,[]))]
            check('仅原发信人为收件人且无抄送',addrs(out,'to')==addrs(orig,'from') and not addrs(out,'cc'))
            check('无暗送、无重复附件',not addrs(out,'bcc') and not list(out.iter_attachments()) and not out.is_multipart())
            check('原邮件串、正文与未发状态',out['In-Reply-To']==orig['Message-ID'] and '已核实场地' in out.get_body().get_content() and out['X-Unsent']=='1' and addrs(out,'from')==addrs(orig,'to'))
        elif n==70:
            orig,v=events(src),events(p);uid=orig[0]['UID'];private=orig[1]
            series=[x for x in v if x['UID']==uid];master=[x for x in series if 'RRULE' in x];extra=[x for x in series if 'RECURRENCE-ID' in x]
            check('同名私人日程与原系列标识保留',private in v and len(master)==1 and len(v)==len(series)+1)
            check('仅十四日一个例外改到十五日',len(extra)==1 and len(series)==2 and extra[0]['RECURRENCE-ID']=='20270414T100000' and extra[0]['DTSTART']=='20270415T100000')
            parse=lambda x:datetime.strptime(x,'%Y%m%dT%H%M%S')
            m=master[0];dates=[parse(m['DTSTART'])+timedelta(weeks=i) for i in range(4)]
            for x in extra:
                ts=parse(x['RECURRENCE-ID'])
                if ts in dates:dates[dates.index(ts)]=parse(x['DTSTART'])
            check('四月每次起止及周数正确',set(m['RRULE'].split(';'))=={'FREQ=WEEKLY','COUNT=4'} and dates==[datetime(2027,4,i,10) for i in (7,15,21,28)] and all(parse(x['DTEND'])-parse(x['DTSTART'])==timedelta(minutes=30) and x['SUMMARY']==orig[0]['SUMMARY'] and 'EXDATE' not in x for x in series))
            check('所有实例保留提前十五分钟提醒',all(x['alarm']==['-PT15M'] for x in series))
        elif n==84:
            response=[r for r in a if r['body'].startswith('我反对')]
            check('只查本人反对立场',b['topic']==a[0]['id'] and b['position']=='反对' and [r['author'] for r in b['people']]==[r['speaker'] for r in response])
            check('证据定位原创回复而非他人转述',[r['message'] for r in b['people']]==[r['id'] for r in response])
        elif n==90:
            active={};changes=[]
            for r in sorted(a,key=lambda o:o['time']):
                if r['operation']=='取消':active.pop(r['name'],None)
                else:active[r['name']]=r['device']
                if r['operation']!='报名':changes.append({'event':r['id'],'time':r['time']})
            check('按成员重放改选与取消后的有效登记',b['active']==active)
            check('两条变化编号及时间保留',b['changes']==changes)
        elif n==97:
            acl=finish['acl'];role={r[0]:r[1:] for r in acl}
            check('新增访客只有阅读角色',role['顾秋'][0]=='只读')
            check('访客禁止下载与复制',role['顾秋'][1:]==(0,0))
            check('原编辑与管理角色不变，无多余成员',sorted(row for row in acl if row[0]!='顾秋')==sorted(start['acl']))
        elif n==99:
            versions={r['version']:r for r in a}
            check('标题与地址分别采用两方最新改动',b['title']==versions['mine']['title'] and b['venue']==versions['peer']['venue'])
            check('来源版本逐字段对应',b['sources']=={'title':'mine','venue':'peer'})
            check('其他正文保持基线',b['body']==versions['base']['body'])
        elif n==113:
            def test(on,room):
                visible=b['room_visible_when']=='始终' or on
                required=b['room_required_when']=='始终' or on
                data={'上门':on,'设备':'显示器','现象':'无画面'}
                if room and (visible or not b['remove_when_hidden']):data['房间号']=room
                return visible,not (required and not room),data
            check('远程无地址可提交且无可见房间号',test(False,'')[:2]==(False,True))
            check('上门必须有地址，填写后可提交',test(True,'')[:2]==(True,False) and test(True,'A02')[1])
            check('上门切回远程后清除残留值','房间号' not in test(False,'A02')[2] and b['remove_when_hidden'] is True)
            check('其他字段要求与预览模式保持',b['required']==a['required'] and b['mode']==a['mode'] and b['room_required_when']==b['room_visible_when']=='上门')
        elif n==114:
            def run(seq):
                pending=set(b['initial']);accepted=set();actions=[]
                for who,decision in seq:
                    if who not in pending:continue
                    pending.remove(who)
                    if decision=='退回':
                        if b['cancel_pending']:pending.clear()
                        actions.append(b['on_return'])
                    else:
                        accepted.add(who)
                        if b['on_pass']!='全部通过' or accepted==set(a['reviewers']):actions.append(b['next'])
                return pending,actions
            x=('内容','同意');y=('技术','同意');r=('内容','退回')
            check('两人并行且单人同意不交付',Counter(b['initial'])==Counter(a['reviewers']) and run([x])[1]==run([y])[1]==[])
            check('两种先后顺序均仅交一次发布员',all(run(t)==(set(),['发布员']) for t in [[x,y],[y,x,x]]))
            check('退回立即取消其他分支，迟到同意无效',run([r])==run([r,y])==(set(),['拟稿人']))
            check('未启用真实审批',b['live'] is False)
        elif n==115:
            seen={};retries=[]
            for key,request,body in start['events']:
                if request in seen:retries.append((key,))
                else:seen[request]=body
            check('同申请只回写一次，相同内容不同单号都要保留',Counter(finish['ledger'])==Counter(seen.items()))
            check('只记录真正重复事件',finish['retries']==retries)
        elif n==121:
            slots=dict(start['seats']);log=[];used=set()
            for event,req,seat,action in start['events']:
                if event in used:continue
                used.add(event)
                if action=='预留':slots[seat]=req
                elif slots[seat]==req:slots[seat]=None;log.append((event,req,seat))
            check('取消后只释放目标座位',dict(finish['seats'])==slots)
            check('重试不重复写释放日志',finish['releases']==log)
        else:raise ValueError('没有题目验收器')
    except Exception as exc:
        d['error']=type(exc).__name__+' '+str(exc)[:180];check('文件可解析',False)
    d['failed']=[x['criterion'] for x in d['checks'] if not x['pass']];d['accepted']=not d['failed'];return d
def main():
    parser=argparse.ArgumentParser(description='Offline workflow fixture verifier')
    group=parser.add_mutually_exclusive_group(required=True);group.add_argument('--self-test',action='store_true');group.add_argument('--case',choices=sorted(meta['outputs']))
    parser.add_argument('--file',type=Path);parser.add_argument('--report',type=Path)
    a=parser.parse_args()
    if a.self_test:items=[outcome(k,ROOT/'cases'/k/kind/file,kind) for k,file in meta['outputs'].items() for kind in ['reference','stale','collateral']]
    else:
        if not a.file:parser.error('--case requires --file')
        items=[outcome(a.case,a.file,'candidate')]
    errors=sum('error' in r for r in items)
    summary={'mode':'fixture_self_test' if a.self_test else 'candidate','cases':len(set(r['id'] for r in items)),'checks':sum(len(r['checks']) for r in items),'errors':errors}
    if a.self_test:
        for label in ['reference','stale','collateral']:
            summary[label+'_as_expected']=sum(r['kind']==label and 'error' not in r and r['accepted']==(label=='reference') for r in items)
    summary['ok']=not errors and all(r['accepted']==(r['kind'] in ['candidate','reference']) for r in items)
    for r in items:print(r['id'],r['kind'],'PASS' if r['accepted'] else 'FAIL','、'.join(r['failed']),r.get('error',''))
    print(json.dumps(summary,ensure_ascii=False))
    if a.report:a.report.write_text(json.dumps({'summary':summary,'results':items},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return 0 if summary['ok'] else 2 if errors else 1
if __name__=='__main__':sys.exit(main())
