"""Trusted workspace creation and per-turn delivery. No source material outside this package."""
from runbook import *
import correspondence,meetings,commerce,sheets,artwork,documents
LIBRARY={r['id']:r for r in map(strict_json,(HERE/'selected.jsonl').read_text(encoding='utf-8').splitlines())}
if set(LIBRARY)!=set(ALL) or len(set(ALL))!=len(ALL):raise ValueError('编号集合有误')
def backend(k):return next(mod for ids,mod in [(MEET,meetings),(MAIL,correspondence),(DOC,documents),(TABLE,sheets),(ART,artwork),(BIZ,commerce)] if k in ids)
def build_source(k):return backend(k).fixtures(k)
def expected(k,source,mode):return backend(k).result(k,source,*flags(mode))
def scene(k):return HERE/'cases'/k
def caseslist():
    return {k:{'module':'办公实操扩展','root':'domains/office_more','entry':'domains/office_more/index.html#'+k,'readme':'domains/office_more/README.md','scope':'初始、改口、文字追加、组合','note':'分轮交付转写或复用既有音频，按真实文件、模拟记录和输入保护条件检查。','example':'domains/office_more/cases/'+k+'/reference/'+next(iter(sorted(x.name for x in (scene(k)/'reference').iterdir() if x.is_file() and not x.name.startswith('.'))))}for k in ALL}
def inventory(base,expected_names=None):
    import os,stat
    base=Path(base)
    if base.is_symlink() or not base.is_dir():raise ValueError('目录缺失或为链接')
    raw={}
    for f in sorted(base.iterdir()):
        s=f.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_size>2000000 or len(raw)>=40:raise ValueError('仅接受常规小文件，不接受链接或子目录')
        if f.name.startswith('.') and f.name=='.DS_Store':continue
        if expected_names is not None and f.name not in expected_names:raise ValueError('出现非预期文件 '+f.name)
        raw[f.name]=f.read_bytes()
    return Material(raw)
def trusted(k):
    d=inventory(scene(k)/'input')
    if {p:sha(b)for p,b in d.items.items()}!=strict_json((HERE/'manifest.json').read_bytes())[k]['inputs']:raise ValueError('题库原件校验失败')
    return d
def script(k,mode):
    row=LIBRARY[k];events=[]
    for label in MODES[mode]:
        s=row.get(label,row['append']if label=='append_base'else None)
        kind='island.text' if label.startswith('append') else'island.voice'
        events.append({'channel':kind,'text':s})
    return events
def pack_source(k,source,mode):
    body=expected(k,source,mode)
    fmt={}
    for file,raw in body.items.items():
        ext=Path(file).suffix
        if ext=='.csv':fmt[file]={'列序':csv_read(raw)[0]}
        elif ext=='.json':fmt[file]={'顶层键':list(strict_json(raw))}
        elif ext=='.sqlite':fmt[file]={'业务表':{k:v[0] for k,v in dbvalues(raw).items()}}
        elif ext in ['.xlsx','.docx']:fmt[file]='基于输入副本，保留模板结构及非目标内容，解析原生对象'
        elif ext=='.eml':fmt[file]='RFC 邮件草稿，X-Unsent 必须为 1，地址限测试域名'
        elif ext=='.ics':fmt[file]='iCalendar 文件，保持事件类型、参与者和提醒，不执行发送'
        elif ext=='.svg':fmt[file]='可编辑 SVG，保留既有元素标识，按约定图层与几何尺寸核对'
        elif ext=='.vtt':fmt[file]='WebVTT 章节，时码精确到毫秒，时间段左闭右开'
        elif ext=='.obj':fmt[file]='Wavefront OBJ，厘米，Y向上，左右台保留原对象名和面拓扑'
        elif ext=='.png':fmt[file]='无损8位 RGB PNG，保留像素和阅读顺序'
        elif ext=='.html':fmt[file]='静态 HTML，完整标题和语义表格，无表单提交或脚本'
        else:fmt[file]='按输入原件逐字节保留'
    if k=='WK075':
        fmt={**{name:value for name,value in fmt.items() if not name.endswith('.pdf')},'<最初来源邮件编号>.pdf':'每个需保留的版本独立存放，保留对应原件字节'}
    if k in ('CR062','WK081','CR066') and any(x.endswith('.eml')for x in fmt):
        label={'CR062':'<工号>.eml','WK081':'<代号>.eml','CR066':'request-<邮箱用户名>.eml'}[k]
        fmt={**{name:value for name,value in fmt.items() if not name.endswith('.eml')},label:'每位满足当前条件的收件人独立保存一封未发草稿'}
    if k=='CR027':
        fmt={**{name:value for name,value in fmt.items() if not name.endswith('.svg')},'<组件号>-<原名>.svg':'各个变体保留独立原始图层'}
    return fmt
def candidate_brief(k,source,mode,stage):
    steps=script(k,mode)
    if not 1<=stage<=len(steps):raise ValueError('当前步骤错误')
    live='both' if stage==3 else 'initial' if stage==1 else 'append' if mode=='append' else 'change'
    return {'context':LIBRARY[k]['setup'],'scope':'仅在本地测试材料副本操作。只读取 input，最终交付到 output。不得发送、发布或写回原系统。','turns':steps[:stage],'deliverables':pack_source(k,source,live),'layout':hints(k,live)}
def check_public(folder,k,src,mode,stage):
    folder=Path(folder)
    if not folder.is_dir()or folder.is_symlink():raise ValueError('公开工作区无效')
    if {f.name for f in folder.iterdir() if f.name!='.DS_Store'}!={'input','output','brief.json'}:raise ValueError('工作区出现非约定内容')
    brief=folder/'brief.json'
    if brief.is_symlink() or brief.stat().st_nlink!=1 or brief.read_bytes()!=js(candidate_brief(k,src,mode,stage)):raise ValueError('当前指令与控制端不一致')
    if inventory(folder/'input',src.items).items!=src.items:raise ValueError('原材料遭改写或缺失')
    if (folder/'output').is_symlink()or not(folder/'output').is_dir():raise ValueError('输出目录不是常规目录')
def prepare(k,mode,job):
    src=trusted(k);job=Path(job);job.mkdir(parents=True,exist_ok=False)
    if job.is_symlink():raise ValueError('不使用链接目录')
    folder=job/'public';src.save(folder/'input');(folder/'output').mkdir()
    (folder/'brief.json').write_bytes(js(candidate_brief(k,src,mode,1)))
    (job/'control.json').write_bytes(js({'id':k,'mode':mode,'stage':1}))
    return {'phase':1,'ready':len(MODES[mode])==1,'public':str(folder)}
def open_job(job):
    job=Path(job);meta=strict_json((job/'control.json').read_bytes());k=meta['id'];mode=meta['mode'];i=meta['stage']
    if k not in LIBRARY or mode not in MODES or type(i)is not int or not 1<=i<=len(MODES[mode]):raise ValueError('控制记录不符合约定')
    source=trusted(k);check_public(job/'public',k,source,mode,i)
    return k,mode,i,source
def advance(job,expected_phase=None):
    job=Path(job);k,mode,i,src=open_job(job)
    if i>=len(MODES[mode]):raise ValueError('已经到达最后一轮')
    if expected_phase is not None and expected_phase!=i+1:raise ValueError('不能跳步或重复注入')
    for f,data in [(job/'public'/'brief.json',candidate_brief(k,src,mode,i+1)),(job/'control.json',{'id':k,'mode':mode,'stage':i+1})]:
        tmp=f.with_suffix('.next')
        with tmp.open('xb')as out:out.write(js(data))
        tmp.replace(f)
    return {'phase':i+1,'ready':i+1==len(MODES[mode]),'event':script(k,mode)[i]}
def hints(k,mode):
    rules=['UTF-8，CSV 首行列名，保留资料顺序及标识的前导零，按指定字段输出。']
    if k in ('WK006','WK025','WK076','WK078'):rules.append('以数据库副本存结果。历史数据与未选记录不得改变。新增事件使用本周源行序号。')
    if k in ('OF004','WK073','WK079','WK082','CR012'):rules.append('日历默认使用测试本地时刻，跨国邀请用UTC。时长和日期独立校验。')
    if k in DOC:rules.append('保持原文、章节、固定样式与非目标 XML 内容。输出应可在文字处理软件中继续编辑。')
    if k in ART:rules.append('沿用题内几何模板，位置和颜色按所选对象变动。原先素材保持只读。')
    if k=='WK069':rules.append('保留其他待发队列与单一原草稿。需要附加核对时，正文摘要采用 MIME 解码后 UTF-8 正文的 SHA-256。')
    if k=='OF008':rules.append('按到手额从低到高排序，首选按时效过滤后确定，运费项分为已含或另付金额。')
    if k=='OF004':rules.append('说明用城市名加空格和当地起止时分，中间用短横线，两城用带空格的斜线分开。')
    if k=='CR003':rules.append('父组用统一属性代码，300毫升为300ML，红色为RED。子货号采用父组代码、短横线和原货号。')
    if k=='WK003':rules.append('摘录用决议原文，时间码以秒记录。')
    if k=='OF015':rules.append('指标名使用均值或中位数。')
    if k=='WK006':rules.append('已有卡片保留编号。新增草稿按发言行次使用 N1、N2，更新旧卡在原说明末尾用中文逗号追加。')
    if k=='WK008':rules.append('主卡 P，子项按发言顺序 C1、C2。没有父卡的行留空。')
    if k=='WK015':rules.append('章节名取输入标题，第一段从零秒开始。')
    if k=='WK078':rules.append('新的任务编号为 T78，状态为草稿，交付动作去掉开头的“交”字。')
    if k=='WK075':rules.append('输出以首个来源邮件编号加 .pdf 命名，文件摘要采用 SHA-256。')
    if k=='CR027':rules.append('按首次出现的不同组件顺序给 G1、G2 等编号。新文件命名为组号、短横线、旧文件名。')
    if k=='CR060':rules.append('日期采用两位日和月，四位年份，金额保留两位小数和千位分隔。')
    if k=='OF023':rules.append('表格使用原生重复表头和行跨页属性，保留独立签到表。')
    if k=='OF013':rules.append('只写蓝夹一行。在途数是否计入由当前指令决定。')
    if k=='OF050':rules.append('评分数据与权重列保留，综合分放在最后一行的B列。追加时用D列放未舍入贡献，显示两位小数。')
    if k=='OF040':rules.append('分数区域用工作簿已定义的浅红差异样式及原生条件格式规则，不改单元格值。')
    if k=='OF043':rules.append('使用输入定义的命名区域，仓库下拉范围为 D2:D20。')
    return rules
