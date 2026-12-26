"""Cross-functional artifacts built from local catalog rows, receipts and commitments."""
from runbook import *
from urllib.parse import urlencode,urlsplit,urlunsplit,parse_qsl
from decimal import Decimal,ROUND_HALF_UP
def fixtures(k):
    m=Material()
    def t(headers,rows,name='data.csv'):m.table(headers,rows,name)
    def d(x):m.data(x,'data.json')
    if k=='CR003':t('货号 颜色 毫升',[['R3','红',300],['B3','蓝',300],['R5','红',500]])
    elif k=='CR004':
        t('分类 标题',[['C1','随行杯'],['C2','保温壶'],['C3','通用杯具']]);t('分类 渠道编号',[['C2',72],['C1',41]],'mapping.csv')
    elif k=='CR005':d({'单价元':20,'优惠门槛件数':3,'每件优惠元':2,'运费元':5})
    elif k=='CR007':t('时期 曝光 购买人数',[['活动前',1000,20],['活动后',800,24]])
    elif k=='CR008':t('店铺 颜色 尺寸 可用',[['A','白','小',0],['A','黑','小',5],['A','白','大',3]])
    elif k=='CR009':t('区域 首重公斤 首重元 续重公斤 续重元 重量公斤',[['华东',1,6,1,2,3],['华南',1,8,1,3,3]])
    elif k=='CR012':
        t('空档编号 北京时间',[['A','2027-04-05T09:00'],['B','2027-04-06T15:00'],['C','2027-04-08T09:00']]);d({'预告':'素材岗甲','回顾':'素材岗乙','最短间隔小时':24})
    elif k=='CR013':d({'入口':'https://campaign.example.invalid/start?ref=org','邮件':'news','应用内':'app','字段':'source'})
    elif k=='CR015':
        t('代号 距上次活跃天数 服务通知',[['甲',3,'同意'],['乙',30,'同意'],['丙',65,'已退订']]);d({'活跃天数以内':7,'沉睡天数起':30})
    elif k=='CR050':t('供应方 计费周期 元 含席位',[['甲','月',60,3],['乙','年',600,3]])
    elif k=='CR052':t('需求 覆盖 成本 置信度',[['甲',100,5,1],['乙',60,2,1]])
    elif k=='CR056':t('标识 类别 项目 状态 负责人',[['B1','技术','性能','已验','技术岗'],['B2','技术','退款','未验','测试岗'],['B3','内容','品牌图','待批','品牌审核岗'],['B4','内容','说明文字','已批','内容岗']])
    elif k=='CR060':d({'date':'2026-02-03','amount':'1250.50','currency':'EUR','channels':['de-DE','en-GB']})
    elif k=='CR062':t('工号 测试邮箱 昵称 状态',[[code,code.lower()+'@example.invalid','小林',status]for code,status in [('U1','待交'),('U2','完成'),('U3','待交')]])
    elif k=='CR065':
        t('来源 日期 依据 可对外',[['G1','周三','原计划','否'],['M2','周五','已确认','是']],'timeline.csv')
        t('编号 负责人 通过 待测',[['T3','林',6,2]],'project.csv')
        d({'角色':'团队内部','备注':'讨论时考虑过延后，不对外转述。'})
    elif k=='CR066':
        t('供方 授权邮箱 报价元 检测报告',[['甲','s1@example.invalid',98,'缺'],['乙','s2@example.invalid',112,'齐'],['丙','s3@example.invalid',101,'齐']])
        d({'必需项':'检测报告','审批':'仅草稿','比较顺序':'合格者从低到高'})
    elif k=='CR068':
        for id,txt in [('C7','版本2.0保存筛选后导出空文件。'),('C9','界面看不见按钮。')]:
            m.put(id+'.eml',mail(id.lower()+'@example.invalid',['help@example.invalid'],'问题反馈 '+id,txt,id,draft=False))
        t('缺陷编号 关联来信 版本 复现',[['D3','C7','2.0','保存筛选后导出空文件']])
    elif k=='CR070':
        t('项目号 新负责人 私密目录',[['J1','接口岗','J1/个人备忘'],['J2','运营岗','J2/个人备忘'],['J3','','J3/个人备忘']])
        d({'授权操作':False,'私密文件可访问':False,'申请状态':'待审草稿'})
    elif k=='CR071':
        t('代号',[[f'U{i:02d}'] for i in range(1,31)],'registration.csv')
        t('代号',[[f'U{i:02d}'] for i in range(1,27)],'attendance.csv')
        t('代号',[[f'U{i:02d}'] for i in range(1,21)],'valid.csv')
        d({'座位上限':40,'问卷仅限签到者':True,'每人最多一份':True})
    else:raise KeyError(k)
    return m
def result(k,m,c,a):
    o=Material();t=o.table
    if k=='CR003':
        grouped=[r for r in m.rows() if r[1]=='红']if c else[r for r in m.rows()if r[2]=='300']
        dim='容量毫升'if c else'颜色';group='RED' if c else '300ML'
        t('父组 货号 '+dim,[[group,r[0],r[2 if c else 1]] for r in grouped])
        if a:t('原货号 子货号',[(r[0],group+'-'+r[0]) for r in grouped],'children.csv')
    elif k=='CR004':
        keys=dict(m.rows('mapping.csv'));rows=m.rows();selected='保温壶'if c else'随行杯'
        t('分类 渠道编号',[(id,keys[id])for id,title in rows if title==selected and id in keys])
        if a:t('分类 标题',[r for r in rows if r[0]not in keys],'unmapped.csv')
    elif k=='CR005':
        d=m.get();qty=2 if c else 3;disc=qty*d['每件优惠元']if qty>=d['优惠门槛件数']else 0;base=qty*d['单价元']-disc
        values=[('数量',qty),('商品元',base),('运费元',d['运费元']),('到手元',base+d['运费元'])]+([('优惠元',disc)]if a else[])
        o.put('preview.html',html_table('试算报价',['项目','数值'],values))
    elif k=='CR007':
        r=m.rows();n0,n1=[int(row[1])for row in r];p0,p1=[int(row[2])for row in r]
        if c:o.data({'购买人数相对增长%':round(100*(p1-p0)/p0,3),**({'基数人':p0}if a else{})})
        else:
            x=100*p0/n0;y=100*p1/n1
            o.data({'活动前转化率%':x,'活动后转化率%':y,'增加百分点':y-x,**({'两期曝光基数':[n0,n1]} if a else{})})
    elif k=='CR008':
        rows=m.rows();first=rows[0];stable=1 if c else 2
        t('店铺 颜色 尺寸 可用'+(' 变化属性'if a else''),[r+(['尺寸' if c else'颜色']if a else[])for r in rows if r[stable]==first[stable] and int(r[-1])>0])
    elif k=='CR009':
        row=m.rows()[int(c)];limit,fee,step,unit,qty=map(int,row[1:]);count=math.ceil(max(qty-limit,0)/step)
        t('区域 运费元'+(' 首重次数 首重元 续重次数 续重总元'if a else''),[[row[0],fee+count*unit]+([1,fee,count,count*unit]if a else[])])
    elif k=='CR012':
        roles=m.get();times=[datetime.fromisoformat(r[1])for r in m.rows()]
        first=min(times);second=min(z for z in times if(z-first).total_seconds()>=roles['最短间隔小时']*3600 and (c or z.hour<12))
        events=[]
        for id,label,x in [('notice','预告',first),('recap','回顾',second)]:
            events.append((id,label,x.strftime('%Y%m%dT%H%M%S'),(x+timedelta(minutes=30)).strftime('%Y%m%dT%H%M%S'),['STATUS:TENTATIVE']+(['DESCRIPTION:'+roles[label]] if a else []),None))
        o.put('plan.ics',calendar(events))
    elif k=='CR013':
        g=m.get();base=g['入口'];p=urlsplit(base);pairs=parse_qsl(p.query,keep_blank_values=True)+[(g['字段'],g['应用内' if c else'邮件'])]
        t('追踪地址'+(' 原始地址'if a else''),[[urlunsplit((p.scheme,p.netloc,p.path,urlencode(pairs),p.fragment))]+([base]if a else[])])
    elif k=='CR015':
        config=m.get();ids=[ref for ref,days,opt in m.rows()if opt=='同意'and (int(days)>=config['沉睡天数起'] if c else int(days)<=config['活跃天数以内'])]
        t('代号 状态 草稿',[(x,'未发送','邀请您参加本期测试体验。')for x in ids],'drafts.csv')
        if a:o.data({'人数':len(ids)},'aggregate.json')
    elif k=='CR050':
        res=[]
        for who,period,amt,num in m.rows():
            months=(12 if c else 1);value=Decimal(amt)*months/(12 if period=='年' else 1)
            share=(value/Decimal(num)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
            res.append([who,'年'if c else'月',str(value)]+([str(share),'四舍五入至分'] if a else []))
        t('供应方 周期 费用元'+(' 每席元 舍入' if a else''),res)
    elif k=='CR052':
        res=[]
        for id,scope,cost,confidence in m.rows():
            mark=int(scope)if c else int(scope)/int(cost);expr=scope if c else scope+'/'+cost
            res.append([id,mark]+([expr]if a else[]))
        t('需求 得分'+(' 算式'if a else''),sorted(res,key=lambda r:-r[1]))
    elif k=='CR056':
        t('标识 项目 状态'+(' 负责人' if a else''),[[id,project,status]+([owner]if a else[])for id,category,project,status,owner in m.rows()if status in ('未验','待批') and (not c or category=='内容')])
    elif k=='CR060':
        src=m.get();dt=datetime.fromisoformat(src['date']);money=f"{float(src['amount']):,.2f}"
        if not c:money=money.translate(str.maketrans(',.','.,'))
        o.data({'地区':src['channels'][int(c)],'日期':dt.strftime('%d/%m/%Y'if c else '%d.%m.%Y'),'含币种金额':('€'+money if c else money+' €'),**({'原值':{k:src[k]for k in ('date','amount','currency')}} if a else {})})
    elif k=='CR062':
        for id,addr,alias,status in m.rows():
            if (status=='完成')==c:
                title='完成确认'if c else'待交提醒';text='已确认完成。' if c else'请补交资料。'
                o.put(id+'.eml',mail('desk@example.invalid',[addr],title,alias+'，'+text+('\n记录 '+id+' · '+status if a else ''),'notice-'+id))
    elif k=='CR065':
        timeline=m.rows('timeline.csv');doc,who,done,pending=m.rows('project.csv')[0];event=next(r for r in timeline if r[2]=='已确认')
        header=['时间','通过','待测']+([]if c else['负责人']);vals=[event[1],done,pending]+([]if c else[who])
        o.put('report.html',html_table('对外进度说明' if c else'内部周报',header,[vals]))
        if a:t('引用 原计划 变更依据 已确认时间 可见范围',[(timeline[0][0],timeline[0][1],event[0],event[1],'仅内部')],'internal.csv')
    elif k=='CR066':
        bids=m.rows();valid=sorted((r for r in bids if r[3]=='齐'),key=lambda x:int(x[2]));miss=[r for r in bids if r[3]!='齐']
        if not c:t('供方 报价元',[(r[0],r[2]) for r in valid],'eligible.csv')
        t('供方 报价元 缺件',[(r[0],r[2],m.get()['必需项']) for r in miss],'missing.csv')
        if a:
            for who,addr,amt,flag in miss:o.put('request-'+addr.split('@')[0]+'.eml',mail('review@example.invalid',[addr],'材料补充','请补充本次询价需要的'+m.get()['必需项']+'。','request-66'))
    elif k=='CR068':
        name='C9' if c else 'C7';msg=mailread(m.items[name+'.eml']);matched=[r for r in m.rows()if r[1]==name]
        rec={'来源':name,'依据':msg.get_body().get_content().strip(),'缺陷':None,'信息缺口':['版本','平台','截图'],'建议':'补齐后复核'}
        if matched:rec.update({'缺陷':matched[0][0],'信息缺口':[],'建议':'按已知条件复现'})
        o.data(rec,'case.json')
        if a:o.put('reply.eml',mail('help@example.invalid',[str(msg['From'])],'Re: '+str(msg['Subject']),'收到您关于按钮不可见的反馈。请补充版本、平台和截图。'if c else '收到您关于2.0版保存筛选后导出空文件的反馈。我们将按此条件复核。','reply-68',reply=name))
    elif k=='CR070':
        entries=[r for r in m.rows()if not c or not r[1]]
        t('项目号 承接角色'+(' 禁交接目录'if a else''),[[id,to or'待认领']+([limit] if a else[])for id,to,limit in entries],'handover.csv')
        if not c:t('项目号 授予对象 状态',[(id,role,m.get()['申请状态'])for id,role,_ in entries if role],'proposals.csv')
    elif k=='CR071':
        reg,arr,answers=[{r[0]for r in m.rows(n+'.csv')} for n in ('registration','attendance','valid')]
        if c:
            t('签到人数 有效问卷 有效率百分数',[[len(arr),len(answers&arr),f'{len(answers&arr)*100/len(arr):.1f}']],'rate.csv')
        else:
            vals=[('报名',len(reg)),('签到',len(arr&reg)),('反馈',len(answers&arr))]
            capacity=m.get()['座位上限']
            hands=['<svg xmlns="http://www.w3.org/2000/svg" width="520" height="320" viewBox="0 0 520 320"><rect width="520" height="320" fill="#f5f9f9"/><text x="20" y="33" font-size="17" fill="#153a48">活动复盘 · 场地容量 '+str(capacity)+' 人</text>']
            for j,(title,num)in enumerate(vals):
                w=num*12;start=260-w/2;y=57+j*79
                hands.append(f'<rect id="layer{j}" x="{start}" y="{y}" width="{w}" height="63" fill="{["#063B50","#09665F","#117569"][j]}"/><text x="260" y="{y+39}" text-anchor="middle" font-size="21" fill="#fff">{title} {num}</text>')
            o.put('funnel.svg',''.join(hands)+'</svg>')
        if a:t('代号 动作 状态',[(person,'问卷回访','草稿')for person in sorted(arr-answers)],'followup.csv')
    else:raise KeyError(k)
    return o

def html_table(title,columns,rows):
    return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(title)+'</title><style>body{font:17px system-ui;color:#123749;margin:6% auto;padding:0 5%;max-width:48em}h1{font-size:1.6em}th,td{padding:14px 12px;text-align:left}th{background:#124351;color:white}tbody tr:nth-child(odd){background:#ecf5f1}table{border-collapse:collapse;width:100%}</style></head><body><h1>'+escape(title)+'</h1><table><thead><tr>'+''.join('<th>'+escape(x)+'</th>'for x in columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>'for x in row)+'</tr>'for row in rows)+'</tbody></table></body></html>'
