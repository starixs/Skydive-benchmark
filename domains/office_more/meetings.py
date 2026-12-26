from runbook import *

def fixtures(k):
    m=Material();t=m.table
    if k=='WK002':
        t('轨道 起秒 止秒 说话人 发言',[['A',12,20,'甲通道','本周先测入口'],['B',27,39,'唐工','我来准备样本'],['A',42,58,'甲通道','图示仍用旧稿'],['A',74,89,'甲通道','新版本已同步'],['B',91,103,'唐工','测试环境已清好'],['A',112,124,'甲通道','请再过一遍']], 'transcript.csv')
        t('通道 起秒 发言人',[['A',0,'孙工'],['A',73,'叶工'],['B',0,'唐工']],'mic-log.csv')
    elif k=='WK003':
        t('段号 起秒 止秒 主题 决议',[['M1',120,240,'离线模式','缓存最近十篇'],['M2',300,360,'内部分工','交接排班'],['M3',540,660,'同步冲突','写入前提示选择版本'],['M4',1140,1260,'离线模式','断网时只读']],'segments.csv')
    elif k=='WK004':
        t('秒数 发言人 性质 数量 单位',[[120,'主持人','初报',4,'城市'],[126,'旁听人','提议',5,'城市'],[128,'主持人','更正',4,'站点']],'utterances.csv')
        t('站号 城市',[['A','东城'],['B','东城'],['C','南城'],['D','北城']],'sites.csv')
    elif k=='WK006':
        m.put('board.sqlite',database({'cards':('id title body evidence status',[('T7','导入规范','整理初稿','','进行中'),('T8','格式检查','保留图例','','冻结')]),'history':('id card body',[('H1','T7','上周已核过流程'),('H2','T7','附件保留旧稿.txt')])}))
        t('发言号 标题 本周事项',[['U7','导入规范','补充字段顺序'],['U8','迁移示例','增加离线迁移实例']],'remarks.csv')
    elif k=='WK008':
        t('图号 任务 人员 期限',[['图3','改图例','陈宁','周三'],['图3','核对原始数据','章遥','周三']],'actions.csv')
        m.data({'主任务':'修图3','小组':'制图组','已存在依赖':[['T1','T2']]},'board.json')
    elif k=='WK012':
        t('编号 议题 状态',[['A1','命名','已定'],['A2','同步','待试验结果'],['A3','缓存','未讨论']],'agenda.csv')
        m.put('next.ics',calendar([('agenda-next','后续议题','20270415T090000','20270415T100000',[],None)]))
    elif k=='WK013':
        t('时间 事件号 环节 关联问题 动作',[['10:00','Q1','会中','Q1','提问'],['10:06','M1','会中','Q1','答复'],['10:12','Q2','会中','Q2','提问'],['10:22','Q3','会中','Q3','提问'],['11:12','M4','会后','Q3','收到'],['11:30','M5','会后','Q2','答复']],'messages.csv')
    elif k=='WK015':
        t('名称 起点分钟 止点分钟',[['背景',0,5],['方法',5,17],['案例',17,27],['答疑',27,30]],'chapters.csv')
    elif k=='WK017':
        t('会次 签字编号 状态 决定',[[2,'J2','已签','扩大至两个园区'],[3,'J3','已签','因网络问题暂停扩围'],[1,'J1','已签','门店试行'],[3,'','提议','永久取消']],'minutes.csv')
    elif k=='WK018':
        t('轨道 起秒 止秒',[['主持人',0,60],['嘉宾',60,150],['主持人',120,210],['嘉宾',230,350]],'tracks.csv')
    elif k=='WK023':
        t('编号 名称 点数 强制 原因',[['A','登录',3,'是',''],['B','同步',5,'否','等待接口'],['C','搜索',4,'否','与同步互斥']],'pool.csv')
        m.data({'容量':8,'互斥':['B','C']},'constraints.json')
    elif k=='WK024':
        t('事项 原日期 前置 工作日间隔',[['方案','2027-04-05','',0],['联调','2027-04-07','方案',2],['验收','2027-04-08','联调',1],['展示','2027-04-09','固定',0]],'plan.csv')
    elif k=='WK025':
        m.put('board.sqlite',database({'issues':('id state note evidence',[('41','已解决','离线恢复已修正',''),('42','待处理','标签截断','')]),'runs':('id issue suite result',[('T5','41','冒烟','通过'),('T6','41','回归','失败'),('T7','42','回归','未执行')])}))
    elif k=='WK029':
        t('验收项 用例 本轮状态',[['A','TA','通过'],['B','TB','未执行'],['C','TC','通过'],['D','','']],'matrix.csv')
    elif k=='WK030':
        t('卡号 报告时间 错误 构建 复现 诊断',[['D2','10:08','E8','8.0','重新连接','离线同步'],['D1','09:56','E8','8.0','刷新会话','离线同步'],['D3','11:16','E8','8.0','导入大文件','待核实']],'defects.csv')
    elif k=='WK031':
        t('编号 功能 动作 来源',[['D31','导出','开发完成','项目文档'],['R31','筛选','已上线','正式记录'],['M31','导出','快好了','项目群']],'sources.csv')
    else:raise KeyError(k)
    return m

def result(k,m,c,a):
    o=Material();t=o.table
    if k=='WK002':
        log=m.rows('mic-log.csv');first={}
        updates=[]
        for channel,on,off,person,body in m.rows('transcript.csv'):
            pool=[(int(sec),who)for ch,sec,who in log if ch==channel and (not int(sec) or c and int(on)>=int(sec))]
            speaker=max(pool)[1];updates.append((channel,on,off,speaker,body));first.setdefault(speaker,on)
        t('轨道 起秒 止秒 说话人 发言',updates,'transcript.csv')
        if a:t('发言人 首句秒数',first.items(),'index.csv')
    elif k=='WK003':
        topic='同步冲突' if c else '离线模式'
        t('段号 议题 决议'+(' 起秒 止秒' if a else ''),[[id,kind,statement]+([s,e] if a else [])for id,s,e,kind,statement in m.rows('segments.csv') if kind==topic])
    elif k=='WK004':
        candidates=[x for x in m.rows('utterances.csv') if x[1]=='主持人']
        sec,who,label,count,unit=candidates[-1 if c else 0]
        t('数量 单位'+(' 性质 秒数' if a else ''),[[count,unit]+([label,sec] if a else [])])
    elif k=='WK006':
        db=dbvalues(m.items['board.sqlite']);rec=m.rows('remarks.csv');cards=db['cards'][1]
        for j,(e,title,body)in enumerate(rec):
            prior=next((row for row in cards if row[1]==title),None)
            if c and prior:cards[cards.index(prior)]=(prior[0],title,prior[2]+'，'+body,e if a else '',prior[4])
            else:cards.append(('N'+str(j+1),title,body,e if a else '','草稿'))
        o.put('board.sqlite',database({key:(' '.join(cols),data)for key,(cols,data)in db.items()}))
    elif k=='WK008':
        src=m.rows('actions.csv');meta=m.get('board.json')
        fields='编号 父卡 任务 负责人'+(' 截止'if a else '')
        rows=[['P','',meta['主任务'],meta['小组']]+(['' if c else src[0][3]] if a else [])]
        if c:
            rows+=[['C'+str(i),'P',job,user]+([day] if a else [])for i,(_,job,user,day)in enumerate(src,1)]
        elif a:rows[0][2]+=' / '+'、'.join(who+'负责'+job for _,job,who,_ in src)
        t(fields,rows,'cards.csv')
    elif k=='WK012':
        data=m.rows('agenda.csv')
        t('编号 议题'+(' 原因' if a else ''),[row if a else row[:2] for reason in ['未讨论']+(['待试验结果'] if c else []) for row in data if row[2]==reason],'next.csv')
    elif k=='WK013':
        events=[ev for ev in m.rows('messages.csv')if c or ev[2]=='会中']
        replied={ev[3] for ev in events if ev[4]=='答复'}
        t('问题号',[(ev[3],)for ev in events if ev[4]=='提问' and ev[3] not in replied],'open.csv')
        if a:t('补答消息号',[(ev[1],)for ev in events if ev[4]=='答复' and ev[2]=='会后'],'reply-index.csv')
    elif k=='WK015':
        ch=m.rows('chapters.csv')
        if c:ch[1:3]=[['做法与实例',ch[1][1],ch[2][2]]]
        timeline=[(name,60*int(start),60*int(end))for name,start,end in ch]
        o.put('chapters.vtt','WEBVTT\n\n'+'\n\n'.join(f'{stamp(start)} --> {stamp(end)}\n{name}' for name,start,end in timeline)+'\n')
        if a:t('章节 开始秒',[(n,b)for n,b,_ in timeline],'index.csv')
    elif k=='WK017':
        s=sorted(r for r in m.rows('minutes.csv') if r[2]=='已签')
        t('阶段决定'+(' 会次 签字记录' if a else ''),[[r[3]]+(r[:2]if a else [])for r in s[:3 if c else 2]],'timeline.csv')
    elif k=='WK018':
        talk=defaultdict(set)
        for label,s,e in m.rows('tracks.csv'):talk[label].update(range(int(s),int(e)))
        x,y=talk['主持人'],talk['嘉宾']
        vals={'嘉宾独讲秒数':len(y-x),'重叠秒数':len(x&y)} if c else {'嘉宾总发言秒数':len(y)}
        if a:vals['有效说话秒数']=len(x|y)
        o.data(vals)
    elif k=='WK023':
        r=m.rows('pool.csv');selected=[x for x in r if x[3]=='是' or x[1]==('搜索' if c else '同步')]
        t('编号 名称 点数',[row[:3]for row in selected],'sprint.csv')
        o.data({'剩余点数':m.get('constraints.json')['容量']-sum(int(row[2])for row in selected)},'capacity.json')
        if a:t('编号 名称 原因',[(x[0],x[1],x[4]) for x in r if x not in selected],'backlog.csv')
    elif k=='WK024':
        source=m.rows('plan.csv');dates={}
        for title,d,dep,offset in source:
            v=datetime.fromisoformat(d).date()
            if not dep:v+=timedelta(days=2 if c else 1)
            elif dep!='固定':
                v=dates[dep];pending=int(offset)
                while pending:
                    v+=timedelta(days=1)
                    if v.weekday()<5:pending-=1
            dates[title]=v
        t('节点 日期',[(x,d.isoformat())for x,d in dates.items()],'schedule.csv')
        if a:o.data({'展示前可验收':dates['验收']<=dates['展示']},'risk.json')
    elif k=='WK025':
        db=dbvalues(m.items['board.sqlite'])
        issue=next(r for r in db['issues'][1]if r[0]=='41')
        test=next(r for r in db['runs'][1]if r[1]==issue[0] and r[2]==('回归'if c else'冒烟'))
        db['issues'][1][db['issues'][1].index(issue)]=(issue[0],'待关闭' if test[-1]=='通过' else '重新打开',issue[2],test[0] if a else '')
        o.put('board.sqlite',database({key:(' '.join(cols),data)for key,(cols,data)in db.items()}))
    elif k=='WK029':
        t('验收项'+(' 用例号 原因' if a else ''),[[p]+([test,'有用例未执行' if test else '缺用例'] if a else [])for p,test,status in m.rows('matrix.csv') if not test or c and status=='未执行'])
    elif k=='WK030':
        cases=sorted(m.rows('defects.csv'),key=lambda r:r[1]);group=[r for r in cases if r[2]==cases[0][2] and (not c or r[-1]==cases[0][-1])]
        t('卡号 错误 复现'+(' 主记录'if a else ''),[[r[0],r[2],r[4]]+([group[0][0]] if a else []) for r in group])
    elif k=='WK031':
        data=[r for r in m.rows('sources.csv') if r[3]=='正式记录' or not c and r[3]=='项目文档']
        t('功能 状态'+(' 记录号'if a else ''),[row[1:3]+([row[0]]if a else [])for row in data])
    else:raise KeyError(k)
    return o
