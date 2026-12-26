"""Independent checks of the revised-and-appended version of 11 local tasks."""
import argparse,hashlib,json,math,re,shutil,subprocess,sys,tempfile,wave,zipfile,io
from pathlib import Path
from fractions import Fraction
from collections import defaultdict
import numpy as np
import docx,pptx,openpyxl
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN
from docx.oxml.ns import qn
ROOT=Path(__file__).resolve().parent
CASES=ROOT/'cases'
EXT={k:ext for ext,ns in [('docx',[19,20]),('xlsx',[37,42,47]),('pptx',[61,63,73]),('mp4',[76,79]),('srt',[86])] for k in ['OF%03d'%n for n in ns]}
def equal(a,b):return a==b or isinstance(a,(float,int)) and isinstance(b,(float,int)) and abs(a-b)<1e-6
def checkitems(items,expected):return len(items)==len(expected) and all(equal(a,b) for a,b in zip(items,expected))
def checks(d,key,test,detail=None):
    d['checks'].append({'criterion':key,'passed':bool(test),**({'observed':detail} if detail is not None else {})})
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def doccheck(k,source,output,d):
    before,after=[docx.Document(p) for p in [source,output]]
    def text(doc):return [p.text for p in doc.paragraphs]
    def runs(ps):
        return [(s,(r.font.subscript is True,str(r.font.color.rgb) if r.font.color.type is not None else '',r.bold,r.italic,r.font.name,r.font.size)) for p in ps for r in p.runs for s in r.text]
    checks(d,'正文与顺序保持',text(before)==text(after))
    checks(d,'页眉及页脚未改',all(runs(getattr(before.sections[0],a).paragraphs)==runs(getattr(after.sections[0],a).paragraphs) for a in ('header','footer')))
    if k=='OF019':
        target=after.paragraphs[2];pos=target.text.index('H2O');chars=runs([target])
        selected=chars[pos:pos+3]
        checks(d,'水分子式数字下标与整词颜色',[(v[0],v[1]) for s,v in selected]==[(False,'174D83'),(True,'174D83'),(False,'174D83')])
        checks(d,'旧目标 CO2 与周边字符无残留',all(runs([a])==runs([b]) if i!=2 else runs([a])[:pos]+runs([a])[pos+3:]==chars[:pos]+chars[pos+3:] for i,(a,b) in enumerate(zip(before.paragraphs,after.paragraphs))))
    else:
        ps=after.paragraphs
        checks(d,'第六段采用引文格式',ps[5].style.style_id==before.paragraphs[3].style.style_id and ps[5].style.paragraph_format.left_indent==before.paragraphs[3].style.paragraph_format.left_indent and ps[5].style.paragraph_format.first_line_indent==before.paragraphs[3].style.paragraph_format.first_line_indent,ps[5].style.name)
        checks(d,'与下段同页',ps[5].paragraph_format.keep_with_next is True)
        checks(d,'其他段落样式与范例未改',all(a.style.style_id==b.style.style_id and a.style.element.xml==b.style.element.xml and runs([a])==runs([b]) for i,(a,b) in enumerate(zip(before.paragraphs,ps)) if i!=5))
def shape_state(z):
    return (z.left,z.top,z.width,z.height,z.rotation,z.text if z.has_text_frame else None,hashlib.sha256(z.image.blob).hexdigest() if z.shape_type==MSO_SHAPE_TYPE.PICTURE else None)
def deckcheck(k,source,output,d):
    b,p=[pptx.Presentation(str(path)) for path in (source,output)]
    checks(d,'页数和尺寸未改',(len(b.slides),b.slide_width,b.slide_height)==(len(p.slides),p.slide_width,p.slide_height))
    def geometry(so,skip):return sorted((x.name,shape_state(x)) for x in so.shapes if x.name!=skip)
    def table(sl):return next(x for x in sl.shapes if x.has_table)
    selected={'OF061':'门店预算','OF063':'主图说明','OF073':'达成率'}[k]
    checks(d,'受保护对象及页内其他文字一致',all(geometry(a,selected)==geometry(f,selected) for a,f in zip(b.slides,p.slides)))
    slide=p.slides[-1]
    checks(d,'对象均在页面内',all(z.left>=0 and z.top>=0 and z.left+z.width<=p.slide_width+20 and z.top+z.height<=p.slide_height+20 for z in slide.shapes))
    if k=='OF063':
        get=lambda s,t:next(x for x in s.shapes if x.name==t)
        orig=get(b.slides[0],selected);z=get(slide,selected);m=get(slide,'主图')
        checks(d,'说明框右缘对齐主图，容差0.1毫米',abs(z.left+z.width-m.left-m.width)<=3600,round(z.left/360000,3))
        checks(d,'保持大小、纵向位置与文字',shape_state(z)[1:]==shape_state(orig)[1:])
        checks(d,'段落左对齐',all(x.alignment==PP_ALIGN.LEFT for x in z.text_frame.paragraphs))
        return
    checks(d,'唯一原生表格',sum(x.has_table for x in slide.shapes)==1)
    obj=table(slide);t=obj.table
    rows=[[c.text.strip() for c in r.cells] for r in t.rows]
    if k=='OF061':
        checks(d,'表头和原始数值未改',[[x.rstrip('★*☆') for x in row] for row in rows]==[['门店','预算','完成'],['甲店','90','95'],['乙店','100','90'],['丙店','80','80']])
        checks(d,'仅超预算门店带星号',rows[1][0] in ('甲店★','甲店*','甲店☆') and [r[0] for r in rows[2:]]==['乙店','丙店'])
        def rgb(c):
            try:return bytes(c.fill.fore_color.rgb)
            except (TypeError,ValueError,AttributeError):return b''
        def pink(c):
            x=rgb(c);return len(x)==3 and x[0]>=235 and x[1]>=180 and x[2]>=180 and x[0]-max(x[1],x[2])>=10
        ref=table(b.slides[-1]).table
        checks(d,'整行浅红且其余单元格保持',all((pink(c) if i==1 else rgb(c)==rgb(ref.cell(i,j))) for i,row in enumerate(t.rows) for j,c in enumerate(row.cells)))
    else:
        w=openpyxl.load_workbook(source.with_name('ledger.xlsx'),data_only=True)
        eligible=sorted((pct,region) for region,pct in list(w.active.values)[1:] if pct<1)
        expected=[[region,str(round(pct*100))+'%',str(round(100-pct*100))+'个百分点'] for pct,region in eligible]
        checks(d,'低于百分百的区域全部入表，按达成率排序',[x[0] for x in rows[1:]]==[x[0] for x in expected],[x[0] for x in rows[1:]])
        checks(d,'数值、百分点与表头',rows[0]==['区域','达成率','距目标差额'] and [[v.replace(' ','') for v in row] for row in rows[1:]]==expected)
        checks(d,'表格未与页脚碰撞',obj.top+obj.height<=next(z.top for z in slide.shapes if z.name=='页码'))
def xlsxcheck(k,source,output,d,tmp,pending,idn):
    with zipfile.ZipFile(output) as z:
        if any('externalLinks/' in n or 'vbaproject' in n.lower() or 'connections.xml' in n.lower() for n in z.namelist()):raise ValueError('本地样件不接受含外链、数据连接或宏的工作簿')
    b=openpyxl.load_workbook(source);c=openpyxl.load_workbook(output)
    write={'OF037':{'周报!C6'},'OF042':{f'利润!B{i}' for i in range(2,5)},'OF047':{'摘要!A2','摘要!B2','摘要!C2','摘要!D2'}}[k]
    def values(w):
        return {(s.title,x.coordinate):x.value for s in w for row in s for x in row if s.title+'!'+x.coordinate not in write and x.value is not None}
    checks(d,'非目标单元格与工作表顺序',b.sheetnames==c.sheetnames and values(b)==values(c))
    if k=='OF037':
        z=c['周报']['C6'];note=z.comment.text if z.comment else ''
        checks(d,'计算范围和状态条件写入批注',('C2' in note and 'C5' in note or '第二' in note and '五' in note) and '已核' in note,note)
        expected=[({},[45]),({'C2':19,'B5':'已核'},[77]),({'B3':'待核','C4':31},[43])]
        sourcepage='周报';targetpage='周报';refs=['C6'];formulas=refs
    elif k=='OF042':
        expected=[({},[100,1800,40]),({'B4':1201,'B6':120},[120,2399,41]),({'B2':95,'B3':52,'B4':1300,'B6':88},[88,2484,31])]
        sourcepage='假设';targetpage='利润';refs=['B2','B3','B4'];formulas=['B3','B4']
    else:
        flags='环比' in str(c['摘要']['A2'].value) and '%' in c['摘要']['B2'].number_format
        checks(d,'环比标识与百分数格式',flags)
        expected=[({},[.2,'今年三月',100]),({'B2':25,'B3':80,'B4':100},[.25,'今年三月',80]),({'B3':200,'B4':160},[-.2,'今年三月',200])]
        sourcepage='月报';targetpage='摘要';refs=['B2','C2','D2'];formulas=['B2']
    checks(d,'结果使用公式',all(c[targetpage][x].data_type=='f' for x in formulas))
    for j,(changes,expect) in enumerate(expected):
        x=openpyxl.load_workbook(output)
        for ref,val in changes.items():x[sourcepage][ref].value=val
        f=tmp/f'book{idn}_{j}.xlsx';x.save(f);pending.append((d,j,f,targetpage,refs,expect))
def recalc(tmp,pending):
    if not pending:return
    office=shutil.which('soffice') or shutil.which('libreoffice')
    if not office:raise RuntimeError('LibreOffice is required for workbook verification')
    out=tmp/'out';out.mkdir()
    cmd=[office,'-env:UserInstallation='+(tmp/'profile').resolve().as_uri(),'--headless','--convert-to','xlsx','--outdir',str(out)]+[str(f) for _,_,f,*rest in pending]
    subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=150,check=True)
    for d,j,f,targetpage,refs,expect in pending:
        try:
            sheet=openpyxl.load_workbook(out/f.name,data_only=True)[targetpage];actual=[sheet[n].value for n in refs]
            checks(d,['原始输入重算','第一次换值重算','第二次换值重算'][j],checkitems(actual,expect),actual)
        except Exception as exc:checks(d,'工作簿重算',False,type(exc).__name__)
def output_bytes(cmd):
    return subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=50).stdout
def pixels(p):
    data=output_bytes(['ffmpeg','-nostdin','-v','error','-i',str(p),'-an','-vf','scale=32:18','-f','rawvideo','-pix_fmt','rgb24','-'])
    return np.frombuffer(data,dtype=np.uint8).reshape(-1,18,32,3).astype('float32')
def audio(p):
    data=output_bytes(['ffmpeg','-nostdin','-v','error','-i',str(p),'-vn','-ar','48000','-ac','1','-f','f32le','-'])
    return np.frombuffer(data,dtype='<f4')
def rms(data):return float(np.sqrt(np.mean(np.square(data)))) if len(data) else 0
def movie(k,source,output,d):
    meta=json.loads(output_bytes(['ffprobe','-v','error','-print_format','json','-show_streams',str(output)]))
    videos=[s for s in meta['streams'] if s['codec_type']=='video'];audios=[s for s in meta['streams'] if s['codec_type']=='audio']
    fps=30 if k=='OF076' else 24;v=videos[0];hz=48000
    checks(d,'单视频、单音轨、像素及帧率',len(videos)==len(audios)==1 and (v['width'],v['height'])==(320,180) and Fraction(v['avg_frame_rate'])==fps and Fraction(v['r_frame_rate'])==fps)
    z=pixels(output);a=audio(output)
    checks(d,'完整十二秒并逐帧可解码',len(z)==12*fps and abs(len(a)-12*hz)<=1536,{'frames':len(z),'fps':fps})
    if k=='OF076':
        first=pixels(source/'host.mp4');second=pixels(source/'guest.mp4')
        target=np.concatenate((first[:195],second[195:]))
        role=(z[:,4,5,0]>z[:,4,5,2]).astype(int);events=(np.flatnonzero(np.diff(role))+1).tolist()
        checks(d,'切到嘉宾的时刻为第195帧，后续不切回',events==[195] and role[0]==0 and len(z)-195>=90,events)
        blocks=np.abs(a[:len(a)//480*480].reshape(-1,480)).mean(axis=1);active=np.flatnonzero(blocks>.05)
        checks(d,'对白在第6秒起音',len(active)>0 and abs(int(active[0])-600)<=1,round(int(active[0])/100,3) if len(active) else '缺音轨')
        ref=audio(source/'dialogue.wav')
    else:
        ref=audio(source/'beats.wav').copy();ref[-hz//2:]*=np.linspace(1,0,hz//2)
        target=np.concatenate([pixels(source/f'shot_{n}.mp4')[:72] for n in range(1,5)])
        colors=z[:,4,5,:];edges=(np.flatnonzero(np.max(abs(np.diff(colors,axis=0)),axis=1)>60)+1).tolist()
        checks(d,'每六拍切换，四段均为三秒',edges==[72,144,216] and len(z)==288,edges)
        level=[round(rms(a[i:i+4800]),4) for i in range(552000,576000,4800)]
        checks(d,'片尾半秒衰减至近乎静音',all(x>y for x,y in zip(level,level[1:])) and level[0]>.1 and level[-1]<.035 and rms(a[575040:576000])<.012,level)
    delta=float(np.max(np.mean(abs(z-target),axis=(1,2,3)))) if len(z)==len(target) else None
    checks(d,'每帧构图均匹配预期源段',delta is not None and delta<5,round(delta,3) if delta is not None else '帧数不匹配')
    n=min(len(a),len(ref));similarity=float(np.corrcoef(a[:n],ref[:n])[0,1]) if n and np.std(a[:n])>0 else 0
    checks(d,'声音与所给音源同步',similarity>.975 and abs(len(a)-len(ref))<1536,round(similarity,5))
def subtitles(source,output,d):
    def read(p):
        result=[]
        for x in re.split(r'\n\s*\n',p.read_text(encoding='utf-8-sig').strip()):
            ix,clock,body=x.split('\n',2)
            def ms(time):
                h,m,s,u=map(int,re.split('[:,]',time));return ((h*60+m)*60+s)*1000+u
            a,b=map(ms,clock.split(' --> '));result.append((ix,a,b,body))
        return result
    orig=read(source/'original.srt');new=read(output)
    checks(d,'字幕编号、内容和时长一致',[(n,e-s,t) for n,s,e,t in orig]==[(n,e-s,t) for n,s,e,t in new])
    shifts=[b[1]-a[1] for a,b in zip(orig,new)]
    checks(d,'相对原字幕后移600毫秒且段间隔保持',shifts==[600]*len(orig),shifts)
    a=audio(source/'voiceover.wav').reshape(-1,48)
    flags=np.max(abs(a),axis=1)>.12;starts=np.flatnonzero(flags & ~np.roll(flags,1)).tolist()
    checks(d,'与替换音轨五个起音匹配',[s for n,s,e,t in new]==starts and new[-1][2]<=38000,starts)
def validate(jobs):
    frozen=json.loads((ROOT/'inputs.sha256.json').read_text());pending=[];reports=[]
    with tempfile.TemporaryDirectory(prefix='office-verify-') as t:
        temp=Path(t)
        for i,(k,label,path) in enumerate(jobs):
            source=CASES/k/'input';d={'seed_id':k,'variant':label,'checks':[]};reports.append(d)
            try:
                testset={x:h for x,h in frozen.items() if x.startswith(f'cases/{k}/input/')}
                checks(d,'挑战包原件摘要一致',bool(testset) and all((ROOT/x).exists() and digest(ROOT/x)==h for x,h in testset.items()))
                if not path.is_file() or path.suffix.lower()!='.'+EXT[k]:raise ValueError('缺少成品或扩展名不匹配')
                if EXT[k] in ('docx','xlsx','pptx'):
                    original=source/('original.'+EXT[k])
                    if EXT[k]=='xlsx':xlsxcheck(k,original,path,d,temp,pending,i)
                    elif EXT[k]=='docx':doccheck(k,original,path,d)
                    else:deckcheck(k,original,path,d)
                elif EXT[k]=='mp4':movie(k,source,path,d)
                elif EXT[k]=='srt':subtitles(source,path,d)
            except Exception as exc:
                d['error']=type(exc).__name__+' '+str(exc)[:180];checks(d,'读取与解析',False)
        try:recalc(temp,pending)
        except Exception as exc:
            for d in reports:
                if EXT[d['seed_id']]=='xlsx':d['error']=type(exc).__name__+' '+str(exc)[:120];checks(d,'本地重算引擎',False)
    for d in reports:
        d['accepted']=all(x['passed'] for x in d['checks'])
        d['failed']=[x['criterion'] for x in d['checks'] if not x['passed']]
    return reports
def main():
    parser=argparse.ArgumentParser(description='Validate an updated submission or run local reference/negative controls.')
    g=parser.add_mutually_exclusive_group(required=True)
    g.add_argument('--self-test',action='store_true')
    g.add_argument('--case',choices=sorted(EXT))
    parser.add_argument('--file',type=Path);parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    if args.self_test:
        jobs=[(k,variant,CASES/k/variant/('result.'+ext)) for k,ext in EXT.items() for variant in ('reference','negative')]
    else:
        if not args.file:parser.error('--case requires --file')
        jobs=[(args.case,'candidate',args.file.resolve())]
    reports=validate(jobs);stats={'scope':'local fixture self-test' if args.self_test else 'local candidate','cases':len(set(d['seed_id'] for d in reports))}
    if args.self_test:
        stats['references_accepted']=sum(d['accepted'] and d['variant']=='reference' for d in reports)
        stats['negatives_rejected']=sum(not d['accepted'] and d['variant']=='negative' and 'error' not in d for d in reports)
    stats['errors']=sum('error' in d for d in reports)
    stats['ok']=all(('error' not in d and d['accepted']==(d['variant']!='negative')) for d in reports)
    for d in reports:print(d['seed_id'],d['variant'],'PASS' if d['accepted'] else 'FAIL',','.join(d['failed']),d.get('error',''))
    print(json.dumps(stats,ensure_ascii=False))
    if args.report:args.report.write_text(json.dumps({'summary':stats,'reports':reports},indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    return 0 if stats['ok'] else 2 if stats['errors'] else 1
if __name__=='__main__':sys.exit(main())
