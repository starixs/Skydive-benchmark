"""Original vector, waveform and raster-page fixtures. All assets are generated locally."""
import hashlib,json,math,wave,io
from pathlib import Path
import numpy as np
import cv2
from PIL import Image,ImageDraw,ImageFont
import fitz
SR=8000
def output(p,samples):
    values=np.rint(samples).astype('<i2')
    with wave.open(str(p),'wb') as w:
        w.setparams((1 if values.ndim==1 else values.shape[1],2,SR,0,'NONE','not compressed'));w.writeframes(values.tobytes())
def tone(sec,hz,magnitude):
    return np.rint(magnitude*np.sin(2*np.pi*hz*np.arange(sec*SR)/SR))
def scan(path,code,version,count):
    doc=fitz.open()
    for n in range(1,count+1):
        img=Image.new('L',(520,660),249);p=ImageDraw.Draw(img)
        def line(y,text,size=22):
            p.text((44,y),text,fill=34,font=ImageFont.load_default(size=size))
        p.rectangle((44,48,476,54),fill=40)
        line(78,'ARCHIVE    /    FIELD NOTES',17);line(155,code,49);line(228,'Revision  '+str(version),26)
        line(312,'Record of a simulated workshop.',20)
        line(360,'Only anonymous materials are included.',18)
        line(420,'Review copy. No publication.',18)
        p.rectangle((44,554,476,556),fill=125);line(582,f'Page {n} / {count}',19)
        buf=io.BytesIO();img.save(buf,format='PNG',optimize=True)
        pg=doc.new_page(width=390,height=495);pg.insert_image(pg.rect,stream=buf.getvalue())
    doc.save(path,deflate=True,garbage=3,no_new_id=True);doc.close()
def media(i,d,kind,put,tab):
    src=kind=='input';old=kind=='stale';bad=kind=='collateral'
    if i==21:
        icon='#195952' if src or old else '#2255CC';title='#2255CC' if old else '#1A3552'
        opacity='0.55' if bad else '1'
        put(d/('source.svg' if src else 'result.svg'),f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 260" width="560" height="260">
<g id="background" aria-label="背景" opacity="1"><rect width="560" height="260" rx="15" fill="#F0F5F2"/></g>
<g id="icon" aria-label="图标" fill="{icon}" opacity="{opacity}"><path d="M64 70 H142 L180 108 V190 H64 Z M92 105 V118 H139 V105 Z M92 138 V151 H152 V138 Z" fill-rule="evenodd"/></g>
<g id="title" aria-label="标题" fill="{title}" opacity="1"><text x="213" y="147" font-family="sans-serif" font-size="43" font-weight="bold">到店体验日</text></g>
</svg>''')
        if src:put(d/'palette.json',{'品牌蓝':'#2255CC'})
    elif i==23:
        sym=cv2.QRCodeEncoder_create().encode('DEMO-EVENT-0308')
        sym=np.pad(sym,2,constant_values=255)
        path=''.join('M%d %dh1v1h-1z'%(x,y) for y,x in zip(*np.where(sym<100)))
        x,y=(25,64) if src else (28,38) if old else (9,112) if bad else (39,112)
        put(d/('source.svg' if src else 'result.svg'),f'''<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="140mm" viewBox="0 0 100 140" font-family="sans-serif">
<rect width="100" height="140" fill="#F9F6EE"/>
<path d="M9 9H91" stroke="#052F3C" stroke-width=".5"/>
<text id="title" x="9" y="24" font-size="8" fill="#113E44" font-weight="bold">春日开放体验</text>
<rect x="9" y="43" width="82" height="52" fill="#DFE8DA"/>
<path d="M9 95V65L40 87L56 59L91 95Z" fill="#146B62"/>
<circle cx="74" cy="58" r="8" fill="#E99350"/>
<text id="time" text-anchor="middle" x="{x}" y="{y}" font-size="4.2" fill="#123644">3月8日 14:00</text>
<g id="qr" transform="translate(65 100)" shape-rendering="crispEdges"><rect width="29" height="29" fill="#fff"/><path d="{path}" fill="#000"/></g>
</svg>''')
        if src:put(d/'print.json',{'宽毫米':100,'高毫米':140,'最小边距毫米':5,'码值':'DEMO-EVENT-0308','日期':'3月8日 14:00'})
    elif i==26:
        if src:tab(d/'数据.csv',['渠道','人次','颜色'],[['到店',20,'#123A59'],['线上',80,'#CC6226']]);return
        frac=45 if bad else 20
        marks='<rect id="store" x="56" y="120" width="60" height="32" fill="#123A59"/><rect id="online" x="56" y="185" width="240" height="32" fill="#CC6226"/>' if old else f'<g fill="none" stroke-width="40" transform="rotate(-90 165 192)"><circle id="store" cx="165" cy="192" r="97" pathLength="100" stroke="#123A59" stroke-dasharray="{frac} {100-frac}"/><circle id="online" cx="165" cy="192" r="97" pathLength="100" stroke="#CC6226" stroke-dasharray="{100-frac} {frac}" stroke-dashoffset="-{frac}"/></g>'
        put(d/'result.svg',f'''<svg xmlns="http://www.w3.org/2000/svg" width="560" height="355" viewBox="0 0 560 355" font-family="sans-serif"><rect width="560" height="355" fill="#F4F6F5"/><text x="36" y="46" fill="#183749" font-size="22" font-weight="bold">活动参与人次</text>{marks}
<rect id="key1" x="332" y="139" width="16" height="16" fill="#123A59"/><text id="label1" x="360" y="154" font-size="19" fill="#142C48">到店 20 人次</text>
<rect id="key2" x="332" y="200" width="16" height="16" fill="#CC6226"/><text id="label2" x="360" y="215" font-size="19" fill="#142C48">线上 80 人次</text></svg>''')
    elif i==31:
        a=np.concatenate([tone(3,280,4800),np.zeros(SR*2),tone(4,437,5900),np.zeros(SR),tone(2,663,4600)])
        if src:output(d/'recording.wav',a);return
        s,e=(3,5) if old else (9,10);cut=np.concatenate((a[:s*SR],a[e*SR:]))
        if bad:cut[SR:SR*2]=0
        output(d/'result.wav',cut);tab(d/'剪点.csv',['原始起秒','原始止秒','新时长秒'],[[s,e,len(cut)//SR]])
    elif i==32:
        a=tone(2,310,7500);b=tone(2,125,3600)
        if not src:
            a=np.rint(a*(1 if old else 10**(3/20)))
            b=np.rint(b*(10**(-6/20) if old or bad else 1))
            mix=a+b;output(d/'mix.wav',mix)
            put(d/'peak.json',{'peak_pcm16':int(np.max(np.abs(mix))),'clips':int(np.sum(abs(mix)>=32767))})
        output(d/'V.wav',a);output(d/'B.wav',b)
    elif i==39:
        if src:
            x=tone(8,350,4000);y=tone(8,540,3800);x[2*SR:2*SR+1600]=0;y[6*SR:6*SR+4]=[30000,-30000,30000,-30000]
            output(d/'microphones.wav',np.stack((x,y),axis=1));return
        put(d/'定位.json',{'主查':'左' if old else '右','起秒':2 if old else 6,'异常':'中断' if old else '瞬态高峰'})
        tab(d/'声道.csv',['声道','异常','起秒','原始采样点'],[['左','中断',2,16000],['右','瞬态高峰',6,16000 if bad else 48000]])
    elif i==57:
        desc=[('scan-1.pdf','A017',1,2),('scan-2.pdf','B008',1,1),('scan-3.pdf','A017',2,3)]
        if src:
            for name,key,rev,n in desc:scan(d/name,key,rev,n)
        else:
            rows=[[name,key,rev,'历史' if j==0 else '现行','scan-1.pdf' if j==2 else '',1,(2 if bad and j==2 else n),hashlib.sha256((d.parent/'input'/name).read_bytes()).hexdigest(),f'../input/{name}#page=1'] for j,(name,key,rev,n) in enumerate(desc) if not old or j!=0]
            tab(d/'索引.csv',['文件','编号','版本','状态','修订自','起页','止页','SHA256','跳转'],rows)
