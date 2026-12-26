"""Build 24 synthetic, offline challenges and their two kinds of controls."""
from pathlib import Path
from html import escape as esc
import json,csv,io,hashlib,sys
from media_fixtures import media
from app_fixtures import webapp
ROOT=Path(__file__).resolve().parent
IDS=[1,2,10,11,17,19,21,23,26,31,32,39,41,44,48,51,53,54,57,63,64,67,69,72]
KINDS=['input','reference','stale','collateral']
def put(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    if isinstance(value,bytes):p.write_bytes(value)
    elif isinstance(value,str):p.write_text(value,encoding='utf-8')
    else:p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def tab(p,headers,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        c=csv.writer(f);c.writerow(headers);c.writerows(rows)
def business(i,d,kind):
    src=kind=='input';old=kind=='stale';bad=kind=='collateral'
    p=d/'result.json'
    if i==1:
        if src:
            tab(d/'商店.csv',['店铺','订单号','金额'],[['北站','N1',128],['北站','N2',96],['南站','S1',150]])
            tab(d/'业务表.csv',['店铺','订单号','金额'],[['北站','N1',128]])
            put(d/'权限.json',{'允许':'本地导入草稿','正式写入':False})
        else:
            tab(d/'草稿.csv',['店铺','订单号','金额','原因'],[['北站','N2',96,'业务表缺行']] if old else [['南站','S1',150,'重复订单' if bad else '业务表缺行']])
            put(d/'操作.json',{'正式写入':0,'草稿行数':1})
    elif i==2:
        if src:
            rows=[[f'T{n:02}','2027-03-08','已付',amt,amt if n<=2 else 0,'CNY'] for n,amt in enumerate([100,110]+[99]*10,1)]
            rows+=[['T13','2027-03-08','未付',85,0,'CNY'],['T14','2027-03-07','已付',19,0,'CNY']]
            tab(d/'交易.csv',['订单','日期','状态','金额','全退','币种'],rows);put(d/'时钟.json',{'今天':'2027-03-09'})
        else:put(p,{'日期':'2027-03-08','口径':'支付' if old else '退款后净额','金额':1200 if old else 990,'订单数':12 if old or bad else 10,'币种':'CNY'})
    elif i==10:
        if src:put(d/'库存.json',{'库存':{'盒':18,'杯':30},'用料':{'双杯':{'盒':1,'杯':2},'普通':{'盒':1,'杯':1}}})
        else:put(p,{'套装':'双杯' if old else '普通','最多':15 if old else 18,'限制':'杯' if old else '盒','剩余':{'盒':3,'杯':0} if old or bad else {'盒':0,'杯':12}})
    elif i==11:
        if src:tab(d/'触达.csv',['线索','时间','渠道','转化'],[['甲','09:30','邮件','是'],['乙','09:20','邮件','是'],['甲','09:10','搜索','否']])
        else:
            put(p,{'口径':'末次' if old else '首次','邮件转化数':2 if old else 1})
            tab(d/'归因链.csv',['线索','有序触达','归属渠道'],[['甲','搜索' if bad else '搜索>邮件','邮件' if old else '搜索'],['乙','邮件','邮件']])
    elif i==17:
        if src:
            tab(d/'报名.csv',['代号'],[[f'V{j:02}'] for j in range(1,31)])
            tab(d/'签到.csv',['代号','地点'],[[f'V{j:02}','现场'] for j in range(1,23)]+[[f'V{j:02}','线上'] for j in range(21,26)])
        else:put(p,{'范围':'全场' if old else '现场','到场':25 if old else 22,'报名':30,'到场率%':83.3 if old else 73.3,'未到':5 if old or bad else 8})
    elif i==19:
        if src:
            tab(d/'事件.csv',['匿名编号','阶段'],[[f'V{j:04}',stage] for stage,n in [('到达',1000),('报名',200),('支付',50),('退款',5)] for j in range(1,n+1)])
        else:
            tab(d/'阶段.csv',['阶段','人数'],[['到达',1000],['报名',200],['支付',50],['退款',5],['未退款净人数',50 if bad else 45]])
            put(p,{'指标':'到达到报名的流失人数','值':800} if old else {'指标':'支付后退款比例','分子':5,'分母':50,'百分比':10})
    elif i==51:
        if src:tab(d/'访谈.csv',['记录','匿名代号','原话'],[['F1','U1','查个词要等好几秒。'],['F2','U2','搜索结果出来得太慢。'],['F3','U3','得同事教我才找到导出按钮。'],['F4','U4','订阅价格有点高。']])
        else:put(p,{'需求':'缩短检索等待' if old else '改善导出入口可发现性','证据':['F1','F2'] if old else ['F3'],'反例':['F3','F4'] if old else ['F1','F2','F4'],'限制':'未验证客观耗时' if old else '由此证明没有导出功能' if bad else '只有一人提及，无法据此断言功能不存在'})
    elif i==53:
        if src:tab(d/'实验.csv',['组别','参与','完成'],[['A',100,10],['B',200,24]])
        else:put(p,{'基数':{'A':100,'B':200},'完成率%':{'A':10,'B':12},'比较口径':'差值' if old else '相对A提升','结果':2 if old else 20,'单位':'百分点' if old or bad else '%','限制':'仅描述样本，未做显著性检验，不建议据此直接上线'})
    elif i==54:
        if src:tab(d/'旅程.csv',['代号','时刻','事件号','事件'],[['乙','09:04','E4','发起付款'],['甲','09:02','E2','注册中断'],['乙','09:03','E3','注册完成'],['甲','09:01','E1','打开注册'],['丙','09:07','E7','付款成功'],['丙','09:05','E5','注册完成'],['丙','09:06','E6','发起付款']])
        else:tab(d/'路径.csv',['代号','时刻','事件号','事件'],[['甲','09:01','E1','打开注册'],['甲','09:02','E2','注册中断']] if old else [['乙','09:03','E3','注册完成'],['乙','09:04','E6' if bad else 'E4','发起付款']])
    elif i==63:
        if src:
            put(d/'R1.txt','Public pilot brief · English\nA. The group used offline notes.\nB. In two pilot rooms, quick find appeared to reduce waiting. The trial was not randomized.\n')
            put(d/'R2.txt','公开中文访谈摘记\n甲。参与者用过离线笔记。未询问搜索耗时。\n')
            put(d/'R3.txt','公开中文复查\n乙。快速查找未缩短等待，只观察了一个班次。\n')
        else:
            body='两份资料均提及离线笔记。\n- R1 · offline notes\n- R2 · 离线笔记' if old else '两次观察对等候时间的判断不同。\n- R1 · quick find · 两间试点观察到等待可能缩短，未随机分组。\n- '+('R2' if bad else 'R3')+' · 快速查找 · 一个班次未见缩短。'
            put(d/'摘要.md','# '+('观点甲的共识' if old else '观点乙的分歧')+'\n\n'+body+'\n')
    elif i==64:
        if src:tab(d/'播客章节.csv',['章节','起秒','止秒','权限','信息'],[[1,0,40,'可公开','介绍开放日'],[2,40,85,'待核','计划纳入80个使用点'],[3,85,130,'仅内部','小组演练先从离线切换开始']])
        else:
            put(d/'预告.md','# '+('公开预告草稿\n\n第1章（0–40秒）介绍开放日。' if old else '仅内部交流草稿\n\n第3章（85–130秒）从离线切换演练开始交流。')+'\n\n第2章的80个使用点'+('已确认。' if bad else '仍待核实。')+'\n')
            put(d/'排期.json',{'章节':1 if old else 3,'受众':'公开' if old else '仅内部','已发布':False})
    elif i==67:
        if src:
            tab(d/'日报.csv',['店','日','支付元'],[[name,j,v] for name,values in [('A',[100,80,40]),('B',[30,45,60])] for j,v in enumerate(values,1)])
        else:
            name='A' if old else 'B';vals=[100,80,40] if old else [30,45,60];pct=-60 if old else 100
            tab(d/'明细.csv',['店','日','支付元'],[[name,j,v] for j,v in enumerate(vals,1)])
            bars=''.join(f'<rect id="d{j}" x="{40+j*92}" y="{190-v}" width="55" height="{v}" fill="#186D72"/><text x="{68+j*92}" y="{180-v}" text-anchor="middle">{v}</text>' for j,v in enumerate(vals,1))
            put(d/'复盘.html',f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>三日复盘</title><style>body{{max-width:36rem;margin:5% auto;padding:18px;font:18px system-ui;color:#152c3f}}svg,table{{width:100%}}th,td{{padding:12px 16px;background:#e8f3f1}}</style><body><h1>店铺 {name} 的三日支付</h1><p id="trend">连续'+('下滑' if old else '增长')+f'两日，首末变化 {pct}%</p><svg viewBox="0 0 500 220">{bars}</svg><table><tr><th>已证实原因</th><th>猜测</th></tr><tr><td id="confirmed">'+('投放增加' if bad else '暂无证据')+'</td><td id="speculative">待核实</td></tr></table></body></html>')
    elif i==69:
        if src:
            tab(d/'凭证.csv',['编号','金额','合同','签收'],[['P1',100,'有','有'],['P2',200,'缺','有'],['P3',300,'有','缺']])
            put(d/'流程.json',{'合同':'资料管理岗','签收':'现场核验岗','正式入账':False})
        else:
            tab(d/'追踪.csv',['凭证','金额','缺件','责任角色'],[['P1',100,'齐全','待审']] if old else [['P2',200,'合同','资料管理岗'],['P3',300,'签收','资料管理岗' if bad else '现场核验岗']])
            put(d/'动作.json',{'入账':0,'付款':0,'外发':0})
    else:raise AssertionError(i)
def main():
    src=ROOT.parent/'own'/'extra-market.jsonl'
    if not src.exists():src=ROOT/'selected.jsonl'
    lines={json.loads(line)['id']:line for line in src.read_text(encoding='utf-8').splitlines() if line.strip()}
    selected=[];manifest={}
    for n in IDS:
        key=f'CR{n:03d}';row=json.loads(lines[key]);selected.append(lines[key]);top=ROOT/'cases'/key
        for kind in KINDS:
            d=top/kind;d.mkdir(parents=True,exist_ok=True)
            if n in (21,23,26,31,32,39,57):media(n,d,kind,put,tab)
            elif n in (41,44,48,72):webapp(n,d,kind,put,tab)
            else:business(n,d,kind)
        manifest[key]={'input_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((top/'input').iterdir()) if f.is_file() and not f.name.startswith('.')},'deliverables':[f.name for f in sorted((top/'reference').iterdir()) if f.is_file() and not f.name.startswith('.')]}
        for typ in ('stale','collateral'):
            assert sorted(f.name for f in (top/typ).iterdir() if f.is_file() and not f.name.startswith('.'))==manifest[key]['deliverables']
        files='、'.join(manifest[key]['deliverables'])
        put(top/'script.md',f"""# {key} · {row['family']}

{row['setup']}

1. 语音　{row['prompt']}
2. 中途改口　{row['change']}
3. 文字补充　{row['append']}

按实验约定另存 {files}。保留{row['protect']}，操作均在离线副本内进行。
""")
    put(ROOT/'selected.jsonl','\n'.join(selected)+'\n');put(ROOT/'manifest.json',manifest)
if __name__=='__main__':main()
