"""Small native Word packages. Section, title, comment and row flags remain editable."""
from runbook import *
from sheets import CT,OFFREL,REL
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
WD='application/vnd.openxmlformats-officedocument.wordprocessingml.'
def run(text):return '<w:r><w:t xml:space="preserve">'+escape(str(text))+'</w:t></w:r>'
def para(text='',style='Normal',extra='',body=None):
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{extra}</w:pPr>'+(run(text)if body is None else body)+'</w:p>'
def section(header='',footer='',restart=False,blank_first=False):
    v='<w:sectPr>'
    if header:v+=f'<w:headerReference w:type="default" r:id="r{header}"/>'
    if footer:v+=f'<w:footerReference w:type="default" r:id="r{footer}"/>'
    if footer and blank_first:v+=f'<w:footerReference w:type="first" r:id="r{footer}"/>'
    v+='<w:type w:val="nextPage"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1420" w:bottom="1420" w:left="1440" w:right="1440" w:header="700" w:footer="700" w:gutter="0"/>'
    if restart:v+='<w:pgNumType w:fmt="decimal" w:start="1"/>'
    if blank_first:v+='<w:titlePg/>'
    return v+'</w:sectPr>'
def pagebreak(title):return para(title,'Title','<w:pageBreakBefore/>')
def pack(body,sect=None,headers=None,footers=None,comments=None,meta=''):
    entries={'word/document.xml':f'<w:document xmlns:w="{W}" xmlns:r="{OFFREL}"><w:body>'+body+(sect or section())+'</w:body></w:document>'}
    mimes={'document':'document.main','styles':'styles'};relations=[('styles','styles')]
    styles=[]
    for key,name,size,tint,outline in [('Normal','Normal',24,'203E49',None),('Title','Title',42,'145963',None),('Heading1','heading 1',34,'0E565E',0),('Heading2','heading 2',27,'26687A',1),('Caption','Caption',20,'5D6570',None),('Quote','Quote',24,'506777',None)]:
        base='<w:basedOn w:val="Normal"/>'if key!='Normal'else''
        lvl=f'<w:outlineLvl w:val="{outline}"/>'if outline is not None else ''
        bold='<w:b/>' if key.startswith('Heading') or key=='Title' else ''
        default_style=' w:default="1"' if key=='Normal' else ''
        styles.append(f'<w:style w:type="paragraph" w:styleId="{key}"{default_style}><w:name w:val="{name}"/>{base}<w:qFormat/><w:pPr><w:spacing w:after="150"/>{lvl}</w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="等线"/>{bold}<w:color w:val="{tint}"/><w:sz w:val="{size}"/></w:rPr></w:style>')
    entries['word/styles.xml']=f'<w:styles xmlns:w="{W}">'+''.join(styles)+'</w:styles>'
    for key,text in (headers or {}).items():
        relations.append((key,'header'));mimes[key]='header'
        entries[f'word/{key}.xml']=f'<w:hdr xmlns:w="{W}">'+para(text,'Caption')+'</w:hdr>'
    for key,(align,cached)in (footers or {}).items():
        relations.append((key,'footer'));mimes[key]='footer'
        field='<w:fldSimple w:instr=" PAGE ">'+run(cached)+'</w:fldSimple>'
        entries[f'word/{key}.xml']=f'<w:ftr xmlns:w="{W}">'+para(extra=f'<w:jc w:val="{align}"/>',body=field)+'</w:ftr>'
    if comments:
        relations.append(('comments','comments'));mimes['comments']='comments'
        entries['word/comments.xml']=f'<w:comments xmlns:w="{W}">'+''.join(f'<w:comment w:id="{k}" w:author="审阅组">'+para(t)+'</w:comment>'for k,t in comments.items())+'</w:comments>'
    entries['docProps/core.xml']='<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier>'+escape(meta)+'</dc:identifier></cp:coreProperties>'
    entries['[Content_Types].xml']=f'<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'+''.join(f'<Override PartName="/word/{file}.xml" ContentType="{WD}{typ}+xml"/>'for file,typ in mimes.items())+'</Types>'
    entries['_rels/.rels']=f'<Relationships xmlns="{REL}"><Relationship Id="rDoc" Type="{OFFREL}/officeDocument" Target="word/document.xml"/><Relationship Id="rProp" Type="{REL}/metadata/core-properties" Target="docProps/core.xml"/></Relationships>'
    entries['word/_rels/document.xml.rels']=f'<Relationships xmlns="{REL}">'+''.join(f'<Relationship Id="r{key}" Type="{OFFREL}/{typ}" Target="{key}.xml"/>'for key,typ in relations)+'</Relationships>'
    return excel_zip(entries)
def table(values,head,cant_split):
    b='<w:tbl><w:tblPr><w:tblW w:w="8800" w:type="dxa"/><w:tblBorders>'+''.join(f'<w:{side} w:val="single" w:sz="4" w:color="B3C8C9"/>'for side in ('top','bottom','left','right','insideH','insideV'))+'</w:tblBorders></w:tblPr><w:tblGrid><w:gridCol w:w="4400"/><w:gridCol w:w="4400"/></w:tblGrid>'
    for i,row in enumerate(values):
        b+='<w:tr><w:trPr>'+('<w:cantSplit/>'if cant_split and i>=2 else'')+'<w:trHeight w:val="620" w:hRule="atLeast"/>'+('<w:tblHeader/>'if i<head else'')+'</w:trPr>'
        for value in row:
            shade='<w:shd w:fill="D5EAE7"/>' if i<2 else ''
            b+='<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="4400"/>'+shade+'</w:tcPr>'+para(value)+'</w:tc>'
        b+='</w:tr>'
    return b+'</w:tbl>'
def render(k,c,a,m,source=False):
    o=Material();headers={};footers={};comments={};meta='';sec=section()
    if k=='WK036':
        key=m.get()['跟踪号'];term='' if source or c else '内部跟踪号 '+key
        body=para('发文字号　编号待定','Caption')+para('试点工作安排','Title')+para(term)+para('请将材料提交至试点办公室。')+para('签字位　__________')+para('用印区　__________')
        if c and not source:meta=key
        if a:headers={'head1':'会签草稿'if c else'待会签'};sec=section('head1')
    elif k=='WK041':
        fields=m.get();val='' if source else fields['签发日'if c else'起草日']
        body=para('资料移交说明','Title')+para('项目组按交付目录办理移交。')+para('成文日期','Caption')
        lock='<w:lock w:val="contentLocked"/>' if a else ''
        body+='<w:sdt><w:sdtPr><w:tag w:val="record_date"/>'+lock+'</w:sdtPr><w:sdtContent>'+para(val)+'</w:sdtContent></w:sdt>'
    elif k=='WK042':
        body=para('场地使用手册','Title');lines=[];count=0
        for pid,role,text in m.rows('outline.csv'):
            style='Caption'if role=='图片说明'else 'Normal'
            if not source and (role=='章'or c and role=='节'):
                style='Heading1'if role=='章'else'Heading2';lines.append([pid,role,text])
            body+=para(text,style)
            if role=='节':body+=para('本节列出现场操作要点，演示时请使用专用样件。')
        if a:o.table('段号 层级 文字',lines,'navigation.csv')
    elif k=='WK049':
        body=para('现场手册','Title')
        removed=[]
        for id,state,detail,comment in m.rows('reviews.csv'):
            if source or not c and state=='待回复':
                comments[id]=comment
                text=f'<w:commentRangeStart w:id="{id}"/>'+run(detail)+f'<w:commentRangeEnd w:id="{id}"/><w:r><w:commentReference w:id="{id}"/></w:r>'
                body+=para(body=text)
            else:body+=para(detail);removed.append([id])
        body+=para('公开注释　现场演示数据仅供练习。','Caption')
        if a:o.table('移除编号',removed,'internal.csv')
    elif k=='WK050':
        names=m.get();body=para(names['总册'],'Title')+para(extra=section())
        for j,title in enumerate(names['分卷'],1):
            ref='head'+str(j);headers[ref]='' if source else title if c else names['总册']
            body+=para(title,'Title')+para('第1页　适用范围')+pagebreak(title+' · 操作示例')+para('第2页　模拟步骤')
            sec=section(ref,'page1',False,a)
            if j==1:body+=para(extra=sec)
        footers={'page1':('right','1')}
    elif k=='OF021':
        body=para('业务操作手册','Title')+para('封面不编号')+para(extra=section())
        start=1 if c else 0
        names=m.rows('sections.csv')
        for i,(name,count)in enumerate(names):
            for j in range(1,int(count)+1):
                body+=(para(name,'Title') if j==1 else pagebreak(name+' · 续页'))+para(f'{name}第{j}页内容')
            numbered=not source and i>=start
            sec=section('', 'page1' if numbered else '',numbered and i==start)
            if i<len(names)-1:body+=para(extra=sec)
        if not source:footers={'page1':('right'if a else'center','1')}
    elif k=='OF023':
        roster=[['培训名册','演练分组'],['编号','匿名姓名']]+[[f'{i:03}',f'学员{i:02}'] for i in range(1,48)]
        body=table(roster,0 if source else 2 if c else 1,a)+para('独立签到表','Caption')+table([['班次','签到'],['上午','留空']],0,False)+para()
    elif k=='OF033':
        terms=m.get();before=terms['正文'];word='工作区'if c else'工作空间'
        body=para('帮助中心术语校订','Title')
        num=0
        for text in before:
            changed=text if source else re.sub('工作空间|工作区',word,text)
            num+=int(changed!=text);body+=para(changed)
        body+=para(terms['引文'],'Quote')+para(terms['网址'],'Caption')
        if a:o.table('统一词 改动处数',[(word,num)],'revision.csv')
    else:raise KeyError(k)
    o.put('original.docx' if source else 'result.docx',pack(body,sec,headers,footers,comments,meta))
    return o
def fixtures(k):
    m=Material()
    if k=='WK036':m.data({'跟踪号':'D18','正式登记号':None},'data.json')
    elif k=='WK041':m.data({'起草日':'2027年3月4日','会签日':'2027年3月6日','签发日':'2027年3月8日'},'data.json')
    elif k=='WK042':
        levels=[('章','一　使用准备'),('节','1.1 场地'),('节','1.2 设备'),('图片说明','图1　会场图'),('章','二　演练'),('节','2.1 分组'),('节','2.2 检查'),('图片说明','图2　位置图'),('章','三　交接'),('节','3.1 交接单'),('节','3.2 清点'),('章','四　归档'),('节','4.1 版本')]
        m.table('段号 元素 原文',[[i+1,x,y]for i,(x,y)in enumerate(levels)],'outline.csv')
    elif k=='WK046':
        old=[['T1',1,'使用范围'],['T2',2,'流程甲'],['T3',3,'记录填写'],['T4',4,'归档要求'],['T5',5,'时限规定']]
        new=[['T1',1,'使用范围'],['T2',2,'流程乙'],['N3',3,'新增复核'],['T3',4,'记录填写'],['T4',5,'归档要求'],['T5',6,'时限规定']]
        for n,rr in [('v1',old),('v2',new)]:
            m.table('稳定标识 条号 正文',rr,n+'.csv')
            m.put(n+'.docx',pack(para('操作章程','Title')+''.join(para(f'第{ix}条　{text}') for _,ix,text in rr)))
        return m
    elif k=='WK049':
        m.table('批注编号 状态 正文 批注',[[i,'待回复' if i==3 else '已解决',v,f'内部复核意见{i}']for i,v in enumerate(['携带纸质资料','打开测试账号','检查样本数据','完成导出并归档'])],'reviews.csv')
    elif k=='WK050':m.data({'总册':'产品手册','分卷':['操作卷','排障卷']},'data.json')
    elif k=='OF021':m.table('分节 页数',[['目录',2],['正文',8],['附录',2]],'sections.csv')
    elif k=='OF033':m.data({'正文':['进入工作空间。','选择工作区。','工作空间内可检索。','关闭工作区。','再进入工作空间。'],'引文':'用户原话　能再加一个工作空间吗？','网址':'https://guide.example.invalid/space'},'data.json')
    m.items.update(render(k,False,False,m,True).items);return m
def result(k,m,c,a):
    if k!='WK046':return render(k,c,a,m)
    before={id:(ix,title)for id,ix,title in m.rows('v1.csv')};rows=[]
    for id,ix,title in m.rows('v2.csv'):
        if id not in before and not c:continue
        prev,text=before.get(id,('',''))
        if text==title:continue
        rows.append([id,'改写' if prev else '新增',text,title]+([prev,ix] if a else []))
    o=Material();o.table('标识 性质 旧文 新文'+(' 旧条号 新条号' if a else ''),rows);return o
