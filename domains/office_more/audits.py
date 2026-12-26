"""Independent checks authored against the stated task facts, not the renderer."""
from runbook import *
from state import obj,calendar_state,mail_state,vtt,xmlread
from artwork import pixels
from urllib.parse import urlparse,parse_qs

def table(s,name='result.csv'):return csv_read(s.items[name])[1:]
def xml(b):return xmlread(b)
def sql(s,name,t):return dbvalues(s.items[name])[t][1]
def isodates(b):
    return re.findall(r'(?m)^DTSTART:([0-9TZ]+)',b.decode())
def verify(k,o,mode):
    c,a=flags(mode);raw=o.items
    t=lambda file='result.csv':table(o,file)
    data=lambda name='result.json':strict_json(raw[name])
    has=lambda name:name in raw
    def count(file):return len(t(file))
    if k=='WK002':
        r=t('transcript.csv')
        return [x[3]for x in r]==(['孙工','唐工','孙工','叶工','唐工','叶工']if c else ['孙工','唐工','孙工','孙工','唐工','孙工']) and(not a or len(t('index.csv'))==2+c)
    if k=='WK003':return [r[0]for r in t()]==(['M3']if c else['M1','M4'])and(not a or [r[-2:]for r in t()]==([['540','660']]if c else[['120','240'],['1140','1260']]))
    if k=='WK004':return t()[0][:2]==['4','站点'if c else'城市']and(not a or int(t()[0][-1])==(128 if c else 120))
    if k=='WK006':
        cards=sql(o,'board.sqlite','cards');by={r[0]:r for r in cards}
        return len(cards)==(3 if c else 4) and ('补充字段顺序'in by['T7'][2])==c and len(sql(o,'board.sqlite','history'))==2 and (not a or sorted(r[3]for r in cards if r[3])==['U7','U8'])
    if k=='WK008':
        q=t('cards.csv')
        return len(q)==(3 if c else 1) and all(r[1]=='P'for r in q[1:]) and (not a or sum(r[-1]=='周三'for r in q)==(2 if c else 1))
    if k=='WK012':return [r[0]for r in t('next.csv')]==(['A3','A2']if c else['A3'])
    if k=='WK013':return t('open.csv')==([['Q3']]if c else[['Q2'],['Q3']])and(not a or t('reply-index.csv')==([['M5']]if c else []))
    if k=='WK015':
        ch=vtt(raw['chapters.vtt'])
        return ch[-1][1]==1800000 and [b//60000 for b,e,n in ch]==([0,5,27]if c else[0,5,17,27]) and(not a or count('index.csv')==len(ch))
    if k=='WK017':return count('timeline.csv')==2+c and (not a or t('timeline.csv')[-1][-1]==('J3' if c else 'J2'))
    if k=='WK018':return sum(v for key,v in data().items()if key!='有效说话秒数')==210 and ('重叠秒数'in data())==c and (not a or data()['有效说话秒数']==330)
    if k=='WK023':return sum(int(r[-1])for r in t('sprint.csv'))==8-c and data('capacity.json')['剩余点数']==int(c) and(not a or t('backlog.csv')[0][0]==('B'if c else'C'))
    if k=='WK024':return t('schedule.csv')[2][1]==('2027-04-12'if c else'2027-04-09')and(not a or data('risk.json')['展示前可验收']!=c)
    if k=='WK025':
        issues=sql(o,'board.sqlite','issues')
        return issues[0][1]==('重新打开'if c else'待关闭') and issues[1][1]=='待处理' and (not a or issues[0][3]==('T6'if c else'T5'))
    if k=='WK029':return [r[0]for r in t()]==(['B','D']if c else['D']) and (not a or t()[-1][1]=='')
    if k=='WK030':return [r[0]for r in t()]==(['D1','D2']if c else['D1','D2','D3']) and(not a or all(x[-1]=='D1'for x in t()))
    if k=='WK031':return count('result.csv')==2-c and (not a or t()[-1][-1]=='R31')
    if k=='OF001':
        ins=raw['invite.ics'];draft=mailread(raw['draft.eml'])
        return ('tang@example.invalid'in str(draft['To']))==c and ('lin@example.invalid'in str(draft['To']))!=c and next(draft.iter_attachments()).get_payload(decode=True)==ins and (b'TRIGGER:-PT10M'in ins)==a
    if k=='OF003':return isodates(raw['slot.ics'])==['20270407T140000'if c else'20270407T100000']and ('暂定'in raw['slot.ics'].decode())==a
    if k=='OF004':return isodates(raw['invite.ics'])==['20270115T110000Z'if c else'20270115T080000Z']and(not a or ('12:45' if c else '09:45') in raw['invite.ics'].decode())
    if k=='OF006':return raw['proposal.pdf'].count(b'/Type /Page ')==(5 if c else 3)and(not a or int(t('index.csv')[0][-1])==(5 if c else 3))
    if k=='WK069':return ('D69'in data('queue.json')['队列'])!=c and len(data('queue.json')['草稿'])==1 and has('audit.csv')==a
    if k=='WK071':
        s=raw['shared.ics' if c else 'personal.ics'].decode()
        return ('复诊'in s)!=c and ('R3'in s)!=c and '项目复盘'in s and has('scope.csv')==a
    if k=='WK073':return [r[1]for r in t('schedule.csv')]==(['2027-04-08' if c else '2027-04-12']+(['2027-04-16','2027-04-23']if a else[]))
    if k=='WK074':
        mail=mailread(raw['reply.eml'])
        return ('service@'in str(mail['From']))==c and ('DEMO-MOBILE'in mail.get_body().get_content())==(not c and not a) and bool(mail.get('Reply-To'))==a
    if k=='WK075':return sum(f.endswith('.pdf')for f in raw)==3-c and (not a or len({r[2]for r in t('map.csv')})==3-c)
    if k=='WK076':return len(data('rule.json')['命中'])==3-c and (not a or sum('运行提醒'in row[2]for row in sql(o,'inbox.sqlite','inbox'))==3-c)
    if k=='WK077':return t('proposal.csv')[0][0]==('松厅'if c else'竹厅')and(not a or int(t('proposal.csv')[0][1])==(12 if c else 8))
    if k=='WK078':
        last=sql(o,'todo.sqlite','tasks')[1]
        return last[2]==('周五'if c else'周四') and (not a or last[4]==('M78' if c else'M77'))
    if k=='WK079':return int(t()[0][0])==(5 if c else -5)and (not a or t()[0][2]==('11:10'if c else'11:20'))
    if k=='WK081':return len(raw)==1+c and all(len(list(mailread(x).iter_attachments()))==1-a for x in raw.values())
    if k=='WK082':return isodates(raw['shift.ics'])==['20270508T053000'if c else'20270507T220000']and(b'-PT10M'in raw['shift.ics'])==a
    if k=='WK046':return count('result.csv')==1+c and (not a or t()[-1][-2:]==(['','3'] if c else ['2','2']))
    if k in DOC:
        docs=safe_zip(raw['result.docx']);doc=xml(docs['word/document.xml'])
        tags=lambda tag:doc.findall('.//{*}'+tag)
        tx=lambda part:''.join(t.text or '' for t in xml(docs[part]).findall('.//{*}t'))
        text=tx('word/document.xml')
        if k=='WK036':return ('D18'in text)!=c and(b'D18'in docs['docProps/core.xml'])==c and(not a or tx('word/head1.xml')==('会签草稿' if c else '待会签'))
        if k=='WK041':return ('3月8日'if c else'3月4日')in text and bool(tags('lock'))==a
        if k=='WK042':return sum('Heading' in ''.join(t.attrib.values()) for t in tags('pStyle'))==(11 if c else 4) and (not a or count('navigation.csv')==(11 if c else 4))
        if k=='WK049':return len(tags('commentReference'))==1-c and '公开注释'in text and (not a or count('internal.csv')==3+c)
        if k=='WK050':return len(tags('footerReference'))==2+2*a and len(tags('titlePg'))==2*a and [tx('word/head'+str(j)+'.xml')for j in [1,2]]==(['操作卷','排障卷']if c else ['产品手册']*2)
        if k=='OF021':return [j for j,s in enumerate(tags('sectPr'))if s.find('{*}pgNumType')is not None]==[1+int(c)] and (b'right'in docs['word/page1.xml'])==a
        if k=='OF023':return len(tags('tblHeader'))==1+c and len(tags('cantSplit'))==47*a and '独立签到表'in text
        if k=='OF033':return text.count('工作空间')==(1 if c else 6) and text.count('工作区')==(5 if c else 0) and (not a or int(t('revision.csv')[0][-1])==2+c)
    if k=='OF008':return [r[0]for r in t() if r[3]=='是']==['丙'if c else'甲']and (not a or t()[-1][-1]=='另付150元')
    if k=='OF012':return t()[0][-1]==('E5'if c else'E2')and (not a or {x[1]for x in t('review.csv')}|{t()[0][-1]}=={'E2','E5','E7'})
    if k=='OF013':return int(t()[0][1])==3-c and(not a or int(t()[0][2])==(4 if c else 1))
    if k=='OF015':return int(t()[0][1])==(8 if c else 14) and(not a or t()[0][2]=='3')
    if k=='OF016':return (t()[0][1]=='是')==c and(not a or float(t()[0][2])==(15 if c else 8))
    if k=='OF017':return data()['项数']==(3 if c else 5) and(not a or ('50.0%'if c else '83.3%')in data()['消息'])
    if k=='OF018':return len(t())==2+c and(not a or t()[-1][2]==('2027-04-09'if c else'2027-04-07'))
    if k=='OF028':return t()[0][0]==('176' if c else '184') and(not a or t()[0][-1]=='8')
    if k=='OF029':return int(t()[0][1])==(40000 if c else 42000)and (not a or sum(map(int,t()[0][2:]))==42000)
    if k=='OF030':return data('caption.json')['峰数']==2-c and(not a or data('caption.json')['峰周次']==([3]if c else[2,4]))
    if k=='OF035':return [int(r[-1]) for r in t()]==(([32] if c else [25,7])+([32] if a else[]))
    if k=='OF038':return t()[0][2]==('四月地址'if c else'三月地址') and (not a or t('removed.csv')[0][-1]==('4'if c else'2'))
    if k in ('OF040','OF043','OF049','OF050'):
        tab=xml(safe_zip(raw['result.xlsx'])['xl/worksheets/sheet1.xml'])
        if k=='OF040':
            cond=tab.find('.//{*}formula').text
            return ('80'in cond)==c and ('ISNUMBER'in cond)==a
        if k=='OF043':return (tab.find('.//{*}formula1').text=='CrossBorder')==c and ('error'in tab.find('.//{*}dataValidation').attrib)==a
        if k=='OF049':
            vals=[v.text for v in tab.findall('.//{*}t')]
            return ('0400'in vals)==c and '0012'in vals and bool(tab.findall('.//{*}pane'))==a
        if k=='OF050':
            cell=tab.find(".//{*}c[@r='B5']")
            return round(float(cell.findtext('{*}v')),2)==(79.0 if c else 76.67) and len(tab.findall('.//{*}f'))==(4 if a else 1)
    if k=='OF051':return [int(x[1])for x in t()]==([30,40,-20] if c else [30]) and len(t()[0])==2+a
    if k in ART:
        if k=='OF115':
            image=[pixels(b)for n,b in sorted(raw.items())]
            return len(image)==3-c and sum(x[1]for x in image)==3600 and ('01.png'in raw)==a
        if k=='CR027':return count('components.csv')==2+c and (not a or count('map.csv')==3)
        if k=='CR029':
            models=obj(raw['stands.obj'])
            return [max(v[1]for v in q['v'])for q in models.values()]==([32,30]if c else[40,22]) and has('front.svg')==a
        svg=xml(raw['result.svg']);el={e.get('id'):e for e in svg.iter() if e.get('id')}
        if k=='OF107':return (float(el['badge'].get('x'))>350)==c and (float(el['badge'].get('x'))-(375 if c else 45)>150)==a
        if k=='OF108':return el['subtitle'].text==('穿过老街'if c else'沿河两日') and (el['subtitle'].get('text-anchor')=='middle')==a
        if k=='OF112':
            widths=[float(el[f'bar{j}'].get('width'))for j in (0,1)]
            return abs(max(widths)/min(widths)-(3 if c else 1.5))<.001 and ('source'in el)==a
        if k=='OF113':
            x=[float(el[f'point{i}'].get('cx'))for i in range(3)]
            return abs((x[1]-x[0])/(x[2]-x[1])-(.8 if c else 1.0))<.001 and ('month0'in el)==a
        if k=='OF114':return [int(el['box'+str(i)].get('width'))for i in [0,1]]==([700,350]if c else[525,525]) and (el['heading0'].get('y')==el['heading1'].get('y'))==a
    if k=='CR003':return [r[1]for r in t()]==(['R3','R5'] if c else['R3','B3'])and (not a or count('children.csv')==2)
    if k=='CR004':return t()[0][-1]==('72'if c else'41')and (not a or t('unmapped.csv')[0][0]=='C3')
    if k=='CR005':
        vals=dict(re.findall('<td>(.*?)</td><td>(.*?)</td>',raw['preview.html'].decode()))
        return int(vals['到手元'])==(45 if c else 59)and (not a or int(vals['优惠元'])==(0 if c else 6))
    if k=='CR007':return (data().get('购买人数相对增长%')==20 if c else data().get('增加百分点')==1)and (not a or (data()['基数人']==20 if c else data()['两期曝光基数']==[1000,800]))
    if k=='CR008':return t()[0][3]==('3' if c else '5')and (not a or t()[0][-1]==('尺寸' if c else'颜色'))
    if k=='CR009':return int(t()[0][1])==(14 if c else 10)and (not a or t()[0][4]=='2')
    if k=='CR012':return isodates(raw['plan.ics'])==['20270405T090000','20270406T150000'if c else'20270408T090000']and raw['plan.ics'].count(b'DESCRIPTION:')==2*a
    if k=='CR013':return parse_qs(urlparse(t()[0][0]).query)=={'ref':['org'],'source':['app' if c else'news']} and len(t()[0])==1+a
    if k=='CR015':return t('drafts.csv')[0][0]==('乙'if c else'甲')and(not a or data('aggregate.json')=={'人数':1})
    if k=='CR050':return [float(r[2]) for r in t()]==([720,600]if c else[60,50]) and(not a or float(t()[1][3])==(200 if c else 16.67))
    if k=='CR052':return [float(r[1])for r in t()]==([100,60]if c else[30,20])and len(t()[0])==2+a
    if k=='CR056':return [r[0]for r in t()]==(['B3'] if c else ['B2','B3'])and (not a or t()[-1][-1]=='品牌审核岗')
    if k=='CR060':return data()['日期']==('03/02/2026'if c else'03.02.2026')and(not a or data()['原值']['currency']=='EUR')
    if k=='CR062':return set(raw)==({'U2.eml'}if c else{'U1.eml','U3.eml'})and all((name[:-4]in mailread(b).get_body().get_content())==a for name,b in raw.items())
    if k=='CR065':
        body=raw['report.html'].decode()
        return ('林'in body)!=c and '周三'not in body and '周五'in body and has('internal.csv')==a
    if k=='CR066':return has('eligible.csv')!=c and t('missing.csv')[0][1]=='98'and has('request-s1.eml')==a
    if k=='CR068':return data('case.json')['缺陷']==(None if c else'D3') and has('reply.eml')==a
    if k=='CR070':return count('handover.csv')==(1 if c else 3) and has('proposals.csv')!=c and len(t('handover.csv')[0])==2+a
    if k=='CR071':
        if c:ok=t('rate.csv')==[['26','20','76.9']]
        else:ok=[int(x.get('width'))for x in xml(raw['funnel.svg']).findall('{*}rect')[1:]]==[360,312,240]
        return ok and(not a or [r[0]for r in t('followup.csv')]==[f'U{i}'for i in range(21,27)])
    raise KeyError(k)
