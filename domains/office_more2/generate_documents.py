"""One-time construction of fully editable Word controls, no external templates."""
from core import *
import docx
from docx.shared import Pt,Cm,RGBColor
from docx.enum.section import WD_SECTION,WD_ORIENT
from docx.enum.text import WD_TAB_ALIGNMENT,WD_TAB_LEADER,WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
DREL='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
TYPES='http://schemas.openxmlformats.org/package/2006/content-types'
def X(tag,**values):
    z=OxmlElement('w:'+tag)
    for name,v in values.items():z.set(qn('w:'+name),str(v))
    return z
def run(label):
    r=X('r');t=X('t');t.text=label;r.append(t);return r
def field(p,code,cache):
    e=X('fldSimple',instr=code);e.append(run(cache));p._p.append(e)
def mark(p,number,name,body):
    p._p.append(X('bookmarkStart',id=number,name=name));body();p._p.append(X('bookmarkEnd',id=number))
def base():
    d=docx.Document();s=d.sections[0];s.page_width=Cm(21);s.page_height=Cm(29.7)
    s.left_margin=s.right_margin=Cm(2.5);s.top_margin=s.bottom_margin=Cm(2.7)
    for name in ['Normal','Title','Heading 1','Heading 2','Heading 3']:
        style=d.styles[name];style.font.name='Arial';style.element.rPr.rFonts.set(qn('w:eastAsia'),'Hiragino Sans GB')
        style.font.color.rgb=RGBColor.from_string('183951' if name!='Heading 2' else '177465')
    normal=d.styles['Normal'];normal.font.size=Pt(12);normal.paragraph_format.space_after=Pt(9)
    return d
def extra_notes(path,kind,sources):
    files=members(path.read_bytes())
    content=etree.fromstring(files['[Content_Types].xml'])
    etree.SubElement(content,'{'+TYPES+'}Override',PartName=f'/word/{kind}s.xml',ContentType=f'application/vnd.openxmlformats-officedocument.wordprocessingml.{kind}s+xml')
    files['[Content_Types].xml']=etree.tostring(content,encoding='utf-8',xml_declaration=True)
    refs=etree.fromstring(files['word/_rels/document.xml.rels'])
    etree.SubElement(refs,'{'+REL+'}Relationship',Id='rId90',Type=DREL+'/'+kind+'s',Target=kind+'s.xml')
    files['word/_rels/document.xml.rels']=etree.tostring(refs,encoding='utf-8',xml_declaration=True)
    notes=etree.Element('{'+W+'}'+kind+'s',nsmap={'w':W,'r':DREL})
    links=etree.Element('{'+REL+'}Relationships',nsmap={None:REL})
    for j,k in [(-1,'separator'),(0,'continuationSeparator')]:
        note=X(kind,id=j,type=k);p=X('p');r=X('r');r.append(X(k));p.append(r);note.append(p);notes.append(note)
    for j,(label,href)in enumerate(sources,1):
        elem=X(kind,id=j);p=X('p');r=X('r');r.append(X(kind+'Ref'));p.append(r);p.append(run('  '))
        hyperlink=X('hyperlink');hyperlink.set(qn('r:id'),'rId'+str(j));hyperlink.append(run(label));p.append(hyperlink);elem.append(p);notes.append(elem)
        etree.SubElement(links,'{'+REL+'}Relationship',Id='rId'+str(j),Type=DREL+'/hyperlink',Target=href,TargetMode='External')
    files['word/'+kind+'s.xml']=etree.tostring(notes,encoding='utf-8',xml_declaration=True)
    files['word/_rels/'+kind+'s.xml.rels']=etree.tostring(links,encoding='utf-8',xml_declaration=True)
    path.write_bytes(archive(files))
def build(k,stage):
    d=base();input_=stage=='input';good=stage=='reference'
    base_dir=ROOT/'cases'/k/stage;base_dir.mkdir(parents=True,exist_ok=True);dst=base_dir/('input.docx'if input_ else'result.docx')
    def attach(name,raw):
        if input_:(base_dir/name).write_bytes(raw if isinstance(raw,bytes) else js(raw))
    if k=='WK038':
        d.add_heading('附件说明',0);notes=['试点单位现场设备检查记录、入场名单确认程序及分批演练时段安排与物资准备情况汇总表','系统交接清单','各区域现场实施与异常情况回退方案确认记录、负责人说明与跨部门联络方式及日程安排表']
        for i,n in enumerate(notes,1):
            p=d.add_paragraph();p.paragraph_format.line_spacing=Pt(24);p.paragraph_format.tab_stops.add_tab_stop(Cm(2))
            if good:
                p.paragraph_format.left_indent=Cm(2);p.paragraph_format.first_line_indent=Cm(-2)
            p.add_run('附件'+str(i));p.add_run('   ' if input_ else '\t');p.add_run(n)
        attach('guide.json',{'编号左缘毫米':0,'名称起点毫米':20,'附件名':notes})
    elif k=='WK039':
        for j in range(1,6):
            h=d.add_heading('模拟来函' if j==1 else '正文第'+str(j)+'页',0)
            if j>1:h.paragraph_format.page_break_before=True
            d.add_paragraph('说明第'+str(j)+'节。本页为离线演练的固定内容。')
        if good:
            p=d.add_paragraph();p.paragraph_format.page_break_before=True
        else:p=d.add_paragraph()
        p.paragraph_format.space_before=Cm(23.05 if good else 18)
        p.add_run('版记　试点资料室印发')
        attach('layout.json',{'原正文页数':4,'附表增页':1,'排版模式':'双面','要求':'版记只能出现在最终偶数页底部'})
    elif k=='WK040':
        d.add_heading('会签安排',0);d.add_paragraph('本文用于内部排版演练，不含真实签章。')
        names=[('项目负责人','林杉'),('质量与验收负责人','顾小禾'),('资料管理员','周航')]
        for idx,(role,name)in enumerate(names):
            p=d.add_paragraph();p.paragraph_format.line_spacing=Pt(25)
            p.add_run(role)
            p.add_run(('\n' if not good and idx==1 else '　')+(name[0]+'\n'+name[1:]if input_ and idx==1 else name))
        d.add_paragraph('本页正文与会签人标识应保持原样。')
        attach('signers.json',{'签发区':names,'正文字号':12,'行距磅':25})
    elif k=='WK043':
        d.add_heading('试点图册',0)
        from PIL import Image,ImageDraw
        for j in range(4):
            chapter=j//2+1;number=j%2+1
            if j%2==0:
                p=d.add_heading('第'+str(chapter)+'章',level=1)
                if j==2:p.paragraph_format.page_break_before=True
            image=Image.new('RGB',(360,100),'#E6F2F0');painter=ImageDraw.Draw(image)
            for col in range(4):painter.rectangle((40+col*72,93-(15+(j+col)%4*19),81+col*72,93),fill='#196651'if col!=j else'#E38F4C')
            buf=io.BytesIO();image.save(buf,'PNG');buf.seek(0);d.add_picture(buf,width=Cm(10))
            p=d.add_paragraph();p.add_run('图')
            def build_number():
                if good:p.add_run(str(chapter)+'-')
                field(p,' SEQ Figure'+(str(chapter)if good else'')+' ',str(number if good else j+1))
            mark(p,j+1,'FIG'+str(j+1),build_number)
        d.add_paragraph('章节交叉引用')
        for j in [1,3,4]:
            p=d.add_paragraph('详见图');field(p,' REF FIG'+str(j)+' \\h ',str((j-1)//2+1)+'-'+str((j-1)%2+1) if good else str(j))
    elif k=='WK044':
        footer=d.sections[0].footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT;field(footer,' PAGE ','1')
        for num in range(1,31):
            s=d.sections[0]if num==1 else d.add_section(WD_SECTION.NEW_PAGE)
            wide=(num==10 if good else num in [9,10,11]if not input_ else False)
            s.orientation=WD_ORIENT.LANDSCAPE if wide else WD_ORIENT.PORTRAIT
            s.page_width=Cm(29.7 if wide else 21);s.page_height=Cm(21 if wide else 29.7)
            d.add_heading({9:'第九节　情况说明',10:'附表　阶段对照',11:'阶段说明',12:'第十节　后续工作',30:'附录　小表'}.get(num,f'演练材料 {num}'),0)
            d.add_paragraph('稳定定位标识 P'+str(num).zfill(2))
            if num in (10,30):
                table=d.add_table(rows=4,cols=8 if num==10 else 2);table.style='Table Grid';table.autofit=False
                for j,row in enumerate(table.rows):
                    for l,cell in enumerate(row.cells):cell.text=f'{j+1} · {l+1}'
            else:d.add_paragraph('本段文字保留原样，不纳入表格页的版面变化。')
        attach('pages.json',{'表格正文页':10,'前导页':9,'说明页':11,'总页数':30})
    elif k=='OF022':
        labels=[(1,'准备'),(2,'开场'),(3,'名单'),(2,'材料'),(3,'文件'),(1,'实践'),(2,'操作'),(3,'验证'),(2,'协作'),(1,'总结'),(2,'反馈'),(3,'复核')]
        d.add_heading('目录',0)
        if not input_:
            last=3 if good else 2
            for j,(n,title) in enumerate(labels):
                if n>last:continue
                p=d.add_paragraph();p.paragraph_format.left_indent=Cm((n-1)*.8)
                p.paragraph_format.tab_stops.add_tab_stop(Cm(15),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
                if j==0:
                    r=p.add_run();r._r.append(X('fldChar',fldCharType='begin'))
                    instr=X('instrText');instr.text=f' TOC \\o "1-{last}" \\h \\z ';p.add_run()._r.append(instr);p.add_run()._r.append(X('fldChar',fldCharType='separate'))
                link=X('hyperlink',anchor='T'+str(j));link.append(run(title));p._p.append(link);p.add_run('\t');field(p,' PAGEREF T'+str(j)+' \\h ','2')
            p.add_run()._r.append(X('fldChar',fldCharType='end'))
        for j,(n,title)in enumerate(labels):
            p=d.add_paragraph(style=f'Heading {n}');mark(p,j+1,'T'+str(j),lambda:p.add_run(title))
            if j==0:p.paragraph_format.page_break_before=True
        d.add_paragraph().add_run('看起来像标题的正文').bold=True
    elif k=='OF024':
        d.add_heading('修订工作稿',0);kept=[]
        authors=['方宁','陈澄','方宁','陈澄','陈澄'];phrases=['补齐编号','更新日期','调整入口','补列来源','核对清单']
        for j,(author,phrase)in enumerate(zip(authors,phrases),1):
            section='第'+str(j)+'节';p=d.add_paragraph();seed_run=p.add_run(section+'　')
            keep=input_ or (author=='方宁' if good else author=='陈澄')
            if keep:
                change=X('ins',id=j,author=author,date=f'2027-03-0{j}T10:00:00Z');change.append(run(phrase));p._p.append(change);kept.append([j,author,section])
            else:p.add_run(phrase)
            if j<5:d.add_comment(seed_run,text='核对本节说明'+str(j),author='编辑组',initials='ED')
        if not input_:(base_dir/'remaining.csv').write_bytes(tab('修订号 作者 节',kept))
    elif k=='OF026':
        references=[('来源'+str(j),'https://research.example.invalid/r'+str(j))for j in range(1,5)]
        d.add_heading('项目资料汇总',0);kind='endnote'if good else'footnote'
        for j in range(1,5):
            p=d.add_paragraph();p.add_run('样件引文'+str(j)+'　')
            mark(p,j,'REF'+str(j),lambda:p.add_run('['+str(j)+']'))
            if not input_:p.add_run()._r.append(X(kind+'Reference',id=j))
        d.add_heading('来源目录',1)
        for label,url in references:d.add_paragraph(label+'　'+url)
        attach('sources.csv',tab('资料 地址',references))
    elif k=='OF027':
        attach('pilot.json',{'受邀':20,'试用':12,'完成':9,'原因':['无法登录','未找到入口','超过体验时间']})
        d.add_heading('试点摘要',0)
        if not input_:
            d.add_paragraph('已试用的12家中，9家完成，试用后完成率为75%。'if good else'受邀20家，12家试用，试用率为60%。')
            d.add_heading('未完成的三项原因',1)
            for reason in ['无法登录','未找到入口','超过体验时间']:d.add_paragraph(reason,style='List Bullet')
    d.save(dst)
    if k=='OF026' and not input_:extra_notes(dst,kind,references)
if __name__=='__main__':
    for k in ['WK038','WK039','WK040','WK043','WK044','OF022','OF024','OF026','OF027']:
        for t in ['input','reference','negative']:build(k,t)
