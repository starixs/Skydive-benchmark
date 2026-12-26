from generate_video import *
import subprocess
def sources92():
    root=ROOT/'cases/OF092'
    for stage in ['input','reference','negative']:(root/stage).mkdir(parents=True,exist_ok=True)
    items=[]
    for j in range(4):
        for hq,quality,scale in [(True,'raw',(3840,2160)),(False,'proxy',(1280,720))]:
            name=f'R{j+1}-{quality}.mp4';id=j+1+(0 if hq else 4)
            film(root/'input'/name,25,(cell(id,t,'卷'+str(j+1),proxy=not hq)for t in range(16)),270,scale)
            items.append([f'R{j+1}','take.mp4',name,j*100,4,12,id])
    (root/'input'/'reels.csv').write_bytes(tab('卷号 原文件名 本地文件 起始帧 入点 出点 追踪码',items))
    for good,variant in [(True,'reference'),(False,'negative')]:
        data=items[(0 if good else 1)::2];scale=(3840,2160)if good else(1280,720)
        film(root/variant/'result.mp4',25,(cell(r[-1],t,'卷'+str(i+1),proxy=not good)for i,r in enumerate(data)for t in range(4,12)),270,scale)
        (root/variant/'edits.csv').write_bytes(tab('卷号 本地文件 源入点 源出点',[[x[0],x[2],x[3]+4,x[3]+12]for x in data]))
def source94():
    root=ROOT/'cases'/'OF094'
    for name in ['input','reference','negative']:(root/name).mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory()as cache:
        p=Path(cache);src=p/'source.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','lavfi','-i','color=c=0x256073:s=1920x1080:r=25:d=50','-f','lavfi','-i','sine=f=370:sample_rate=48000:duration=50','-af',"volume=0:enable='between(t,0.5,49.5)'",'-ac','2','-c:v','libx264','-threads','3','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','48k','-movflags','+faststart',str(src)],check=True)
        (root/'input/source.mp4').write_bytes(src.read_bytes())
        dest=p/'archive.mov'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(src),'-c:v','prores_ks','-profile:v','2','-pix_fmt','yuv422p10le','-threads','2','-c:a','pcm_s16le','-ar','48000','-movflags','+faststart',str(dest)],check=True)
        print('master size',dest.stat().st_size,flush=True)
        for stage,mp in [('reference',dest),('negative',src)]:
            (root/stage/'delivery.zip').write_bytes(archive({'archive.mov':mp.read_bytes()}))
def source93():
    root=ROOT/'cases/OF093'
    for sub in ['input','reference','negative']:(root/sub).mkdir(exist_ok=True,parents=True)
    media={}
    with tempfile.TemporaryDirectory()as temp:
        temp=Path(temp)
        for i,name in enumerate(['V1','V2','V3','B1','B2'],1):
            dest=temp/(name+'.mp4');film(dest,25,(cell(i,j,name)for j in range(25)),None)
            media[dest.name]=dest.read_bytes()
        tones(temp/'music.wav',[(3,470)]);media['music.wav']=(temp/'music.wav').read_bytes()
        for j,n in enumerate(['badge.png','logo.png']):
            buf=io.BytesIO();cell(6+j,1,n[:4]).save(buf,'PNG');media[n]=buf.getvalue()
    for k,b in media.items():(root/'input'/k).write_bytes(b)
    keys=list(media);(root/'input'/'usage.json').write_bytes(js({'视频':keys[:3],'音频':keys[5],'图层':keys[6:],'花絮':keys[3:5]}))
    for incl,stage in [(True,'reference'),(False,'negative')]:
        selected=[name for name in keys if incl or not name.startswith('B')]
        app={'assets':['media/'+f for f in selected],'timeline':['media/'+f for f in keys[:3]],'music':'media/music.wav','pictures':['media/'+f for f in keys[6:]]}
        (root/stage/'delivery.zip').write_bytes(archive({'project.json':js(app),**{'media/'+n:media[n]for n in selected}}))
if __name__=='__main__':
    source93();sources92();source94()
