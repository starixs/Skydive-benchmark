"""Lossless audio fixtures use synthetic tones, no human recordings."""
from core import *
from array import array
import sys
RATE=8000
def wavefile(raw,rate=RATE,ch=1,width=2):
    b=io.BytesIO()
    with wave.open(b,'wb')as w:w.setparams((ch,width,rate,0,'NONE','not compressed'));w.writeframes(raw)
    return b.getvalue()
def pcm(blob):
    with wave.open(io.BytesIO(blob),'rb')as f:
        rate,ch,width,count=f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes()
        if f.getcomptype()!='NONE'or count*ch*width>15_000_000:raise ValueError('只接受定长 PCM')
        data=f.readframes(count)
        if len(data)!=count*ch*width:raise ValueError('音频不完整')
        return data,rate,ch,width,count
def cycle(hz,s,rate=RATE,width=2,amp=4400):
    step=rate//math.gcd(hz,rate)
    piece=b''.join(round(amp*math.sin(2*math.pi*hz*n/rate)).to_bytes(width,'little',signed=True)for n in range(step))
    count=int(round(rate*s));return (piece*((count+step-1)//step))[:count*width]
def values(raw):
    ar=array('h');ar.frombytes(raw)
    if sys.byteorder!='little':ar.byteswap()
    return ar
def encode(items):
    ar=array('h',items)
    if sys.byteorder!='little':ar.byteswap()
    return ar.tobytes()
def stereo(a,b):
    if len(a)!=len(b):raise ValueError('左右声道不同长')
    x,y=values(a),values(b);z=array('h',[0])*(len(x)*2);z[::2]=x;z[1::2]=y
    if sys.byteorder!='little':z.byteswap()
    return z.tobytes()
def music(source,good):
    p=values(source);floor=10**((-12 if good else -6)/20)
    def factor(t):
        for b,e in [(3,8),(12,16)]:
            if b-.2<=t<b:return 1-(1-floor)*(t-b+.2)/.2
            if b<=t<e:return floor
            if e<=t<e+.4:return floor+(1-floor)*(t-e)/.4
        return 1
    return encode(round(v*factor(j/RATE))for j,v in enumerate(p))
def tones(id):
    def make(v):return {'delivery.zip':archive(v)}
    def pack(src,ok,bad):return {'source.zip':archive(src)},make(ok),make(bad)
    wav=wavefile
    if id=='OF077':
        src=b''.join(cycle(145+12*j,1)if j not in [15,16,17]else bytes(16000)for j in range(30))
        anchors=[['标题',2],['光标',12],['确认',20],['结束',27]]
        def cut(full):
            raw=src[:6*16000]+src[8*16000:15*16000]+(b''if full else src[15*16000:18*16000])+src[18*16000:]
            return {'edit.wav':wav(raw),'anchors.csv':tab('同步标记 新秒',[[tag,at-(2 if at>=8 else 0)-(3 if full and at>=18 else 0)] for tag,at in anchors])}
        return pack({'source.wav':wav(src),'anchors.csv':tab('同步标记 源秒',anchors)},cut(True),cut(False))
    if id=='OF087':
        track=cycle(220,20);voice=bytes(3*16000)+cycle(490,5)+bytes(4*16000)+cycle(620,4)+bytes(4*16000)
        return pack({'music.wav':wav(track),'voice.wav':wav(voice)},{'music.wav':wav(music(track,True)),'voice.wav':wav(voice)},{'music.wav':wav(music(track,False)),'voice.wav':wav(voice)})
    if id=='OF088':
        def clapper(hz,delta):
            signal=values(cycle(hz,9))
            for t in (1,7):signal[int(round((t+delta)*RATE))]=27500
            return encode(signal)
        src={'camera.wav':wav(clapper(230,0)),'lapel.wav':wav(clapper(375,.24)),'boom.wav':wav(clapper(690,.48))}
        def align(which,offset):
            p=pcm(src[which+'.wav'])[0];start=round(offset*RATE)*2
            return {'output.wav':wav(p[start:start+8*RATE*2]),'tracks.json':js({'主轨':which,'静音':['camera'],'保留':['camera','lapel','boom']})}
        return pack(src,align('boom',.48),align('lapel',.24))
    if id=='OF089':
        left,right=[cycle(f,3,48000)for f in (390,710)]
        return pack({'master.wav':wav(stereo(left,right),48000,2),'alias.json':js({'左':'中文','右':'英语'})},{'output.wav':wav(stereo(right,right),48000,2)},{'output.wav':wav(stereo(left,left),48000,2)})
    if id=='OF090':
        a,b=[values(cycle(f,20))for f in (320,620)];voice=wav(cycle(910,20))
        def mix(at):
            def f(j):
                x=max(0,min(1,(j/RATE-at+.1)/.2));return round(a[j]*(1-x)+b[j]*x)
            return {'room.wav':wav(encode(f(j)for j in range(len(a)))),'voice.wav':voice,'timeline.json':js({'视频切点':10,'交叉中心秒':at,'交叉毫秒':200})}
        return pack({'market.wav':wav(encode(a)),'hall.wav':wav(encode(b)),'voice.wav':voice},mix(11),mix(9))
    if id=='OF117':
        intro,main,q=cycle(280,10),cycle(400,60),cycle(725,20)
        return pack({'podcast.wav':wav(intro+main+q),'index.csv':tab('章 起秒 止秒',[['片头',0,10],['正题',10,70],['问答',70,90]])},{'sample.wav':wav(main+q),'index.csv':tab('章 起秒',[['正题',0],['问答',60]])},{'sample.wav':wav(main),'index.csv':tab('章 起秒',[['正题',0]])})
    if id=='OF118':
        v={}
        for name,frequency,silent in [('主持',230,5),('嘉宾',390,14)]:
            v[name+'.wav']=wav(cycle(frequency,silent,48000,3,amp=450000)+bytes(48000*3)+cycle(frequency,29-silent,48000,3,amp=450000),48000,1,3)
        return pack({'A.wav':v['主持.wav'],'B.wav':v['嘉宾.wav'],'roles.json':js({'A':'主持','B':'嘉宾'})},v,{'主持.wav':v['主持.wav'],'嘉宾.wav':v['主持.wav']})
    if id=='CR034':
        src=wav(cycle(120,30)+cycle(270,90)+cycle(430,10))
        return pack({'original.wav':src,'chapters.csv':tab('章节 秒',[['开场',0],['访谈',30],['结尾',120]])},
         {'cut.wav':wav(pcm(src)[0][160000:]),'chapters.csv':tab('章节 秒',[['开场',0],['访谈',20],['结尾',110]])},
         {'cut.wav':src,'chapters.csv':tab('章节 秒',[['开场',0],['访谈',30],['结尾',120]])})
    if id=='CR035':
        src=cycle(190,4)+cycle(380,2)+cycle(620,2)+cycle(810,1)+cycle(240,3)
        words=[['4','6','DEMO-PHONE'],['8','9','DEMO-NAME']]
        def mask(a,b):
            audio=src[:a*16000]+bytes((b-a)*16000)+src[b*16000:]
            return {'internal.wav':wav(audio),'text.csv':tab('起秒 止秒 标记',[[start,end,'已遮罩'if int(start)==a else word]for start,end,word in words]),'scope.json':js({'受众':'限内部'})}
        return pack({'source.wav':wav(src),'text.csv':tab('起秒 止秒 标记',words)},mask(8,9),mask(4,6))
    if id=='CR036':
        raw=cycle(620,2,24000);b=wav(raw,24000);a=wav(cycle(180,2,16000),16000)
        def convert(correct):
            tone=cycle(620 if correct else 180,2,48000)
            return {'B.wav':wav(stereo(tone,tone),48000,2),'manifest.json':js({'素材':'乙','采样率':48000,'声道':2,'时长秒':2})}
        return pack({'A.wav':a,'B.wav':b},convert(True),convert(False))
    if id=='CR037':
        x=cycle(290,30);y=cycle(410,2);z=cycle(620,5)
        return pack({'program.wav':wav(x),'T2.wav':wav(y),'T5.wav':wav(z)}, {'show.wav':wav(x+z),'credit.csv':tab('编号 起秒 时长',[['T5',30,5]])},{'show.wav':wav(x+y),'credit.csv':tab('编号 起秒 时长',[['T2',30,2]])})
    raise KeyError(id)
def check_audio(id,inp,out):
    src=members(inp['source.zip']);files=members(out['delivery.zip'])
    def get(n):return pcm(files[n])
    def before(n):return pcm(src[n])[0]
    def props(n,h=8000,c=1,w=2,secs=None):
        v,r,channels,width,nframes=get(n);return (r,channels,width)==(h,c,w) and (secs is None or nframes==secs*h)
    if id=='OF077':
        raw=before('source.wav');new=get('edit.wav')[0]
        return {'区间逐采样等价':new==raw[:96000]+raw[128000:240000]+raw[288000:],'成品25秒':props('edit.wav',secs=25),'四个同步点':readtab(files['anchors.csv'])==[['标题','2'],['光标','10'],['确认','15'],['结束','22']],'文件范围':set(files)=={'edit.wav','anchors.csv'}}
    if id=='OF087':
        music=values(get('music.wav')[0]);orig=values(before('music.wav'))
        def delta(t,span=.04):
            ix=round(t*RATE);n=round(span*RATE);num=sum(x*x for x in music[ix:ix+n]);den=sum(x*x for x in orig[ix:ix+n]);return 10*math.log10(max(1,num)/max(1,den))
        expected=10**(-12/20);errors=[]
        for j,b in enumerate(orig):
            t=j/RATE;gain=1
            for start,end in ((3,8),(12,16)):
                if start-.2<=t<=end+.4:gain=expected+(1-expected)*max(0,(start-t)/.2,(t-end)/.4)
            errors.append(abs(music[j]-gain*b))
        return {'主段衰减分贝':all(abs(delta(t)+12)<.05 for t in [3.3,7.7,12.5,15.8]),'双侧包络逐采样':max(errors)<=1.02,'旁白及长度':props('music.wav',secs=20)and files['voice.wav']==src['voice.wav']and len(files)==2}
    if id=='OF088':
        result=get('output.wav')[0];peaks=[i for i,z in enumerate(values(result))if abs(z)>25000];tracks=strict(files['tracks.json'])
        return {'前后拍板':peaks==[8000,56000],'所选音源与对齐':props('output.wav',secs=8)and result==before('boom.wav')[7680:135680],'静音且保留':tracks['主轨']=='boom'and tracks['静音']==['camera']and set(tracks['保留'])=={'camera','lapel','boom'}and len(files)==2}
    if id=='OF089':
        result=values(get('output.wav')[0]);raw=values(before('master.wav'))
        return {'双声道48千赫':props('output.wav',48000,2,2,3),'两路同为源右':result[::2]==result[1::2]==raw[1::2] and len(files)==1}
    if id=='OF090':
        x,y,target=[values(v)for v in (before('market.wav'),before('hall.wav'),get('room.wav')[0])]
        a,b=87200,88800
        return {'音量交叉时间':target[:a]==x[:a]and target[b:]==y[b:]and max(abs(target[j]-(x[j]*(b-j)+y[j]*(j-a))/(b-a))for j in range(a,b))<=1.01,
        '旁白与画面切点':src['voice.wav']==files['voice.wav']and strict(files['timeline.json'])=={'视频切点':10,'交叉中心秒':11,'交叉毫秒':200}and len(files)==3}
    if id=='OF117':
        return {'原声片段':get('sample.wav')[0]==before('podcast.wav')[160000:],'时长与章节':props('sample.wav',secs=80)and readtab(files['index.csv'])==[['正题','0'],['问答','60']]and len(files)==2}
    if id=='OF118':
        return {'单声道格式':all(props(t+'.wav',48000,1,3,30)for t in ['主持','嘉宾']),'源轨与同步位置':all(get(k+'.wav')[0]==before(f+'.wav')for f,k in strict(src['roles.json']).items())and len(files)==2}
    if id=='CR034':
        return {'扣除十秒且无重剪':get('cut.wav')[0]==before('original.wav')[10*RATE*2:],'章节时间基':readtab(files['chapters.csv'])==[['开场','0'],['访谈','20'],['结尾','110']]and len(files)==2}
    if id=='CR035':
        r=get('internal.wav')[0];s=before('source.wav')
        return {'精确静音范围':r[:8*16000]==s[:8*16000]and r[128000:144000]==bytes(16000)and r[144000:]==s[144000:],'文本同步':readtab(files['text.csv'])==[['4','6','DEMO-PHONE'],['8','9','已遮罩']],'内部标记':strict(files['scope.json'])=={'受众':'限内部'}and len(files)==3}
    if id=='CR036':
        result=values(get('B.wav')[0]);target=values(before('B.wav'))
        return {'目标规格':props('B.wav',48000,2,2,2),'保留B轨样本':result[::2]==result[1::2]and result[::4]==target,'列表真实':strict(files['manifest.json'])=={'素材':'乙','采样率':48000,'声道':2,'时长秒':2}and len(files)==2}
    if id=='CR037':
        return {'节目和授权尾音的边界':get('show.wav')[0]==before('program.wav')+before('T5.wav'),'编号与时长':readtab(files['credit.csv'])==[['T5','30','5']]and props('show.wav',secs=35)and len(files)==2}
    raise KeyError(id)
TASKS={
'OF077':('涟漪剪辑波形与同步锚点','edit.wav、anchors.csv，列为同步标记和新秒。'),
'OF087':('双段背景乐衰减与淡入淡出包络','music.wav 和 voice.wav，增益在线性幅值上插值。'),
'OF088':('两次拍板位置与独立录音选择','output.wav 八秒，tracks.json 记录主轨、静音和保留轨，名称不带扩展名。'),
'OF089':('逐采样查左右声道映射','output.wav，样件用两种音调表示不同语言，保留原量化精度。'),
'OF090':('声画错切与环境声交叉淡化','room.wav、voice.wav、timeline.json，记录视频切点、交叉中心秒与交叉毫秒，按线性幅值混合。'),
'OF117':('剪取连续音频并重编章节','sample.wav、index.csv，列为章、起秒。'),
'OF118':('48000 Hz、24位单轨和角色对应','按角色命名主持.wav与嘉宾.wav。'),
'CR034':('音频剪点与章节偏移','cut.wav、chapters.csv，列为章节和秒。'),
'CR035':('分段遮音和文本遮罩一致性','internal.wav、text.csv、scope.json。标记使用已遮罩，受众写限内部。'),
'CR036':('重采样及双声道来源追溯','B.wav 和 manifest.json，含素材、采样率、声道、时长秒。'),
'CR037':('逐帧样本及尾段编号授权','show.wav 和 credit.csv，列为编号、起秒、时长。')}
for k,(topic,desc)in TASKS.items():
    register(k,topic,'输入 source.zip，提交 delivery.zip，均为平铺 ZIP。'+desc,'使用合成音调与虚拟标记。无法代表人声识别、听感、主观剪辑质量或真实工程兼容性。',lambda i,o,k=k:check_audio(k,i,o),lambda k=k:tones(k),'WAV 波形与标记','delivery.zip')
def srt(items):
    def ts(ms):return f'00:{ms//60000:02}:{ms%60000//1000:02},{ms%1000:03}'
    return ('\n\n'.join(f'{i}\n{ts(s)} --> {ts(e)}\n'+a+('\n'+b if b else '')for i,(s,e,a,b)in enumerate(items,1))+'\n').encode()
def subs(n):
    original=list(zip(range(2000,40000,7000),range(6300,40000,7000),['打开文件','选择条目','确认日期','导出副本','核对结果'],['Open the file.','Choose the item.','Check the date.','Export a copy.','Verify the result.']))[:n]
    return {'captions.csv':tab('起毫秒 止毫秒 中文 英文',original)},{'subtitle.srt':srt(original)},{'subtitle.srt':srt([[s,e,a,'']for s,e,a,b in original])}
def checksubs(i,o):
    ref=readtab(i['captions.csv']);blocks=o['subtitle.srt'].decode('utf-8-sig').replace('\r\n','\n').strip().split('\n\n')
    alignment=[];lines=[]
    for idx,block in enumerate(blocks,1):
        n,time,*words=block.splitlines()
        def decode(t):
            h,m,s,f=map(int,re.split('[:,]',t));return ((h*60+m)*60+s)*1000+f
        bounds=list(map(decode,time.split(' --> ')));alignment.append(bounds);lines.append(words)
    return {'两语顺序':lines==[r[2:]for r in ref],'起止及不重叠':alignment==[list(map(int,r[:2]))for r in ref]and all(alignment[j][1]<=alignment[j+1][0]for j in range(len(alignment)-1))}
for k,n in [('OF085',5),('CR038',3)]:
    register(k,'真实 SRT 与中英文逐句区间配对','交 subtitle.srt，时码沿用原序列，中文在上。','只验独立字幕文件，成片烧录、画面遮挡及翻译质量须另行验收。',checksubs,lambda n=n:subs(n),'SRT 对齐','subtitle.srt')
table('CR033',{'发言':[['甲','日期',8,'十日交付'],['乙','预算',25,'六百元'],['丙','补充',42,'会后安排']]},'说话人 起秒 依据',
 [['乙',25,'六百元']],[['甲',8,'十日交付']],lambda s:[[who,t,detail]for who,role,t,detail in s['发言']if role=='预算'],'以身份和发言时间核对单一摘录','模拟转写，未使用真实录音。')
table('CR040',{'词典':{'A17':'A 十七','B20':'B 二十'},'页码':{'A17':4,'B20':8}},'页码 显示码 旁白词',
 [[8,'B20','B 二十']],[[4,'A17','A 十七']],lambda s:[[s['页码'][k],k,s['词典'][k]]for k in s['词典'] if k=='B20'],'显示标识和旁白词分轨','仅核对旁白稿与读法映射，未合成或听辨自然语言。')
