"""One-time construction of synthetic PPTX workspaces. Runtime grading uses only XML."""
from core import *
from pptx import Presentation
from pptx.util import Cm,Pt
from pptx.enum.shapes import MSO_SHAPE,MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.enum.chart import XL_CHART_TYPE,XL_LEGEND_POSITION
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image,ImageDraw
COLORS=['183F5C','087167','E68C54','EDF4F3','FAFAF7']
IDS=[53,54,55,56,57,58,59,60,62,64,65,66,67,68,69,70,71,72,74]
def rgb(v):return RGBColor.from_string(v)
def paint(z,c):z.fill.solid();z.fill.fore_color.rgb=rgb(c);z.line.fill.background()
def box(s,key,x,y,w,h,c,shape=MSO_SHAPE.RECTANGLE):
    z=s.shapes.add_shape(shape,Cm(x),Cm(y),Cm(w),Cm(h));z.name=key;paint(z,c);return z
def content(z,t,size=20,color='123D51',bold=False,center=False):
    f=z.text_frame;f.clear();f.word_wrap=True;f.margin_top=f.margin_bottom=f.margin_right=f.margin_left=Cm(0)
    f.vertical_anchor=MSO_ANCHOR.MIDDLE
    p=f.paragraphs[0];p.alignment=PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
    r=p.add_run();r.text=t;r.font.name='Hiragino Sans GB';r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=rgb(color)
    return z
def text(s,key,x,y,w,h,t,*args):
    z=s.shapes.add_textbox(Cm(x),Cm(y),Cm(w),Cm(h));z.name=key;return content(z,t,*args)
def frame(p,title,tag='内部演练',layout=6):
    s=p.slides.add_slide(p.slide_layouts[layout]);i=len(p.slides);s._element.cSld.set('name',f'PAGE-{i:02}')
    for shape in list(s.shapes):
        if shape.is_placeholder:shape._element.getparent().remove(shape._element)
    s.background.fill.solid();s.background.fill.fore_color.rgb=rgb('F7FAF8')
    box(s,'signal',1.8,1.17,.78,.13,'127066')
    text(s,'topic',2.9,.88,23,.72,tag,13,'0B6C63',True)
    text(s,'title',1.8,1.97,28.7,1.92,title,29,'103B54',True)
    text(s,'footer',1.8,16.38,9,.65,'本地演练资料',11,'567181')
    text(s,'page',28.25,16.3,1.45,.7,f'{i:02}',14,'10695E',True,True)
    return s
def info(s,body,tag='摘要',key='body'):
    box(s,'info-box',1.8,5.15,28.25,8.5,'E4F0EE');text(s,'info-tag',2.9,6.35,24,.88,tag,14,'126A62',True)
    return text(s,key,2.9,8.1,25.65,3.5,body,23,'174552',True)
def add_notes(s,notes):s.notes_slide.notes_text_frame.text=notes
def diagram(which):
    im=Image.new('RGB',(600,360),'#E4EFEA');d=ImageDraw.Draw(im)
    if which=='samples':
        for k,n in enumerate([3,5,4]):d.rectangle((66+174*k,303-48*n,158+174*k,304),fill=['#1C4867','#126B62','#C27638'][k])
    elif which=='pairs':
        for j in range(2):
            for x in range(4):d.ellipse((50+x*135,50+j*146,134+x*135,134+j*146),fill='#12675F' if j else'#1D4964')
    elif which=='trend':
        d.line([(40,285),(186,244),(328,174),(547,54)],fill='#125E55',width=15)
    elif which=='flow':
        for j in [0,1,2]:d.rounded_rectangle((24+210*j,119,157+210*j,241),radius=14,fill='#175972')
        for j in [0,1]:d.line((157+210*j,180,234+210*j,180),fill='#D27949',width=9)
    elif which in ('panorama','legacy','close'):
        color={'panorama':'#26877C','legacy':'#2E4B6C','close':'#D57443'}[which]
        im=Image.new('RGB',(800,600),'#E1EEE8');d=ImageDraw.Draw(im);d.polygon([(0,438),(800,438),(800,600),(0,600)],fill='#B9CBC5')
        n=3 if which=='panorama'else 1;w=176 if n==3 else 422
        for j in range(n):
            x=400+(j-(n-1)/2)*243
            d.rectangle((x-w/2,146,x+w/2,450),fill=color);d.rectangle((x-w*.3,216,x+w*.3,311),fill='#F7F1D5')
            d.line((x-w*.35,388,x+w*.35,388),fill='#193647',width=13)
    out=io.BytesIO();im.save(out,'PNG');return out.getvalue()
def picture(s,name,raw,x,y,w,h,crop=0):
    z=s.shapes.add_picture(io.BytesIO(raw),Cm(x),Cm(y),Cm(w),Cm(h));z.name=name
    if crop:z.crop_top=crop;z.crop_bottom=crop
    return z
def chart(s,kind,labels,series,x=2.05,y=4.45,w=23,h=10,tail=False):
    data=CategoryChartData();data.categories=labels
    for name,nums in series:data.add_series(name,nums)
    node=s.shapes.add_chart(kind,Cm(x),Cm(y),Cm(w),Cm(h),data);node.name='facts'
    plot=node.chart;plot.has_legend=True;plot.legend.position=XL_LEGEND_POSITION.BOTTOM;plot.legend.font.size=Pt(12);plot.font.size=Pt(13);plot.font.name='Hiragino Sans GB'
    for i,ser in enumerate(plot.series):
        ser.format.fill.solid();ser.format.fill.fore_color.rgb=rgb(COLORS[i])
        ser.format.line.color.rgb=rgb(COLORS[i]);ser.format.line.width=Pt(2)
        if tail:
            one=ser._element;node_labs=OxmlElement('c:dLbls')
            for idx in range(len(labels)-1):
                skip=OxmlElement('c:dLbl');idxelem=OxmlElement('c:idx');idxelem.set('val',str(idx));skip.append(idxelem)
                delete=OxmlElement('c:delete');delete.set('val','1');skip.append(delete);node_labs.append(skip)
            lab=OxmlElement('c:dLbl');j=OxmlElement('c:idx');j.set('val',str(len(labels)-1));lab.append(j)
            show=OxmlElement('c:showVal');show.set('val','1');lab.append(show);node_labs.append(lab)
            for flag in ('showLegendKey','showVal','showCatName','showSerName','showPercent','showBubbleSize'):
                hide=OxmlElement('c:'+flag);hide.set('val','0');node_labs.append(hide)
                if flag!='showVal':
                    off=OxmlElement('c:'+flag);off.set('val','0');lab.append(off)
            one.insert_element_before(node_labs,'c:cat','c:val')
    return node
def link(s,tag,label,x,y,dest=None):
    btn=content(box(s,tag,x,y,7.8,1.45,'11685D',MSO_SHAPE.ROUNDED_RECTANGLE),label,16,'FFFFFF',True,True)
    if dest is not None:btn.click_action.target_slide=dest
    return btn
def node(s,key,x,y,fill='164963'):
    return content(box(s,key,x,y,5.5,2.2,fill,MSO_SHAPE.ROUNDED_RECTANGLE),key,17,'173E55' if fill=='CDE9FB'else'FFFFFF',True,True)
def edge(s,left,right,fromid,toid,title=None,tx=None,ty=None):
    e=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,0,0,0,0)
    e.name='从'+left.name+'至'+right.name;e.begin_connect(left,fromid);e.end_connect(right,toid)
    e.line.color.rgb=rgb('437D75');e.line.width=Pt(2)
    tip=OxmlElement('a:tailEnd');tip.set('type','triangle');e._element.spPr.get_or_add_ln().append(tip)
    if title:text(s,'tag-'+title,tx,ty,3,.8,title,14,'0C6B63',True,True)
    return e
def output(i,variant):
    k=f'OF{i:03d}';orig=variant=='input';good=variant=='reference';d=ROOT/'cases'/k/variant;d.mkdir(parents=True,exist_ok=True)
    def add(name,data):
        if orig:(d/name).write_bytes(data if isinstance(data,bytes)else js(data))
    p=Presentation();p.slide_width=Cm(32);p.slide_height=Cm(18)
    if i==53:
        add('pilot.json',{'操作':'选择导入后按目录核对结果','示例':'单据 A17','原均时':20,'新均时':14,'样本':60,'限制':'未含周末'})
        if orig:p.slides.add_slide(p.slide_layouts[6])
        else:
            if good:
                info(frame(p,'操作'), '选择导入，完成后按目录逐项核对。','培训第一步')
                info(frame(p,'示例'), '用单据 A17 演练，检查导入编号与归档标签。','课堂演练')
            else:info(frame(p,'现状'),'原来每单平均耗时20分钟。')
            s=frame(p,'结果','60 单试点');chart(s,XL_CHART_TYPE.COLUMN_CLUSTERED,['试点前','试点后'],[('平均分钟',[20,14])],w=18.5)
            text(s,'benefit',21.4,7,9,2.2,'节省6分钟',25,'0B6558',True)
            info(frame(p,'限制'if good else'建议'),'仅覆盖60单，未含周末。','统计边界')
    elif i==54:
        add('sales.csv',tab('月份 营收万元 毛利万元',[['四月',120,30],['五月',150,45]]));month='五月'if good else'四月';v=[150,45]if good else[120,30]
        info(frame(p,month+'经营周会'),month+'数据回顾','财务周报')
        s=frame(p,month+'数字摘要');info(s,f'营收{v[0]}万元，毛利{v[1]}万元。'+(''if orig else '毛利率'+('30.0%'if good else'25.0%')+'。'))
        chart(frame(p,month+'数据对比'),XL_CHART_TYPE.COLUMN_CLUSTERED,['营收','毛利'],[(month+'（万元）',v)],w=27)
    elif i==55:
        add('notes.json',{'样本':12,'结果':'用时缩短','局限':'仅一处试点','计划':'补充第二次观察','图1':'样本分布，第3页','图2':'对照设计，第5页'})
        for nm in ['samples','pairs']:add(nm+'.png',diagram(nm))
        if orig:p.slides.add_slide(p.slide_layouts[6])
        else:
            if not good:info(frame(p,'背景'),'观察现场用时。')
            for j,(label,fig,pg) in enumerate([('样本分布','samples',3),('对照设计','pairs',5)]):
                s=frame(p,('背景与' if good and j==0 else'')+label)
                picture(s,fig,diagram(fig),2,4.4,15,9)
                text(s,'detail',18.2,6,11,5,'记录现场用时，样本共12份。' if j==0 else'对比调整前后两个阶段的样本。',21)
                text(s,'caption',2,13.8,17,.95,f'图{j+1}　研究报告第{pg}页',14,'416E75')
            info(frame(p,'结果'),'用时缩短。');info(frame(p,'局限与后续计划' if good else'局限'),'仅一处试点。'+('补充第二次观察。'if good else ''))
            if not good:info(frame(p,'后续计划'),'补充第二次观察。')
    elif i==56:
        slides=[]
        for title,body in [('封面','演示目录'),('痛点','重复检索'),('报价','报价为320元'),('演示','现场演练'),('答疑','交流疑问')]:
            s=frame(p,title);info(s,body);add_notes(s,'原页备注 · '+title);slides.append(s)
        link(slides[0],'demo','跳转演示',2,14.2,slides[3])
        if not orig:
            seq=p.slides._sldIdLst;target=seq[3];seq.remove(target);seq.insert(1 if good else 2,target)
    elif i==57:
        for idx,tag in [(1,'教学'),(5,'案例')]:
            lay=p.slide_layouts[idx];lay.name=tag
            for el in list(lay.shapes):
                if el.is_placeholder:el._element.getparent().remove(el._element)
            temp=Presentation();holder=temp.slides.add_slide(temp.slide_layouts[6])
            z=text(holder,'课程页脚',25,16.2,6,.7,'内部培训' if not orig and ((idx==5)==good)else'',12,'11685D',True,True)
            lay._element.cSld.spTree.append(z._element)
        frame(p,'培训提纲','现场演练')
        for j in range(7):
            title=('教学'if j<4 else'案例')+str(j+1 if j<4 else j-3)
            s=frame(p,title,'分组培训',1 if j<4 else 5)
            for z in list(s.shapes):
                if z.name=='page':z._element.getparent().remove(z._element)
            info(s,'请先核对演示环境，再完成本页操作。')
    elif i==58:
        for j in range(1,5):
            s=frame(p,'第'+str(j)+'节')
            if j in (2,4):
                zh='导入已归档资料。'if j==2 else'检查同步状态。';en='Import archived files.'if j==2 else'Check sync status.'
                info(s,'Cloud Port X7  ·  '+(zh if not orig and j==(4 if good else 2) else en),'使用说明')
                add_notes(s,zh)
            else:info(s,'索引与应用说明。')
    elif i==59:
        add('route.json',{'正常':['收件','核对','归档'],'异常备选':['退回收件','人工复查后归档'],'颜色':'164963'})
        s=frame(p,'收件流程')
        if not orig:
            q={name:node(s,name,x,y) for name,x,y in [('收件',2.2,5.9),('核对',13.25,5.9),('归档',24.3,5.9)]}
            edge(s,q['收件'],q['核对'],3,1);edge(s,q['核对'],q['归档'],3,1,'通过',20,5.8)
            if good:
                q['复查']=node(s,'复查',13.25,11.4)
                edge(s,q['核对'],q['复查'],2,0,'待查',16.6,9.3);edge(s,q['复查'],q['归档'],3,2)
            else:edge(s,q['核对'],q['收件'],2,2,'待查',8.7,9.3)
    elif i==60:
        add('org.csv',tab('团队 上级',[['实施组','交付部'],['咨询组','运营部'],['支持组','待更新']]))
        s=frame(p,'项目组织关系')
        if not orig:
            q={n:node(s,n,x,y,'CDE9FB'if n=='支持组'else'164963')for n,x,y in [('交付部',4.8,5),('运营部',21.3,5),('实施组',3.3,11),('支持组',13.2,11),('咨询组',23.2,11)]}
            for p1,p2 in [('交付部','实施组'),('运营部','咨询组'),('运营部' if good else'交付部','支持组')]:edge(s,q[p1],q[p2],2,0)
    elif i==62:
        for j in range(5):info(frame(p,f'经营回顾 {j+1}'),'前三个月按相同口径比较收支。')
        s=frame(p,'三个月收支','单位为万元')
        chart(s,XL_CHART_TYPE.PIE if orig else XL_CHART_TYPE.LINE if good else XL_CHART_TYPE.COLUMN_CLUSTERED,['一月','二月','三月'],[('收入',[60,90,120]),('支出',[40,55,70])],w=27,tail=not orig)
    elif i==64:
        for name in ['legacy','panorama','close']:add(name+'.png',diagram(name))
        s=frame(p,'案例展示')
        picture(s,'主图',diagram('legacy'if orig else'close'if good else'panorama'),2,4.7,17.6,9.9,.125)
        picture(s,'缩略图',diagram('legacy'),22.1,6.7,6.4,4.8)
        s2=frame(p,'历史版本');picture(s2,'旧图',diagram('legacy'),7.5,4.4,14.4,10.8)
    elif i==65:
        facts={'3':['先核对输入，再制作草稿。','哪些操作可以撤回？'],'5':['平均耗时下降六分钟。','下一轮应如何验证？']};add('facts.json',facts)
        for j,title in enumerate(['概览','目标','流程','说明','结果'],1):
            s=frame(p,title);info(s,facts[str(j)][0]if str(j)in facts else '以现场演练材料为准。')
            if not orig and j==(5 if good else 3):
                a,b=facts[str(j)];add_notes(s,a+'请看这一页的演示记录。我们按统一口径逐项对比，保留已经确认的事实，未核实的影响还需要下次试验。'+b)
    elif i==66:
        s=frame(p,'导入操作','操作指引')
        for j,desc in enumerate(['准备','执行','复核']):node(s,desc,3.1+j*10.05,7.4)
        if not orig:
            time=OxmlElement('p:timing');seq=OxmlElement('p:tnLst');time.append(seq)
            root=OxmlElement('p:par');seq.append(root)
            ct=OxmlElement('p:cTn');root.append(ct)
            for field,val in [('id','1'),('dur','indefinite'),('restart','never'),('nodeType','tmRoot')]:ct.set(field,val)
            child=OxmlElement('p:childTnLst');ct.append(child)
            main=OxmlElement('p:seq');main.set('concurrent','1');main.set('nextAc','seek');child.append(main)
            mainct=OxmlElement('p:cTn');mainct.set('id','2');mainct.set('dur','indefinite');mainct.set('nodeType','mainSeq');main.append(mainct)
            steps=OxmlElement('p:childTnLst');mainct.append(steps)
            for j,desc in enumerate(['准备','执行','复核']):
                shape=next(z for z in s.shapes if z.name==desc)
                id=10+j*5;kind='clickEffect' if not good or j==0 else 'withEffect';delay='indefinite'if not good or j==0 else str(j*1000)
                tag='http://schemas.openxmlformats.org/presentationml/2006/main'
                steps.append(etree.fromstring(f'<p:par xmlns:p="{tag}"><p:cTn id="{id}" fill="hold" nodeType="{kind}"><p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst><p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{id+1}" dur="500" fill="hold"/><p:tgtEl><p:spTgt spid="{shape.shape_id}"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>'))
            s._element.append(time)
    elif i==67:
        for j in range(1,9):info(frame(p,f'演示页 {j}'),'培训专用' if j in [3,4]else '合作专用' if j in [5,6] else '公共内容')
        if not orig:
            shows=OxmlElement('p:custShowLst');show=OxmlElement('p:custShow');show.set('name','现场版');show.set('id','1')
            ln=OxmlElement('p:sldLst');show.append(ln);shows.append(show)
            for idx in ([1,2,5,6,7,8]if good else[1,2,3,4,7,8]):
                obj=OxmlElement('p:sld');obj.set(qn('r:id'),p.slides._sldIdLst[idx-1].get(qn('r:id')));ln.append(obj)
            p._element.insert_element_before(shows,'p:defaultTextStyle','p:extLst')
    elif i==68:
        slides=[]
        for j,title in enumerate(['目录','背景','方法','录屏教程','检查','反馈','练习说明'],1):
            s=frame(p,title);slides.append(s);info(s,'请按当前章节完成练习。')
        target=7 if good else 4
        link(slides[0],'实操','实操',2,14,slides[target-1]if not orig else None)
        for n in [4,7]:link(slides[n-1],'返回','返回目录',2,14,slides[0]if not orig and n==target else None)
    elif i==69:
        alt={'流程图':'三个步骤依次相连。','趋势图':'四期数值逐期上升。'};add('alt.json',alt);s=frame(p,'项目说明')
        for j,name in enumerate(alt):
            img=picture(s,name,diagram('flow' if j==0 else 'trend'),2+j*14.6,5.3,13.4,8.04)
            cn=img._element.nvPicPr.cNvPr;cn.attrib.pop('descr',None)
            if not orig and j==int(good):cn.set('descr',alt[name])
        bar=box(s,'装饰条',2,14.1,28,.15,'D28A4D')
        if not orig:
            cn=bar._element.nvSpPr.cNvPr
            cn.append(etree.fromstring('<a:extLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:ext uri="{C183D7F6-B498-43B3-948B-1728B52AA6E4}"><adec:decorative xmlns:adec="http://schemas.microsoft.com/office/drawing/2017/decorative" val="1"/></a:ext></a:extLst>'))
    elif i==70:
        info(frame(p,'调研到试点'),'三阶段试验资料。')
        for j,name in enumerate(['调研','调研','设计','设计','试点','试点']):
            s=frame(p,name+'工作记录');info(s,'本页展示阶段内已经完成的工作。')
            for idx in range(3):
                on=not orig and (j//2==idx) and idx==(2 if good else 0)
                box(s,'点'+str(idx+1),21+idx*.86,1.1,.42,.42,'215ACA' if on else'ACBDCB',MSO_SHAPE.OVAL)
                if on:text(s,'进度章节',24,.84,5,1,name,15,'215ACA',True)
    elif i==71:
        review=[['F1',1,'设计','未解决','调整图例'],['F2',2,'运营','未解决','补充日期'],['F3',3,'设计','已解决','修改配色'],['F4',4,'设计','未解决','修复断行'],['F5',2,'运营','已解决','调整顺序']]
        add('review.csv',tab('编号 原页 岗位 状态 要求',review))
        slides=[]
        for j in range(1,5):
            s=frame(p,f'审阅页 {j}');info(s,'原始审阅内容请见同期意见表。');slides.append(s)
        if not orig:
            s=frame(p,'待办事项')
            for j,(id,no,group,status,label)in enumerate(row for row in review if row[3]=='未解决'and(not good or row[2]=='设计')):
                text(s,id,2,5+j*3.2,15,1.5,label);link(s,'page-'+id,'第'+str(no)+'页',21,5+j*3.2,slides[no-1])
    elif i==72:
        data={'步骤':['备份','导入','核对'],'问题':[['如何保留原始数据？','先建立独立备份。'],['导入完成如何确认？','抽查三列并比对行数。']]};add('card.json',data)
        if orig:p.slides.add_slide(p.slide_layouts[6])
        else:
            for j,t in enumerate(data['步骤']):info(frame(p,t),'按操作卡执行第'+str(j+1)+'步。')
            if good:
                for j,(q,ans)in enumerate(data['问题'],1):
                    s=frame(p,f'练习 {j}');info(s,q);add_notes(s,ans)
            else:
                s=frame(p,'练习');info(s,' '.join(q for q,ans in data['问题']));add_notes(s,' '.join(ans for q,ans in data['问题']))
    elif i==74:
        for j in range(1,9):
            s=frame(p,'操作环节 '+str(j));info(s,'正式内容 '+str(j) if j<=6 else '备查编号 '+str(j));add_notes(s,'内部讲稿-'+str(j))
            if j>6:s._element.set('show','0')
    f=d/('input.pptx'if orig else'result.pptx');p.save(f)
if __name__=='__main__':
    for id in IDS:
        print('building',id,flush=True)
        for phase in (['input']if id==74 else['input','reference','negative']):output(id,phase)
