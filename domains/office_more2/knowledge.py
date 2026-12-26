from core import *
from html.parser import HTMLParser
def lookup(s):
    row=next(x for x in s['文档'] if x[1]==s['空间'])
    return {'文档':row[0],'动作':row[2],'定位':s['根路径']+row[0]+'#'+row[3]}
structured('WK052',{'空间':'内容组','根路径':'local://wiki/','文档':[['U2','终端组','初始化客户端','init'],['U5','内容组','新建栏目稿','draft']]},
 {'文档':'U5','动作':'新建栏目稿','定位':'local://wiki/U5#draft'},{'文档':'U2','动作':'初始化客户端','定位':'local://wiki/U2#init'},lookup,'同名项目的空间、动作和小节链接')
table('WK053',{'网况':'断网','规则':[['P1','在线','服务台选故障类别'],['X3','断网','纸本登记'],['X4','恢复','服务台补录']]},'步骤 规则号 动作',
 [[1,'X3','纸本登记'],[2,'X4','服务台补录']],[[1,'P1','服务台选故障类别']],
 lambda s:[[i+1,r[0],r[2]] for i,r in enumerate([x for x in s['规则']if x[1]in ([s['网况'],'恢复']if s['网况']=='断网' else ['在线'])])],'按网络状态选用例外条款及恢复步骤','仅验两行操作卡，现场网络与书面补录均未执行。')
table('WK055',{'目录':[[2,'资格','认证成员'],[4,'范围','试点空间'],[9,'入口','工具栏离线包'],[13,'到期','重新申请']],'关心':['资格','入口','到期']},'主题 条款 节号',
 [['资格','认证成员',2],['入口','工具栏离线包',9],['到期','重新申请',13]],[['入口','工具栏离线包',9]],
 lambda s:[[topic,value,n]for n,topic,value in s['目录']if topic in s['关心']],'跨章节筛选、动作和章节来源')
table('WK056',{'原词':'同步窗','词表':{'同步窗':['离线合并期']},'标题':[['A','文章','同步窗'],['B','文章','离线合并期'],['C','截图','同步窗口']]},'文档 命中方式',
 [['A','原词'],['B','同义词']],[['A','原词'],['C','原词']],lambda s:[[i,'原词'if label==s['原词']else'同义词']for i,typ,label in s['标题'] if typ=='文章'and label in [s['原词']]+s['词表'][s['原词']]],'同义词展开和文档类型过滤')
def sources(s):
    live={id:base+'#'+anchor for id,base,anchor,status in s['来源']if status=='现行'}
    return {'公开链接':live,'内部排除':{id:status for id,_,_,status in s['来源']if id not in live}}
structured('WK057',{'来源':[['M7','local://wiki/M7','first','现行'],['M9','local://wiki/M9','first','已撤回']]},
 {'公开链接':{'M7':'local://wiki/M7#first'},'内部排除':{'M9':'已撤回'}},{'公开链接':{'M9':'local://wiki/M9#first'},'内部排除':{}},sources,'有效锚点和撤回项分离','只验证发布前链接计划，真实服务的可达性另核。','按来源编号映射目标地址或排除原因。')
def exams():
    src=[['Q1','如何登录','使用测试口令','1.1'],['Q2','如何同步','点击云朵图标','2.4'],['Q3','如何安全退出','从头像菜单退出','3.2']]
    h='题号 问题 答案 节号'
    return {'guide.csv':tab(h,src)}, {'student.csv':tab('题号 问题',[r[:2]for r in src]),'teacher.csv':tab(h,src)}, {'student.csv':tab(h,src),'teacher.csv':tab(h,src)}
def exam_check(i,o):
    raw=readtab(i['guide.csv']);student=readtab(o['student.csv']);teacher=readtab(o['teacher.csv'])
    return {'学员卷与答案分开':student==[r[:2]for r in raw],'讲师答案与节号':teacher==raw,'无答案残留':all(row[2]not in o['student.csv'].decode('utf-8-sig')for row in raw)}
register('WK058','题号映射、答案隔离和教师证据列','交 student.csv 和 teacher.csv。学员卷列题号、问题，教师卷另加答案、节号。沿用手册原题顺序。','题目的教学质量和发布权限另行核验。',exam_check,exams,'双文件隔离','student.csv')
def mistakes(s):
    errors=defaultdict(list)
    for id,unit,correct in s['记录']:
        if not correct:errors[unit].append(id)
    return [[name,'|'.join(errors[name]),s['索引'][name]]for name in sorted(errors,key=lambda n:-len(errors[n]))]
table('WK059',{'记录':[['T1','检索',True],['T2','权限',False],['T3','权限',False],['T4','导出',False]],'索引':{'检索':'#a','权限':'#b','导出':'#c'},'题号分隔符':'|'},'主题 题号锚点 章节链接',
 [['权限','T2|T3','#b'],['导出','T4','#c']],[['权限','T2','#b'],['权限','T3','#b'],['导出','T4','#c']],mistakes,'错题聚合并按频次排序')
def topo(s):
    req=s['终点'];out=[]
    while req:
        prev,skill=s['依赖'][req];out.insert(0,[req,skill]);req=prev
    return out
table('WK060',{'终点':'V','依赖':{'E':['U','修改正文'],'U':['','打开文档'],'V':['U','核对修订']}},'课程 能力目标',[['U','打开文档'],['V','核对修订']],[['U','打开文档'],['E','修改正文']],topo,'按岗位依赖链还原阅读顺序')
def release(s):
    pilot=next(v for v in s['记录']if v[1]=='通告');base=next(v for v in s['记录']if v[1]=='手册')
    return {'适用上限':pilot[3]if s['环境']==pilot[2]else base[3],'试点范围':pilot[2],'引用':[base[0],pilot[0]]}
structured('WK061',{'环境':'正式','记录':[['C1','群聊','未标',200],['H1','手册','正式',100],['R1','通告','测试空间',200]]},
 {'适用上限':100,'试点范围':'测试空间','引用':['H1','R1']},{'适用上限':200,'试点范围':'正式','引用':['C1']},release,'灰度范围与两份权威依据',hint='引用按手册、通告顺序列编号。')
def migration(s):
    return {'可迁':[x for x,scope,ok in s['页面']if ok and scope=='全员'],'不可迁':{x:('过期'if not ok else '受限')for x,scope,ok in s['页面']if not(ok and scope=='全员')},'执行数':0}
structured('WK062',{'页面':[['A','全员',1],['B','项目',1],['C','全员',0]],'目标':'全员','计划模式':True},
 {'可迁':['A'],'不可迁':{'B':'受限','C':'过期'},'执行数':0},{'可迁':['A','B'],'不可迁':{'C':'过期'},'执行数':0},migration,'按有效性和受众计算迁移计划',hint='不可迁按页编号映射受限或过期。')
def learn(s):
    v1,v2=s['旧'],s['新'];idx=next(j for j,n in enumerate(v2)if n not in v1)
    return {'新增':v2[idx],'上一步':v2[idx-1],'下一步':v2[idx+1],'改名':{s['入口'][0]:s['入口'][1]}}
structured('WK063',{'旧':['登录','选择空间'],'新':['登录','设备确认','选择空间'],'入口':['收藏','常用']},
 {'新增':'设备确认','上一步':'登录','下一步':'选择空间','改名':{'收藏':'常用'}},{'新增':'常用','上一步':'登录','下一步':'选择空间','改名':{}},learn,'用序列差异和别名表区分新步骤与改名')
structured('WK064',{'站内链接':[['L1',200,'#valid'],['L2',301,'#new-anchor'],['L3',403,None]]},
 {'建议修复':{'L2':'#new-anchor'},'访问受限':['L3']},{'建议修复':{'L2':'#new-anchor','L3':None},'访问受限':[]},lambda s:{'建议修复':{k:to for k,code,to in s['站内链接']if code==301 and to},'访问受限':[k for k,code,to in s['站内链接']if code==403]},'迁移与访问受限两类链接分别处理',hint='建议修复为旧编号到新锚点的映射，访问受限为链接编号列表。')
table('WK065',{'常规':['周四','#manual'],'特批':{'第18周':['周三','#minute']},'本周':'第18周','下周':'第19周'},'周期 日期 依据',
 [['第18周','周三','#minute'],['第19周','周四','#manual']],[['第18周','周三','#minute'],['第19周','周三','#minute']],lambda s:[[s[key]]+s['特批'].get(s[key],s['常规']) for key in ('本周','下周')],'只在例外周应用特批并复算后续一周','下周数据用于验证例外没有外溢。真实排程未操作。')
class Links(HTMLParser):
    def __init__(self,source):
        super().__init__();self.links=[];self.active=False;self.feed(source.decode())
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.links.append(dict(attrs).get('href'))
        if tag in ('script','iframe','form'):self.active=True
def package(k,files,allowed,manifest=False):
    def generate():
        inp={name:txt.encode()for name,txt in files.items()}
        inp['access.json']=js({'允许':allowed,'版本':{name:'v'+str(i+1)for i,name in enumerate(files)}})
        def version(items):
            inside={n:inp[n]for n in items}
            if manifest:inside['清单.csv']=tab('文件 版本',[[name,strict(inp['access.json'])['版本'][name]]for name in items])
            else:inside['index.html']=('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>学习资料</title><h1>入门资料</h1>'+''.join(f'<p><a href="{n}">{n}</a></p>'for n in items)+'</html>').encode()
            return {'bundle.zip':archive(inside)}
        return inp,version(allowed),version([x for x in files if x not in allowed]+allowed[:1])
    def check(inp,out):
        store=members(out['bundle.zip']);policy=strict(inp['access.json']);names=policy['允许'];index='清单.csv'if manifest else'index.html'
        valid={'范围且无多余附件':set(store)==set(names+[index]),'逐文件摘要':all(store.get(x)==inp[x]for x in names)}
        if manifest:valid['版本清单']=readtab(store[index])==[[x,policy['版本'][x]]for x in names]
        else:
            parser=Links(store[index]);valid['可相对寻址']=not parser.active and sorted(parser.links)==sorted(names) and all(x in store for x in parser.links)
        return valid
    register(k,'实际归档包文件集合、字节摘要和索引','交 bundle.zip，文件平铺，包含'+('清单.csv，列为文件、版本。'if manifest else'index.html，全部使用包内相对链接。'),'实际阅读体验与包外权限仍需复核。',check,generate,'ZIP 文件集合','bundle.zip')
package('WK066',{'guide.txt':'先下载练习，再按章节打开。','practice.csv':'样本,数量\nA,13\n','answers.txt':'答案仅限讲师。','review.txt':'内部纠错记录。'},['guide.txt','practice.csv'])
package('CR058',{'unit-1.txt':'第一单元。','unit-2.csv':'章节,练习\n二,复述流程\n','teacher.txt':'练习一加一的答案为二。','student.txt':'练习一加一。'},['unit-1.txt','unit-2.csv','teacher.txt'],True)
def email68(s,r):
    m=r['draft.eml'];sentences=re.split('。|？',m['body'])
    return {'收件与线程':m['to']==['desk@example.invalid']and m['reply']=='<M3@example.invalid>','已知信息在前':len(sentences)>=2 and all(w in sentences[0] for w in ('东门','九点')),'只追问材料':len(sentences)>=2 and '材料'in sentences[1]and not any(w in sentences[1]for w in ('入口','几点'))}
mailtask('WK068',{'消息':[['M1','入口、时间和准备材料是什么？'],['M2','从东门进入。'],['M3','上午九点开始。']],'收件':'desk','寄件':'self'},
 {'draft.eml':['self','desk','跟进','已收到东门和九点的安排。请问还要准备哪些材料？','M3']},{'draft.eml':['self','desk','跟进','入口在东门。请问几点开始、带哪些材料？','M2']},email68,'回复上下文、已答事实和追问范围','检查限定词与问句分隔，礼貌、表达及正文事实的完整性另审。')
def email72(s,r):
    m=r['draft.eml'];free=next(x for x in s['空闲']if x>=s['提议'] and x not in s['占用'])
    return {'回复最新邮件':m['reply']=='<R2@example.invalid>' and m['to']==['organizer@example.invalid'],'紧邻空闲':str(free)+'点'in m['body'] and '周三'in m['body'],'建议而非确认':'建议'in m['body'] and '现场会'not in m['body'] and '确定参会'not in m['body']}
mailtask('WK072',{'约定':'用阿拉伯数字写小时，回复组织者最新邮件R2，不能附邀请。','组织者':'organizer','旧时间':'周二10点','提议':14,'星期':'周三','占用':[14],'空闲':[11,15,16]},
 {'draft.eml':['self','organizer','调整评审时间','建议安排在周三15点，您看是否方便？','R2']},{'draft.eml':['self','organizer','确认评审','周二10点确定参会。','R1']},email72,'读取冲突时段并核实未发提议','非标准中文时间表达和多时区情形需另审。')
def calendar():
    items=[['10','必到','内部评审'],['11','可选','共享交流'],['12','私人','个人占位']]
    def make(selected):
        rows=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Local//Busy//EN']
        for h in selected:rows+=['BEGIN:VEVENT',f'UID:busy-{h}@example.invalid','DTSTAMP:20270401T080000Z','DTSTART:20270401T'+h+'0000','DTEND:20270401T'+str(int(h)+1)+'0000','SUMMARY:忙碌','END:VEVENT']
        return {'busy.ics':('\r\n'.join(rows+['END:VCALENDAR'])+'\r\n').encode()}
    return {'events.csv':tab('开始小时 性质 标题',items)},make(['10','12']),make(['10','11'])
def calendarcheck(s,v):
    rows=readtab(s['events.csv']);expect=[r[0]for r in rows if r[1]!='可选'];data=v['busy.ics'].decode();events=re.findall('BEGIN:VEVENT(.*?)END:VEVENT',data,re.S)
    return {'忙闲集合':sorted(re.findall('DTSTART:20270401T(\\d\\d)0000',data))==expect,'完整时段':len(events)==len(expect) and all(f'DTEND:20270401T{int(h)+1}0000'in block for h,block in zip(expect,events)),'隐私边界':all(r[2]not in data for r in rows)and data.count('SUMMARY:忙碌')==len(expect)and not re.search(r'ATTENDEE|LOCATION|DESCRIPTION',data)}
register('WK080','日历忙闲集合和可见范围','提交 busy.ics。测试日期为2027年4月1日，每项一小时，忙闲摘要固定为忙碌。','个人日历实际共享权限与远程同步未执行。',calendarcheck,calendar,'ICS 忙闲块','busy.ics')
