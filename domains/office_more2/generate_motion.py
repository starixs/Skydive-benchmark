"""Synthetic block scenes, original charts, and timed caption fixtures."""
from generate_video import *
def boxparts(x1,y1,z1,x2,y2,z2,colors):
    points=np.array([(x1,y1,z1),(x2,y1,z1),(x2,y2,z1),(x1,y2,z1),(x1,y1,z2),(x2,y1,z2),(x2,y2,z2),(x1,y2,z2)],dtype='float64')
    faces=[(0,1,2,3),(4,5,6,7),(0,4,7,3),(1,5,6,2),(3,2,6,7),(0,1,5,4)]
    return [(points[list(index)],colors[j]) for j,index in enumerate(faces)]
def solids(deg,spin,j):
    width,height=320,180
    im=Image.new('RGB',(width*2,height*2),'#E4F0EB');draw=ImageDraw.Draw(im)
    th=math.radians(deg);az=math.radians(22) if spin else th
    camera=np.array([math.sin(az)*3,1.2,math.cos(az)*3]);target=np.array([0.,0.,0.]);forward=target-camera;forward/=np.linalg.norm(forward)
    right=np.cross(forward,np.array([0.,1.,0.]));right/=np.linalg.norm(right);up=np.cross(right,forward)
    def project(pts):
        space=pts-camera
        depth=space@forward
        return np.array([320+435*(space@right)/depth,163-435*(space@up)/depth]).T,depth.mean()
    for x in np.arange(-5,5,.5):
        for a,b in [([x,-.72,-4],[x,-.72,4]),([-4,-.72,x],[4,-.72,x])]:
            z=np.array([a,b]);d=z-camera
            if np.min(d@forward)>.05:
                p,_=project(z);draw.line(list(map(tuple,p)),fill='#BBCFC6',width=1)
    face=['#193C52','#205977','#123846','#2B6675','#598C98','#143F53'];orange=['#99512F','#F07F41','#C0663D','#E97634','#FFB775','#7C3518']
    if spin:
        mesh=boxparts(-.55,-.55,-.12,-.19,.55,.12,face)+boxparts(-.18,-.55,-.12,.6,-.19,.12,orange)+boxparts(.05,.12,-.11,.42,.5,.11,orange)
    else:mesh=boxparts(-.6,-.68,-.43,.6,.58,.43,face)+boxparts(-.28,-.2,.43,.31,.28,.52,orange)
    poly=[]
    for pts,color in mesh:
        if spin:
            mat=np.array([[math.cos(th),0,math.sin(th)],[0,1,0],[-math.sin(th),0,math.cos(th)]])
            pts=pts@mat.T
        p,depth=project(pts);poly.append((depth,list(map(tuple,p)),color))
    for depth,p,col in sorted(poly,key=lambda x:-x[0]):draw.polygon(p,fill=col)
    im=im.resize((160,90),Image.Resampling.LANCZOS)
    pen=ImageDraw.Draw(im);pen.rectangle((0,75,159,89),fill='#13293A')
    code=round(deg*10)
    for t in range(16):pen.rectangle((4+t*9,79,10+t*9,86),fill='#FFF'if code>>t&1 else'#111')
    return im
def media(k,stage):
    d=ROOT/'cases'/f'OF{k:03d}'/stage;d.mkdir(exist_ok=True,parents=True)
    src=stage=='input';good=stage=='reference'
    output=d/('source.mp4'if src else'result.mp4')
    def sidecar(obj):(d/('original.json'if src else'project.json')).write_bytes(js(obj))
    if k==95:
        cues=[['开场介绍',0,50],['资料核对',50,100],['完成预览',100,150]]
        times=[]
        for i,(words,b,e) in enumerate(cues):
            x=828 if not good else 688;y=1672 if not good else 1500
            times.append({'字幕':words,'起帧':b,'止帧':e,'字号':48,'区域':[x,y,216,64]})
        def draw(j):
            img=Image.new('RGB',(270,480),'#103951');p=ImageDraw.Draw(img);p.rectangle((20,60,250,320),fill='#17665F')
            p.ellipse((100,140,172,212),fill='#E89E51')
            cue=times[j//50];x,y,_,_=cue['区域'];p.text((x//4,y//4),cue['字幕'],font=font(12),fill='white')
            return img
        film(output,25,(draw(x)for x in range(150)),260,(1080,1920));sidecar({'字幕表':times,'时基':25,'画布':[1080,1920]})
    elif k==100:
        target=180 if good else 90
        count=150
        film(output,25,(solids(target*j/(count-1),False,j)for j in range(count)),210)
        # The camera sits on a 3-m horizontal rail, looking at the product centre.
        path=[[j,round(3*math.sin(math.radians(j*target/6)),7),1.2,round(3*math.cos(math.radians(j*target/6)),7)]for j in range(7)]
        sidecar({'轨道半径米':3,'水平角终点':target,'时长秒':6,'目标':[0,0,0],'关键帧':path})
    elif k==101:
        total=100 if src else 160 if good else 120
        def frame(j):
            val=round(total*j/249);amount=round(val*120/200)
            img=cell(0,val,'');p=ImageDraw.Draw(img);p.rectangle((0,0,159,74),fill='#183D4E')
            p.text((20,8),str(val)+' 件  /  200',font=font(10),fill='white')
            p.rectangle((20,30,139,41),fill='#D5E6DF')
            if amount:p.rectangle((20,30,19+amount,41),fill='#F18948')
            p.text((20,48),f'{val/2:g}%',font=font(11),fill='white')
            return img
        film(output,25,(frame(j)for j in range(250)),180)
        sidecar({'量程':200,'从':0,'到':total,'秒':10,'插值':'线性'})
    elif k==102:
        end=40 if src else 80 if good else 50
        def frame(j):
            north=round(40+(end-40)*j/124,1)
            img=cell(0,round(north*10),'');p=ImageDraw.Draw(img);p.rectangle((0,0,159,74),fill='#112E48')
            a=[('北区',north,'#2C68F2'),('南区',60,'#2AB179')]
            a.sort(key=lambda x:(-x[1],x[0]=='北区'))
            for z,(label,num,color)in enumerate(a):
                y=12+z*33
                p.text((16,y),label,font=font(9),fill='white')
                p.rectangle((40,y,39+round(num),y+12),fill=color)
                p.text((124,y),str(round(num)),font=font(8),fill='white')
            p.polygon([(8,9),(10,14),(15,15),(11,18),(12,23),(8,20),(3,23),(5,18),(1,15),(6,14)],fill='#F4C555')
            return img
        film(output,25,(frame(j)for j in range(125)),310);sidecar({'北区':[40,end],'南区':[60,60],'首位星标':True,'持续秒':5,'排名':'按值降序'})
    elif k==103:
        lengths=[3,3 if src else 7 if good else 5,3,3];starts=[sum(lengths[:i])for i in range(4)]
        def frame(t):
            idx=max(i for i,a in enumerate(starts)if t>=25*a);local=t-starts[idx]*25
            img=cell(idx+1,local,'步骤'+str(idx+1));p=ImageDraw.Draw(img)
            p.rectangle((3,68,155,70),fill='white');p.rectangle((3,68,3+int(152*t/(sum(lengths)*25-1)),70),fill='#E67535')
            return img
        film(output,25,(frame(t)for t in range(sum(lengths)*25)),230)
        sidecar({'阶段秒':lengths,'过程终点秒':sum(lengths)})
        if not src:(d/'chapters.csv').write_bytes(tab('章节 起秒 止秒',[[j+1,sec,sec+lengths[j]]for j,sec in enumerate(starts)]))
    elif k==104:
        count=144 if good else 96
        film(output,24,(solids(j*360/count,True,j)for j in range(count)),300)
        sidecar({'首帧':0,'出点不含':count,'圈数':1,'每秒帧数':24,'步长角度':360/count})
if __name__=='__main__':
    for k in [95,100,101,102,103,104]:
        print(k,flush=True)
        for stage in ('input','reference','negative'):media(k,stage)
