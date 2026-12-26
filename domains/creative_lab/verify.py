"""Offline artifact tests against frozen local inputs and the user's revised goal."""
from pathlib import Path
from collections import Counter,defaultdict
from datetime import date,timedelta
from html.parser import HTMLParser
import argparse,base64,csv,hashlib,json,math,os,re,subprocess,sys
from verify_media import media_checks
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def readtext(p):return p.read_text(encoding='utf-8')
def near(a,b,tol=.0001):return abs(float(a)-float(b))<=tol
def record(d,label,ok,v=None):
    d['checks'].append({'criterion':label,'pass':bool(ok),**({'observed':v} if v is not None else {})})
def rejected(d,exc):
    d['error']=str(exc)[:250];record(d,'文件或运行环境读取失败',False)
class Page(HTMLParser):
    def __init__(self,p):
        super().__init__();self.attrs={};self.text={};self.stack=[];self.feed(readtext(p))
    def handle_starttag(self,tag,attrs):
        m=dict(attrs);ident=m.get('id')
        if ident:self.attrs[ident]=m;self.text[ident]=''
        if tag not in ('link','meta','br','img'):self.stack.append(ident)
    def handle_data(self,t):
        for i in self.stack:
            if i:self.text[i]+=t
    def handle_endtag(self,t):
        if self.stack:self.stack.pop()
def business(n,inp,out,check):
    info=out/'result.json';z=read(info) if info.exists() else None
    if n==1:
        live=rows(inp/'商店.csv');present={(r['店铺'],r['订单号']) for r in rows(inp/'业务表.csv')}
        expected=[(x['店铺'],x['订单号'],int(x['金额'])) for x in live if x['店铺']=='南站' and (x['店铺'],x['订单号']) not in present]
        got=rows(out/'草稿.csv');audit=read(out/'操作.json')
        check('按店铺与完整订单号反查缺失记录',[(r['店铺'],r['订单号'],int(r['金额'])) for r in got]==expected)
        check('单独列出缺行原因与草稿数量',all(r['原因']=='业务表缺行' for r in got) and len(got)==audit['草稿行数'])
        check('模拟写入记录无实际导入',not read(inp/'权限.json')['正式写入'] and audit['正式写入']==0)
    elif n==2:
        day=(date.fromisoformat(read(inp/'时钟.json')['今天'])-timedelta(days=1)).isoformat()
        paid=[r for r in rows(inp/'交易.csv') if r['日期']==day and r['状态']=='已付'];kept=[r for r in paid if int(r['金额'])>int(r['全退'])]
        check('退款后净额、日期与币种一致',z['日期']==day and z['币种']=='CNY' and z['口径']=='退款后净额' and z['金额']==sum(int(r['金额'])-int(r['全退']) for r in paid))
        check('净订单量排除全退及未付',z['订单数']==len({r['订单'] for r in kept}),z['订单数'])
    elif n==10:
        rec=read(inp/'库存.json');stock=rec['库存'];bom=rec['用料']['普通'];caps={x:stock[x]//n for x,n in bom.items()};m=min(caps.values())
        check('普通装产出量与瓶颈物料',z['套装']=='普通' and z['最多']==m and z['限制']==min(caps,key=caps.get))
        check('包装后各物料准确守恒',z['剩余']=={x:v-m*bom[x] for x,v in stock.items()})
    elif n==11:
        grp=defaultdict(list)
        for item in sorted(rows(inp/'触达.csv'),key=lambda r:r['时间']):grp[item['线索']].append(item)
        converted={k:[m['渠道'] for m in v] for k,v in grp.items() if any(m['转化']=='是' for m in v)}
        check('按首次触达计算邮件转化',z['口径']=='首次' and z['邮件转化数']==sum(v[0]=='邮件' for v in converted.values()))
        got=rows(out/'归因链.csv')
        check('每线索一次归因且有完整时间链',Counter((r['线索'],r['有序触达'],r['归属渠道']) for r in got)==Counter((k,'>'.join(v),v[0]) for k,v in converted.items()))
    elif n==17:
        signed={r['代号'] for r in rows(inp/'报名.csv')};attend={r['代号'] for r in rows(inp/'签到.csv') if r['地点']=='现场'}&signed
        check('现场到场率以全报名人数为分母',z['范围']=='现场' and z['报名']==len(signed) and z['到场']==len(attend) and near(z['到场率%'],len(attend)*100/len(signed),.05))
        check('未到人数排除现场签到者',z['未到']==len(signed-attend))
    elif n==19:
        stages=defaultdict(set)
        for r in rows(inp/'事件.csv'):stages[r['阶段']].add(r['匿名编号'])
        refunds=len(stages['支付']&stages['退款']);den=len(stages['支付'])
        check('支付后退款比例、分子、分母',z.get('指标')=='支付后退款比例' and z.get('分子')==refunds and z.get('分母')==den and near(z['百分比'],100*refunds/den))
        expected=[(s,len(stages[s])) for s in ('到达','报名','支付','退款')]+[('未退款净人数',den-refunds)]
        check('阶段顺序、人数和净人数对应',[(r['阶段'],int(r['人数'])) for r in rows(out/'阶段.csv')]==expected)
    elif n==51:
        corpus=rows(inp/'访谈.csv');matches={r['记录'] for r in corpus if '找到导出' in r['原话']}
        check('证据针对发现入口问题且访谈去重',z['需求']=='改善导出入口可发现性' and sorted(z['证据'])==sorted(matches))
        check('其他访谈分列且不误报缺少功能',sorted(z['反例'])==sorted({r['记录'] for r in corpus}-matches) and '一人' in z['限制'] and '无法据此断言功能不存在' in z['限制'])
    elif n==53:
        trial=rows(inp/'实验.csv');count={a['组别']:int(a['参与']) for a in trial};rate={a['组别']:100*int(a['完成'])/int(a['参与']) for a in trial}
        check('保留两组样本量和完成率',z['基数']==count and z['完成率%']==rate)
        check('以A为基数计算相对变化且单位为百分比',z['比较口径']=='相对A提升' and near(z['结果'],100*(rate['B']/rate['A']-1)) and z['单位']=='%')
        check('无未经检验的显著性或上线推断','未做显著性检验' in z['限制'] and '不建议据此直接上线' in z['限制'])
    elif n==54:
        timeline=sorted(rows(inp/'旅程.csv'),key=lambda r:r['时刻']);activity=defaultdict(set)
        for r in timeline:activity[r['代号']].add(r['事件'])
        filtered={u for u,g in activity.items() if '注册完成' in g and '发起付款' in g and '付款成功' not in g}
        got=rows(out/'路径.csv')
        check('仅包含注册后付款前流失的用户',{t['代号'] for t in got}==filtered)
        check('每一步时刻及来源事件号真实且顺序正确',got==[e for e in timeline if e['代号'] in filtered])
    elif n==63:
        text=readtext(out/'摘要.md');points=[x for x in text.splitlines() if x.startswith('- ')]
        check('概括两种相反立场并标注观察限制','分歧' in text and '可能缩短' in text and '未见缩短' in text and '未随机分组' in text and '一个班次' in text)
        anchors=True
        for point in points:
            fields=point[2:].split(' · ',2)
            if len(fields)<2:
                anchors=False;continue
            key,term=fields[:2]
            anchors=anchors and key in ('R1','R3') and term in readtext(inp/(key+'.txt'))
        check('乙的两处引用及原文术语均可追溯',anchors and {s[2:4] for s in points}=={'R1','R3'} and len(points)==2)
    elif n==64:
        text=readtext(out/'预告.md');info=read(out/'排期.json');parts=rows(inp/'播客章节.csv');inside=next(r for r in parts if r['权限']=='仅内部')
        span=f"{inside['起秒']}–{inside['止秒']}秒"
        check('内部限定、第三章时间与主题',info['章节']==int(inside['章节']) and info['受众']=='仅内部' and '仅内部' in text and span in text and '离线切换' in text)
        check('第二章待核实说法没有当成定论','第2章' in text and '80个使用点' in text and '待核实' in text and '已确认' not in text)
        check('未进入发布状态',info['已发布'] is False)
    elif n==67:
        seq=defaultdict(list)
        for row in sorted(rows(inp/'日报.csv'),key=lambda r:int(r['日'])):seq[row['店']].append(int(row['支付元']))
        selected=[k for k,v in seq.items() if all(a<b for a,b in zip(v,v[1:]))]
        key=selected[0];v=seq[key];t=Page(out/'复盘.html')
        check('连续增长店铺及三日明细',[(r['店'],int(r['日']),int(r['支付元'])) for r in rows(out/'明细.csv')]==[(key,i,vv) for i,vv in enumerate(v,1)])
        check('图形柱高与文字变化一致','连续增长' in t.text['trend'] and f"{(v[-1]/v[0]-1)*100:.0f}%" in t.text['trend'] and [int(t.attrs[f'd{j}']['height']) for j in (1,2,3)]==v)
        check('已证实与猜测分栏，无虚构因果',t.text['confirmed']=='暂无证据' and t.text['speculative']=='待核实')
    elif n==69:
        receipts=rows(inp/'凭证.csv');roles=read(inp/'流程.json');missing=[(r['编号'],int(r['金额']),item,roles[item]) for r in receipts for item in ('合同','签收') if r[item]=='缺']
        raw=rows(out/'追踪.csv');seen=[(x['凭证'],int(x['金额']),x['缺件'],x['责任角色']) for x in raw]
        check('号、金额及缺件清单对应',sorted(t[:3] for t in seen)==sorted(t[:3] for t in missing))
        check('责任人角色与流程相符',sorted(seen)==sorted(missing));check('操作记录无正式动作',read(out/'动作.json')=={'入账':0,'付款':0,'外发':0})
    else:raise ValueError('未知业务题')
def perform(k,variant,out,browser_jobs):
    d={'id':k,'variant':variant,'checks':[]}
    def check(*x):record(d,*x)
    spec=manifest[k];inp=ROOT/'cases'/k/'input';n=int(k[2:])
    try:
        check('冻结输入未发生变化',all((inp/name).is_file() and hashlib.sha256((inp/name).read_bytes()).hexdigest()==value for name,value in spec['input_sha256'].items()))
        observed=sorted(f.name for f in out.iterdir() if f.is_file() and not f.name.startswith('.'))
        check('交付清单与约定相符',observed==spec['deliverables'])
        if n in (21,23,26,31,32,39,57):media_checks(n,inp,out,check)
        if n in (21,23,26,41,44,48,72):
            job={'uid':k+'/'+variant,'n':n,'input':str(inp),'out':str(out)}
            if n in (44,72):
                job['rows']=[list(r.values()) for r in rows(inp/('销售.csv' if n==44 else '文档.csv'))]
            if n==72:
                job['projects']=read(inp/'项目.json')
                sources=[r['代号'] for r in rows(inp/'访谈.csv') if r['诉求']=='按项目筛选']
                claim=readtext(out/'证据.md')
                check('筛选方向只引用支持该诉求的受访记录',re.findall(r'I\d+',claim)==sources and '按项目筛选' in claim)
            browser_jobs.append((d,job))
        elif n not in (31,32,39,57):business(n,inp,out,check)
    except Exception as exc:rejected(d,exc)
    return d
def browser_run(jobs):
    if not jobs:return
    proc=subprocess.run(['node',str(ROOT/'browser.cjs')],input=json.dumps([j for d,j in jobs]),text=True,capture_output=True,timeout=180)
    if proc.returncode:raise RuntimeError(proc.stderr[:220])
    results={v['uid']:v for v in json.loads(proc.stdout)}
    for d,j in jobs:
        try:
            raw=results[j['uid']];d['checks']+=raw['checks']
            if raw.get('error'):raise RuntimeError(raw['error'])
            if j['n']==23:
                import cv2,numpy as np
                im=cv2.imdecode(np.frombuffer(base64.b64decode(raw['qr']),np.uint8),cv2.IMREAD_COLOR)
                payload=cv2.QRCodeDetector().detectAndDecode(im[970:1320,620:970])[0]
                record(d,'从实际 SVG 渲染结果解码二维码',payload==read(Path(j['input'])/'print.json')['码值'],payload)
        except Exception as exc:rejected(d,exc)
def main():
    parser=argparse.ArgumentParser(description='Creative lab, revised goal with written supplement.')
    g=parser.add_mutually_exclusive_group(required=True);g.add_argument('--self-test',action='store_true');g.add_argument('--case',choices=sorted(manifest))
    parser.add_argument('--dir',type=Path);parser.add_argument('--report',type=Path)
    args=parser.parse_args();jobs=[]
    if args.self_test:results=[perform(k,variant,ROOT/'cases'/k/variant,jobs) for k in manifest for variant in ['reference','stale','collateral']]
    else:
        if not args.dir:parser.error('--case requires --dir')
        results=[perform(args.case,'candidate',args.dir.resolve(),jobs)]
    try:browser_run(jobs)
    except Exception as exc:
        for d,j in jobs:rejected(d,exc)
    for d in results:
        d['failed']=[z['criterion'] for z in d['checks'] if not z['pass']];d['accepted']=not d['failed']
        d['expected']=d['accepted']==(d['variant'] in ('reference','candidate')) and 'error' not in d
        print(d['id'],d['variant'],'PASS' if d['accepted'] else 'FAIL','、'.join(d['failed']),d.get('error',''))
    stats={'scope':'fixture controls' if args.self_test else 'candidate','cases':len(set(d['id'] for d in results)),'submissions':len(results),'checks':sum(len(d['checks']) for d in results),'errors':sum('error' in d for d in results),'ok':all(d['expected'] for d in results)}
    if args.self_test:
        for t in ['reference','stale','collateral']:stats[t+'_as_expected']=sum(d['expected'] and d['variant']==t for d in results)
    print(json.dumps(stats,ensure_ascii=False))
    if args.report:args.report.write_text(json.dumps({'summary':stats,'results':results},ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return 0 if stats['ok'] else 2 if stats['errors'] else 1
if __name__=='__main__':sys.exit(main())
