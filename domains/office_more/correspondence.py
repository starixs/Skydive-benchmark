from runbook import *
ME='self@example.invalid'
def pdf(title,n):
    """A minimal self-contained synthetic text PDF with explicit page numbering."""
    pages=list(range(4,4+2*n,2));objs=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids ['+' '.join(f'{j} 0 R'for j in pages)+f'] /Count {n} >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    for page,num in enumerate(pages,1):
        content=f'BT /F1 17 Tf 50 730 Td ({title}) Tj 0 -36 Td /F1 11 Tf (Local review copy / Page {page} of {n}) Tj ET\n'
        objs+=[f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {num+1} 0 R >>',f'<< /Length {len(content)} >>\nstream\n'+content+'endstream']
    body='%PDF-1.4\n';pos=[]
    for i,obj in enumerate(objs,1):pos.append(len(body));body+=f'{i} 0 obj\n{obj}\nendobj\n'
    start=len(body);body+=f'xref\n0 {len(objs)+1}\n0000000000 65535 f \n'+''.join(f'{x:010d} 00000 n \n'for x in pos)
    return (body+f'trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n').encode()
def fixtures(k):
    m=Material()
    def t(fields,rows):m.table(fields,rows,'data.csv')
    def d(obj):m.data(obj,'data.json')
    def msg(id,name,subject,body,**kw):m.put(id+'.eml',mail(name+'@example.invalid',[ME],subject,body,id,draft=False,**kw))
    if k=='OF001':
        t('版本 人员 邮箱',[('初版','林岚','lin@example.invalid'),('初版','焦海','jiao@example.invalid'),('修订版','焦海','jiao@example.invalid'),('修订版','唐晶','tang@example.invalid')])
        m.put('calendar.ics',calendar([('protected','私有占位','20270408T090000','20270408T093000',[],None)]))
        m.data({'时区':'北京','本周四':'20270408','活动':'团队培训','允许':'只写草稿'},'policy.json')
    elif k=='OF003':
        t('人员 日期 起始 结束',[(n,'20270407',b,e) for n,spans in [('甲',[(9,12),(14,16)]),('乙',[(10,12),(13,15)]),('口译',[(14,17)])]for b,e in spans])
    elif k=='OF004':
        d({'日期':'20270115','时长分钟':45,'上海UTC偏移':8,'柏林UTC偏移':1,'标题':'对接会'})
    elif k=='OF006':
        for i,sender,sub,day,n in [('R1','author','起草人初稿',2,3),('R2','owner','主管明确确认版',6,5),('R3','relay','同名转发',8,2)]:
            msg(i,sender,sub,'附件为本次评审材料。',attachments=[('proposal.pdf',pdf('Proposal '+i,n))],extra={'Date':datetime(2027,5,day,9,tzinfo=timezone.utc)})
    elif k=='WK069':
        m.put('D69.eml',mail(ME,['team@example.invalid'],'进度提醒','请更新本周进度。','D69'))
        d({'当前本地时间':'2027-04-07T16:00','草稿':['D69'],'队列':{'D66':'2027-04-10T08:00'},'已发送':[]})
    elif k=='WK071':
        m.put('original.ics',calendar([('private','个人复诊','20270408T110000','20270408T113000',['CLASS:PRIVATE','LOCATION:模拟诊室R3','DESCRIPTION:测试复诊占位'],None),('work','项目复盘','20270408T140000','20270408T150000',['CLASS:PUBLIC','LOCATION:线上'],None)]))
    elif k=='WK073':
        d({'本周一':'2027-04-05','休息日':['2027-04-09'],'每周时刻':'17:00','公休日':[5,6]})
    elif k=='WK074':
        msg('S74','visitor','资料领取','在哪里领取资料？')
        t('身份 发件地址 署名 私人字段',[('个人',ME,'叶宁','手机占位符 DEMO-MOBILE'),('服务组','service@example.invalid','服务组','')])
    elif k=='WK075':
        for i,name in enumerate(['目录.pdf','转寄附件.pdf','目录.pdf'],1):
            msg(f'M{i}','desk','培训资料','目录见附件。',attachments=[(name,pdf('Catalog '+('A B C' if i==3 else 'A B'),1))])
    elif k=='WK076':
        for i,(name,title) in enumerate([('station','暂停开放'),('other','暂停开放'),('station','服务暂停'),('station','服务恢复')],1):msg(f'M{i}',name,title,'请以站务通知为准。')
        m.put('inbox.sqlite',database({'inbox':('id folder label',[(f'M{i}','收件箱','重要'if i==1 else'') for i in range(1,5)])}))
        d({'站务组':'station@example.invalid','已发布规则':[]})
    elif k=='WK077':
        t('厅 容量 投屏 日期 时间',[('竹厅',8,'否','20270408','14:00'),('松厅',12,'是','20270408','14:00'),('云厅',6,'是','20270408','14:00')])
    elif k=='WK078':
        msg('M77','writer','交图安排','周四交草图。');msg('M78','writer','Re: 交图安排','周五交最终图。',reply='M77')
        m.put('todo.sqlite',database({'tasks':('id action due thread source status',[('T5','核对尺寸','周一','','','已完成')])}))
    elif k=='WK079':
        m.put('day.ics',calendar([('first','第一场','20270408T100000','20270408T110000',['LOCATION:南楼'],None),('second','第二场','20270408T111500','20270408T121500',['LOCATION:北楼'],None)]));t('方式 分钟',[['步行',20],['接驳车',10]])
    elif k=='WK081':
        t('代号 回执 签到 地址',[[n,r,sign,n.lower()+'@example.invalid'] for n,r,sign in [('A','参加',1),('B','请假',0),('C','未响应',0)]])
        m.put('public.pdf',pdf('Public handbook',1))
        d({'公开资料':'https://guide.example.invalid/intro','受限资料':'签到表.csv','可发送':False})
    elif k=='WK082':
        t('类型 起始 结束',[('夜班','20270507T220000','20270508T060000'),('交接','20270508T053000','20270508T060000')])
    return m
def result(k,m,c,a):
    o=Material()
    if k=='OF001':
        p=m.get('policy.json');date=p['本周四'];people=[row[2]for row in m.rows()if row[0]==('修订版'if c else'初版')]
        event=('training',p['活动'],date+'T140000',date+'T143000',['ATTENDEE:mailto:'+x for x in people],10 if a else None)
        invite=calendar([event]);o.put('invite.ics',invite)
        o.put('draft.eml',mail(ME,people,p['活动'],'请参加团队培训，时间见所附日程。','training',attachments=[('invite.ics',invite)]))
    elif k=='OF003':
        slots=defaultdict(set)
        for who,day,begin,end in m.rows():slots[who].update(range(int(begin),int(end)))
        start=min(set.intersection(*(slots[x]for x in ['甲','乙']+(['口译']if c else []))))
        o.put('slot.ics',calendar([('hold',('暂定'if a else '')+'主讲对接',day+f'T{start:02d}0000',day+f'T{start+1:02d}0000',[],None)]))
    elif k=='OF004':
        p=m.get();d=datetime.strptime(p['日期'],'%Y%m%d').replace(hour=19 if c else 16)-timedelta(hours=p['上海UTC偏移'])
        end=d+timedelta(minutes=p['时长分钟']);notes=[]
        if a:
            notes=['DESCRIPTION:'+' / '.join(city+' '+(d+timedelta(hours=p[city+'UTC偏移'])).strftime('%H:%M')+'-'+(end+timedelta(hours=p[city+'UTC偏移'])).strftime('%H:%M')for city in ('上海','柏林'))]
        o.put('invite.ics',calendar([('coord',p['标题'],d.strftime('%Y%m%dT%H%M%SZ'),end.strftime('%Y%m%dT%H%M%SZ'),notes,None)]))
    elif k=='OF006':
        msgs=[mailread(b)for b in m.items.values()];x=next(r for r in msgs if ('owner@' if c else 'author@')in str(r['From']))
        f=next(x.iter_attachments());n=f.get_filename();raw=f.get_payload(decode=True)
        o.put(n,raw);o.table('邮件 附件'+(' 日期 页数' if a else ''),[[str(x['Message-ID'])[1:3],n]+([x['Date'].datetime.date().isoformat(),len(re.findall(rb'/Type /Page\s',raw))] if a else [])],'index.csv')
    elif k=='WK069':
        d=m.get();raw=m.items['D69.eml']
        if not c:
            d['队列']['D69']=(datetime.fromisoformat(d['当前本地时间'])+timedelta(days=1)).replace(hour=9).isoformat(timespec='minutes')
        o.put('D69.eml',raw);o.data(d,'queue.json')
        if a:o.table('标识 主题 正文摘要',[['D69',str(mailread(raw)['subject']),sha(mailread(raw).get_body().get_content().encode())]],'audit.csv')
    elif k=='WK071':
        txt=m.items['original.ics'].decode()
        if c:txt=txt.replace('SUMMARY:个人复诊','SUMMARY:忙碌').replace('LOCATION:模拟诊室R3\r\n','').replace('DESCRIPTION:测试复诊占位\r\n','')
        o.put('personal.ics'if not c else 'shared.ics',txt)
        if a:o.table('用途 私人详情保留',[[('共享'if c else '个人'),('否' if c else '是')]],'scope.csv')
    elif k=='WK073':
        d=m.get();monday=datetime.fromisoformat(d['本周一']);r=[]
        for i in range(3 if a else 1):
            day=monday+timedelta(days=7*i+4)
            while day.weekday()in d['公休日'] or day.date().isoformat()in d['休息日']:day+=timedelta(days=-1 if c else 1)
            r.append((i+1,day.date().isoformat(),d['每周时刻']))
        o.table('归属周 提醒日 当地时间',r,'schedule.csv')
    elif k=='WK074':
        identity,sender,sign,phone=m.rows()[int(c)];source=mailread(m.items['S74.eml'])
        o.put('reply.eml',mail(sender,[str(source['From'])],'Re: '+str(source['Subject']),'请到资料台领取。\n'+sign+(' '+phone if phone and not a else ''),'D74',reply='S74',extra={'Reply-To':sender} if a else {}))
    elif k=='WK075':
        ids={};links=[]
        for p,raw in sorted(m.items.items()):
            item=next(mailread(raw).iter_attachments());payload=item.get_payload(decode=True);id=sha(payload)
            f=ids.setdefault(id,p[:-4]+'.pdf') if c else p[:-4]+'.pdf'
            o.put(f,payload);links.append((p[:-4],item.get_filename(),f,id))
        if a:o.table('邮件 原附件 保存名 哈希',links,'map.csv')
    elif k=='WK076':
        src=m.get();results=[]
        for f,b in sorted(m.items.items()):
            if not f.endswith('.eml'):continue
            msg=mailread(b)
            if '暂停'in str(msg['Subject']) and (not c or str(msg['From'])==src['站务组']):results.append(f[:-4])
        o.data({'主题包含':'暂停','发件人':src['站务组'] if c else None,'命中':results,'启用':False},'rule.json')
        if a:
            entries=dbvalues(m.items['inbox.sqlite'])['inbox'][1]
            o.put('inbox.sqlite',database({'inbox':('id folder label',[(id,folder,'|'.join(filter(bool,[tag,'运行提醒'if id in results else None]))) for id,folder,tag in entries])}))
    elif k=='WK077':
        rec=min((r for r in m.rows()if int(r[1])>=7 and (not c or r[2]=='是')),key=lambda r:int(r[1]))
        o.table('厅'+(' 容量 投屏 日期 时间'if a else ''),[rec if a else rec[:1]],'proposal.csv')
    elif k=='WK078':
        mid='M78'if c else'M77';msg=mailread(m.items[mid+'.eml']);due,job=msg.get_body().get_content().strip('。\n').split('交')
        rows=dbvalues(m.items['todo.sqlite'])['tasks'][1]+[('T78',job,due,'M77' if a else '',mid if a else '','草稿')]
        o.put('todo.sqlite',database({'tasks':('id action due thread source status',rows)}))
    elif k=='WK079':
        events=m.items['day.ics'].decode();values=[datetime.strptime(t,'%Y%m%dT%H%M%S')for t in re.findall(r'DT(?:START|END):(\d{8}T\d{6})',events)]
        transport,wait=m.rows()[int(c)];arrival=values[1]+timedelta(minutes=int(wait));slack=int((values[2]-arrival).total_seconds()/60)
        o.table('余量分钟'+(' 方式 最早到达' if a else ''),[[slack]+([transport,arrival.strftime('%H:%M')]if a else [])])
    elif k=='WK081':
        link=m.get()['公开资料']
        for who,status,attended,dest in m.rows():
            if attended=='0' and (c or status=='请假'):
                o.put(who+'.eml',mail(ME,[dest],'演练会补发资料','本次演练的资料已备好。'+('\n'+link if a else ''),'draft-'+who,attachments=[] if a else [('public.pdf',m.items['public.pdf'])]))
    elif k=='WK082':
        title,begin,end=m.rows()[int(c)];o.put('shift.ics',calendar([('shift',title,begin,end,[],10 if a else None)]))
    else:raise KeyError(k)
    return o
