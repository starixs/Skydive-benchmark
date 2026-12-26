"""Structural and rendered-frame checks for project delivery and dynamic charts."""
from core import *
from movies import inspect,regs
from fractions import Fraction
import subprocess
def reel(inp,out):
    import numpy as np
    spec,frames,_=inspect(out['result.mp4']);track,number=regs(frames)
    source=readtab(inp['reels.csv']);wanted={r[0]:r for r in source if 'raw'in r[2]}
    plan=readtab(out['edits.csv'])
    matches=[[id,row[2],int(row[3])+int(row[4]),int(row[3])+int(row[5])]for id,row in wanted.items()]
    return {'原片超高清规格':(spec['width'],spec['height'])==(3840,2160) and len(frames)==32,'原片卷号和剪点范围':csvrows(plan,matches),'实际来源登记与曝光帧':np.array_equal(track,np.repeat([1,2,3,4],8))and np.array_equal(number,np.tile(np.arange(4,12),4))}
def probe(raw):
    cmd=['ffprobe','-v','error','-protocol_whitelist','pipe','-show_entries','stream=codec_type,codec_name,avg_frame_rate,nb_frames,width,height,channels,duration,profile','-of','json','pipe:0']
    result=subprocess.run(cmd,input=raw,capture_output=True,timeout=25,check=True)
    return strict(result.stdout)['streams']
def bundle(inp,out):
    archivefile=members(out['delivery.zip']);project=strict(archivefile['project.json']);roles=strict(inp['usage.json'])
    media={p:sha(b) for p,b in inp.items()if p!='usage.json'}
    ref={'media/'+p:v for p,v in media.items()};found={p:sha(b)for p,b in archivefile.items()if p!='project.json'}
    count=0
    for n in project['timeline']:
        if n not in found:continue
        stream=next(s for s in probe(archivefile[n]) if s['codec_type']=='video')
        count+=int(stream['nb_frames'])
    return {'八份授权媒体与原始摘要':found==ref,'项目仅相对路径且无断链':Counter(project['assets'])==Counter(ref.keys())and set(project)=={'assets','timeline','music','pictures'},
    '重定位后可读取时间线片段':count==75 and project['timeline']==['media/'+n for n in roles['视频']],'配乐和图层重定位':project['music']=='media/'+roles['音频'] and project['pictures']==['media/'+n for n in roles['图层']]}
def archive94(inp,out):
    # This is a highly compressible, solid-colour 1080p, 50-second ProRes file.
    with zipfile.ZipFile(io.BytesIO(out['delivery.zip']))as z:
        if z.namelist()!=['archive.mov']or z.getinfo('archive.mov').file_size>72_000_000:raise ValueError('仅允许单个约定长度的样片')
        blob=z.read('archive.mov')
    streams=probe(blob);video=next(s for s in streams if s['codec_type']=='video');audio=next(s for s in streams if s['codec_type']=='audio')
    decode=subprocess.run(['ffmpeg','-v','error','-xerror','-nostdin','-threads','3','-protocol_whitelist','pipe','-i','pipe:0','-t','51','-vf','scale=8:8:flags=neighbor','-an','-pix_fmt','rgb24','-frames:v','1251','-f','rawvideo','-'],input=blob,capture_output=True,timeout=95)
    return {'真实QuickTime与ProRes422':blob[4:12]==b'ftypqt  ' and video['codec_name']=='prores'and video['profile']=='Standard','PCM双声道':audio['codec_name'].startswith('pcm_')and audio['channels']==2,
    '画幅和时基':video['width']==1920 and video['height']==1080 and Fraction(video['avg_frame_rate'])==25,'五十秒逐帧解码':decode.returncode==0 and len(decode.stdout)==1250*8*8*3 and abs(float(video['duration'])-50)<.001}
def captions(inp,out):
    import numpy as np
    data=strict(out['project.json']);before=strict(inp['original.json'])
    info,frames,_=inspect(out['result.mp4'],(270,480))
    def retained():
        for item,original in zip(data['字幕表'],before['字幕表']):
            x,y,w,h=item['区域']
            if x<0 or y<0 or x+w>940 or y+h>1600:return False
            if any(item[key]!=original[key] for key in ('字幕','起帧','止帧','字号'))or len(item['字幕'].splitlines())>2:return False
        return len(data['字幕表'])==3
    white=np.all(frames>200,axis=3)
    return {'成片及三段时长':info['width']==1080 and info['height']==1920 and len(frames)==150,
     '编辑工程与字号':retained(),'渲染后两处安全区':white[:,:400,:235].sum(axis=(1,2)).min()>12 and not white[:,400:,:].any() and not white[:,:,235:].any()}
def animation(n,inp,out):
    import numpy as np
    info,frames,_=inspect(out['result.mp4']);src,ix=regs(frames);data=strict(out['project.json'])
    checks={'时基正确':Fraction(info['avg_frame_rate'])==(24 if n==104 else 25)}
    def ok(key,state):checks[key]=bool(state)
    if n==100:
        path=np.asarray(data['关键帧'],float)
        ok('均匀的水平半圆轨道',path.shape==(7,4)and np.allclose(path[:,0],np.arange(7))and np.allclose(np.hypot(path[:,1],path[:,3]),3)and np.allclose(np.rad2deg(np.unwrap(np.arctan2(path[:,1],path[:,3]))),np.arange(7)*30,atol=.001))
        ok('时钟、中心与光轴高度',data['目标']==[0,0,0]and data['轨道半径米']==3 and np.allclose(path[:,2],1.2)and data['时长秒']==6)
        ok('渲染镜头转角及画面变化',len(frames)==150 and np.max(abs(ix-np.linspace(0,1800,150)))<.6 and np.mean(np.abs(frames[0,:75].astype(float)-frames[-1,:75]))>3)
    elif n==101:
        expected=np.linspace(0,160,250)
        ok('逐帧数值与半程',len(ix)==250 and np.max(abs(ix-expected))<.6 and abs(ix[125]-80)<=1)
        rr=frames[:,35,20:140];width=((rr[:,:,0]>210)&(rr[:,:,1]<178)).sum(axis=1)
        ok('实际进度条与百分比',len(width)==250 and np.max(abs(width-expected*.6))<3 and abs(width[-1]-96)<=2)
        ok('量程和时间保留',data['量程']==200 and data['秒']==10 and data['到']==160)
    elif n==102:
        ok('实际数值增长',len(frames)==125 and np.max(abs(ix-np.linspace(400,800,125)))<=.6)
        north=frames[:,15,47,2]>200;swaps=np.flatnonzero(np.diff(north.astype(int)))+1
        ok('排名变化且颜色不串位',len(swaps)==1 and abs(int(swaps[0])-63)<=1 and not north[0]and north[-1]and (frames[-1,48,47,1]>137))
        ok('星标与南区不变',data['南区']==[60,60]and data['首位星标'] and np.min(frames[:,16,8,0])>172)
    elif n==103:
        durations=[3,7,3,3];bounds=[0,3,10,13,16]
        ok('字幕章节与帧源',len(src)==400 and np.array_equal(src,np.repeat([1,2,3,4],[75,175,75,75]))and np.array_equal(ix,np.concatenate([np.arange(25*x)for x in durations])))
        ok('导入表与计时器同步',data['阶段秒']==durations and data['过程终点秒']==16 and csvrows(readtab(out['chapters.csv']),[[j+1,bounds[j],bounds[j+1]]for j in range(4)]))
    elif n==104:
        ok('单圈无重复端点',len(frames)==144 and np.array_equal(ix,np.arange(144)*25)and data['首帧']==0 and data['出点不含']==144)
        if len(frames):
            steps=np.diff(np.r_[ix,ix[0]+3600])
            ok('循环边界角速度及实际姿态',np.all(steps==25) and data['步长角度']==2.5 and np.count_nonzero(abs(frames[0,:75].astype(float)-frames[-1,:75])>12)>15)
    return checks
for key,fn,topic,spec,file in [('OF092',reel,'原片替换、镜头表与逐帧卷号','交 result.mp4、edits.csv。按卷号顺序，每卷16帧，取源第4至12帧，出点不含。清单按卷号、本地文件、源入点、源出点填写，时间为卷起始帧加相对帧。','result.mp4'),
('OF093',bundle,'工程目录与相对路径媒体引用','交 delivery.zip。工程 project.json 以 assets 列媒体，timeline 列实际视频，music 写配乐路径，pictures 列图层，媒体都放 media 子目录。','delivery.zip'),
('OF094',archive94,'真实 MOV 文件、ProRes422、PCM 及完整帧序列解码','交 delivery.zip，内仅 archive.mov。用恒定场景降低体积，解压为约38 MB。','delivery.zip'),
('OF095',captions,'画面白色字幕与项目安全区','交 project.json 和 result.mp4，沿用 original.json 的字幕属性，区域按 x、y、宽、高计像素。','result.mp4')]:
    register(key,topic,spec,'主要核验模拟媒体的技术交付。真实镜头质量、字幕语义及第三方剪辑工程可迁移性需另外复核。',fn,None,'媒体交付','delivery.zip' if file.endswith('zip')else file)
for n,tip in [(100,'相机位置关键帧为秒、X、Y、Z，轨道高度1.2米。'),(101,'计数从零线性变化。'),(102,'两区按值降序，并列时保持上一个顺序。'),(103,'另存 chapters.csv，列为章节、起秒、止秒。'),(104,'记录旋转角度和排他终点。')]:
    register(f'OF{n}','关键帧、动态数值及原始帧标识','交 result.mp4 和 project.json，保持原始标记区约定。'+tip,
             '以自制场景和底部时标核对关键变化。轨迹估计不能替代引擎真实视图、文字可读性和动画观感的人工检查。',lambda s,r,n=n:animation(n,s,r),None,'可编辑参数与 MP4','result.mp4')
