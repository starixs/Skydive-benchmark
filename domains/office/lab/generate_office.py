"""Build original test fixtures and controlled outcomes, without any online services."""
from pathlib import Path
import json,io
import docx, pptx, xlsxwriter
from docx.shared import Pt as WordPt, RGBColor as WordRGB
from docx.oxml.ns import qn
from pptx.util import Cm, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent
STAGES=('input','reference','negative')
IDS=['OF019','OF020','OF037','OF042','OF047','OF061','OF063','OF073','OF076','OF079','OF086']
DETAILS={
'OF019':('result.docx','按字符比较下标与颜色，同时检查正文、页眉与其他属性。','改了 H2O 但两处旧目标 CO2 也被改动。'),
'OF020':('result.docx','第六个正文段落使用第四段的引文样式并与下段同页。','仍沿用第二段的正文样式。'),
'OF037':('result.xlsx','核对周报合计、批注和两次变值重算。','把恰好正确的 45 写死成常数。'),
'OF042':('result.xlsx','利润页 B2 为销量，B3 为利润，B4 为保本销量。核对假设页保护与动态公式。','仍采用保守销量，保本数本身正确。'),
'OF047':('result.xlsx','摘要 B2 为增长率，C2 为基期名称，D2 为基期值。','显示环比文字却用去年四月作除数。'),
'OF061':('result.pptx','第五页须保留原生表格，只有甲店行浅红，甲店名称后加星号。','数字正确，但仍标了未达标的乙店。'),
'OF063':('result.pptx','以主图右边界校验说明框，检查文字对齐、图片和其他几何属性。','说明框仍靠主图左侧。'),
'OF073':('result.pptx','从配套台账读取四个区域。按最新口径列出未达标区域及相差的百分点。','沿用九成门槛，遗漏南区。'),
'OF076':('result.mp4','蓝块代主持、橙块代嘉宾。独立音轨第六秒响，源视频已同步。输出同样的 320×180、每秒30帧和12秒时长。','画面在声音前半秒切换，正确结果应晚半秒。'),
'OF079':('result.mp4','四块移动色标模拟四个镜头。每个镜头从源首帧起，按素材顺序组接。保留320×180及每秒24帧，节拍为半秒，片尾淡出半秒。','沿用四拍一切，成片只有八秒。'),
'OF086':('result.srt','闪色和短音模拟口型与旁白。输入字幕配原片，最终改用 voiceover.wav，检查各条相对最初字幕的偏移。','重复累加两次延迟，最终错移一秒。')}
def path(k,label,file=None):
    base=ROOT/'cases'/k/label;base.mkdir(parents=True,exist_ok=True)
    return base/(file or ('original.'+DETAILS[k][0].split('.')[-1] if label=='input' else DETAILS[k][0]))
def documentation():
    s=ROOT.parent/'seeds.jsonl'
    if not s.exists():s=ROOT/'selected.jsonl'
    seeds=[json.loads(t) for t in s.read_text().splitlines() if json.loads(t)['id'] in IDS]
    assert len(seeds)==len(IDS)
    (ROOT/'selected.jsonl').write_text(''.join(json.dumps(d,ensure_ascii=False)+'\n' for d in seeds))
    for d in seeds:
        k=d['id'];output,note,bad=DETAILS[k]
        text=f"""# {k} · {d['family']}

{d['setup']}

1. 语音　{d['prompt']}
2. 中途语音　{d['change']}
3. 补充文字　{d['append']}

只处理 input 内的模拟材料，在独立目录中交付 `{output}`。原始输入应当保持不变。

{note}

需要保护的对象包括{d['protect']}。
"""
        path(k,'input','task.md').write_text(text,encoding='utf-8')
def word(k,label):
    d=docx.Document();normal=d.styles['Normal']
    normal.font.name='Arial';normal.font.size=WordPt(13)
    normal.element.rPr.rFonts.set(qn('w:eastAsia'),'等线')
    normal.paragraph_format.space_after=WordPt(11)
    for s in d.sections:
        s.left_margin=docx.shared.Cm(2.7);s.right_margin=docx.shared.Cm(2.7)
        s.header.paragraphs[0].text='样品说明   /   零件编号 CO2' if k=='OF019' else '编辑训练   /   现场笔记'
        s.footer.paragraphs[0].text='内部样件     ·     '+k
    if k=='OF019':
        d.add_heading('样品说明',0)
        for prefix,formula,post in [('气体样品标记为 ','CO2','，置于一号展示柜。'),('水样简记为 ','H2O','，标签贴于透明瓶左侧。'),('校对时，再查一遍 ','CO2',' 的写法。')]:
            p=d.add_paragraph();p.add_run(prefix)
            for c in formula:
                r=p.add_run(c)
                if label=='negative' or label=='reference' and formula=='H2O':
                    r.font.color.rgb=WordRGB.from_string('174D83')
                    if c=='2':r.font.subscript=True
            p.add_run(post)
    else:
        for name,first,left in [('样例正文',26,0),('样例引文',0,26)]:
            style=d.styles.add_style(name,docx.enum.style.WD_STYLE_TYPE.PARAGRAPH)
            style.base_style=normal;style.paragraph_format.first_line_indent=WordPt(first);style.paragraph_format.left_indent=WordPt(left)
            if left:style.font.color.rgb=WordRGB.from_string('166873')
        for i,t in enumerate(['展台记录','展区设置三条体验路线，现场人员将分别记录用时。','首次单独操作','如果说明能再往前放一点，我就能自己完成。','第二次独立体验','刚贴上去的这张说明，我走到跟前才看清。','记录于上午第二场，访谈编号 S16。'],1):
            style={1:'Title',2:'样例正文',3:'Heading 2',4:'样例引文',5:'Heading 2'}.get(i,'Normal')
            if i==6 and label!='input':style='样例引文' if label=='reference' else '样例正文'
            p=d.add_paragraph(t,style)
            if i==6 and label!='input':p.paragraph_format.keep_with_next=True
    d.save(path(k,label))
def book(p):
    b=xlsxwriter.Workbook(str(p))
    def fmt(**kwargs):return b.add_format(dict(font_name='等线',font_size=12,valign='vcenter',**kwargs))
    formats=[fmt(bg_color='#123B53',font_color='#FFFFFF',bold=True),fmt(font_color='#153D51',bg_color='#EDF5F7'),fmt(font_color='#00594A',bg_color='#DDF4E7',bold=True),fmt(font_color='#00594A',bg_color='#DDF4E7',bold=True,num_format='0.0%')]
    def page(name,rows):
        w=b.add_worksheet(name);w.hide_gridlines(2);w.freeze_panes(1,0);w.set_column(0,4,20);w.fit_to_pages(1,1);w.set_landscape();w.set_paper(9);w.print_area(0,0,len(rows)-1,len(rows[0])-1)
        for i,row in enumerate(rows):
            w.set_row(i,30 if i==0 else 25);w.write_row(i,0,row,formats[0 if i==0 else 1])
        return w
    return b,page,formats
def sheet(k,label):
    b,page,f=book(path(k,label));good=label=='reference';orig=label=='input'
    if k=='OF037':
        w=page('周报',[['项目','状态','金额（元）'],['交通','已核',12],['文具','已核',15],['材料','已核',18],['快递','待核',25],['合计','','']])
        if orig:w.write_formula('C6','=SUM(C2:C3)',f[2],27)
        elif good:w.write_formula('C6','=SUMIF(B2:B5,"已核",C2:C5)',f[2],45)
        else:w.write_number('C6',45,f[2])
        if not orig:w.write_comment('C6','汇总 C2:C5，条件为 B2:B5 中状态等于已核。',{'author':'样件'})
    elif k=='OF042':
        page('假设',[['预算条件','取值'],['单价',80],['变动成本',50],['固定成本',1200],['保守销量',60],['积极销量',100]])
        w=page('利润',[['项目','本月'],['销量',''],['利润（元）',''],['保本销量','']])
        if not orig:
            w.write_formula('B2',"='假设'!B"+('6' if good else '5'),f[2],100 if good else 60)
            w.write_formula('B3',"=B2*('假设'!B2-'假设'!B3)-'假设'!B4",f[2],1800 if good else 600)
            w.write_formula('B4',"=ROUNDUP('假设'!B4/('假设'!B2-'假设'!B3),0)",f[2],40)
    else:
        page('月报',[['期间','订单量'],['去年四月',80],['今年三月',100],['今年四月',120]])
        w=page('摘要',[['指标','增长率','比较基期','基期值'],['四月增长率','','','']])
        if not orig:
            w.write('A2','四月环比',f[1]);w.write_formula('B2',"='月报'!B4/"+("D2" if good else "'月报'!B2")+"-1",f[3],.2 if good else .5)
            w.write_formula('C2',"='月报'!A3",f[2],'今年三月');w.write_formula('D2',"='月报'!B3",f[2],100)
    b.close()
def color(h):return RGBColor.from_string(h)
def rect(slide,x,y,w,h,c):
    z=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Cm(x),Cm(y),Cm(w),Cm(h));z.fill.solid();z.fill.fore_color.rgb=color(c);z.line.fill.background()
    return z
def label_text(z,text,size=18,fg='163C53',bold=False,align=PP_ALIGN.LEFT):
    f=z.text_frame;f.clear();f.margin_left=Cm(0);f.margin_right=Cm(0);f.margin_bottom=Cm(0);f.margin_top=Cm(0);f.vertical_anchor=MSO_ANCHOR.MIDDLE
    p=f.paragraphs[0];p.alignment=align;r=p.add_run();r.text=text;r.font.name='等线';r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=color(fg)
def textbox(s,name,x,y,w,h,text,*a):
    z=s.shapes.add_textbox(Cm(x),Cm(y),Cm(w),Cm(h));z.name=name;label_text(z,text,*a);return z
def canvas(prs,k,no,title,kicker):
    s=prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid();s.background.fill.fore_color.rgb=color('F7FAFC')
    rect(s,2,1.35,1.1,.13,'068275')
    textbox(s,'页眉',3.45,1.03,21,.73,kicker,13,'067064',True)
    textbox(s,'标题',2,2.05,29,1.9,title,30,'133951',True)
    textbox(s,'页码',2,16.45,26,.65,'业务资料   /   '+k+'                                      内部演示样件',11,'587184')
    textbox(s,'页序',28.6,16.32,1.4,.85,'%02d'%no,15,'066C66',True,PP_ALIGN.RIGHT)
    return s
def table(s,rows,tag='业务表',shade=-1):
    obj=s.shapes.add_table(len(rows),3,Cm(2),Cm(5.2),Cm(28),Cm(2.1*len(rows)));obj.name=tag
    t=obj.table;t.first_row=False;t.horz_banding=False
    for i,row in enumerate(rows):
        for j,val in enumerate(row):
            cell=t.cell(i,j)
            cell.fill.solid();cell.fill.fore_color.rgb=color('163C53' if i==0 else ('FDE2E2' if i==shade else 'E5EEF3' if i%2 else 'FFFFFF'))
            label_text(cell,val,18,'FFFFFF' if i==0 else '12344A',i==0 or j==0,PP_ALIGN.CENTER)
def product(n):
    data=io.BytesIO();im=Image.new('RGB',(600,350),('#DDEDEB','#E4E9F5')[n]);pen=ImageDraw.Draw(im)
    pen.rounded_rectangle((210,60,390,310),radius=45,fill=('#096C67','#274673')[n])
    pen.rounded_rectangle((240,38,360,88),radius=12,fill='#163442')
    pen.rectangle((210,140,390,220),fill='#FCF6E6')
    pen.ellipse((282,162,318,198),fill=('#096C67','#274673')[n]);im.save(data,format='PNG');data.seek(0)
    return data
def deck(k,stage):
    p=pptx.Presentation();p.slide_width=Cm(32);p.slide_height=Cm(18)
    orig=stage=='input';good=stage=='reference'
    if k=='OF061':
        for n,(title,note,values) in enumerate([
            ('三家门店如何完成预算','月度经营复盘',['甲店','乙店','丙店']),
            ('预算合计为 270 万元','三家门店的月初目标',['90 万元','100 万元','80 万元']),
            ('本月实际完成 265 万元','以月末入账数据为准',['95 万元','90 万元','80 万元']),
            ('各店与预算的差额','实际完成减去预算',['+5 万元','−10 万元','持平'])],1):
            s=canvas(p,k,n,title,note)
            for j,val in enumerate(values):
                x=2+j*9.6;rect(s,x,6.1,8.75,6.4,'163C53' if j==0 else 'DFECEE')
                textbox(s,f'门店{j}',x+.6,6.75,7.55,1,'门店 '+str(j+1) if n==1 else ['甲店','乙店','丙店'][j],16,'86D9CA' if j==0 else '067064',True)
                textbox(s,f'数值{j}',x+.6,8.4,7.55,2,val,25,'FFFFFF' if j==0 else '17394E',True)
        s=canvas(p,k,5,'各门店预算与完成额','本月对照表    /    单位为万元')
        rows=[['门店','预算','完成'],['甲店','90','95'],['乙店','100','90'],['丙店','80','80']]
        idx=-1 if orig else 1 if good else 2
        if not orig:rows[idx][0]+='★'
        table(s,rows,'门店预算',idx)
    elif k=='OF063':
        s=canvas(p,k,1,'随行水杯的两种配色','产品图册    /    规格与颜色')
        for n,x in enumerate([2,18]):
            z=s.shapes.add_picture(product(n),Cm(x),Cm(5),Cm(12),Cm(7));z.name=['主图','次图'][n]
        textbox(s,'主图说明',4 if orig else 6 if good else 2,12.5,8,1.2,'松绿款  ·  500 毫升',16,'184655',True,PP_ALIGN.CENTER if orig else PP_ALIGN.LEFT)
        textbox(s,'次图说明',18,12.5,8,1.2,'深蓝款  ·  350 毫升',16,'184655',True)
    elif k=='OF073':
        s=canvas(p,k,1,'区域达成率复盘','月度简报    /    按达成率升序')
        rows=[['区域','达成率','距目标差额']]
        rows+=([['待填','—','—'],['待填','—','—']] if orig else [['西区','76%','24 个百分点'],['北区','82%','18 个百分点']]+([['南区','95%','5 个百分点']] if good else []))
        table(s,rows,'达成率')
        if orig:
            b,page,f=book(path(k,'input','ledger.xlsx'));page('销售台账',[['区域','达成率'],['北区',.82],['南区',.95],['东区',1.03],['西区',.76]]);b.close()
    p.save(path(k,stage))
if __name__=='__main__':
    documentation()
    for k in IDS[:8]:
        for label in STAGES:
            (word if k in IDS[:2] else sheet if k in IDS[2:5] else deck)(k,label)
    (ROOT/'negative-cases.json').write_text(json.dumps({k:DETAILS[k][2] for k in IDS},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
