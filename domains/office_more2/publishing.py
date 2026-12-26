"""PDF page, typography, content, package and citation checks."""
from core import *
from html.parser import HTMLParser
from urllib.parse import urlsplit,parse_qsl,urlunsplit,urlencode
def compact(t):return re.sub(r'\s+','',t)
def pdfread(data):
    import fitz
    return fitz.open(stream=data,filetype='pdf')
def pdftext(data):
    with pdfread(data)as d:return [compact(page.get_text())for page in d]
def pdfpages(items,size=(595,420),author=None):
    import fitz
    doc=fitz.open()
    for ix,(title,desc,footer)in enumerate(items):
        width,height=size;page=doc.new_page(width=width,height=height)
        page.draw_rect((0,0,width,height),color=None,fill=(.975,.982,.968))
        page.draw_rect((38,41,96,45),color=None,fill=(.08,.4,.35))
        page.insert_text((38,85),'OFFLINE   /   WORKSHOP',fontsize=10,color=(.04,.33,.34))
        page.insert_text((38,155),title,fontname='china-s',fontsize=26,color=(.06,.22,.28))
        page.insert_text((38,218),desc,fontname='china-s',fontsize=15,color=(.08,.23,.29))
        page.draw_line((38,height-68),(width-38,height-68),color=(.77,.8,.8))
        page.insert_text((38,height-41),footer,fontname='china-s',fontsize=11,color=(.18,.36,.4))
    if author:doc.set_metadata({'author':author,'creator':'内部修订者'})
    return doc.tobytes(garbage=4,deflate=True,no_new_id=True)
def certificates(k):
    roster=[['A01','小许','甲',1],['A02','小周','甲',2],['B01','小林','乙',3],['B02','小江','乙',4],['B03','小程','乙',5]] if k=='OF025'else [['C01','小禾','会场',2],['C02','小川','会场',0],['C03','小石','会场',1]]
    def create(selected):
        bundle={};index=[]
        for row in selected:
            code,name,group,order=row;file=code+'-certificate.pdf'
            bundle[file]=pdfpages([('参与证书',name+'　报名号 '+code,'本地培训演练')]);index.append([file,code,name,1])
        bundle['index.csv']=tab('文件 编号 姓名 页数',index)
        return {'certificates.zip':archive(bundle)}
    good=roster[2:] if k=='OF025'else [roster[2],roster[0]]
    return {'roster.csv':tab('编号 姓名 组 签到顺序',roster),'template.txt':'参与证书　{{姓名}}　报名号 {{编号}}'.encode()},create(good),create(roster[:2 if k=='OF025'else 3])
def checkcert(k,inp,out):
    roster=readtab(inp['roster.csv']);selected=[r for r in roster if r[2]=='乙'] if k=='OF025'else sorted((r for r in roster if int(r[3])>0),key=lambda r:int(r[3]))[:2]
    pack=members(out['certificates.zip']);index=readtab(pack['index.csv']);expected=[(r[0],r[1]) for r in selected]
    ok=[];names=[]
    for file,code,name,count in index:
        pages=pdftext(pack[file]);names.append(file)
        ok.append(len(pages)==int(count)==1 and pages[0].count(name)==1 and code in pages[0]and file.startswith(code)and '{{'not in pages[0]and '�'not in pages[0])
    return {'报名及签到顺序':[(code,name)for f,code,name,cnt in index]==expected,'每人单页且标识与文本匹配':all(ok),'无额外身份资料':set(names+['index.csv'])==set(pack)}
for k in ['OF025','CR024']:
    register(k,'按名单或签到顺序抽取证书并解析真实 PDF','平铺 certificates.zip 含每份报名号开头的 PDF 与 index.csv，列序为文件、编号、姓名、页数。','对复杂字体缺字与版面质量另作视觉抽查。',lambda s,r,k=k:checkcert(k,s,r),lambda k=k:certificates(k),'PDF 文件包','certificates.zip')
def tablecards():
    guests=[['P1','周宁','主讲'],['P2','林文','主讲'],['H1','小乔','主持'],['A1','志愿甲','志愿者'],['A2','志愿乙','志愿者'],['A3','志愿丙','志愿者'],['A4','志愿丁','志愿者']]
    def pieces(items):
        raw={};full=[]
        for id,name,role in items:
            row=(name,role,'现场交流');full.append(row);raw[id+'.pdf']=pdfpages([row])
        return {'individual.zip':archive(raw),'merged.pdf':pdfpages(full)}
    return {'people.csv':tab('代号 显示名 角色',guests)},pieces([guests[2],*guests[:2]]),pieces(guests[:2])
def cardcheck(i,o):
    people=readtab(i['people.csv']);wanted=sorted((r for r in people if r[2]!='志愿者'),key=lambda r:r[2]!='主持')
    pack=members(o['individual.zip']);pages=pdftext(o['merged.pdf'])
    return {'角色与独立文件':set(pack)=={id+'.pdf'for id,name,role in wanted},
    '合订页数与顺序':len(pages)==len(wanted)and all(name in x and role in x for (id,name,role),x in zip(wanted,pages)),
    '逐页内容及角色一致':all(x+'.pdf'in pack and pdftext(pack[x+'.pdf'])==[pages[j]] for j,(x,name,role)in enumerate(wanted)),'无无关人员':not any('志愿'in page for page in pages)}
register('OF116','逐人 PDF 和合订 PDF 的成员、身份、顺序与页数','交 individual.zip 与 merged.pdf。独立文件按代号.pdf 命名，主讲相对顺序不变。','成品印刷观感、实际使用和真实身份保密另核。',cardcheck,tablecards,'PDF 文件包','merged.pdf')
def letterbundle():
    rows=[['U1','星河服务站','联络甲'],['U2','青山服务站','联络乙'],['U3','春水服务站','']];mail='service@example.invalid'
    def package(active):
        docs={id+'.pdf':pdfpages([('征求意见函草稿',label+'　'+(contact or mail),'仅供内部核对')])for id,label,contact in active}
        return {'letters.zip':archive(docs)}
    return {'contacts.csv':tab('标识 收文单位 联系人',rows),'form.json':js({'统一邮箱':mail,'拟稿模板':'{{单位}}　{{联系人}}'})},package(rows),package(rows[:2])
def checkletters(s,r):
    docs=members(r['letters.zip']);roster=readtab(s['contacts.csv']);fallback=strict(s['form.json'])['统一邮箱']
    texts={name:''.join(pdftext(raw))for name,raw in docs.items()}
    checks={'三家单位各一份':set(texts)=={u+'.pdf'for u,name,contact in roster},'无未填占位符':not any(re.search('[{}]',value)for value in texts.values())}
    for id,name,contact in roster:
        doc=texts.get(id+'.pdf','')
        checks[id+'收文主体与联系方式']=name in doc and(contact or fallback)in doc and all(other not in doc for j,other,_ in roster if j!=id)
    return checks
register('WK045','缺联系人时使用许可邮箱并逐函核对','交 letters.zip，按收文代号.pdf 命名，不发信。','不评估发文效力、实际送达和收文机构身份。',checkletters,letterbundle,'PDF 函件','letters.zip')
def privacy():
    name='模拟人甲';phone='DEMO-PHONE-7';id='STAFF-A09'
    def make(internal,raw=False):
        return pdfpages([('操作手册','培训部　五月八日'+('　'+name+' '+id if internal else''),phone if raw else'仅供培训')],author=name if internal else None)
    return {'source.pdf':make(True,True),'visibility.json':js({'公开':['培训部','五月八日'],'内部':[name,id],'手机':phone})},{'public.pdf':make(False)},{'public.pdf':make(True)}
def safety(s,r):
    d=pdfread(r['public.pdf']);rules=strict(s['visibility.json']);words=''.join(compact(p.get_text())for p in d)
    restricted=rules['内部']+[rules['手机']]
    return {'保留公开字段':all(x in words for x in rules['公开']),'敏感词不在可提取内容与文档属性':all(x not in words+str(d.metadata)for x in restricted),'属性中无作者和修订人':not d.metadata.get('author') and not d.metadata.get('creator'),
    '无批注、图片、附件及旧修订':not d.embfile_count()and not d.get_xml_metadata()and not any(list(p.annots())or p.get_images()for p in d)and d.version_count==1}
register('OF031','检查 PDF 文本层、属性、批注与附件','交 public.pdf，本题只含原生文本及装饰色块，不使用位图替代或遮盖文字。','限定练习材料中的合成字段。人工复查可视残留、其他对象及真实分发边界，不能据此出具脱敏保证。',safety,privacy,'PDF 文本与属性','public.pdf')
class LinkTable(HTMLParser):
    def __init__(self,b):
        super().__init__();self.rows=[];self.active=False;self.feed(b.decode())
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.rows.append(dict(attrs))
        if tag in ('script','embed','iframe','object'):self.active=True
def volumes():
    rows=[['T1','技术','2027-05-03',2],['T2','技术','2027-05-05',4],['B1','商务','2027-04-04',2],['B2','商务','2027-05-04',1],['B3','商务','2027-04-19',3],['X1','作废','2027-06-20',1]]
    assets={id+'.pdf':pdfpages([(category+'卷 '+id,day,str(j+1))for j in range(pages)])for id,category,day,pages in rows}
    def page(index):
        links=''.join(f'<p><a href="../input/{id}.pdf" data-id="{id}" data-date="{day}" data-pages="{n}">{id}　{day}　{n}页</a></p>'for id,category,day,n in index)
        return {'index.html':('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>材料索引</title><h1>材料索引</h1>'+links+'</html>').encode()}
    return assets,page([rows[3],rows[4],rows[2]]),page(rows[:2])
def check_vol(s,r):
    page=LinkTable(r['index.html']);valid=[]
    for f,raw in s.items():
        txt=pdftext(raw)
        if '商务卷'in txt[0]:valid.append((f[:-4],re.search(r'2027-\d\d-\d\d',txt[0])[0],len(txt)))
    valid.sort(key=lambda x:x[1],reverse=True)
    return {'仅取商务卷并按实际封面日期倒序':[(x['data-id'],x['data-date'],int(x['data-pages']))for x in page.rows]==valid,'相对链接逐份定位':all(x['href']=='../input/'+x['data-id']+'.pdf'and x['data-id']+'.pdf'in s for x in page.rows)and not page.active}
register('OF034','解析每份 PDF 封面日期、实际页数及链接','交 index.html。每行一个链接，href 为 ../input/卷号.pdf，data-id、data-date、data-pages 记录卷号、日期、页数。','不评价投标符合性或扫描 OCR。',check_vol,volumes,'PDF 与 HTML 链接','index.html')
def qrcitations():
    refs=[['M1','manual','1','D1','?utm_source=first'],['M2','manual','1','D1','?ref=weekly'],['M3','manual','2','D2',''],['M4','review','1','D3',''],['M5','guide','1','D4','']]
    def page(merge):
        targets=['M1','M1'if merge else'M2','M3','M5'];keep=[x[0]for x in refs if x[0]!='M2' or not merge]
        source=''.join(f'<p>段落 {j}　<a href="#r{keep.index(t)+1}" data-ref="{t}">[{keep.index(t)+1}]</a></p>'for j,t in enumerate(targets,1))
        labels=''.join(f'<p id="r{j}"><a data-source="{id}" href="../input/{id}.txt">[{j}] {id}</a></p>'for j,id in enumerate(keep,1))
        return {'index.html':('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>参考文献</title><h1>手册引用</h1>'+source+'<h2>参考资料</h2>'+labels+'</html>').encode()}
    return {'catalog.csv':tab('标识 标题 版本 内容码 追踪',refs),'links.json':js(['M1','M2','M3','M5']),**{x[0]+'.txt':('模拟手册资料 '+x[3]).encode()for x in refs}},page(True),page(False)
def check_refs(s,r):
    table=readtab(s['catalog.csv']);candidates={};aliases={}
    for id,name,v,key,tracking in table:
        ident=(name,v,sha(s[id+'.txt']));base=candidates.setdefault(ident,id);aliases[id]=base
    expected=list(candidates.values());actual=LinkTable(r['index.html']);all_refs=[x for x in actual.rows if 'data-source'in x];links=[x for x in actual.rows if 'data-ref'in x]
    from html.parser import HTMLParser
    wanted=[aliases[x]for x in strict(s['links.json'])]
    return {'同版同内容去重':[x['data-source']for x in all_refs]==expected,'局部锚点存在':len(links)==4 and [x['href']for x in links]==['#r'+str(expected.index(k)+1)for k in wanted] and all(('id="r'+str(i+1)+'"') in r['index.html'].decode()for i in range(4)), '引用与版本可达':not actual.active and [x['data-ref']for x in links]==wanted and all(x['href']=='../input/'+x['data-source']+'.txt' for x in all_refs)}
register('WK047','按稳定版本和正文摘要去重，再解析四个引用目标','交 index.html。文中引用以 data-ref 标识合并后的文献号并跳到 #r加序号，文末用 data-source 和 ../input/编号.txt。保留首次出现，序号从1起。','只验可达性、表内引用和版本分离，不评价引用格式。',check_refs,qrcitations,'HTML 交叉引用','index.html')
def bookmarks():
    import fitz
    titles=['正文','附件一','第一节','附件二','第二节','附件三','第三节'];d=fitz.open();table=[]
    for n,title in enumerate(titles):
        pg=d.new_page(width=400,height=540);pg.insert_text((42,85),title,fontname='china-s',fontsize=21);pg.insert_text((42,165),'Local materials / '+str(n+1),fontsize=14)
        table.append([2 if '节'in title else 1,title,n+1,65])
    pg=d.new_page(width=400,height=540);pix=fitz.Pixmap(fitz.csRGB,fitz.IRect(0,0,150,120),False);pix.clear_with(125);pg.insert_image((65,100,315,300),pixmap=pix)
    d[0].insert_link({'kind':fitz.LINK_URI,'from':fitz.Rect(42,146,225,181),'uri':'https://guide.example.invalid/'})
    def save(index):
        d.set_toc(index)
        return d.tobytes(garbage=4,deflate=True,no_new_id=True)
    return {'source.pdf':save([])},{'bookmarks.pdf':save(table)},{'bookmarks.pdf':save([x for x in table if '附件'in x[1]])}
def check_bookmarks(i,o):
    import fitz
    orig=pdfread(i['source.pdf']);new=pdfread(o['bookmarks.pdf']);hier=new.get_toc(simple=False)
    expected=[]
    for j,page in enumerate(orig):
        title=page.get_text().strip().splitlines()
        if title:expected.append([2 if '节'in title[0]else 1,title[0],j+1])
    return {'标题页与层级精确':expected==[r[:3]for r in hier],'实际投影坐标与标题':all(abs(new[page-1].search_for(title)[0].y0-dest['to'].y)<25 for _,title,page,dest in hier),
    '原有跳转与页面像素':len(new)==len(orig) and [x.get('uri')for x in new[0].get_links()]==[x.get('uri')for x in orig[0].get_links()]and all(p.get_pixmap().digest==q.get_pixmap().digest for p,q in zip(orig,new))}
register('WK048','PDF 目录树、真实页码、目标坐标和页面渲染一致性','交 bookmarks.pdf，原有页面和链接不得变化。','仅验证给定文件的书签及标题锚点。',check_bookmarks,bookmarks,'PDF 导航','bookmarks.pdf')
def trim():
    mm=72/25.4
    pages=[(f'活动手册 {i}','正式内容保持不变','现场演练') for i in range(1,5)]
    original=pdfpages(pages,(154*mm,216*mm));mobile=pdfpages(pages,(148*mm,210*mm));doc=pdfread(original)
    for pg in doc:
        pg.set_trimbox(pg.rect+(3*mm,3*mm,-3*mm,-3*mm));pg.draw_line((0,3*mm),(2*mm,3*mm));pg.draw_line((3*mm,0),(3*mm,2*mm))
    printer=doc.tobytes(garbage=4,deflate=True,no_new_id=True)
    return {'source.pdf':printer},{'mobile.pdf':mobile},{'mobile.pdf':printer}
def trimcheck(s,r):
    pdf=pdfread(r['mobile.pdf']);w=148*72/25.4;h=210*72/25.4
    return {'四页真实裁后尺寸':len(pdf)==4 and all(abs(p.rect.width-w)<.1 and abs(p.rect.height-h)<.1 for p in pdf),'可检索文本一致':pdftext(s['source.pdf'])==pdftext(r['mobile.pdf']),'无外出血框':all(p.mediabox==p.cropbox==p.trimbox for p in pdf)}
register('CR025','四页裁切框、物理尺寸与搜索文字一致性','交 mobile.pdf，保持148乘210毫米。','实体印刷和颜色还原另行检查。',trimcheck,trim,'PDF 成品尺寸','mobile.pdf')
def compare_design():
    from PIL import Image,ImageDraw,ImageFont
    import fitz
    pages={'v1':[('WELCOME',70),('NEXT',55),('FIRST VISIT',70)],'v2':[('WELCOME',70),('NEXT',165),('RETURN VISIT',70)]}
    inputs={};images={}
    for ver,items in pages.items():
        doc=fitz.open()
        for j,(copy,x)in enumerate(items):
            pg=doc.new_page(width=420,height=240);pg.draw_rect(pg.rect,fill=(.93,.97,.95),color=None)
            pg.draw_rect((x-15,95,x+210,152),color=None,fill=(.1,.26,.33))
            pg.insert_text((x,132),copy,fontsize=20,color=(1,1,1))
        inputs[ver+'.pdf']=doc.tobytes(garbage=4,deflate=True,no_new_id=True)
    def image(n):
        canvas=Image.new('RGB',(840,240),'white')
        for j,key in enumerate(['v1.pdf','v2.pdf']):
            pix=pdfread(inputs[key])[n].get_pixmap();canvas.paste(Image.frombytes('RGB',(420,240),pix.samples),(420*j,0))
        draw=ImageDraw.Draw(canvas)
        for delta in (0,420):draw.rectangle((37+delta,83,406+delta,166),outline='#D0402A',width=5)
        buf=io.BytesIO();canvas.save(buf,format='PNG')
        return {'comparison.png':buf.getvalue(),'mapping.json':js({'页码':n+1,'旧文字':pages['v1'][n][0],'新文字':pages['v2'][n][0]})}
    return inputs,image(2),image(1)
def designcheck(s,r):
    from PIL import Image
    import fitz
    d=strict(r['mapping.json']);im=Image.open(io.BytesIO(r['comparison.png'])).convert('RGB');original,revised=pdfread(s['v1.pdf']),pdfread(s['v2.pdf'])
    changed=[j+1 for j,(p,q)in enumerate(zip(original,revised)) if p.get_text()!=q.get_text()]
    verify=True
    for j,pg in enumerate([original[changed[0]-1],revised[changed[0]-1]]):
        pix=pg.get_pixmap();source=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        verify=verify and im.crop((420*j+54,96,420*j+280,149)).tobytes()==source.crop((54,96,280,149)).tobytes()
    return {'仅列文字变化的页':changed==[d['页码']],'文案与原始文件相符':d['旧文字']==original[changed[0]-1].get_text().strip()and d['新文字']==revised[changed[0]-1].get_text().strip(),'实际缩略图与变化区域一致':verify,'框选标记':im.size==(840,240) and all(im.getpixel((n+95,85))[0]>190 and im.getpixel((n+95,85))[1]<135 for n in (0,420))}
register('CR028','比较 PDF 文字变化和标注图中的真实区域','交 mapping.json 和 comparison.png，分别记录页码、旧文字、新文字。两页按原尺寸左右并列，在第83至166像素区域外框标红，保留内部字形。','按固定图框检查变化，其他相似布局需另行复核。',designcheck,compare_design,'PDF 与标注图','comparison.png')
def columns():
    import fitz
    paragraphs=[(f'P{i:02d}','Review paragraph '+str(i))for i in range(1,11)]
    entries=[(id,content,12)for id,content in paragraphs]
    def make(adjust):
        doc=fitz.open();page=doc.new_page(width=440,height=344)
        for j,(id,content,space)in enumerate(entries):
            x=25 if j<5 else 240;row=j%5
            pos=55+row*(31+2*space)
            if j==9:
                if adjust:pos-=12
                else:page=doc.new_page(width=440,height=344);x=25;pos=55
            page.insert_text((x,pos),id+' '+content,fontsize=11)
            if j==9:page.insert_text((x,pos+19),'Final full line.',fontsize=11)
        return doc.tobytes(garbage=4,deflate=True,no_new_id=True)
    src=make(False)
    return {'original.pdf':src,'spacing.csv':tab('段号 段前 段后',[[id,space,space]for id,content,space in entries])},{'result.pdf':make(True),'changes.csv':tab('段号 段前 段后',[['P10',0,12]])},{'result.pdf':src,'changes.csv':tab('段号 段前 段后',[])}
def columncheck(i,o):
    d=pdfread(o['result.pdf']);old=pdfread(i['original.pdf']);raw=readtab(o['changes.csv'])
    spans=[s for page in d for b in page.get_text('dict')['blocks'] for l in b.get('lines',[])for s in l['spans']]
    before={w[4]:w[1]for p in old for w in p.get_text('words')if re.fullmatch('P[0-9]{2}',w[4])}
    after={w[4]:w[1]for p in d for w in p.get_text('words')if re.fullmatch('P[0-9]{2}',w[4])}
    changes={name for name in before if abs(before[name]-after.get(name,-1))>.1}
    return {'单页双栏全文':len(d)==1 and ''.join(pdftext(o['result.pdf']))==''.join(pdftext(i['original.pdf'])),'字号及有效版心':all(s['size']>=10 and s['bbox'][3]<294 for s in spans),'段落定位与间距':changes=={r[0]for r in raw}=={'P10'}and all(0<=int(v)<=12 for _,before,after in raw for v in [before,after])}
register('CR030','双栏全文、页数、字号与变动段号','交 result.pdf 和 changes.csv，列为段号、段前、段后。保留两栏，版心底边294磅。','仅检查渲染后坐标和字号，不能从 PDF 验证编辑器中实际设置的段落间距。',columncheck,columns,'PDF 版面','result.pdf')
