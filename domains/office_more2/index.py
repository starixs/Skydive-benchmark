"""Build an offline, read-only reviewer index with paths relative to this lab."""
from core import *
from urllib.parse import quote
p=ROOT
display=defaultdict(list)
manual=[['题号','业务域','题型','检查介质','已覆盖客观项','原题完整验收','保护范围','仍需复核']]
subjects=strict((p/'manifest.json').read_bytes())
validation=strict((p/'validation.json').read_bytes())
checks={r['id']:r for r in validation['records']}
for k,d in SEEDS.items():
    display[d['domain']].append(k)
    a=subjects[k];manual.append([k,d['domain'],d['family'],a['kind'],a['criteria'],d['verify'],d['protect'],a['manual']])
(p/'manual-review.csv').write_bytes(tab(manual[0],manual[1:]))
def url(rel):return quote(Path(rel).as_posix(),safe='/')
def link(rel,label=None):
    f=p/rel
    if not f.is_file():raise ValueError(f)
    return f'<a href="{url(rel)}">{escape(label or f.name)}</a>'
def filegroup(k,mode):
    folder=Path('cases',k,mode);summary=subjects[k];files=summary[mode]
    return ''.join(link(folder/n)for n in sorted(files))
def preview(k):
    root=Path('cases',k,'reference');items=[]
    for f in sorted(subjects[k]['reference']):
        path=root/f;ext=path.suffix.lower()
        if ext=='.mp4':items.append(f'<video controls playsinline preload="none" aria-label="{k} {escape(f)}" src="{url(path)}"></video>')
        if ext in ('.png','.svg')and f not in ['east.png','west.png']:items.append(f'<img alt="{k} {escape(f)}" loading="lazy" src="{url(path)}">')
    return '<div class="preview">'+''.join(items)+'</div>' if items else ''
def main():
    stat=validation['summary'];ctrl=stat['controls']
    source=['''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>办公创作专项 · 逐题复核</title><style>
:root{font-family:system-ui,"PingFang SC",sans-serif;color:#153440;background:#f6f8f6;line-height:1.66}*{box-sizing:border-box}main{max-width:1100px;margin:auto;padding:34px 5% 80px}header{border-top:5px solid #126257;padding:24px 0 8px}h1{margin:4px 0 8px;line-height:1.2;font-size:clamp(30px,5vw,46px);letter-spacing:-.02em}small{font-size:14px;color:#496468}header p{max-width:800px}p,h3{margin:0 0 9px}h2{font-size:23px;border-top:2px solid #176b63;color:#16605a;margin:24px 0 5px;padding-top:14px}h3{font-size:19px}code{font:600 15px ui-monospace,monospace;color:#17665e;margin-right:13px}a{display:inline-block;color:#00615d;margin:1px 14px 4px 0;overflow-wrap:anywhere;text-underline-offset:.21em}article{padding:20px 0;border-bottom:1px solid #cadbd4;scroll-margin-top:125px}article:target{background:#fff3d9}details{padding:12px 16px;background:#e8f0ec;margin-top:12px;border-radius:6px}summary{font-weight:600;cursor:pointer}details p{margin-top:11px}dt{float:left;width:5.5em;color:#52686c}dd{margin:0 0 8px 5.5em}dl{margin:8px 0}nav{display:grid;grid-template-columns:1fr 210px 128px;gap:10px;position:sticky;top:0;background:#f6f8f6;padding:15px 0;z-index:2}input,select,button{min-width:0;border-radius:7px;padding:12px 13px;border:1px solid #8aa9a4;font:16px system-ui;color:#16394a;background:white}button{background:#0d6458;color:white;cursor:pointer}button:focus-visible,select:focus-visible,input:focus-visible{outline:3px solid #cb8e2d}#summary{color:#315d61;font-weight:600}.preview{display:flex;flex-wrap:wrap;gap:15px;margin:15px 0}.preview video,.preview img{width:min(100%,350px);height:auto;max-height:285px;object-fit:contain;background:#fff;border-radius:6px}.review{color:#655137}[hidden]{display:none!important}@media(max-width:630px){main{padding:18px 4.2% 55px}code{display:block;margin-bottom:6px}nav{grid-template-columns:1fr 105px;padding:10px 0}input{grid-column:1/3}article{scroll-margin-top:155px}dt{float:none;width:auto}dd{margin-left:0}details{padding:10px}}
</style></head><body><main><header><small>StarDiveBench　/　控制端复核</small><h1>办公创作专项</h1>''']
    source.append(f"<p>{len(SEEDS)} 个任务，{len(display)} 个领域。每题按口头首句、语音改口和文字补充顺序执行。自检接受了 {ctrl['reference_accepted']} 份参考交付，拒绝了 {ctrl['negative_rejected']} 份有业务错误的交付。只报告本地文件或状态测到的部分，每题另列人工复核项。</p>")
    source.append(''.join(link(f,t)for f,t in [('README.md','使用说明'),('manual-review.csv','人工复核清单'),('validation.json','逐题结果'),('render-audit.json','办公文件渲染记录'),('book-recalculation.json','工作簿变值重算'),('bindings.json','绑定表')]))
    source.append('</header><nav aria-label="筛选"><input id="search" type="search" placeholder="按编号、任务、检查项查找" aria-label="查找任务"><select id="domain" aria-label="选择领域"><option value="">全部领域</option>'+''.join(f'<option>{escape(d)}</option>'for d in display)+'</select><button id="clear">清除筛选</button></nav><output id="summary" role="status"></output>')
    for domain,ids in display.items():
        source.append(f'<section data-domain="{escape(domain)}"><h2>{escape(domain)} · {len(ids)}</h2>')
        for k in ids:
            d=SEEDS[k];a=subjects[k];result=checks[k]
            source.append(f'<article id="{k}"><h3><code>{k}</code>'+escape(d['family'])+'</h3><small>'+escape(a['kind']+'　/　'+a['criteria'])+'</small><dl>')
            for label,key in [('首次语音','prompt'),('改口','change'),('文字补充','append')]:source.append('<dt>'+label+'</dt><dd>'+escape(d[key])+'</dd>')
            source.append('<dt>原始材料</dt><dd>'+filegroup(k,'input')+'</dd></dl><details><summary>查看交付、判据与人工复核边界</summary>')
            source.append('<p>'+escape(a['contract'])+'</p>')
            source.append('<p><b>参考交付　</b>'+filegroup(k,'reference')+'</p>'+preview(k)+'<p><b>错误对照　</b>'+filegroup(k,'negative')+'</p>')
            source.append('<p><b>原题完整验收　</b>'+escape(d['verify'])+'</p><p><b>保护范围　</b>'+escape(d['protect'])+'</p>')
            source.append('<p><b>实际命中的错误　</b>'+escape('、'.join(result['negative']['failed']))+'</p><p class="review"><b>另需复核　</b>'+escape(a['manual'])+'</p></details></article>')
        source.append('</section>')
    source.append('''<script>
const by=id=>document.getElementById(id),areas=[...document.querySelectorAll('section[data-domain]')]
function refresh(){
const q=by('search').value.toLowerCase().trim(),choice=by('domain').value;let count=0
for(const area of areas){let hits=0
for(const a of area.querySelectorAll('article')){const on=(!choice||area.dataset.domain===choice)&&(!q||a.textContent.toLowerCase().includes(q));a.hidden=!on;if(on)hits++}
area.hidden=!hits;count+=hits}
by('summary').textContent=count?'显示 '+count+' 道题':'没有匹配任务，请调整关键词。'
}
function clearFilters(){by('domain').value='';by('search').value='';refresh()}
by('search').oninput=refresh;by('domain').onchange=refresh;by('clear').onclick=clearFilters;refresh()
window.addEventListener('hashchange',()=>{clearFilters();const t=by(location.hash.slice(1));if(t)t.scrollIntoView()})
</script></main></body></html>''')
    (p/'index.html').write_text(''.join(source),encoding='utf-8')
if __name__=='__main__':main()
