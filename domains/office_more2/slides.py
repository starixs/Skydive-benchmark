"""PowerPoint OOXML inspection. This does not drive a PowerPoint session."""
from core import *
import posixpath
RID='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def label(node):return ''.join(t.text or '' for t in node.findall('.//{*}t'))
def meta(z):return z.find('.//{*}cNvPr')
def parts(s):
    tree=s.find('.//{*}spTree')
    return {meta(v).get('name'):v for v in tree if meta(v)is not None and meta(v).get('name')}
def coords(z):
    at=z.find('.//{*}xfrm');p=at.find('{*}off');d=at.find('{*}ext')
    return tuple(int(x)for x in [p.get('x'),p.get('y'),d.get('cx'),d.get('cy')])
def fill(s):
    v=s.find('{*}spPr/{*}solidFill/{*}srgbClr');return None if v is None else v.get('val').upper()
class Slides:
    def __init__(self,b):
        self.z=members(b);self.p=xml(self.z['ppt/presentation.xml']);self.pr=self.links('ppt/presentation.xml')
        self.paths=[self.pr[child.get(RID+'id')][0]for child in self.p.findall('{*}sldIdLst/{*}sldId')]
        if len(set(self.paths))!=len(self.paths)or any('vbaProject'in key for key in self.z):raise ValueError('无效演示结构')
        self.pages=[xml(self.z[f])for f in self.paths]
        self.shapes=[parts(s)for s in self.pages]
        self.text=[label(s)for s in self.pages]
        self.length=len(self.paths)
    def links(self,path):
        base=posixpath.dirname(path);key=posixpath.join(base,'_rels',posixpath.basename(path)+'.rels')
        rels=xml(self.z[key]);refs={}
        for e in rels:
            t=e.get('Target');p=posixpath.normpath(posixpath.join(base,t)).lstrip('/')
            if e.get('TargetMode')=='External':raise ValueError('本地测试演示不得新增外部链接')
            refs[e.get('Id')]=(p,e.get('Type').split('/')[-1])
        return refs
    def target(self,i,kind):
        return next((t for t,k in self.links(self.paths[i]).values()if k==kind),None)
    def notes(self,i):
        p=self.target(i,'notesSlide')
        if not p:return ''
        root=xml(self.z[p]);return ''.join(label(x)for x in root.findall('.//{*}sp')if x.find('.//{*}ph[@type="body"]')is not None)
    def link(self,i,name):
        el=self.shapes[i][name].find('.//{*}hlinkClick')
        if el is None:return None
        loc=self.links(self.paths[i])[el.get(RID+'id')][0]
        return self.paths.index(loc)+1
    def pic(self,i,name):
        ref=self.shapes[i][name].find('.//{*}blip').get(RID+'embed')
        return self.z[self.links(self.paths[i])[ref][0]]
    def titles(self):return [label(v['title'])if'title'in v else''for v in self.shapes]
    def chart(self,i):
        ref=self.target(i,'chart')
        root=xml(self.z[ref]);series=[]
        for z in root.findall('.//{*}ser'):
            series.append([float(v.text)for v in z.findall('{*}val/{*}numRef/{*}numCache/{*}pt/{*}v')])
        sheet=next(path for path,kind in self.links(ref).values()if kind=='package')
        sh=xml(members(self.z[sheet])['xl/worksheets/sheet1.xml'])
        values=[[float(cc.findtext('{*}v'))for cc in r.findall('{*}c')if cc.get('t')!='s' and cc.find('{*}v') is not None]for r in sh.findall('.//{*}row')]
        embedded=[list(vals)for vals in zip(*[row for row in values if row])]
        return root,series,embedded
def edges(slide):
    lookup={meta(node).get('id'):name for name,node in slide.items()};found=set()
    for k,z in slide.items():
        if not z.tag.endswith('}cxnSp'):continue
        if z.find('.//{*}tailEnd')is None:continue
        found.add(tuple(lookup[z.find('.//{*}'+key).get('id')]for key in ['stCxn','endCxn']))
    return found
def same_visible(d,b):
    return d.length==b.length and d.text==b.text and all(all(name in d.shapes[i]and coords(x)==coords(d.shapes[i][name])for name,x in layer.items())for i,layer in enumerate(b.shapes))
def validate(n,inputs,out):
    k=f'OF{n:03d}';b=Slides(inputs['input.pptx']);d=Slides(out['result.pptx']);texts=d.text;title=d.titles()
    checks={'无重复页面及非空内容':d.length>0 and all(texts)}
    def check(key,state):checks[key]=bool(state)
    if n==53:
        fact=strict(inputs['pilot.json'])
        check('四页主题与顺序',title==['操作','示例','结果','限制'])
        check('60单、周末限制与指定操作示例',any('60' in t for t in texts)and'周末'in texts[-1]and'导入'in texts[0]and'A17'in texts[1])
        ch,nums,stored=d.chart(title.index('结果'))
        check('原生图表缓存与可编辑工作簿',nums==stored==[[fact['原均时'],fact['新均时']]])
        check('节省分钟数',str(fact['原均时']-fact['新均时'])+'分钟'in texts[2])
        check('宽高比保留',d.p.find('{*}sldSz').attrib==b.p.find('{*}sldSz').attrib)
    elif n==54:
        month,inc,margin=readtab(inputs['sales.csv'])[1]
        check('三页月份无旧值',d.length==3 and all(month in s and'四月'not in s for s in texts))
        pct=f'{100*int(margin)/int(inc):.1f}%'
        check('摘要与毛利率',all(x in texts[1] for x in [month,inc,margin,pct]))
        ch,cache,actual=d.chart(2);check('图页与源表同步',cache==actual==[[int(inc),int(margin)]])
    elif n==55:
        check('两组合并后结构',title==['背景与样本分布','对照设计','结果','局限与后续计划'])
        check('结论与限制','用时缩短'in ''.join(texts)and'试点'in texts[-1]and'观察'in texts[-1]and'12'in ''.join(texts))
        for j,(which,pg)in enumerate([('samples',3),('pairs',5)]):
            index=next(a for a,v in enumerate(d.shapes) if which in v);shape=d.shapes[index][which]
            x,y,w,h=coords(shape);caption=d.shapes[index]['caption']
            check(which+'原图与比例',d.pic(index,which)==inputs[which+'.png']and abs(w/h-5/3)<.01)
            check(which+'下方引用',coords(caption)[1]>=y+h and '图'+str(j+1)in label(caption) and f'第{pg}页'in label(caption))
    elif n==56:
        check('页序和稳定标识',title==['封面','演示','痛点','报价','答疑'] and set(d.paths)==set(b.paths))
        check('目录的实际链接',d.link(0,'demo')==2)
        check('旧页内容与备注未错位',all(texts[j]==b.text[b.paths.index(path)]and d.notes(j)==b.notes(b.paths.index(path)) for j,path in enumerate(d.paths)))
    elif n==57:
        layouts=[d.target(j,'slideLayout')for j in range(d.length)]
        hits=[]
        for j,ref in enumerate(layouts):
            fields=parts(xml(d.z[ref]));footer=fields.get('课程页脚')
            if footer is not None and '内部培训' in label(footer):hits.append(j+1)
        check('只有案例页继承',hits==[6,7,8]and len(set(layouts[5:]))==1 and layouts[5]not in layouts[:5])
        check('页面本体未覆盖',same_visible(d,b)and all('内部培训'not in l for l in d.text))
        check('版式图形距右一厘米',all(abs(int(d.p.find('{*}sldSz').get('cx'))-sum(coords(parts(xml(d.z[layouts[i-1]]))['课程页脚'])[::2])-360000)<200 for i in hits))
    elif n==58:
        idx=3;zh=b.notes(idx);z=d.shapes[idx]['body'];r=z.find('.//{*}rPr')
        check('仅第四页正文替换',zh and zh in texts[idx]and'Cloud Port X7'in texts[idx]and'Check sync status'not in texts[idx] and all(t==b.text[j]for j,t in enumerate(texts)if j!=idx))
        check('讲稿与正文样式保留',all(d.notes(i)==b.notes(i)for i in range(4))and r.attrib==b.shapes[idx]['body'].find('.//{*}rPr').attrib)
    elif n in (59,60):
        s=d.shapes[0];graph=edges(s)
        if n==59:
            check('分支方向与连接锚点',graph=={('收件','核对'),('核对','归档'),('核对','复查'),('复查','归档')})
            check('两条边标签及节点为原生对象',all(name in s and label(s[name])==name for name in ['收件','核对','复查','归档']) and all(x in texts[0]for x in ['通过','待查']))
        else:
            check('唯一直属上级和保留关系',graph=={('交付部','实施组'),('运营部','咨询组'),('运营部','支持组')})
            check('仅支持组浅蓝色',fill(s['支持组'])=='CDE9FB'and all(fill(s[n])=='164963'for n in ['实施组','交付部','运营部','咨询组']))
    elif n==62:
        root,values,embedded=d.chart(5);series=root.findall('.//{*}ser')
        check('第六页双系列折线',root.find('.//{*}lineChart')is not None and len(series)==2)
        check('内嵌表与缓存原值',values==embedded==[[60,90,120],[40,55,70]])
        check('三个原月份连续',all([t.text for t in z.findall('{*}cat/{*}strRef/{*}strCache/{*}pt/{*}v')]==['一月','二月','三月']for z in series))
        check('每个系列只显尾项',all([t.find('{*}idx').get('val')for t in z.findall('.//{*}dLbl')if t.find('{*}delete')is None and t.find('{*}showVal')is not None and t.find('{*}showVal').get('val')=='1']==['2'] for z in series))
        check('图外说明不变',texts==b.text)
    elif n==64:
        check('主图来自特写素材',d.pic(0,'主图')==inputs['close.png'])
        check('旧图缩略图与原位置保留',d.pic(0,'缩略图')==d.pic(1,'旧图')==b.pic(0,'主图')and same_visible(d,b))
        shape=d.shapes[0]['主图'];crop=shape.find('.//{*}srcRect');x,y,w,h=coords(shape)
        check('裁切对称且与框体等比',crop is not None and crop.get('t')==crop.get('b') and abs(800/(600*(1-2*int(crop.get('t'))/100000))-w/h)<.002)
    elif n==65:
        facts=strict(inputs['facts.json']);notes=d.notes(4)
        check('仅第五页备注变动',same_visible(d,b)and all(d.notes(i)==b.notes(i)for i in range(b.length)if i!=4))
        check('结果事实、结尾以及估时字数',facts['5'][0]in notes and notes.endswith(facts['5'][1])and 46<=len(notes)<=95)
    elif n==66:
        items=d.pages[0].findall('.//{*}animEffect');frames=[];order=[]
        for act in items:
            frames.append((act.get('filter'),act.get('transition'),act.find('.//{*}cTn').get('dur')));order.append(act.find('.//{*}spTgt').get('spid'))
        steps=[v for v in d.pages[0].findall('.//{*}cTn')if v.get('nodeType')in ['clickEffect','withEffect']]
        check('三个原生淡入和目标顺序',frames==[('fade','in','500')]*3 and order==[meta(d.shapes[0][k]).get('id')for k in ['准备','执行','复核']])
        check('单次触发及后续起始偏移',[(v.get('nodeType'),v.find('.//{*}cond').get('delay'))for v in steps]==[('clickEffect','indefinite'),('withEffect','1000'),('withEffect','2000')])
        check('静态标题和正文保留',same_visible(d,b))
    elif n==67:
        plays=d.p.findall('.//{*}custShow');refs=[e.get(RID+'id')for e in plays[0].findall('.//{*}sld')]
        check('唯一放映名',len(plays)==1 and plays[0].get('name')=='现场版')
        check('六页顺序和原八页未改',[d.paths.index(d.pr[z][0])+1 for z in refs]==[1,2,5,6,7,8] and same_visible(d,b))
    elif n==68:
        check('往返播放目标',d.link(0,'实操')==7 and d.link(6,'返回')==1)
        check('教程按钮无新链接且未改版式',d.link(3,'返回')is None and same_visible(d,b))
    elif n==69:
        desc=strict(inputs['alt.json']);items=d.shapes[0]
        check('替代文本位置',meta(items['趋势图']).get('descr')==desc['趋势图']and not meta(items['流程图']).get('descr'))
        mark=meta(items['装饰条']).find('.//{*}decorative');check('装饰对象标记',mark is not None and mark.get('val')=='1')
        check('图片与框体保留',all(d.pic(0,n)==b.pic(0,n)for n in desc)and same_visible(d,b))
    elif n==70:
        check('仅试点两页更新',title==b.titles() and all(v==b.text[i]for i,v in enumerate(texts[:5])))
        check('当前章名与唯一进度点',all([fill(d.shapes[j]['点'+str(x)])for x in [1,2,3]]==['ACBDCB','ACBDCB','215ACA'if j>=5 else'ACBDCB']for j in range(1,7))and all(label(d.shapes[j]['进度章节'])=='试点'for j in [5,6]))
    elif n==71:
        source=readtab(inputs['review.csv']);eligible=[r for r in source if r[2]=='设计'and r[3]=='未解决']
        check('原页保留且只多一个待办页',d.length==b.length+1 and d.text[:-1]==b.text)
        check('按负责人筛选',set(r[0]for r in eligible)=={t for t in d.shapes[-1]if re.fullmatch('F[0-9]+',t)})
        check('真实页码回跳',all(d.link(-1,'page-'+r[0])==int(r[1]) and r[4]in texts[-1]for r in eligible))
    elif n==72:
        src=strict(inputs['card.json']);check('三页操作与两页独立练习',d.length==5 and title[:3]==src['步骤'])
        check('各题与答案落在对应页和讲稿',all(3+j<d.length and q in texts[3+j] and ans in d.notes(3+j)and ans not in ''.join(texts) for j,(q,ans)in enumerate(src['问题'])))
    return checks
def handout(inputs,out):
    import fitz
    pres=Slides(inputs['input.pptx']);source_count=sum(page.get('show','1')!='0'for page in pres.pages)
    d=fitz.open(stream=out['handout.pdf'],filetype='pdf')
    extracted=[page.get_text()for page in d]
    return {'恰两张讲义':len(d)==2 and source_count==6,'每页三个预览图块':all(len(pg.get_images())==3 for pg in d),'编号与来源范围':all([int(i)for i in re.findall(r'Slide (\d+)',text)]==list(range(3*j+1,3*j+4))and f'Page {j+1}'in text for j,text in enumerate(extracted)),
            '无附加文件和备查标识':not d.embfile_count()and all('备查'not in text and'内部讲稿'not in text for text in extracted)}
SPECS={
53:'页题依次沿用操作、示例、结果、限制。结果用原生图表。',54:'三页标题注明月份，内嵌表含营收和毛利。',55:'图形沿用 samples 和 pairs，图注名 caption，保留图号及页码。',56:'保留页面及 demo 跳转标识和全部备注。',57:'用版式中的课程页脚形状，不逐页粘贴文本框。',58:'沿用 body 正文样式与原备注。',59:'原生节点名取收件、核对、归档、复查，连接符需吸附端点。',60:'部门节点名使用原有部门名称，支持组浅蓝色为 CDE9FB。',62:'图表保留两个工作表数据系列，并用原生尾点标签。',64:'大图名为主图，缩略图和旧图保留原标识。',65:'讲稿写入备注，实验按46到95字估计时长。',66:'以 clickEffect 和 withEffect 表示单击及自动开始，后续起点相对首次触发。',67:'保留原顺序并添加一套自定义放映。',68:'目录按钮为实操，落地页返回按钮为返回。',69:'图片说明写入对象的替代文字，装饰条使用装饰性标记。',70:'进度圆点名为点1到点3，章名文本框为进度章节。',71:'批注台账来自 review.csv。待办项用批注号命名，跳转按钮为 page-批注号。',72:'按操作卡标题和原题面制作，备注和放映页面分离。'}
for n,spec in SPECS.items():
    limit='实际软件中放映触发顺序、视觉质量、文字表达与平台兼容性需人工检查。'
    if n==66:limit='只检查工程中声明的定时节点、动画属性及对象。未通过原生放映程序播放，不能证明实际效果。'
    if n==71:limit='使用独立的审阅清单，未验证 PowerPoint 原生云批注和在线解决状态。'
    register(f'OF{n:03d}','按页面顺序与对应 XML 关系检查原生对象','交 result.pptx。'+spec,limit,lambda i,o,n=n:validate(n,i,o),None,'PPTX 对象检查','result.pptx')
register('OF074','讲义纸张数量、图片块、页码以及编号映射','提交 handout.pdf。各缩略图标 Slide 加原页号，页脚标 Page 加纸张号。','图块与源内容的视觉一致性、隐藏资料的全面泄露排查仍需人工复核。',handout,None,'PDF 讲义结构','handout.pdf')
