"""Read rendered test files with FFmpeg. No real cameras, people or proprietary assets."""
from core import *
import subprocess
from fractions import Fraction
def inspect(raw,small=(160,90),with_sound=False):
    import numpy as np
    w,h=small
    def decode(*opts):
        p=subprocess.run(['ffmpeg','-v','error','-nostdin','-xerror','-threads','2','-protocol_whitelist','pipe','-i','pipe:0','-t','65',*opts,'-'],input=raw,capture_output=True,timeout=40)
        if p.returncode:raise ValueError('媒体解码失败')
        return p.stdout
    p=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','pipe','-show_entries','stream=codec_type,width,height,avg_frame_rate,start_time,nb_frames','-of','json','pipe:0'],input=raw,capture_output=True,timeout=15,check=True)
    streams=strict(p.stdout)['streams']
    v=[x for x in streams if x['codec_type']=='video'];s=[x for x in streams if x['codec_type']=='audio']
    if len(v)!=1 or len(s)!=1 or len(streams)!=2:raise ValueError('只允许一个画面流和一个声音流')
    stream=v[0]
    if stream['width']>4096 or stream['height']>4096 or Fraction(stream['avg_frame_rate'])>120:raise ValueError('媒体规格超出测试范围')
    frames=np.frombuffer(decode('-an','-vf',f'scale={w}:{h}:flags=neighbor','-pix_fmt','rgb24','-frames:v','1700','-f','rawvideo'),dtype=np.uint8).reshape(-1,h,w,3)
    if with_sound:
        audio=np.frombuffer(decode('-vn','-ar','16000','-ac','1','-f','f32le'),dtype='<f4')
    else:audio=None
    return stream,frames,audio

def regs(f):
    import numpy as np
    x=[7+9*i for i in range(16)]
    values=(f[:,82,x,0]>128).astype('int64')@(1<<np.arange(16))
    return values//4096,values%4096
def freq(a,b,e):
    import numpy as np
    samples=a[int(b*16000):int(e*16000)]
    return int(round(np.count_nonzero(np.diff(np.signbit(samples)))/(2*(e-b))))
def match(tags,frames):
    import numpy as np
    return np.array_equal(tags,frames)
def evaluate(n,inp,out):
    import numpy as np
    if n==98:
        data=strict(inp['chapters.json']);result={}
        for name,chapter in [('02实操','实操'),('03答疑','答疑')]:
            info,frames,_=inspect(out[name+'.mp4']);src,ix=regs(frames);b,e=data[chapter]
            result[name+'逐帧范围']=match(ix,np.arange(25*b,25*e))and bool((src==4).all())
            result[name+'时基及原点']=Fraction(info['avg_frame_rate'])==25 and abs(float(info['start_time']))<.0001
        return result
    filename='片头审阅.mp4'if n==99 else'result.mp4'
    stream,frames,signal=inspect(out[filename],(90,160)if n==81 else(160,90),n in (75,78,81,82,97))
    fps=30 if n==78 else 25
    total={75:8,78:8,80:30,81:3,82:16,83:20,84:15,91:20,96:15,97:15,99:6}[n]*fps
    result={'时基与逐帧解码':Fraction(stream['avg_frame_rate'])==fps and len(frames)==total,
            '尺寸':(stream['width'],stream['height'])==((1080,1920)if n==81 else(1920,1080)if n==84 else(160,90))}
    def test(key,condition):result[key]=bool(condition)
    if n==81:
        pixels=frames.astype('int16');r,g,b=[pixels[:,:,:,i]for i in range(3)];mask=(g>90)&(g>r+55)&(g>b+10)
        x=np.where(np.any(mask,axis=0))[1]
        test('绿色产品在中心',len(x)>0 and abs(np.mean(x)-45)<2 and np.min(mask.sum(axis=(1,2)))>505)
        test('底部留白且原音保留',not mask[:,-17:,:].any()and abs(freq(signal,.4,2.6)-270)<=2)
        return result
    ids,sequence=regs(frames)
    indicator=frames[:,10,151,0]>174
    if n==75:
        plan=strict(out['cut.json']);test('选中打包镜头',match(sequence,np.arange(200))and np.all(ids==3))
        test('标题前两秒且剪点与原话一致',match(indicator,np.arange(200)<50)and plan['声音区间']==[14,22] and plan['标签']=='店主自述' and plan['标签区间']==[0,2])
        test('已去除其他发言的声音标记',all(abs(freq(signal,x+.1,x+.9)-650)<=2 for x in range(8)))
    elif n==78:
        test('动作连续且只切一次',match(sequence,np.arange(240))and match(ids,np.where(np.arange(240)<150,1,2)))
        test('切点前后原始音调无掉音',all(abs(freq(signal,x+.12,x+.9)-270)<=2 for x in range(8)))
    elif n==80:
        test('三秒片头与四秒片尾',match(ids,np.repeat([1,2,3],[75,575,100]))and match(sequence,np.r_[np.arange(75),np.arange(575),np.arange(100)]))
        captions=strict(out['caption.json'])
        test('最后二十五帧有片尾字幕',match(indicator,np.arange(total)>=725)and captions=={'文字':'下周见','入秒':29,'出秒':30})
    elif n==82:
        test('慢动作只取原第400至599帧',match(sequence,np.r_[np.arange(0,400,4),np.arange(400,600),np.arange(600,1000,4)])and np.all(ids==1))
        test('中段全程仅环境标记',all(abs(freq(signal,x+.1,x+.9)-(500 if 4<=x<12 else 270))<=2 for x in range(16)))
    elif n==83:
        source=strict(out['project.json']);mask={r['对象']:r['区间'] for r in source['遮罩']}
        test('两个遮罩分别绑定实际帧段',mask=={'访客证':[75,200],'订单号':[300,400]}and source['时基']==25 and source['片源']=='source.mp4')
        data=frames[:,:72];red=(data[:,:,:,0]>210)&(data[:,:,:,1]<110);yellow=(data[:,:,:,0]>200)&(data[:,:,:,1]>160)&(data[:,:,:,2]<100)
        test('逐帧无可见敏感标色',(red|yellow).sum(axis=(1,2)).max()<8)
        test('黑色遮罩实际覆盖移动轨迹',len(frames)==500 and all(np.max(frames[j,(34 if j<200 else 52),(18+j%95 if j<200 else 100)])<66 for j in [*range(75,200),*range(300,400)]))
        test('时间线未删除其他内容',match(sequence,np.arange(500))and np.all(ids==1))
    elif n==84:
        pixels=frames.astype('int16');blue=(pixels[:,:,:,2]-pixels[:,:,:,0]>100)&(pixels[:,:,:,2]-pixels[:,:,:,1]>48)
        width=blue[:,38:64,84:151].sum(axis=2).max(axis=1)
        test('仅导出按钮三秒1.5倍放大',len(width)==375 and np.all(abs(width-np.where((np.arange(375)>=250)&(np.arange(375)<325),48,32))<=3))
        test('搜索区域未放大',np.max(blue[:,29,8:65].sum(axis=1))<=35)
        pointer=(pixels[:,:,:,0]>202)&(pixels[:,:,:,1]<120)
        test('指针每帧可见且尾段恢复',pointer.sum(axis=(1,2)).min()>6 and match(sequence,np.arange(total)))
    elif n==91:
        old=inspect(inp['source.mp4'])[1]
        test('未选片段受保护',len(old)==len(frames) and float(np.mean(np.abs(old[:450].astype(float)-frames[:450])))<1.1)
        test('片尾实际出现画面变化',len(old)==len(frames)and sum(np.count_nonzero(np.abs(a[5:22,69:146].astype(float)-b[5:22,69:146])>40)>30 for a,b in zip(old[450:475],frames[450:475]))==25)
        test('返修台账',strict(out['changes.json'])['修改']==[['R2',18,'五月八日']])
    elif n==96:
        d=strict(inp['clips.json']);highlight=np.argmax(d['评分'])+1;order=[highlight]+[v for v in d['镜头编号']if v!=highlight]
        test('高光优先其余保持时序',match(ids,np.repeat(order,125))and match(sequence,np.tile(np.arange(125),3)))
        test('各镜头第一秒显示局名',match(indicator,np.arange(total)%125<25)and strict(out['labels.json'])['标签']==[[j*5,d['局名'][v-1],1]for j,v in enumerate(order)])
    elif n==97:
        test('源B中间四秒完整替换',match(ids,np.repeat([1,3,1],[125,100,150]))and match(sequence,np.r_[np.arange(125),np.arange(25,125),np.arange(225,375)]))
        test('锁定音频无断点',all(abs(freq(signal,x+.05,x+.95)-270)<=2 for x in range(15)))
    elif n==99:
        state=strict(out['queue.json'])
        test('其他队列和短版来源',strict(inp['queue.json'])['他人任务']==state['他人任务'] and np.all(ids==7)and match(sequence,np.arange(150)))
        test('本次撤销及完成分别留痕',state['本次']==[['长版','已撤销'],['短版','完成']])
    return result
SPEC={
75:'另附 cut.json，包含声音区间、标签和标签区间，区间以秒标记。首单音调650 Hz。',
78:'用第一、二机位，保留每帧登记带和原声。',
80:'另附 caption.json，键为文字、入秒、出秒。',
81:'交竖版 1080×1920，输入色块模拟人物和产品。原始音调270 Hz。',
82:'使用高速素材真实帧，以25帧工程输出，环境声用500 Hz。',
83:'另附 project.json，含片源、时基、遮罩。每个遮罩含对象及以帧为单位的区间，演练用实心深色遮挡。',
84:'输出1920×1080，仅对指定界面窗放大，不改变测试登记带。',
91:'另交 changes.json，修改为由审片号、秒数和改后的文字组成的三列数组。',
96:'另交 labels.json，标签为由起秒、原局名、持续秒数组成的三列数组。',
97:'保持原始音调与每帧登记带。',
98:'仅交02实操.mp4和03答疑.mp4，两个文件的时间戳从零计。',
99:'交片头审阅.mp4 和 queue.json，保留他人任务，另在本次数组按时间列序列名和状态。'}
for n,msg in SPEC.items():
    kind='受控视频帧、时钟、视觉标记和声轨'
    spec=('提交 result.mp4。' if n not in [98,99]else'')+msg
    limit='只验证合成样件中可解码的帧、时间、几何或信号。人工另核原话语义、字幕字形、真实人物跟踪和剪辑节奏。底部二进制登记带用于识别镜头和源帧，不能遮盖。'
    if n==99:limit+=' 队列是独立模拟记录，不包含真实应用取消回执。'
    register(f'OF{n:03d}',kind,spec,limit,lambda i,o,n=n:evaluate(n,i,o),None,'MP4 实际解码',('02实操.mp4'if n==98 else'片头审阅.mp4'if n==99 else'result.mp4'))
