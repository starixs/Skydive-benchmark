"""Synthetic assets for three timeline tasks. No remote inputs or production footage."""
from pathlib import Path
import io, math, subprocess, wave
import numpy as np
ROOT=Path(__file__).resolve().parent/'cases'
W,H,SR=320,180,48000
def folder(k,sub):
    p=ROOT/k/sub
    p.mkdir(parents=True,exist_ok=True)
    return p
def tone(n,hz): return 0.22*np.sin(np.arange(round(n*SR))*2*math.pi*hz/SR)
def wav(p,arr):
    raw=(np.asarray(arr)*32767).round().astype('<i2')
    with wave.open(str(p),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes(raw.tobytes())
def frames(col,i,total,index):
    img=np.zeros((H,W,3),dtype='uint8');img[:]=col
    img[H-24:]=[15,23,42]; img[H-14:H-10,12:12+round((W-24)*(i+1)/total)]=[255,255,255]
    for n in range(index+1):
        img[18:25,16+16*n:26+16*n]=[255,255,255]
    x=12+int((W-60)*i/total); img[64:110,x:x+42]=[248,242,219]
    return img
def render(path,fps,pictures,sound=None):
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','pipe:0']
    if sound is not None:
        temp=path.with_suffix('.tmp.wav');wav(temp,sound)
        cmd+=['-i',str(temp),'-c:a','aac','-ar',str(SR),'-b:a','96k']
    cmd+=['-c:v','libx264','-threads','2','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for frame in pictures: p.stdin.write(frame.tobytes())
        p.stdin.close()
        if p.wait(): raise RuntimeError(path)
    finally:
        if sound is not None:temp.unlink(missing_ok=True)
def conversation():
    k='OF076';d=folder(k,'input');pal=[[23,85,140],[176,75,34]];fps=30
    a=np.concatenate([np.zeros(SR*6),tone(6,620)]);wav(d/'dialogue.wav',a)
    for i,name in enumerate(['host','guest']):
        render(d/(name+'.mp4'),fps,(frames(pal[i],j,360,i) for j in range(360)))
    for label,cut in [('reference',195),('negative',165)]:
        render(folder(k,label)/'result.mp4',fps,(frames(pal[int(j>=cut)],j,360,int(j>=cut)) for j in range(360)),a)
def montage():
    k='OF079';d=folder(k,'input');pal=[[16,105,142],[202,100,37],[34,136,77],[129,63,156]];fps=24
    t=np.arange(SR*12)/SR;a=tone(12,220)+.18*np.sin(2*np.pi*880*t)*np.exp(-45*np.mod(t,.5))
    wav(d/'beats.wav',a)
    for i in range(4):
        render(d/f'shot_{i+1}.mp4',fps,(frames(pal[i],j,144,i) for j in range(144)))
    for label,sec in [('reference',3),('negative',2)]:
        x=a[:4*sec*SR].copy();x[-SR//2:]*=np.linspace(1,0,SR//2)
        render(folder(k,label)/'result.mp4',fps,(frames(pal[i],j,144,i) for i in range(4) for j in range(sec*fps)),x)
def sub():
    k='OF086';d=folder(k,'input')
    origin=[(1600,3400,'先打开素材库。'),(7800,10000,'接着找到左边的标记。'),(17200,19400,'把镜头往后移。'),(26560,28360,'听一下这一段。'),(35000,37000,'最后导出预览。')]
    def stamp(q):return f'00:00:{q//1000:02},{q%1000:03}'
    for name,delay in [('input',0),('reference',600),('negative',1000)]:
        out='\n\n'.join(f'{i}\n{stamp(s+delay)} --> {stamp(e+delay)}\n{m}' for i,(s,e,m) in enumerate(origin,1))+'\n'
        (folder(k,name)/('original.srt' if name=='input' else 'result.srt')).write_text(out,encoding='utf-8')
    for name,delay in [('original',400),('voiceover',600)]:
        starts=[s+delay for s,e,m in origin];waveform=np.zeros(SR*38)
        for t in starts:waveform[t*48:t*48+4800]=tone(.1,440)
        if name=='original':
            render(d/'original.mp4',25,(frames([198,91,32] if any(0<=j*40-s<120 for s in starts) else [27,58,105],j,950,0) for j in range(950)),waveform)
        else:wav(d/'voiceover.wav',waveform)
if __name__=='__main__':
    conversation();montage();sub()
