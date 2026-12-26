from core import *
def roomcheck(s,r):
    meetings=s['会议'];slots=r['分配']
    events=sorted((t,d)for x,start,end in meetings for t,d in [(start,1),(end,-1)])
    concurrent=peak=0
    for _,delta in events:concurrent+=delta;peak=max(peak,concurrent)
    no_conflict=all(slots[x]!=slots[y]or end<=b or e<=start for x,start,end in meetings for y,b,e in meetings if x!=y)
    return {'最少房间数':r['间数']==peak==len(set(slots.values())),'没有遗漏':set(slots)=={m[0]for m in meetings},'同一房间无重叠':no_conflict}
report('OF002',{'会议':[['甲',540,600],['乙',570,630],['丙',600,660],['丁',585,615]],'单位':'午夜后分钟，丁为暂定，结束时立即可用'},
 {'间数':3,'分配':{'甲':'P1','乙':'P2','丙':'P1','丁':'P3'}},{'间数':2,'分配':{'甲':'P1','乙':'P2','丙':'P1','丁':'P2'}},
 roomcheck,'区间扫描求峰值并验证任意合法房号方案','分配为会议名到房间编号的映射。','未在真实场地预订。','区间可行性')
table('OF005',{'证据':[['M1','09:00','纪要','小许'],['G9','16:00','确认人','小孙'],['G10','16:10','旁听者建议','小方']],'截止':'周五'},'工作 负责人 依据时刻 截止',
 [['联调','小孙','16:00','周五']],[['联调','小许','09:00','周五']],lambda s:[['联调',row[3],row[1],s['截止']]for row in [max((v for v in s['证据']if v[2]=='确认人'),key=lambda r:r[1])]],'有权确认人的最新记录优先')
def docpackage():
    files={'说明.txt':'离线演练资料包。'.encode(),'报价.csv':tab('编号 元',[['R1',890]]),'演示.txt':'外部产品演示。'.encode()}
    def pack(names):
        items={f:files[f]for f in names}
        items['清单.csv']=tab('文件 字节',[[f,len(files[f])]for f in names])
        return {'delivery.zip':archive(items)}
    return {**files,'rules.json':js({'客户':['说明.txt','演示.txt'],'财务':['说明.txt','报价.csv']})},pack(['说明.txt','报价.csv']),pack(['说明.txt','演示.txt'])
def auditpackage(s,r):
    z=members(r['delivery.zip']);refs=strict(s['rules.json'])['财务']
    return {'文件白名单':set(z)==set(refs+['清单.csv']),'原始材料未改':all(z.get(n)==s[n]for n in refs),'清单按字节核对':csvrows(readtab(z['清单.csv']),[[n,len(s[n])]for n in refs],False)}
register('OF007','读回实际 ZIP 的白名单、摘要和字节数','交 delivery.zip，含清单.csv，列为文件、字节，业务原件保留原名并平铺。','真实共享权限与投递未执行。',auditpackage,docpackage,'ZIP 文件集合','delivery.zip')
table('OF009',{'客户':[['海棠科技','华东','C17','04-03'],['海棠科技','华南','C41','04-08']]},'回访日 账户',[['04-08','C41']],[['04-03','C17']],lambda s:[[day,id]for name,region,id,day in s['客户']if name=='海棠科技'and region=='华南'],'同名客户双重筛选')
table('OF010',{'邮件':[['M9',1,'试用确认'],['M9',3,'验收回执'],['M9',5,'签约计划'],['M8',3,'试用确认']],'词典':{'试用确认':'试用中','验收回执':'待报价'},'截止':3},'商机 阶段 邮件主题',
 [['M9','待报价','验收回执']],[['M9','试用中','试用确认']],lambda s:[[row[0],s['词典'][row[2]],row[2]] for row in [max((x for x in s['邮件']if x[0]=='M9' and x[1]<=s['截止'] and x[2]in s['词典']),key=lambda v:v[1])]],'时点截断和状态词典查证')
def ticket(s,v):
    row=s['来信'][-1];reason=v['说明']
    return {'目录命中':v['队列']==s['目录'][row['类型']],'证据':v['依据']==row['编号'],'一句概述':row['类型']in reason and reason.count('。')==1 and all(x['原文'] not in reason for x in s['来信']),'仅草稿':not v['正式派发']}
report('OF011',{'来信':[{'类型':'访问','编号':'F11','原文':'昨天开始我就一直无法登录工作台。'},{'类型':'导出','编号':'F12','原文':'已经能登录了，但是点击导出却没有任何结果。'}],'目录':{'访问':'身份组','导出':'报表组'}},
 {'队列':'报表组','依据':'F12','说明':'导出功能异常。','正式派发':False},{'队列':'身份组','依据':'F11','说明':'访问功能异常。','正式派发':False},ticket,
 '分派队列、最新故障证据与最少披露','说明以句号结尾并包含故障类型，依据写消息编号。','实际客服用语是否准确充分仍需复核。')
def process():
    src={'设备':4600,'安装':700,'复核阈值':5000}
    def draw(cost):
        g='<svg xmlns="http://www.w3.org/2000/svg" width="560" height="190"><rect width="560" height="190" rx="12" fill="#EDF3F2"/><text id="amount" x="32" y="43" font-size="20">金额 '+str(cost)+' 元</text><rect x="32" y="70" width="168" height="74" fill="#124A64"/><text id="step1" x="90" y="114" font-size="19" fill="#fff">组长</text>'
        if cost>5000:g+='<path id="flow" d="M200 107H318L303 97M318 107L303 117" fill="none" stroke="#046057" stroke-width="3"/><rect x="330" y="70" width="192" height="74" fill="#126B61"/><text id="step2" x="372" y="114" font-size="19" fill="#fff">部门经理</text>'
        return {'steps.svg':(g+'</svg>').encode()}
    return {'request.json':js(src)},draw(5300),draw(4600)
def mapcheck(s,r):
    src=strict(s['request.json']);total=src['设备']+src['安装'];root=xml(r['steps.svg']);items={v.get('id'):v for v in root}
    return {'金额一致':str(total)in items['amount'].text,'顺序与次数':[x.text for x in root if x.get('id','').startswith('step')]==['组长']+(['部门经理']if total>src['复核阈值']else[]),'两个节点与连接线':items.get('flow')is not None and float(items['step1'].get('x'))<float(items['step2'].get('x'))}
register('OF014','重新计算合计及审批路径，解析 SVG 节点','交 steps.svg，用 amount、step1、step2 和 flow 标记金额、审核节点和路径。','仅验证节点与连接结构，不发起实际审批。',mapcheck,process,'原生 SVG','steps.svg')
table('OF032',{'转写':[[38,'齐悦','提议','周二'],[396,'主持人','决议','周四']]},'性质 日期 起秒 发言人',
 [['决议','周四',396,'主持人']],[['提议','周二',38,'齐悦']],lambda s:[[kind,day,tm,name]for tm,name,kind,day in s['转写']if kind=='决议'],'按决议状态而非首次日期筛选')
def clean(s,r):
    picked={id:body for id,body in s['评论']if '难洗'in body}
    return {'独立反馈':Counter(r['编号'])==Counter(picked.keys()),'原句可追溯':r['证据号']in picked and r['摘录']in picked[r['证据号']] and '难洗'in r['摘录'],'不含用户信息':not any(x in r['摘录']for x in ['@','电话','手机号'])}
report('CR006',{'评论':[['M1','杯盖漏水'],['M2','杯盖漏水'],['M3','杯盖漏水，杯底难洗'],['M4','杯底难洗，杯盖漏水'],['M5','杯底难洗']]},
 {'编号':['M3','M4','M5'],'证据号':'M5','摘录':'杯底难洗'},{'编号':['M1','M2','M3','M4'],'证据号':'M1','摘录':'杯盖漏水'},clean,
 '多标签归类、反馈去重与匿名证据回指','编号列反馈号数组。','仅验证已知词、出处和显式隐私标记，不判断一般语义或完整匿名化。')
def copy_limits(s,r):
    t=r['文案']
    return {'短信渠道':r['渠道']=='短信','字符与样品尾标':t.endswith(s['尾标'])and len(t)<=s['上限']['短信'],'重量信息':'200克'in t or '二百克'in t,'未用无依据承诺':not any(x in t for x in s['未核词'])}
report('CR014',{'尾标':'（样品）','上限':{'短信':40,'站内':18},'已核':['二百克','八小时'],'未核词':['永不','保证','最轻']},
 {'渠道':'短信','文案':'随身带走一份轻便，机身仅二百克。（样品）'},{'渠道':'短信','文案':'八小时续航，保证永不断电。'},copy_limits,
 '按可见字数、样品标记和重量事实审查','文案为单行文字。','仅检查指定字符、事实词和有限禁用词，文案质量和潜在误导必须人审。')
table('CR016',{'记录':[['F1','A','卡顿','体验群'],['F2','A','卡顿','体验群'],['F3','A','询价','活动页'],['F4','B','询价','论坛']]},'编号 类型 来源',
 [['F3','询价','活动页']],[['F3','询价','活动页'],['F4','询价','论坛']],lambda s:[[id,issue,src]for id,brand,issue,src in s['记录']if brand=='A'and issue=='询价'],'过滤同名异品牌和非目标反馈')
table('CR018',{'素材':[['一','A','A18','对外'],['二','B','B18','内测']],'标记':'尚无对外许可的编号留空，范围差异写入缺口。'},'草稿 素材 对外授权编号 缺口',
 [['二','B','','内测']],[['二','B','B18','内测']],lambda s:[[k,asset,'',scope]for k,asset,ref,scope in s['素材']if scope!='对外'],'原始素材与许可范围关联')
def bilingual(s,r):
    rows=r['句对'];ja=[x[1]for x in rows];return {'原句对齐':[x[0]for x in rows]==s['原句'],'两条日文':len(ja)==2 and all(re.search('[ぁ-ゟァ-ヿ]',x)and x.endswith('。')for x in ja),'保留品牌和日期':'Luna'in ja[0]and any(v in ja[0]for v in ['2月3日','二月三日'])}
report('CR020',{'原句':['Luna 体验日将于二月三日开放。','请在入口领取导览图。']},
 {'句对':[['Luna 体验日将于二月三日开放。','Luna の体験イベントは2月3日に開催されます。'],['请在入口领取导览图。','入口で案内図をお受け取りください。']]},
 {'句对':[['Luna 体验日将于二月三日开放。','Open on February 3.'],['请在入口领取导览图。','Collect your guide.']]},bilingual,
 '对照条目、专名、日期与目标语文字范围','句对为两行原句与译文的二维数组。','字符规则无法判断翻译是否准确自然，译审需独立进行。')
def nodes(s):
    todo=['订单'];res=[]
    while todo:
        x=todo.pop(0);node=next(r for r in s['控件']if r[0]==x)
        res.append([x,node[2],s['版号']]);todo.extend(r[0]for r in s['控件'] if r[1]==x)
    return res
table('CR049',{'版号':'U4','控件':[['首页','','home'],['订单','','orders'],['消息','','messages'],['设置','','settings_unauthorized'],['订单详情','订单','detail'],['配送信息','订单详情','shipping']]},
 '页面 控件 版本',[['订单','orders','U4'],['订单详情','detail','U4'],['配送信息','shipping','U4']],[['订单','orders','U4'],['设置','settings_unauthorized','U4']],nodes,'从给定样机关系恢复可达子树','只复核结构与控件证据，未访问真实产品或测试未授权页面。')
def concurrency(s,r):
    def apply(local,remote,confirmed):
        if local!=remote and r['冲突需确认']and not confirmed:return '拒绝并重新确认'
        return '允许'
    return {'联网版本冲突':apply(2,3,False)=='拒绝并重新确认','同版可继续':apply(3,3,False)=='允许','失败用例':r['失败示例']==[s['客户端'],s['服务端'],'拒绝并重新确认'],'不覆盖新内容':r['未确认写入次数']==0}
report('CR055',{'客户端':2,'服务端':3,'状态':'联网','策略':'遇到同一记录的旧版本先拒绝并重新确认'},
 {'冲突需确认':True,'失败示例':[2,3,'拒绝并重新确认'],'未确认写入次数':0},{'冲突需确认':False,'失败示例':[2,3,'允许'],'未确认写入次数':1},concurrency,
 '重放新旧版本差异和失败样例','失败示例为客户端版、服务端版、预期结果。','不操作真实数据库，冲突对话与失败恢复需人工检查。','并发规则模拟')
def summary(s,r):
    return {'限定受众':r['受众']=='内部','数据与页码':sorted(r['数据'])==sorted([[v,s['版本'],p]for p,v in s['正文']]),'不含未提供数值':all(x[0]in [j[1]for j in s['正文']] for x in r['数据'])}
report('CR059',{'版本':'V3','正文':[[2,'体验60次'],[4,'回收48份'],[6,'访谈7场']],'内部附页':'价格另议'},
 {'受众':'内部','数据':[['体验60次','V3',2],['回收48份','V3',4],['访谈7场','V3',6]]},{'受众':'客户','数据':[['体验60次','V3',4]]},summary,
 '白皮书版号、数据和页码构成的证据清单','每项数据为原始数据条目、版本、页码。','只验证摘要的事实底稿和受众标识，摘要质量、字数及原件分发另核。')
def alttext(s,r):
    return {'产品差异':r['杯']!=r['壶']and all(all(t in r[id] for t in facts)for id,facts in s['资料'].items()),'装饰图空描述':r['分隔图']==''}
report('CR061',{'资料':{'杯':['蓝色','随行杯'],'壶':['白色','保温壶']},'装饰':'分隔图'},
 {'杯':'蓝色随行杯，细长杯身。','壶':'白色保温壶，带壶盖。','分隔图':''},{'杯':'水杯','壶':'水杯','分隔图':'分隔装饰线'},alttext,
 '核对每个图位的对象名、色款和装饰图空描述','按图位逐项填写替代文字。','不检查图像级事实、读屏软件兼容性和描述质量。')
