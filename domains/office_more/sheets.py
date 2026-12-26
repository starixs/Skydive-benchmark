"""Small editable OOXML books with named ranges, real formulas and native validation."""
from runbook import *
from statistics import mean,median
from correspondence import pdf
MAIN='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
OFFREL='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
STYLE='''<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Arial"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Arial"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF185768"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFill="1" applyFont="1"/><xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="2" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles><dxfs count="1"><dxf><fill><patternFill><bgColor rgb="FFFADADD"/></patternFill></fill></dxf></dxfs></styleSheet>'''
def book(sheets,freeze=False,textcol=False,names='',endings=None,decimals=False):
    endings=endings or {};docs={'xl/styles.xml':STYLE}
    content=[f'<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>']
    for p,t in [('workbook.xml','sheet.main'),('styles.xml','styles')]:
        ct='application/vnd.openxmlformats-officedocument.spreadsheetml.'+t+'+xml'
        content.append(f'<Override PartName="/xl/{p}" ContentType="{ct}"/>')
    links=[f'<Relationships xmlns="{REL}">'];listings=[]
    for i,(title,rows)in enumerate(sheets.items(),1):
        content.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
        listings.append(f'<sheet name="{escape(title)}" sheetId="{i}" r:id="rId{i}"/>')
        links.append(f'<Relationship Id="rId{i}" Type="{OFFREL}/worksheet" Target="worksheets/sheet{i}.xml"/>')
        b=[f'<worksheet xmlns="{MAIN}"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>']
        if freeze:b.append('<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>')
        b.append('<cols><col min="1" max="5" width="20" customWidth="1"/></cols><sheetData>')
        for rowi,row in enumerate(rows,1):
            b.append(f'<row r="{rowi}" ht="22" customHeight="1">')
            for col,val in enumerate(row):
                ref=chr(65+col)+str(rowi);style=1 if rowi==1 else 2 if textcol and col==0 else 3 if decimals and isinstance(val,tuple) else 0
                if val is None:continue
                if isinstance(val,tuple):data=f'<f>{escape(val[0])}</f><v>{val[1]}</v>';typ='n'
                elif isinstance(val,str):data='<is><t>'+escape(val)+'</t></is>';typ='inlineStr'
                else:data=f'<v>{val}</v>';typ='n'
                b.append(f'<c r="{ref}" s="{style}" t="{typ}">{data}</c>')
            b.append('</row>')
        docs[f'xl/worksheets/sheet{i}.xml']=''.join(b)+'</sheetData>'+endings.get(title,'')+'<pageSetup orientation="landscape" paperSize="9" fitToWidth="1" fitToHeight="1"/></worksheet>'
    docs['[Content_Types].xml']=''.join(content)+'</Types>'
    docs['_rels/.rels']=f'<Relationships xmlns="{REL}"><Relationship Id="rId1" Type="{OFFREL}/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    docs['xl/_rels/workbook.xml.rels']=''.join(links)+f'<Relationship Id="rIdStyles" Type="{OFFREL}/styles" Target="styles.xml"/></Relationships>'
    docs['xl/workbook.xml']=f'<workbook xmlns="{MAIN}" xmlns:r="{OFFREL}"><bookViews><workbookView/></bookViews><sheets>'+''.join(listings)+'</sheets>'+names+'<calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>'
    return excel_zip(docs)
def bookrows(raw,i=1):
    doc=ET.fromstring(safe_zip(raw)[f'xl/worksheets/sheet{i}.xml']);rows=[]
    for r in doc.findall('.//{*}sheetData/{*}row'):
        line=[]
        for cell in r:
            v=cell.findtext('{*}v')
            line.append(cell.findtext('{*}is/{*}t') if v is None else float(v) if '.'in v else int(v))
        rows.append(line)
    return rows
def fixtures(k):
    m=Material()
    def t(fields,rows):m.table(fields,rows,'data.csv')
    if k=='OF008':
        for i,base,freight,days in [('甲',1280,0,3),('乙',1190,150,2),('丙',1310,0,1)]:
            sender={'甲':'first','乙':'second','丙':'third'}[i]
            m.put(sender+'.eml',mail(sender+'@example.invalid',['self@example.invalid'],'询价回复 '+i,f'报价 {base} 元，另付运费 {freight} 元，交付 {days} 天。',sender,draft=False))
    elif k=='OF012':t('费用编号 票号 日期 变更单',[['E5','F1','04-03','C17'],['E2','F1','04-01',''],['E9','F2','04-02',''],['E7','F1','04-04','']])
    elif k=='OF013':t('物品 现货 在途 目标 每包数量',[['蓝夹',6,8,20,5],['白夹',4,0,10,3]])
    elif k=='OF015':t('工单 发起后分钟 类型',[(k,v,'机器人'if v==0 else '人工')for k,lag in [('T1',4),('T2',8),('T3',30)] for v in [0,lag,lag+5]])
    elif k=='OF016':t('方案 标价 成交价 复核阈值百分数',[['旧',10000,9200,10],['新',10000,8500,10]])
    elif k=='OF017':t('工作项 状态',[[f'T{i+1}',v]for i,v in enumerate(['已验收','待复核','已验收','进行中','待复核','已验收'])])
    elif k=='OF018':
        t('编号 到期 最新到期',[['B','2027-04-08','2027-04-08'],['C','2027-04-12','2027-04-12'],['A','2027-04-06','2027-04-06'],['D','2027-04-07','2027-05-07']])
        m.data({'今天':'2027-04-05'},'clock.json')
    elif k=='OF028':
        m.put('first.pdf',page_report('Initial bulletin',6,'Q2 Tickets 184 / YoY 12%'))
        m.put('revision.pdf',page_report('Corrected bulletin',2,'Q2 Tickets 176 / YoY 8%'))
        t('刊名 文件 版次',[['初刊','first.pdf',1],['更正刊','revision.pdf',2]])
    elif k=='OF029':
        m.put('north.pdf',page_report('North',3,'Sent 2.4 / unit WAN'))
        m.put('south.pdf',page_report('South',7,'Sent 18000 / unit PCS'))
        m.data({'WAN':10000,'PCS':1,'未扣退货件数':2000},'units.json')
    elif k=='OF030':
        t('周次 注册 付费',[(i+1,x,y)for i,(x,y)in enumerate(zip([2,5,3,6,4],[1,3,4,3,2]))])
        m.put('lines.svg',plot(m.rows()))
    elif k=='OF035':
        t('日期 参考号 元',[['一日','甲',10],['一日','甲',15],['二日','甲',7]])
        m.table('参考号 元',[['乙',42]],'old.csv')
    elif k=='OF038':t('编号 更新日 地址',[['K3','2027-04-09','四月地址'],['K8','2027-03-11','独立地址'],['K3','2027-03-23','三月地址']])
    elif k=='OF040':
        m.put('original.xlsx',book({'评分':[['编号','分数']]+[[f'R{i}',x]for i,x in enumerate([58,60,73,80,92],1)]}))
    elif k=='OF043':
        m.put('original.xlsx',book({'订单':[['订单号','产品','数量','仓库']]+[[f'O{i:02}','资料夹',i,None] for i in range(1,20)],'配置':[['国内仓','跨境仓'],['杭州','宁波'],['广州','青岛']]},names=names()))
    elif k=='OF049':t('编号 状态',[['0012','已签收'],['0130','已签收'],['0400','退回']])
    elif k=='OF050':
        m.put('original.xlsx',book({'评分':[['项目','分数','项目权重'],['质量',90,.5],['时效',60,.3],['服务',80,.2]]}))
    elif k=='OF051':
        m.table('单号 元',[['甲',100],['乙',80],['丙',40]],'orders.csv')
        m.table('单号 元',[['甲',100],['乙',50],['丁',20]],'received.csv')
    else:raise KeyError(k)
    return m
def names():
    return '<definedNames><definedName name="Domestic">配置!$A$2:$A$3</definedName><definedName name="CrossBorder">配置!$B$2:$B$3</definedName></definedNames>'
def page_report(title,n,fact):
    data=pdf(title,n);token=f'Local review copy / Page {n} of {n}'.encode();r=fact.encode()
    assert len(r)<=len(token)
    return data.replace(token,r.ljust(len(token)),1)
def plot(r):
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="570" height="330" viewBox="0 0 570 330"><rect width="570" height="330" fill="#F2F6F4"/>']
    for i,name,color in [(1,'注册','#096252'),(2,'付费','#B4431B')]:
        svg.append(f'<text x="{70+(i-1)*130}" y="36" fill="{color}" font-size="17">{name}</text>')
        data=[(int(w[0])*90,int(260-29*int(w[i])))for w in r]
        svg.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in data)+f'" fill="none" stroke="{color}" stroke-width="3"/>')
        svg.extend(f'<text x="{x}" y="{y-9 if i==1 else y+19}" font-size="13" fill="{color}">{row[i]}</text>' for row,(x,y) in zip(r,data))
    svg.extend(f'<text x="{int(row[0])*90}" y="304" font-size="15">第{row[0]}周</text>'for row in r)
    return ''.join(svg)+'</svg>'
def result(k,m,c,a):
    o=Material();t=o.table
    if k=='OF008':
        offers=[]
        for fname,content in m.items.items():
            r=mailread(content);v,x,days=map(int,re.findall(r'\d+',r.get_body().get_content()))
            offers.append((str(r['subject']).split()[-1],v+x,days,x))
        first=min((y for y in offers if not c or y[2]<=2),key=lambda z:z[1])[0]
        t('供应方 到手元 天数 首选'+(' 运费口径' if a else ''),[[name,amount,days,'是'if name==first else '否']+([f'另付{fee}元' if fee else '已含']if a else[])for name,amount,days,fee in sorted(offers,key=lambda x:x[1])])
    elif k=='OF012':
        vals=m.rows();amount=Counter(r[1]for r in vals);dup=sorted([r for r in vals if amount[r[1]]>1],key=lambda x:x[2])
        keep=next(y for y in dup if y[3])if c else dup[0]
        t('票号 建议保留',[(keep[1],keep[0])])
        if a:t('票号 需复核',[(item[1],item[0])for item in dup if item!=keep],'review.csv')
    elif k=='OF013':
        x,y,goal,pack=map(int,next(r for r in m.rows() if r[0]=='蓝夹')[1:]);base=x+y*c;count=math.ceil((goal-base)/pack)
        t('产品 包数'+(' 超出件数' if a else ''),[['蓝夹',count]+([base+count*pack-goal] if a else [])])
    elif k=='OF015':
        records=defaultdict(list)
        for order,delta,actor in m.rows():
            if actor=='人工':records[order].append(int(delta))
        first=[min(v)for v in records.values()]
        t('指标 分钟'+(' 样本单数'if a else ''),[[('中位数'if c else '均值'),(median if c else mean)(first)]+([len(first)]if a else[])])
    elif k=='OF016':
        name,base,offer,threshold=m.rows()[int(c)];rate=(int(base)-int(offer))*100/int(base)
        t('方案 需附加复核'+(' 折扣百分数'if a else ''),[[name,'是'if rate>float(threshold)else'否']+([rate]if a else[])])
    elif k=='OF017':
        r=m.rows();yes=[t for t,s in r if s=='已验收'or (not c and s=='待复核')];label='已验收'if c else'已提交'
        o.data({'状态':'草稿','工作项':yes,'口径':label,'项数':len(yes),'消息':label+str(len(yes))+'项'+(f'（{100*len(yes)/len(r):.1f}%）'if a else'')})
    elif k=='OF018':
        today=datetime.fromisoformat(m.get('clock.json')['今天']).date();res=[]
        for id,_,date in sorted(m.rows(),key=lambda x:x[2]):
            v=datetime.fromisoformat(date).date()
            if not 0<=(v-today).days<=(7 if c else 6):continue
            reminder=v-timedelta(days=1)
            while reminder.weekday()>=5:reminder-=timedelta(days=1)
            res.append([id,date]+([str(reminder)]if a else[]))
        t('编号 到期'+(' 提醒日'if a else''),res)
    elif k=='OF028':
        figures=[]
        for publication,name,rev in sorted(m.rows(),key=lambda x:x[2]):
            payload=m.items[name];v=int(re.search(rb'Q2 Tickets (\d+)',payload)[1]);page=payload[:payload.index(b'Q2 Tickets')].count(b'/Type /Page ')
            figures.append((v,publication,page))
        v,title,pg=figures[int(c)]
        t('工单件数'+(' 版本 页码 绝对差件数' if a else ''),[[v]+([title,pg,abs(v-figures[int(not c)][0])] if a else [])])
    elif k=='OF029':
        rates=m.get('units.json');q=[]
        for f in ['north.pdf','south.pdf']:
            val,unit=re.search(rb'Sent ([\d.]+) / unit ([A-Z]+)',m.items[f]).groups();q.append(round(float(val)*rates[unit.decode()]))
        t('口径 合计件数'+(' 北站原件数 南站原件数' if a else ''),[['净数' if c else '毛数',sum(q)-int(c)*rates['未扣退货件数']]+(q if a else[])])
    elif k=='OF030':
        series=[int(row[2 if c else 1])for row in m.rows()];peaks=[j+1 for j in range(1,len(series)-1)if series[j-1]<series[j]>series[j+1]]
        o.data({'图例':'付费'if c else'注册','峰数':len(peaks),**({'峰周次':peaks} if a else{})},'caption.json')
    elif k=='OF035':
        totals=defaultdict(int)
        for day,id,cost in m.rows():totals[(id,) if c else (day,id)]+=int(cost)
        data=[[*key,val]for key,val in totals.items()]
        if a:data.append(([''] if not c else [])+['总计',sum(totals.values())])
        t((''if c else'日期 ')+'参考号 元',data)
    elif k=='OF038':
        r=m.rows();group=defaultdict(list)
        for j,row in enumerate(r,2):group[row[0]].append((row[1],j,row))
        keep=[(max if c else min)(v) for v in group.values()]
        t('编号 更新日 地址',[x[2]for x in keep])
        if a:t('编号 更新日 地址 原行号',[[*v[2],v[1]]for vv in group.values()for v in vv if v not in keep],'removed.csv')
    elif k=='OF040':
        level=80 if c else 60;rule=f'B2&lt;{level}';rule=f'AND(ISNUMBER(B2),{rule})' if a else rule
        cond=f'<conditionalFormatting sqref="B2:B6"><cfRule type="expression" dxfId="0" priority="1"><formula>{rule}</formula></cfRule></conditionalFormatting>'
        o.put('result.xlsx',book({'评分':bookrows(m.items['original.xlsx'])},endings={'评分':cond}))
    elif k=='OF043':
        name='CrossBorder' if c else 'Domestic';add=' showErrorMessage="1" errorStyle="stop" error="仓库不在清单"' if a else ''
        dv=f'<dataValidations count="1"><dataValidation type="list" allowBlank="1" sqref="D2:D20"{add}><formula1>{name}</formula1></dataValidation></dataValidations>'
        o.put('result.xlsx',book({'订单':bookrows(m.items['original.xlsx']),'配置':bookrows(m.items['original.xlsx'],2)},names=names(),endings={'订单':dv}))
    elif k=='OF049':
        records=[r for r in m.rows() if c or r[1]=='已签收']
        o.put('result.xlsx',book({'签收':[['编号','状态']]+records},textcol=True,freeze=a))
    elif k=='OF050':
        records=bookrows(m.items['original.xlsx']);data=records[1:];scores=[];rows=[records[0]+(['贡献']if a else[])]
        for j,row in enumerate(data,2):
            value=row[1]*(row[2]if c else 1/len(data));scores.append(value)
            rows.append(row+([(f'B{j}*C{j}' if c else f'B{j}/3',value)]if a else[]))
        formula='SUM(D2:D4)'if a else('SUMPRODUCT(B2:B4,C2:C4)'if c else'AVERAGE(B2:B4)')
        rows.append(['综合分',(formula,sum(scores))]);o.put('result.xlsx',book({'评分':rows},decimals=a))
    elif k=='OF051':
        ordered,paid=[{ref:int(v)for ref,v in m.rows(n)}for n in ('orders.csv','received.csv')];res=[]
        for key in list(ordered)+[k for k in paid if k not in ordered]:
            diff=ordered.get(key,0)-paid.get(key,0)
            if not diff or (not c and (key not in ordered or key not in paid)):continue
            reason='仅回款' if key not in ordered else '仅订单' if key not in paid else '回款不足'
            res.append([key,diff]+([reason] if a else []))
        t('单号 差额元'+(' 类型'if a else''),res)
    else:raise KeyError(k)
    return o
