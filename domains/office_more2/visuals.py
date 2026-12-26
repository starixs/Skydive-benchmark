"""Task-specific native visual assets and geometry/readback tests."""
from core import *
from html.parser import HTMLParser
from urllib.parse import urlparse
def svg(w,h,body,back='#F7F9F6'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="sans-serif"><rect width="{w}" height="{h}" fill="{back}"/>{body}</svg>'.encode()
def text(id,x,y,msg,size=20,color='#10364A',align='start'):
    return f'<text id="{id}" x="{x}" y="{y}" fill="{color}" text-anchor="{align}" font-size="{size}">{escape(str(msg))}</text>'
def elements(b):return {z.get('id'):z for z in xml(b).iter() if z.get('id')}
def polar(r,angle):
    a=math.radians(angle-90);return 380+r*math.cos(a),376+r*math.sin(a)
def ringpath(inner,outer,start,end):
    a,b=polar(outer,start),polar(outer,end);c,d=polar(inner,end),polar(inner,start);wide=int(end-start>180)
    return f'M{a[0]:.4f} {a[1]:.4f} A{outer} {outer} 0 {wide} 1 {b[0]:.4f} {b[1]:.4f} L{c[0]:.4f} {c[1]:.4f} A{inner} {inner} 0 {wide} 0 {d[0]:.4f} {d[1]:.4f}Z'
def source45():
    data=[['运营','场地',30,3],['运营','交通',20,4],['研发','设备',40,1],['研发','图书',10,2]]
    def plot(proper):
        measure='笔'if proper else'元';t=text('title',380,52,'部门支出（'+measure+'）',30,align='middle')
        groups=([7,3],[3,4,1,2]) if proper else ([50,50],[30,20,40,10])
        for lvl,series in enumerate(groups):
            labels=['运营','研发'] if lvl==0 else [r[1] for r in data]
            colors=['#174666','#176E65']if lvl==0 else['#537D99','#366782','#2F8278','#398875']
            angle=0
            for j,value in enumerate(series):
                end=angle+360*value/sum(series);inner,outer=(54,153)if not lvl else(156,279)
                point=polar((inner+outer)/2,(angle+end)/2);name=labels[j]
                t+=f'<path id="arc-{name}" fill="{colors[j]}" stroke="#F7F9F6" stroke-width="2" d="{ringpath(inner,outer,angle,end)}"/>'
                t+=text('tag-'+name,round(point[0]),round(point[1]+7),f'{name} {value}{measure}',19,'#FFFFFF','middle')
                angle=end
        return {'result.svg':svg(760,706,t)}
    return {'spend.csv':tab('部门 类别 元 笔',data)},plot(True),plot(False)
def plotjudge(s,r):
    parts=elements(r['result.svg']);ds=readtab(s['spend.csv']);groups=Counter()
    for name,category,cost,count in ds:groups[name]+=int(count)
    amounts=[list(groups.items()),[(r[1],int(r[3]))for r in ds]];labels=True;geometry=True
    for level,attrs in enumerate(amounts):
        total=sum(groups.values());pos=0
        for name,v in attrs:
            item=parts['arc-'+name];coords=[float(x)for x in re.findall(r'-?[0-9]+(?:\.[0-9]+)?',item.get('d'))]
            ok=len(coords)==18 and item.get('d').count('A')==2
            if ok:
                point0,point1=coords[:2],coords[7:9];angle=lambda p:(math.degrees(math.atan2(p[1]-376,p[0]-380))+90)%360
                delta=(angle(point1)-angle(point0))%360
                geometry=geometry and abs(delta-v/total*360)<.01 and math.dist(point0,polar(279 if level else 153,360*pos/total))<.03 and int(coords[5])==int(delta>180)
            else:geometry=False
            pos+=v;labels=labels and parts['tag-'+name].text==f'{name} {v}笔'
    return {'两层实际扇区弧长':geometry,'内外标签与单位':labels and '笔'in parts['title'].text}
register('OF045','校验两层 SVG 扇区的端点、大小和文字','交 result.svg。中心为380、376，内层外半径153，外层外半径279。从正上方顺时针按源行顺序，扇区名 arc-类别，标注 tag-类别，标题为 title。','核对导出的矢量几何，不等同于验证电子表格原生旭日图支持。',plotjudge,source45,'SVG 旭日图','result.svg')
def qr(payload):
    import cv2,numpy as np
    x=cv2.QRCodeEncoder_create().encode(payload);x=np.pad(x,4,constant_values=255)
    return cv2.imencode('.png',cv2.resize(x,(248,248),interpolation=cv2.INTER_NEAREST))[1].tobytes()
def image(id,raw,x,y,w):
    return f'<image id="{id}" x="{x}" y="{y}" width="{w}" height="{w}" xlink:href="data:image/png;base64,{base64.b64encode(raw).decode()}"/>'
def embedded(z):
    return base64.b64decode(z.get('{http://www.w3.org/1999/xlink}href').split(',',1)[1])
def decode(raw):
    import cv2,numpy as np
    return cv2.QRCodeDetector().detectAndDecode(cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_GRAYSCALE))[0]
def poster105():
    raw=qr('DEMO-WORKSHOP');person='<g id="portrait"><circle cx="265" cy="270" r="93" fill="#EEAF7A"/><path d="M165 263 Q164 104 299 158 Q375 194 365 254 Q281 211 233 189 Q212 229 165 263Z" fill="#12374C"/><path d="M100 702 V582 Q108 394 265 394 Q415 394 435 582 V702Z" fill="#126D63"/></g>'
    def layout(w,h):
        t=person+text('event',530,306,'春日讲座',96)+text('slot',533,407,'六月八日 14:00',42)+image('qr',raw,w-338,h-338,248)
        return svg(w,h,t)
    return {'poster.svg':layout(1080,1920)},{'result.svg':layout(1920,1080)},{'result.svg':layout(1080,1080)}
def check105(s,r):
    old=elements(s['poster.svg']);new=elements(r['result.svg']);root=xml(r['result.svg']);img=new['qr']
    textok=all(new[t].text==old[t].text and 60<=float(new[t].get('x'))and float(new[t].get('x'))+len(new[t].text)*float(new[t].get('font-size'))<=1860 and 60<=float(new[t].get('y'))-float(new[t].get('font-size')) and float(new[t].get('y'))<=1020 for t in ['event','slot'])
    return {'宽高':root.get('viewBox')=='0 0 1920 1080' and root.get('width')=='1920'and root.get('height')=='1080','主文案与安全区':textok,'原人物图层':ET.tostring(old['portrait'])==ET.tostring(new['portrait']),'原码和尺寸保持':embedded(img)==embedded(old['qr'])and img.get('width')==img.get('height')=='248' and float(img.get('x'))+248<=1860 and float(img.get('y'))+248<=1020 and min(float(img.get('x')),float(img.get('y')))>=60}
register('OF105','分层 SVG 的尺寸、图层、二维码与边界','交 result.svg，沿用图层标识和原画面坐标系，更新画布和 viewBox。','检查未旋转的基础模板边界，实际阅读顺序和品牌效果需人工确认。',check105,poster105,'SVG 海报','result.svg')
def poster106():
    a=qr('HALL-E-0503');b=qr('HALL-W-0510')
    def make(west):
        when,where,key,png=('五月十日','西馆 · 西侧三号厅','W10',b)if west else('五月三日','东馆 · 东侧一号厅','E03',a)
        body=text('event',62,100,'体验交流会',46)+text('day',62,186,when,32)+text('venue',62,250,where,28)+image('qr',png,360,338,248)+text('key',484,635,key,24,'#075D56','middle')
        return svg(680,704,body)
    return {'schedule.csv':tab('场次 短编号 日期 地址 码值',[['东馆','E03','五月三日','东馆 · 东侧一号厅','HALL-E-0503'],['西馆','W10','五月十日','西馆 · 西侧三号厅','HALL-W-0510']]),'east.png':a,'west.png':b,'template.svg':make(False)}, {'result.svg':make(True)}, {'result.svg':make(False)}
def check106(s,r):
    target=next(t for t in readtab(s['schedule.csv'])if t[0]=='西馆');layers=elements(r['result.svg']);code=layers['qr']
    return {'场次与场地':layers['day'].text==target[2]and layers['venue'].text==target[3],'码图实际解码':decode(embedded(code))==target[4],'下方编号':layers['key'].text==target[1] and float(layers['key'].get('y'))>float(code.get('y'))+float(code.get('height'))}
register('OF106','实际二维码与场地、日期绑定','交 result.svg，使用模板的四个字段标识，以 data URI 嵌入 PNG。','仅用离线模拟码，未访问报名系统。',check106,poster106,'SVG 与二维码','result.svg')

def vector():
    from PIL import Image,ImageDraw
    path='M4 4 H20 V20 H4 Z'
    def layer(solid):return '<path id="'+('solid'if solid else'line')+'" d="'+path+'" fill="'+('#146451'if solid else 'none')+'" stroke="#146451" stroke-width="1"/>'
    def draw(flag):
        im=Image.new('RGBA',(96,96),(0,0,0,0));ImageDraw.Draw(im).rectangle((14,14,81,81),fill='#146451'if flag else None,outline='#146451',width=4);buf=io.BytesIO();im.save(buf,'PNG')
        return {'result.svg':('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'+layer(flag)+'</svg>').encode(),'preview.png':buf.getvalue()}
    return {'library.svg':svg(54,26,'<g>'+layer(False)+'</g><g transform="translate(28 0)">'+layer(True)+'</g>')},draw(True),draw(False)
def vcheck(s,r):
    from PIL import Image
    orig=elements(s['library.svg']);z=xml(r['result.svg']);p=z.find('{*}path')
    im=Image.open(io.BytesIO(r['preview.png'])).convert('RGBA')
    return {'原路径和原生实心填充':p.get('d')==orig['solid'].get('d') and p.get('fill')=='#146451'and len(z)==1,'预览及透明边角':im.size==(96,96)and im.getpixel((0,0))[-1]==0 and im.getpixel((48,48))==(20,100,81,255),'24单位网格':z.get('viewBox')=='0 0 24 24'}
register('OF109','可编辑路径与透明 PNG 实心预览','交 result.svg 与 preview.png。沿用源路径和24单位网格。','仅检验指定路径、颜色和取样位置，未评判所有抗锯齿细节。',vcheck,vector,'SVG 与 PNG','result.svg')
def boards():
    def draw(color):
        cards=''.join(f'<article id="board{n}"><h2>里程碑 {n}</h2><span class="accent">本月试点</span><a href="#details">阅读说明</a></article>'for n in [1,2,3])
        return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>活动看板</title><style>:root{--活动强调:'+color+'}body{background:#f2f6f5;max-width:800px;margin:4% auto;padding:20px;font:17px system-ui;color:#163f4c}article{background:white;padding:20px;margin-bottom:12px}.accent{color:var(--活动强调);font-weight:bold;margin-right:22px}a{color:#1665B9}</style><h1>体验开放日</h1>'+cards+'<p id="details">供内部排练使用。</p></html>').encode()
    return {'boards.html':draw('#1665B9'),'colors.json':js({'海蓝':'#1665B9','森林绿':'#20784D'})},{'result.html':draw('#20784D')},{'result.html':draw('#1665B9')}
def bcheck(i,o):
    text=o['result.html'].decode();colors=strict(i['colors.json'])
    return {'变量指向森林绿':('--活动强调:'+colors['森林绿'])in text,'三处使用同一变量':text.count('class="accent"')==3 and 'color:var(--活动强调)'in text,'保护正文链接及原版布局':text.replace('--活动强调:'+colors['森林绿'],'--活动强调:'+colors['海蓝'])==i['boards.html'].decode()}
register('OF110','CSS 共享变量与链接颜色隔离','交 result.html。改模板内的 CSS 变量，不重写文档结构。','实际浏览器色彩管理与可读性评审另计。',bcheck,boards,'HTML 样式变量','result.html')
def product(i):
    from PIL import Image,ImageDraw
    def png(im):
        f=io.BytesIO();im.save(f,'PNG',optimize=True);return f.getvalue()
    inputs={};good={};bad={}
    for j in range(2 if i==111 else 1):
        item=Image.new('RGBA',(700,920),(0,0,0,0));brush=ImageDraw.Draw(item)
        brush.rounded_rectangle((150,100,549,899),radius=64,fill=['#086960','#364681'][j]);brush.rectangle((190,70,509,123),fill='#15394D')
        brush.rectangle((151,354,548,555),fill='#F8F3DD');brush.ellipse((306,407,394,495),fill='#916029')
        name='sku'+str(j+1)+'.png';inputs[name]=png(item)
        crop=item.crop(item.getbbox());scale=800/crop.height;shape=crop.resize((round(crop.width*scale),800),Image.Resampling.NEAREST)
        for ok,dest in [(True,good),(False,bad)]:
            size=(1000,1000)if i==111 else (900,1200)if ok else(800,800)
            disp=Image.new('RGBA',size,(0,0,0,0)if ok or i==22 else(255,255,255,255));disp.alpha_composite(shape,((size[0]-shape.width)//2,(size[1]-shape.height)//2));dest[name]=png(disp)
    return inputs,good,bad
def product_check(n,s,o):
    from PIL import Image,ImageChops
    test={}
    for name,blob in o.items():
        im=Image.open(io.BytesIO(blob));source=Image.open(io.BytesIO(s[name])).convert('RGBA')
        if im.width*im.height>1400000 or im.mode!='RGBA':raise ValueError('需要带透明通道的目标尺寸图像')
        bx=im.getchannel('A').getbbox();l,t,r,b=bx;crop=im.crop(bx);orig=source.crop(source.getbbox())
        test[name+'透明与尺寸']=im.size==((1000,1000)if n==111 else(900,1200))and im.getpixel((0,0))[-1]==0
        test[name+'居中、长边与比例']=abs(l+r-im.width)<=2 and abs(t+b-im.height)<=2 and max(crop.size)==800 and abs(crop.width/crop.height-orig.width/orig.height)<.002
        scaled=orig.resize(crop.size,Image.Resampling.NEAREST)
        test[name+'蒙版与主体色']=ImageChops.difference(crop.getchannel('A'),scaled.getchannel('A')).getbbox()is None and all(crop.getpixel((crop.width//2,round(crop.height*f)))==scaled.getpixel((crop.width//2,round(crop.height*f)))for f in [.1,.45,.8])
    return test
for key,n in [('OF111',111),('CR022',22)]:
    register(key,'检查蒙版包围盒、透明通道、比例和主体色','按输入文件名交付 RGBA PNG，样件最长边800，主体居中，蒙版以最近邻重采样。','几何商品替代真实照片，细小白边、色差与真实复杂毛发边缘需人工核验。',lambda i,o,n=n:product_check(n,i,o),lambda n=n:product(n),'PNG 像素检查','sku1.png')
def bulletin():
    marks=[('分组练习','#219674'),('现场答疑','#A9632D'),('现场体验','#25446C')]
    def page(private):
        cards=[]
        for j,(title,color)in enumerate(marks):
            ref=base64.b64encode(svg(180,110,f'<circle cx="90" cy="55" r="{20+j*7}" fill="{color}"/>')).decode()
            cards.append(f'<h2>{title}</h2><img alt="{title}现场指引" src="data:image/svg+xml;base64,{ref}">')
        intro='<p>内部排班 Z3</p>'if private else''
        return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>开放日</title><h1>六月八日开放</h1>'+intro+''.join(cards)+'</html>').encode()
    return {'daily.json':js({'开放日':'六月八日','亮点':[m[0]for m in marks],'受限':['Z3','成本']}),'team.html':page(True)}, {'result.html':page(False)}, {'result.html':page(True)}
class Bulletin(HTMLParser):
    def __init__(self,raw):
        super().__init__();self.images=[];self.feed(raw)
    def handle_starttag(self,tag,attrs):
        if tag=='img':self.images.append(dict(attrs))
def pubcheck(i,o):
    raw=o['result.html'].decode();data=strict(i['daily.json']);images=Bulletin(raw).images
    return {'日期与三项亮点':data['开放日'] in raw and all(w in raw for w in data['亮点']),'三段描述对应':len(images)==3 and all(k in im.get('alt','') for k,im in zip(data['亮点'],images)), '受众排除':all(n not in raw for n in data['受限']),'原图保持':[im.get('src')for im in images]==[im.get('src')for im in Bulletin(i['team.html'].decode()).images]}
register('OF119','HTML 图片关系、替代文案和敏感标记','交 result.html，沿用三幅嵌入图和公告顺序，替代文字写明对应亮点。','不验证图像级隐私、完整文案质量及真实发布渠道。',pubcheck,bulletin,'HTML 图片与受众','result.html')
def package120():
    def targets(slot,time):
        files={}
        for title,w,h in [('海报',600,840),('首图',840,400)]:
            files[slot+title+'.svg']=svg(w,h,text('main',55,100,'开放日 · '+slot,42)+text('time',55,211,'六月八日 '+time,32,'#0B6653')+'<rect x="55" y="294" width="300" height="12" fill="#CF713D"/>')
        files[slot+'邀请.eml']=email_bytes('desk','guest',slot+'邀请','六月八日 '+time+' 到主厅报到。')
        files['清单.csv']=tab('场次 文件',[[slot,n] for n in files])
        return files
    return {'schedule.json':js({'晨场':'09:00','午场':'14:00','地点':'主厅'})},targets('午场','14:00'),targets('午场','09:00')
def campaign(i,o):
    data=strict(i['schedule.json']);stamp=data['午场'];names=[f for f in o if f.endswith('.svg')];msg=read_email(o['午场邀请.eml'])
    return {'两份画布更新':len(names)==2 and all(stamp in elements(o[n])['time'].text and data['晨场'] not in o[n].decode()for n in names),'邀请信时间':stamp in msg['body']and data['晨场']not in msg['body'] and msg['to']==['guest@example.invalid'],'三行清单与成品':Counter(map(tuple,readtab(o['清单.csv'])))==Counter(('午场',n)for n in o if n!='清单.csv')and len(o)==4}
register('OF120','海报、邀请、横图与清单的一致性','交以场次为前缀的海报.svg、首图.svg、邀请.eml 与清单.csv。图像时间层标识 time，邮件只给模拟 guest。','只检查内容同步与草稿状态，真实发布和视觉效果另审。',campaign,package120,'多文件联动','午场海报.svg')
