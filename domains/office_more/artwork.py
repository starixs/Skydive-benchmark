"""Native SVG layers, a tiny RGB PNG reader/writer, and two simple OBJ meshes."""
from runbook import *
import struct,zlib,binascii
def chunk(kind,data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',binascii.crc32(kind+data)&0xffffffff)
MAGIC=b'\x89PNG\r\n\x1a\n'
def png(w,h,pixels):
    assert len(pixels)==3*w*h
    rows=b''.join(b'\0'+pixels[j:j+3*w] for j in range(0,len(pixels),3*w))
    return MAGIC+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows,7))+chunk(b'IEND',b'')
def pixels(b):
    if not b.startswith(MAGIC):raise ValueError('PNG 文件头不符')
    at=8;parts=[];width=height=0;done=False
    while at<len(b):
        length=struct.unpack('>I',b[at:at+4])[0];name=b[at+4:at+8];item=b[at+8:at+8+length]
        if chunk(name,item)!=b[at:at+12+length]:raise ValueError('PNG 块校验失败')
        at+=12+length
        if name==b'IHDR':
            width,height,*fmt=struct.unpack('>IIBBBBB',item)
            if fmt!=[8,2,0,0,0] or not(0<width<=1080 and 0<height<=3600):raise ValueError('只接受约定的8位RGB规格')
        elif name==b'IDAT':parts.append(item)
        elif name==b'IEND':done=True;break
    limit=(width*3+1)*height
    z=zlib.decompressobj();raw=z.decompress(b''.join(parts),limit+1)
    if not done or at!=len(b) or len(raw)!=limit or not z.eof:raise ValueError('PNG 数据无效')
    step=width*3+1;rows=[]
    for j in range(0,limit,step):
        filter=raw[j]
        if filter==0:rows.append(raw[j+1:j+step]);continue
        if filter not in [1,2,3,4]:raise ValueError('未知过滤方式')
        prev=rows[-1] if rows else bytes(step-1);r=bytearray(raw[j+1:j+step])
        for i,x in enumerate(r):
            a=r[i-3]if i>=3 else 0;b=prev[i];c=prev[i-3]if i>=3 else 0
            p=a+b-c;diff=[abs(p-t)for t in [a,b,c]]
            base={1:a,2:b,3:(a+b)//2,4:[a,b,c][diff.index(min(diff))]}[filter]
            r[i]=(x+base)%256
        rows.append(bytes(r))
    return width,height,b''.join(rows)
def strip():
    rows=[];pal=['1B5867','DDC6A0','217064','E58160','284659','BEDACB']
    for y in range(3600):
        idx=y//600;color=bytes.fromhex(pal[idx]);other=bytes.fromhex(pal[(idx+1)%6]);w=(y*13)%920
        rows.append(color*(70+w)+other*20+color*(990-w))
    return png(1080,3600,b''.join(rows))
def svg(w,h,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="sans-serif"><rect id="paper" width="{w}" height="{h}" fill="#F6F7F1"/>{body}</svg>'
def text(key,x,y,label,size=19,color='#163C4A',align='start'):
    return f'<text id="{key}" x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{align}">{escape(str(label))}</text>'
def rect(id,x,y,w,h,tint):
    return f'<rect id="{id}" x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{tint}"/>'
def mesh(hl,hr):
    arr=['# dimensions in centimetres, Y is up']
    for name,x,h,base in [('left',0,hl,0),('right',70,hr,8)]:
        arr.append('o '+name)
        arr.extend(f'v {x+dx} {y} {z}' for y in [0,h] for dx,z in [(0,0),(50,0),(50,50),(0,50)])
        for face in [(1,2,3,4),(8,7,6,5),(1,5,6,2),(2,6,7,3),(3,7,8,4),(4,8,5,1)]:
            arr.append('f '+' '.join(str(base+i) for i in face))
    return '\n'.join(arr)+'\n'
def artwork(k,m,c=False,a=False,original=False):
    if k=='OF107':
        data=m.rows();body=text('campaign',38,57,'随行水杯',29)
        for j,(name,capacity,amount,color) in enumerate(data):
            x=45+330*j
            body+=f'<g id="item{j}">'+rect('panel'+str(j),x,83,290,302,'#E7EDE7')+rect('cap'+str(j),x+104,121,83,31,'#244952')+rect('body'+str(j),x+92,145,107,121,color)
            body+=text('type'+str(j),x+28,313,name+' · '+capacity+' 毫升',21)+text('price'+str(j),x+28,353,amount+' 元',19)+'</g>'
            if not original and j==int(c):
                sx=x+(216 if a else 16)
                body+='<g id="recommend">'+rect('badge',sx,99,60,31,'#14564F')+text('badge-text',sx+30,121,'推荐',15,'#FFFFFF','middle')+'</g>'
        return svg(710,424,body)
    if k=='OF108':
        data=m.get();title=data['副标题'] if original else '穿过老街' if c else '沿河两日'
        b=rect('accent',37,62,122,7,'#B4563C')+text('main',36,160,data['主标题'],49)+text('subtitle',240 if a else 40,216,title,25,'#125F5F','middle'if a else'start')+rect('band',36,270,405,204,'#B8D8CE')
        b+='<path id="river" d="M60 450 Q180 335 270 388 T428 309" stroke="#196466" stroke-width="22" fill="none"/>'+text('series',36,538,data['系列标记'],15)
        return svg(480,578,b)
    if k=='OF112':
        data=m.rows('sales.csv');bars=[(item,int(units)*(int(cost)if c else 1),color)for item,units,cost,color in data]
        if original:bars.reverse()
        if a:bars.sort(key=lambda x:-x[1])
        unit='元'if c else'件';b=text('title',36,58,'产品销售额'if c else'产品销量',28)
        for j,(name,val,col)in enumerate(bars):
            w=round(410*val/max(row[1]for row in bars),3);y=97+j*90
            b+=text(f'label{j}',40,y+34,name)+rect(f'bar{j}',91,y,w,50,col)+text(f'value{j}',104+w,y+34,str(val)+' '+unit)
        if a:b+=text('source',40,295,'来源　sales.csv',15)
        return svg(662,330,b)
    if k=='OF113':
        b=text('title',48,56,'项目里程碑',28)
        if original:return svg(740,270,b)
        data=[(int(month),label) for month,label in m.rows()]
        b+='<path d="M82 164 H658" stroke-width="3" stroke="#82B3AC"/>'
        for j,(month,label) in enumerate(data):
            ratio=(month-data[0][0])/(data[-1][0]-data[0][0]) if c else j/(len(data)-1)
            x=round(82+576*ratio)
            b+=f'<circle id="point{j}" cx="{x}" cy="164" r="10" fill="#166458"/>'+text(f'event{j}',x,125,label,21,'#143D4A','middle')
            if a:b+=text(f'month{j}',x,213,str(month)+'月',18,'#166458','middle')
        return svg(740,270,b)
    if k=='OF114':
        data=m.get();available=data['总宽']-2*data['外边距']-data['栏距'];left=610 if original else available*2//3 if c else available//2
        b=text('banner',60,78,'周末课程 · 开放体验',37)
        for j,(title,strings)in enumerate(data['内容'].items()):
            x=data['外边距'] if not j else data['外边距']+left+data['栏距'];width=left if not j else available-left;y=165 if not j or a else 191
            b+=f'<g id="column{j}">'+rect(f'box{j}',x,120,width,300,'#DEECE6'if not j else'#E5E5D7')+text(f'heading{j}',x+24,y,title,25)
            for ri,s in enumerate(strings):b+=text(f'item{j}-{ri}',x+24,y+68*ri+62,s,20)
            b+='</g>'
        return svg(1200,480,b+text('footer',60,460,data['页脚'],16))
def fixtures(k):
    m=Material()
    if k=='OF107':m.table('颜色 容量毫升 价格元 色值',[['砂白',350,48,'#F8F2E2'],['松绿',500,64,'#227F69']],'data.csv')
    elif k=='OF108':m.data({'主标题':'城市步行','副标题':'沿河一日','系列标记':'沿河一日'},'data.json')
    elif k=='OF112':m.table('产品 销量 单价元 色值',[['甲',1200,10,'#24485E'],['乙',1800,20,'#127662']],'sales.csv')
    elif k=='OF113':m.table('月份 里程碑',[[3,'立项'],[7,'试点'],[12,'发布']],'data.csv')
    elif k=='OF114':m.data({'总宽':1200,'外边距':60,'栏距':30,'内容':{'课程介绍':['用真实场景练习资料整理','欢迎携带自己的练习本','每组最多六人'],'报名表':['昵称','场次','确认报名']},'页脚':'仅供课程演练，未发布'},'data.json')
    elif k=='OF115':m.put('long.png',strip());return m
    elif k=='CR027':
        for name,shape,color in [('A','M12 12 H52 V52 H12 Z','#174F65'),('B','M12 12 H52 V52 H12 Z','#DF622E'),('C','M32 8 L60 52 H4 Z','#185C47')]:
            m.put(name+'.svg',svg(64,64,f'<path id="icon" d="{shape}" fill="{color}"/>'))
        return m
    elif k=='CR029':m.put('stands.obj',mesh(32,22));return m
    else:raise KeyError(k)
    m.put('original.svg',artwork(k,m,original=True));return m
def result(k,m,c,a):
    o=Material()
    if k=='OF115':
        w,h,flat=pixels(m.items['long.png']);n=2 if c else 3;block=len(flat)//n
        for j in range(n):o.put((f'{j+1:02d}'if a else f'part-{j+1}')+'.png',png(w,h//n,flat[block*j:block*(j+1)]))
    elif k=='CR027':
        labels={};mapping=[];component=defaultdict(list)
        for name,b in sorted(m.items.items()):
            path=ET.fromstring(b).find('{*}path');identity=path.get('d')+(' '+path.get('fill')if c else '')
            code=labels.setdefault(identity,f'G{len(labels)+1}')
            component[code].append(name[0]);out=code+'-'+name
            mapping.append((name,out));o.put(out,b)
        o.table('组件 变体',[(key,'|'.join(x))for key,x in component.items()],'components.csv')
        if a:o.table('旧文件 新文件',mapping,'map.csv')
    elif k=='CR029':
        original=m.items['stands.obj'].decode().split('o ')[1:]
        levels=[max(int(row.split()[2])for row in section.splitlines() if row.startswith('v '))for section in original]
        levels[int(c)]=30 if c else 40
        o.put('stands.obj',mesh(*levels))
        if a:
            b=text('title',45,42,'正视图 · 单位为厘米',22)
            for j,h in enumerate(levels):
                x=54+j*310;b+=rect('stand'+str(j),x,289-5*h,250,5*h,['#1A695E','#1A4359'][j])+text(f'height{j}',x+125,276-5*h,f'{h} cm',18,'#244357','middle')+text(f'width{j}',x+125,321,'50 cm',16,'#214B54','middle')
            o.put('front.svg',svg(674,353,b))
    else:o.put('result.svg',artwork(k,m,c,a))
    return o
