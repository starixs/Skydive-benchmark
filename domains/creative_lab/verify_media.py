"""Independent waveform, scan, and editable vector checks."""
from pathlib import Path
import csv,json,hashlib,math,wave
from xml.etree import ElementTree as ET
from urllib.parse import unquote
def media_checks(n,input_dir,out,check):
    def rows(p):
        with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    if n in [21,23,26]:
        z=ET.parse(out/'result.svg').getroot();parts={p.get('id'):p for p in z.iter() if p.get('id')}
        check('SVG 类型和唯一元素标识',z.tag.endswith('svg') and len(parts)==sum(bool(p.get('id')) for p in z.iter()))
        if n==21:
            raw=ET.parse(input_dir/'source.svg').getroot()
            baseline={p.get('id'):p for p in raw}
            check('背景、图标和文字分层且名称顺序稳定',[(p.get('id'),p.get('aria-label')) for p in raw]==[(p.get('id'),p.get('aria-label')) for p in z] and all(p.tag.endswith('g') for p in z))
            check('品牌色仅应用到图标',parts['icon'].get('fill','').upper()==json.loads((input_dir/'palette.json').read_text())['品牌蓝'] and parts['title'].get('fill')==baseline['title'].get('fill'))
            check('图层透明度保持及标题文字仍可编辑',all(p.get('opacity')==baseline[p.get('id')].get('opacity') for p in z) and parts['title'][0].tag.endswith('text') and parts['title'][0].text==baseline['title'][0].text)
        if n==23:
            spec=json.loads((input_dir/'print.json').read_text())
            raw=ET.parse(input_dir/'source.svg').getroot()
            orig={p.get('id'):p for p in raw}
            check('画布实物尺寸与活动信息保持',z.get('width')=='100mm' and z.get('height')=='140mm' and z.get('viewBox')=='0 0 100 140' and parts['time'].text==spec['日期'] and parts['title'].text==orig['title'].text)
            check('码图结构和位置保持',ET.tostring(orig['qr'])==ET.tostring(parts['qr']))
        if n==26:
            measures=rows(input_dir/'数据.csv')
            expected=[int(t['人次']) for t in measures]
            check('数量、单位和图例逐一匹配',all(parts[f'label{j}'].text.strip()==f"{row['渠道']} {row['人次']} 人次" and parts[f'key{j}'].get('fill')==row['颜色'] for j,row in enumerate(measures,1)))
            rings=[parts[k] for k in ['store','online']]
            is_circle=all(x.tag.endswith('circle') for x in rings)
            check('两个实际环形分区',is_circle)
            if is_circle:
                percentage=[round(100*int(v)/sum(expected),4) for v in expected]
                loaded=[float(x.get('stroke-dasharray').split()[0])/float(x.get('pathLength'))*100 for x in rings]
                check('几何弧长与源数据比例一致且颜色绑定正确',all(abs(loaded[j]-percentage[j])<.01 and rings[j].get('stroke').upper()==measures[j]['颜色'] for j in (0,1)),loaded)
        return
    if n==57:
        import fitz
        scans=sorted(input_dir.glob('*.pdf'));index=rows(out/'索引.csv')
        expected=[('A017','1','历史',''),('B008','1','现行',''),('A017','2','现行','scan-1.pdf')]
        check('三份扫描件均按来源顺序列出',[x['文件'] for x in index]==[p.name for p in scans])
        details={r['文件']:r for r in index};ranges=True;anchors=True;versions=True
        for x,record in zip(scans,expected):
            d=fitz.open(x)
            if x.name not in details:continue
            row=details[x.name]
            versions=versions and tuple(row[k] for k in ['编号','版本','状态','修订自'])==record
            ranges=ranges and int(row['起页'])==1 and int(row['止页'])==len(d) and all(page.get_images() and not page.get_text().strip() for page in d)
            rel,fragment=row['跳转'].split('#',1)
            # Resolve under the published case shape, where input and submission are siblings.
            anchors=anchors and unquote(rel)=='../input/'+x.name and fragment=='page=1' and row['SHA256']==hashlib.sha256(x.read_bytes()).hexdigest()
            d.close()
        check('扫描件编号和历史版本关系',versions);check('独立读出实际扫描页数与页码范围',ranges);check('原始文件摘要与翻页目标',anchors);return
    import numpy as np
    def samples(path):
        with wave.open(str(path),'rb') as w:
            ch=w.getnchannels();hz=w.getframerate()
            if w.getsampwidth()!=2 or hz!=8000:raise ValueError('要求保留输入16位PCM和8000 Hz')
            return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('int32').reshape(-1,ch)
    if n==31:
        src=samples(input_dir/'recording.wav');actual=samples(out/'result.wav');hz=8000;ed=rows(out/'剪点.csv')
        keep=np.concatenate([src[:9*hz],src[10*hz:]])
        check('成品十一秒、通道与原片相同',actual.shape==keep.shape,len(actual)/hz)
        check('逐采样验证保留所有非选区间',np.array_equal(actual,keep))
        check('剪点清单使用原始时标',len(ed)==1 and [float(ed[0][k]) for k in ('原始起秒','原始止秒','新时长秒')]==[9,10,11])
    if n==32:
        v,b=[samples(input_dir/f'{k}.wav') for k in ['V','B']]
        new_v,new_b,mix=[samples(out/f'{k}.wav') for k in ['V','B','mix']]
        peak=json.loads((out/'peak.json').read_text())
        def rms(a):return float(np.sqrt(np.mean(np.square(a.astype(float)))))
        gain=20*math.log10(max(rms(new_v),1e-12)/rms(v))
        check('V轨增益三分贝且时标与采样数保持',abs(gain-3)<.02 and new_v.shape==v.shape and np.max(abs(new_v-np.rint(v*10**(3/20))))<=1,round(gain,4))
        check('背景轨逐采样不变',np.array_equal(b,new_b))
        expected=new_v+new_b
        check('混音为两路叠加且无削波',np.max(abs(expected))<32767 and np.array_equal(mix,expected))
        check('峰值报告可独立复算',peak['peak_pcm16']==int(np.max(abs(mix))) and peak['clips']==int(np.sum(abs(mix)>=32767))==0)
    if n==39:
        a=samples(input_dir/'microphones.wav');rows_found=rows(out/'声道.csv')
        focus=json.loads((out/'定位.json').read_text())
        bins=np.abs(a[:,0].reshape(-1,80)).mean(axis=1);left=int(np.flatnonzero(bins==0)[0])*80
        right=int(np.argmax(abs(a[:,1])))
        check('当前定位对象为右路瞬态峰值',focus['主查']=='右' and focus['起秒']==right/8000 and focus['异常']=='瞬态高峰')
        wanted=[('左','中断',left/8000,left),('右','瞬态高峰',right/8000,right)]
        check('双路时间表的声道、原始采样点和秒数对应',[(r['声道'],r['异常'],float(r['起秒']),int(r['原始采样点'])) for r in rows_found]==wanted,wanted)
