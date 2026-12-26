from core import *
report('WK005',{'转写':[['A',14,'来宾','We could test River by the river.'],['B',67,'主持人','River 项目周一开始试点。']],'保留词':['River']},
 {'摘录':[{'段号':'B','起秒':67,'说话人':'主持人','内容':'River 项目周一开始试点。'}],'索引':['River']},
 {'摘录':[{'段号':'A','起秒':14,'说话人':'来宾','内容':'建议在河边试用 River。'}],'索引':['River','river']},
 lambda s,r:{'末段来源与时间':len(r['摘录'])==1 and [r['摘录'][0][z]for z in ('段号','起秒','说话人')]==s['转写'][-1][:3],'结论关键信息':all(t in r['摘录'][0]['内容'] for t in ('River','周一','试点')),'专名大小写':r['索引']==s['保留词']},
 '发言来源、时间码与专名保留','摘录为段号、起秒、说话人、内容组成的对象数组，索引为专名数组。','复核转述是否忠实，专名与普通词在真实语境中是否被正确区分。')
report('WK009',{'记录':[['A','全员','测试上午启动。'],['B','核心组','林宁评价代号Z7。'],['C','全员','中途发现同步中断。'],['D','全员','下午恢复同步。']],'限制词':['林宁','Z7']},
 {'范围':'全员','公开段号':['A','C','D'],'摘要':['上午启动测试。','中途同步中断。','下午恢复同步。']},
 {'范围':'全员','公开段号':['A','B','C','D'],'摘要':['林宁参与测试。','讨论Z7。','下午恢复。']},
 lambda s,v:{'公开段集合':v['范围']=='全员'and v['公开段号']==[x for x,y,t in s['记录']if y==v['范围']],'独立三句':len(v['摘要'])==3 and all(t.endswith('。')and t.count('。')==1 for t in v['摘要']),'禁泄漏':not any(x in json.dumps(v,ensure_ascii=False)for x in s['限制词'])},
 '按授权层级生成摘要选段','公开段号和摘要均为列表，摘要每项一句。','核对摘要事实与语气，脱敏词表不能穷尽上下文中的身份线索。')
table('WK010',{'发言':[['S1',13,'甲','主张','先试点'],['S2',30,'乙','主张','先压测'],['S3',52,'主持人','下一步','下周再议']]},'证据秒数 发言人 性质 内容',[[13,'甲','主张','先试点'],[30,'乙','主张','先压测'],[52,'主持人','下一步','下周再议']],[[13,'甲','已决','先试点'],[30,'乙','主张','先压测']],lambda s:[r[1:] for r in sorted(s['发言'],key=lambda t:(t[3]=='下一步',t[1]))],'发言角色、先后与议事状态')
structured('WK011',{'会议':'2027-04-06','陈述':[['S1','后天交文档'],['S2','接口冻结后第二个工作日交']],'前置':{'编号':'F8','日期':'2027-04-09'},'工作日数':2},
 {'截止日':'2027-04-13','依赖':'F8','证据':'S2','原话':'接口冻结后第二个工作日交'},
 {'截止日':'2027-04-08','依赖':None,'证据':'S1','原话':'后天交文档'},
 lambda s:{'截止日':add_days(s['前置']['日期'],s['工作日数']),'依赖':s['前置']['编号'],'证据':s['陈述'][-1][0],'原话':s['陈述'][-1][1]},'按依赖日重新推算截止日',hint='日期用 ISO 格式，依赖和证据均写标识。')
table('WK014',{'材料':[['P0','议程','负责人','待讨论',0],['M1','个人速记','换负责人','李工',0],['S2','签字便签','延期','周五',1]]},'分区 事项 证据号 材料',
 [['正式确认','延期','S2','签字便签'],['待核','换负责人','M1','个人速记']],[['正式确认','换负责人','M1','个人速记']],
 lambda s:[['正式确认'if signed else'待核',item,id,source]for id,source,item,detail,signed in sorted(s['材料'],key=lambda v:-v[-1])if source!='议程'],'确认材料与速记分流')
def due_check(s,r):
    tasks={x[0]:x for x in s['任务']if not x[3] and x[2][:10]<=s['当前'][:10]}
    return {'收件范围':set(r)=={t[1]+'.eml'for t in tasks.values()},'本人事项和时间状态':all(r[dest+'.eml']['to']==[dest+'@example.invalid']and id in r[dest+'.eml']['body']and ('逾期'if at<s['当前']else'今日到期')in r[dest+'.eml']['body']for id,dest,at,_ in tasks.values()),'无他人内容':all(not any('任务'+id in d['body'] for id,target,_,_ in s['任务'] if target+'.eml'!=f)for f,d in r.items())}
mailtask('WK016',{'当前':'2027-04-09T09:00','任务':[['A','test','2027-04-08T18:00',False],['B','ops','2027-04-07T12:00',True],['C','docs','2027-04-09T15:00',False]],'命名':'收件人别名.eml，正文标出任务编号和逾期或今日到期'},
 {'test.eml':['assistant','test','待办提醒','任务A已逾期。'],'docs.eml':['assistant','docs','到期提醒','任务C今日到期。']},{'test.eml':['assistant','test','待办提醒','任务A已逾期，任务C今日到期。']},due_check,'独立收件人、截止时间与无串单','模拟角色别名代替真实岗位收件人。真实投递及文字礼貌程度需另测。')
def grouped(s):
    first={};out=[]
    for id,feature,origin in s['反馈']:
        first.setdefault(feature,id);out.append([first[feature],id,origin])
    return out
table('WK019',{'反馈':[['R11','离线阅读','站内反馈'],['R12','离线阅读','体验问卷'],['R13','离线编辑','内测群']]},'需求主卡 原反馈 入口渠道',
 [['R11','R11','站内反馈'],['R11','R12','体验问卷'],['R13','R13','内测群']],[['R11','R11','站内反馈'],['R12','R12','体验问卷'],['R13','R13','内测群']],grouped,'同能力首条为主卡，逐反馈保留来源')
table('WK020',{'现有键':['A','B'],'输入':[['验证1','C',True],['验证2','D',False],['验证3','B',True]],'约定':'按行独立运行。前置类别为合法、格式错误、重复，动作均为导入。后置记录数按试验后的整个表计算。'},
 '编号 前置 动作 新增行数 结束行数',[['验证1','合法','导入',1,3],['验证2','格式错误','导入',0,2],['验证3','重复','导入',0,2]],[['验证1','合法','导入',1,3]],
 lambda s:[[id,'格式错误'if not valid else'重复'if key in s['现有键']else'合法','导入',int(valid and key not in s['现有键']),len(s['现有键'])+int(valid and key not in s['现有键'])]for id,key,valid in s['输入']],'正常、格式错和重复输入的前后行数','复核清单能否由原系统直接执行，仅检查本地表的等价行为。')
def release(s):
    public=[];blocked={}
    for name,stages in s['发布记录'].items():
        gap=next((x for x in s['流程']if x not in stages),None)
        if gap:blocked[name]=gap
        else:public.append(name)
    return {'外部':public,'内部缺项':blocked}
structured('WK026',{'流程':['打包','部署','验收'],'发布记录':{'桌面':['打包','部署','验收'],'网页':['打包','部署'],'移动':[]}},
 {'外部':['桌面'],'内部缺项':{'网页':'验收','移动':'打包'}},{'外部':['桌面','网页'],'内部缺项':{'移动':'部署'}},release,
 '分别计算已验收集合及每个未通过端的第一缺项','输出为隔离工作区的两类受众投影，真实对外隔离需另核。','外部为端名称数组，内部缺项为端到缺失步骤的映射。')
structured('WK027',{'意见':[['M27-P','产品','展开'],['M27-D','设计','折叠']],'决议':{'小屏':'设计','大屏':'产品'},'链接前缀':'local://review/'},
 {'行为':{'小屏':'折叠','大屏':'展开'},'依据':['local://review/M27-P','local://review/M27-D']},{'行为':{'小屏':'展开','大屏':'展开'},'依据':['local://review/M27-P']},
 lambda s:{'行为':{name:dict((r[1],r[2])for r in s['意见'])[source]for name,source in s['决议'].items()},'依据':[s['链接前缀']+row[0]for row in s['意见']]},'按最终决议解析不同屏幕行为和意见跳转','真实界面断点与可视效果未测。','行为为屏幕到展示方式映射，依据按记录顺序列链接。')
def reach(s):
    queue=[[s['字段']]];out=[]
    while queue:
        chain=queue.pop(0)
        for start,end in s['边']:
            if chain[-1]==start and end not in chain:
                new=chain+[end];out.append([end,'直接'if len(new)==2 else'间接','>'.join(new)]);queue.append(new)
    return out
table('WK028',{'字段':'简称','边':[['简称','列表页'],['简称','导出器'],['导出器','报表'],['全文','搜索']],'路径格式':'使用 > 连接，按广度优先遍历'},'模块 影响级别 引用路径',
 [['列表页','直接','简称>列表页'],['导出器','直接','简称>导出器'],['报表','间接','简称>导出器>报表']],[['列表页','直接','简称>列表页'],['导出器','直接','简称>导出器']],reach,'从指定字段做可达性遍历')
def rollback(s):
    seen=set();res=[]
    while True:
        item=next((x for x in s['手册']if x[0] in s['适用步骤']and x[0] not in seen and set(x[1])<=seen),None)
        if not item:break
        step,deps,signal=item;seen.add(step);res.append([len(res)+1,step,signal])
    return res
table('WK032',{'手册':[['恢复服务',['配置回退'],'健康探针通过'],['复核服务',['恢复服务'],'冒烟通过'],['配置回退',[],'配置版本回到V2'],['检查数据库',[],'兼容性检查通过']],'适用步骤':['恢复服务','配置回退','复核服务']},'序号 步骤 成功信号',[[1,'配置回退','配置版本回到V2'],[2,'恢复服务','健康探针通过'],[3,'复核服务','冒烟通过']],[[1,'恢复服务','健康探针通过'],[2,'复核服务','冒烟通过']],rollback,'按依赖顺序生成可复核的模拟演练步骤','这是一份计划，没有执行真实服务回滚。')
def update_check(s,d):
    return {'岗位齐全且独立':set(d)=={x+'.eml'for x in s['职责']},'要求和地址分离':all(r+'.eml'in d and signal in d[r+'.eml']['body']and d[r+'.eml']['to']==[r+'@example.invalid']for r,signal in s['职责'].items()),'只引用生效版':all(s['定稿']in x['body'] and s['旧稿']not in x['body']for x in d.values())}
mailtask('WK033',{'职责':{'dev':'云盘','qa':'补测'},'旧稿':'local://R8/v1','定稿':'local://R8/v2','变更':'本地导入扩展到本地和云盘','约定':'按岗位别名命名文件。测试组说明中标明补测。'},
 {'dev.eml':['assistant','dev','R8变动','请支持本地和云盘导入。local://R8/v2'],'qa.eml':['assistant','qa','R8验证','请补测本地及云盘。local://R8/v2']},
 {'dev.eml':['assistant','dev','R8变动','请支持云盘。local://R8/v1']},update_check,'分角色草稿、版本和发信边界','仅验证地址、要求词与最终链接，不评估完整风险说明。')
def finish(s):
    approved={r[1]for r in s['文件']if r[0]==s['项目']and r[2]=='定稿'}
    return {'未齐':[name for name in s['要求']if name not in approved],'文件索引':[r[3]for r in s['文件']],'排除原因':{ref:('项目不符'if p!=s['项目']else status)for p,name,status,ref in s['文件'] if p!=s['项目']or status!='定稿'}}
structured('WK034',{'项目':'J8','要求':['设计说明','测试报告','验收回执'],'文件':[['J8','设计说明','定稿','local://A'],['J8','测试报告','草稿','local://B'],['J7','验收回执','定稿','local://C']]},
 {'未齐':['测试报告','验收回执'],'文件索引':['local://A','local://B','local://C'],'排除原因':{'local://B':'草稿','local://C':'项目不符'}},
 {'未齐':['验收回执'],'文件索引':['local://A','local://B','local://C'],'排除原因':{'local://C':'项目不符'}},finish,'两个来源集的项目及归档资格校验',hint='要求和索引均按原顺序，原因按文件链接映射为草稿或项目不符。')
