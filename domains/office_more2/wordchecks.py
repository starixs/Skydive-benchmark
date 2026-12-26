"""Inspect editable document structures with an independently exported PDF when needed."""
from core import *
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
RR='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def text(node):return ''.join(v.text or '' for v in node.findall('.//{*}t'))
def texts(doc):return [text(p)for p in doc.findall('.//{*}p')]
def fit(blob):
    import fitz
    return fitz.open(stream=blob,filetype='pdf')
def inspect(k,s,v):
    before=members(s['input.docx']);after=members(v['result.docx'])
    orig=xml(before['word/document.xml']);doc=xml(after['word/document.xml'])
    checks={'无附加可执行载荷':not any(key.endswith(('.bin','.exe','.js')) for key in after)}
    def add(label,pass_):checks[label]=bool(pass_)
    if k=='WK038':
        ind=doc.findall('.//{*}ind');names=strict(s['guide.json'])['附件名']
        add('三条名称、编号及非空格制表位',all(x in text(doc) for x in names) and not re.search(r'附件[123] {2,}',text(doc)) and len(doc.findall('.//{*}r/{*}tab'))==3)
        add('原生悬挂缩进20毫米',len(ind)==3 and all(abs(int(x.get(W+'left','0'))-1134)<=1 and x.get(W+'left')==x.get(W+'hanging') for x in ind))
        pdf=fit(v['preview.pdf']);words=pdf[0].get_text('words')
        extra=[w for w in words if w[1]>125 and not w[4].startswith('附件')]
        add('实际折行位置一致',len(extra)>=5 and max(abs(x[0]-127.6)for x in extra)<2)
    elif k=='WK039':
        pdf=fit(v['preview.pdf']);pages=[pg.get_text()for pg in pdf];hits=[n+1 for n,x in enumerate(pages)if '版记'in x]
        add('正文后单一偶数末页',len(pdf)==6 and hits==[6] and all(x.strip()for x in pages))
        boxes=pdf[-1].search_for('版记')
        add('版记确在末页底部',len(boxes)==1 and boxes[0].y0>pdf[-1].rect.height*.82)
        add('正文原件未改',text(doc)==text(orig) and len(doc.findall('.//{*}pageBreakBefore'))==5)
    elif k=='WK040':
        src=strict(s['signers.json']);pdf=fit(v['preview.pdf']);lines=[''.join(x.split())for x in pdf[0].get_text().splitlines()]
        add('签发区三组各自同一行',all(role+name in lines for role,name in src['签发区']))
        add('直录内容与换行',not doc.findall('.//{*}br') and ''.join(text(orig).split())==''.join(text(doc).split()))
        add('保留原文字号与行距',before['word/styles.xml']==after['word/styles.xml'] and len([a for a in doc.findall('.//{*}spacing')if a.get(W+'line')==str(src['行距磅']*20)])==3)
    elif k=='WK043':
        fields=doc.findall('.//{*}fldSimple');expr=[node.get(W+'instr','').strip().split()for node in fields]
        seq=[args[1]for args in expr if args[0]=='SEQ'];refs=[args[1] for args in expr if args[0]=='REF']
        add('真实的分章计数和交叉引用',seq==['Figure1','Figure1','Figure2','Figure2']and refs==['FIG1','FIG3','FIG4'])
        add('四幅原图和书签',all(after.get(key)==value for key,value in before.items()if key.startswith('word/media/'))and len(doc.findall('.//{*}bookmarkStart'))==4)
        add('缓存题注和引用对应', [text(x)for x in fields if x.get(W+'instr','').strip().startswith('REF')]==['1-1','2-1','2-2'])
        # An inserted item in chapter one must not affect the counter in chapter two.
        counts=Counter();trial=[]
        for name in seq[:1]+seq:
            counts[name]+=1;trial.append(counts[name])
        add('独立推演插图后章内重排',trial==[1,2,3,1,2])
    elif k=='WK044':
        pdf=fit(v['preview.pdf']);ori=[n+1 for n,x in enumerate(doc.findall('.//{*}sectPr')) if x.find('{*}pgSz').get(W+'orient')=='landscape']
        add('仅宽表所在分节横向',ori==[10]and [n+1 for n,p in enumerate(pdf)if p.rect.width>p.rect.height]==[10])
        add('三十页页码、逐页定位符与非空',len(pdf)==30 and all(str(i+1)in p.get_text().splitlines()and f'P{i+1:02d}'in p.get_text() for i,p in enumerate(pdf)))
        add('正文和两张表格数据未改',text(doc)==text(orig) and len(doc.findall('.//{*}tbl'))==2)
    elif k=='OF022':
        fld=' '.join(x.text or ''for x in doc.findall('.//{*}instrText'));bookmarks={x.get(W+'name')for x in doc.findall('.//{*}bookmarkStart')}
        links=doc.findall('.//{*}hyperlink');targets=[x.get(W+'anchor')for x in links]
        add('原生目录域和十二个可达标题','TOC'in fld and '1-3'in fld and len(targets)==12 and len(set(targets))==12 and set(targets)<=bookmarks)
        add('加粗正文不在目录',all('看起来像标题'not in text(h)for h in links)and '看起来像标题'in text(doc))
        add('点线及右对齐',len([x for x in doc.findall('.//{*}tabs/{*}tab')if x.get(W+'val')=='right'and x.get(W+'leader')=='dot'])==12)
        add('更新后仍可导出两页',len(fit(v['preview.pdf']))==2)
    elif k=='OF024':
        def edits(z):return {x.get(W+'id'):(x.get(W+'author'),text(x))for x in z.findall('.//{*}ins')}
        base=edits(orig);left=edits(doc)
        add('只接受陈澄的修订',left=={i:r for i,r in base.items()if r[0]=='方宁'} and text(orig)==text(doc))
        add('批注内容、锚点与未决状态',before['word/comments.xml']==after['word/comments.xml'] and len(doc.findall('.//{*}commentReference'))==4)
        add('剩余作者和所在节',csvrows(readtab(v['remaining.csv']),[[i,author,'第'+i+'节']for i,(author,_)in left.items()]))
    elif k=='OF026':
        ids=[x.get(W+'id')for x in doc.findall('.//{*}endnoteReference')]
        add('四处正文尾注且无脚注残留',ids==['1','2','3','4']and not doc.findall('.//{*}footnoteReference'))
        if 'word/endnotes.xml' in after:
            notes=xml(after['word/endnotes.xml']);urls=xml(after['word/_rels/endnotes.xml.rels'])
            by={r.get('Id'):r.get('Target')for r in urls}
            cited={x.get(W+'id'):by[x.find('.//{*}hyperlink').get(RR+'id')]for x in notes if x.get(W+'id')in ids}
            add('每个锚点指向指定链接',cited=={str(n):row[1]for n,row in enumerate(readtab(s['sources.csv']),1)})
        else:add('尾注部件存在',False)
        add('原文与资料表未改',text(orig)==text(doc))
    elif k=='OF027':
        data=strict(s['pilot.json']);x=texts(doc);intro=x[1]
        expected=100*data['完成']/data['试用']
        add('试用后完成率与计数',f'{expected:g}%'in intro and all(str(data[a])+'家'in intro for a in ['试用','完成'])and'试用'in intro)
        add('原因与去身份化',x[-3:]==data['原因']and '@'not in text(doc))
        add('实际一页',len(fit(v['preview.pdf']))==1)
    return checks
PDF={'WK038','WK039','WK040','WK044','OF022','OF027'}
for k,label in [('WK038','段落缩进、制表位与实际续行'),('WK039','双面文档版记和页底位置'),('WK040','姓名及职务同一行与行距'),('WK043','动态 SEQ 和 REF 域及书签'),('WK044','分节方向与连续页码'),('OF022','可更新目录域与书签链接'),('OF024','Word 作者修订与原生批注'),('OF026','尾注部件及真实链接关系'),('OF027','试点完成率与一页版式')]:
    spec='用 input.docx 生成 result.docx，保留稳定标识与其他对象。'
    if k in PDF:spec+='另附与终稿对应的 preview.pdf。'
    if k=='OF024':spec+='附 remaining.csv，列为修订号、作者、节。'
    if k=='WK043':spec+='采用 Figure1 和 Figure2 两个原生 SEQ 序列。'
    register(k,label,spec,'核对文件中的原生对象与部分可见结果。换字体、实际打印、开放文案质量、用户环境的域刷新和候选 PDF 与 DOCX 的全面一致性仍须另核。',lambda i,o,k=k:inspect(k,i,o),None,'DOCX 结构与版式','result.docx')
