"""Generate tiny geometric test footage and labeled video controls. No external footage."""
from core import *
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import subprocess,tempfile,sys
V=[75,78,80,81,82,83,84,91,96,97,98,99]
FACES=['/System/Library/Fonts/Hiragino Sans GB.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','/System/Library/Fonts/STHeiti Light.ttc']
@lru_cache(None)
def font(size):return ImageFont.truetype(next(f for f in FACES if Path(f).is_file()),size=size)
palette=['#215060','#345D92','#BB5A37','#106859','#946331','#2B5B69','#4D4872','#097975','#9D3D4D','#194969','#595D42','#50426A','#0F526A','#594383','#5F4D41']
def cell(src,frame,caption='',tag='',case=0,hide=None,zoom='',orientation='',proxy=0):
    img=Image.new('RGB',(160,90),palette[src]);pen=ImageDraw.Draw(img)
    if case==81:
        img=Image.new('RGB',(90,160) if orientation else (160,90),'#F1F3EE');pen=ImageDraw.Draw(img)
        def left(x,y):
            pen.ellipse((x-8,y-23,x+8,y-7),fill='#3359CF');pen.rounded_rectangle((x-14,y-5,x+14,y+23),radius=7,fill='#3359CF')
        def right(x,y):
            pen.rounded_rectangle((x-18,y-17,x+18,y+17),radius=4,fill='#16815D')
            pen.rectangle((x-10,y-10,x+10,y+2),fill='#192D31')
            pen.text((x-10,y+5),'X20',fill='white',font=font(8))
        if not orientation:left(38,43);right(121,43)
        elif orientation=='speaker':left(45,69)
        else:right(45,69)
        return img
    if case==84:
        img.paste('#E1E9E9',(0,0,160,74));pen.rectangle((0,0,160,13),fill='#1D465B')
        for x,y,name in [(38,36,'搜索'),(117,51,'导出')]:
            factor=1.5 if name==zoom else 1;rw=int(16*factor);rh=int(8*factor)
            pen.rectangle((x-rw,y-rh,x+rw-1,y+rh-1),fill='#145ACE')
            pen.text((x-int(8*factor),y-int(6*factor)),name,font=font(round(8*factor)),fill='white')
        x,y=(38,36)if frame<250 else(117,51)
        pen.ellipse((x+9,y+2,x+13,y+6),fill='#EC502C')
    elif case==83:
        pen.text((14,5),'演示展厅',font=font(10),fill='white')
        boxes=[('访客证',75,200,14+(frame%95),29,'#F23516'),('订单号',300,400,93,47,'#FFDA19')]
        for name,b,e,x,y,fill in boxes:
            if b<=frame<e:
                pen.rectangle((x,y,x+29,y+14),fill='#151C23'if name in (hide or[])else fill)
                if name not in (hide or[]):pen.text((x+3,y+2),'A01' if name=='访客证'else'O9',font=font(8),fill='black')
    else:
        pen.text((10,7),caption or ('CLIP '+str(src)),font=font(10),fill='white')
        x=12+abs(frame%204-102)
        pen.rounded_rectangle((x,36,x+26,61),radius=5,fill='#F5E2B0')
    if tag:
        pen.rounded_rectangle((68,4,157,24),radius=4,fill='#273340')
        pen.text((73,7),tag,font=font(10),fill='white')
        pen.rectangle((148,7,155,14),fill='#F04D09')
    elif case not in (81,83,84):pen.rectangle((148,7,155,14),fill='#093348')
    if proxy:pen.rectangle((2,63,13,72),fill='magenta')
    # Binary frame register. Top four bits encode the source clip and the rest the unmodified frame.
    pen.rectangle((0,75,159,89),fill='#111B28');number=src*4096+frame
    for b in range(16):
        value='#FFF' if number>>b&1 else '#111'
        pen.rectangle((4+b*9,79,10+b*9,86),fill=value)
    return img
def film(path,fps,stream,hz=270,resize=None):
    itr=iter(stream);first=next(itr);w,h=first.size
    import itertools
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','pipe:0']
    if hz:
        if isinstance(hz,Path):cmd+=['-i',str(hz)]
        else:cmd+=['-f','lavfi','-i',f'sine=f={hz}:sample_rate=16000']
        cmd+=['-c:a','aac','-b:a','32k','-shortest']
    if resize:cmd+=['-vf',f'scale={resize[0]}:{resize[1]}:flags=neighbor']
    cmd+=['-c:v','libx264','-threads','2','-crf','14','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for frame in itertools.chain([first],itr):p.stdin.write(frame.tobytes())
    finally:
        p.stdin.close()
        if p.wait():raise RuntimeError(str(path))
def tones(path,intervals):
    data=[]
    for n,f in intervals:data.extend(np.rint(3800*np.sin(2*math.pi*f*np.arange(16000*n)/16000)).astype('<i2').tobytes())
    with wave.open(str(path),'wb')as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(bytes(data))
def make(n,phase):
    s=phase=='input';g=phase=='reference';path=ROOT/'cases'/f'OF{n:03d}'/phase;path.mkdir(parents=True,exist_ok=True)
    def vid(name,fps,items,tone=270,scale=None):film(path/(name+'.mp4'),fps,items,tone,scale)
    def docs(name,obj):(path/name).write_bytes(js(obj))
    def clip(name,id,fps,frames,title,hz=270):vid(name,fps,(cell(id,i,title)for i in range(frames)),hz)
    if n==75:
        if s:
            with tempfile.TemporaryDirectory()as d:
                wav=Path(d)/'in.wav';tones(wav,[(4,200),(8,410),(2,310),(8,650)])
                clip('interview',1,25,550,'访谈',wav)
            clip('front',2,25,200,'门面');clip('pack',3,25,200,'打包')
            docs('log.json',{'发言':[[0,4,'提问',200],[4,12,'选址',410],[14,22,'首单',650]],'画面':{'front':2,'pack':3},'标题':'店主自述'})
        else:
            vid('result',25,(cell(3 if g else 2,j,'打包'if g else'门面','店主自述'if j<50 else'')for j in range(200)),650 if g else 410)
            docs('cut.json',{'声音区间':[14,22]if g else[4,12],'标签':'店主自述','标签区间':[0,2]})
    elif n==78:
        if s:
            clip('wide',1,30,240,'全景');clip('detail',2,30,240,'近景')
            docs('log.json',{'动作帧':{'落刀':90,'抬刀':150},'全景':1,'近景':2,'原音Hz':270})
        else:
            switch=150 if g else 90
            vid('result',30,(cell(1 if i<switch else 2,i,'全景'if i<switch else '近景')for i in range(240)))
    elif n==80:
        if s:
            clip('intro',1,25,75,'片头');clip('main',2,25,625,'介绍');clip('mark',3,25,100,'体验日')
            docs('log.json',{'片头':1,'介绍':2,'标识':3,'时基':25})
        else:
            end=650 if g else 700
            vid('result',25,(cell(1,j,'片头')if j<75 else cell(2,j-75,'介绍')if j<end else cell(3,j-end,'体验日','下周见'if j>=725 else'')for j in range(750)))
            docs('caption.json',{'文字':'下周见','入秒':29,'出秒':30})
    elif n==81:
        if s:
            vid('source',25,(cell(1,i,case=81) for i in range(75)),270,(3840,2160))
            docs('boxes.json',{'源尺寸':[3840,2160],'讲解员':'蓝色','产品':'绿色','产品名':'X20','最小底边留白':200})
        else:vid('result',25,(cell(1,i,case=81,orientation='product'if g else 'speaker')for i in range(75)),270,(1080,1920))
    elif n==82:
        if s:
            clip('highspeed',1,100,1000,'过杆',270);docs('log.json',{'原速Hz':270,'环境Hz':500,'动作秒':[4,6]})
            tones(path/'ambient.wav',[(8,500)])
        else:
            middle=8 if g else 4
            with tempfile.TemporaryDirectory()as root:
                sound=Path(root)/'mix.wav';tones(sound,[(4,270),(middle,500),(4,270)])
                indices=[*range(0,400,4),*range(400,600,1 if g else 2),*range(600,1000,4)]
                vid('result',25,(cell(1,t,'过杆')for t in indices),sound)
    elif n==83:
        if s:
            vid('source',25,(cell(1,i,case=83) for i in range(500)));docs('log.json',{'访客证':'红色矩形','订单号':'黄色矩形','测试数据':'均为虚构编号'})
        else:
            masks=['访客证','订单号']if g else['访客证'];vid('result',25,(cell(1,i,case=83,hide=masks)for i in range(500)))
            docs('project.json',{'片源':'source.mp4','时基':25,'遮罩':[{'对象':v,'区间':[75,200]if v=='访客证'else[300,400]}for v in masks]})
    elif n==84:
        if s:
            vid('source',25,(cell(1,i,case=84)for i in range(375)),270,(1920,1080))
            docs('markers.json',{'源比例':'每12像素用1个检测单元','搜索':[38,36],'导出':[117,51],'初始框宽单元':32})
        else:
            b,e=(250,325) if g else(75,150);key='导出'if g else'搜索'
            vid('result',25,(cell(1,j,case=84,zoom=key if b<=j<e else '')for j in range(375)),270,(1920,1080))
    elif n==91:
        if s:docs('review.json',{'R1':[5,'试用','待核'],'R2':[18,'五月八日','待核'],'R3':[10,'变更','已驳回'],'标题持续帧':25})
        def shot(t):
            tag=''
            if 125<=t<150:tag='演示' if g or s else '试用'
            if 450<=t<475:tag='五月八日'if g else'五月三日'
            return cell(2,t,'审片',tag)
        vid('source'if s else 'result',25,(shot(t)for t in range(500)))
        if not s:docs('changes.json',{'修改':[['R2',18,'五月八日']]if g else[['R1',5,'试用']]})
    elif n==96:
        names=['第一局','第二局','决胜局']
        if s:
            for idx,name in enumerate(names):clip(str(idx+1),idx+1,25,125,name)
            docs('clips.json',{'评分':[2,1,3],'局名':names,'镜头编号':[1,2,3]})
        else:
            order=[3,1,2]if g else[1,2,3]
            vid('result',25,(cell(i,j,'比赛',names[i-1]if j<25 else '')for i in order for j in range(125)))
            docs('labels.json',{'标签':[[idx*5,names[i-1],1]for idx,i in enumerate(order)]})
    elif n==97:
        if s:
            clip('old',1,25,375,'原节目');clip('A',2,25,150,'接口');clip('B',3,25,150,'按钮')
            docs('source.json',{'原节目':1,'接口':2,'按键':3})
        else:vid('result',25,(cell(3 if g else 2,j-100,'按钮'if g else'接口') if 125<=j<225 else cell(1,j,'原节目')for j in range(375)))
    elif n==98:
        if s:clip('lesson',4,25,1500,'课程');docs('chapters.json',{'开场':[0,10],'实操':[10,35],'答疑':[35,55],'结束':[55,60]})
        else:
            vid('02实操',25,(cell(4,i,'课程')for i in range(250,875)))
            vid('03答疑',25,(cell(4,i,'课程')for i in (range(875,1375)if g else range(875,1500))))
    elif n==99:
        if s:
            docs('queue.json',{'他人任务':{'id':'JOB1','状态':'排队中'},'本项目序列':{'长版':12,'短版':6}})
            clip('long',6,25,300,'长版');clip('short',7,25,150,'短版')
        else:
            docs('queue.json',{'他人任务':{'id':'JOB1','状态':'排队中'},'本次':[['长版','已撤销'],['短版','完成']]if g else[['长版','完成']]})
            clip('片头审阅',7 if g else 6,25,150 if g else 300,'短版'if g else'长版')
if __name__=='__main__':
    for n in V:
        print('build',n,flush=True)
        for mode in ['input','reference','negative']:make(n,mode)
