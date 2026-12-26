from workspace import *
from html import escape
from urllib.parse import quote
def link(path,title=None):
    f=HERE/path
    if not f.is_file():raise ValueError(path)
    return '<a href="'+quote(str(path),safe='/')+'">'+escape(title or f.name)+'</a>'
def page():
    out=['''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>办公实操扩展</title><style>
*{box-sizing:border-box}body{background:#f6f8f5;color:#193742;font:16px/1.7 system-ui,sans-serif}main{max-width:1080px;margin:auto;padding:35px 5%}h1{font-size:clamp(27px,5vw,38px);line-height:1.35;margin:0 0 .35em}a{color:#00615c;display:inline-block;overflow-wrap:anywhere;margin-right:16px;margin-bottom:5px;text-underline-offset:.2em}code{font:600 15px ui-monospace,monospace;color:#126563;margin-right:14px}nav{margin:18px 0}nav a{font-weight:600}h2{font-size:22px;color:#126563;border-top:2px solid #126563;padding-top:12px;margin-top:28px}article{padding:17px 0;border-bottom:1px solid #b8cecb}h3,p{margin:0 0 9px}h3{font-size:19px}article:target{background:#fbf6e1}details{padding:13px 16px;background:#e8efec;border-radius:6px;margin-top:10px}summary{cursor:pointer;font-weight:600}details p{margin:9px 0}small{font-size:14px;color:#486169}dt{float:left;width:5em;color:#486169}dd{margin:0 0 6px 5em} @media(max-width:580px){dt{float:none;width:auto}dd{margin:0 0 10px}code{display:block;margin-bottom:5px}main{padding-top:15px}}
</style></head><body><main><small>StarDiveBench · 分轮文件验收</small><h1>办公实操扩展</h1><p>84 道题，每题有四种输入顺序。文件检查读取模拟材料和交付结果，分开核对原目标及改口后的要求。以下为控制端复核页，含答案。</p>''']
    out.append(link('README.md','使用说明')+link('validation.json','自检报告')+link('bindings.json','完整绑定'))
    groups=defaultdict(list)
    for k in ALL:groups[LIBRARY[k]['domain']].append(k)
    out.append('<nav>'+''.join(f'<a href="#s{j}">{n} · {len(rs)}</a>'for j,(n,rs)in enumerate(groups.items()))+'</nav>')
    for j,(name,ids) in enumerate(groups.items()):
        out.append(f'<h2 id="s{j}">{name}</h2>')
        for k in ids:
            d=LIBRARY[k];out.append(f'<article id="{k}"><h3><code>{k}</code>'+escape(d['family'])+'</h3><p>'+escape(d['setup'])+'</p><dl>')
            for label,key in [('首轮','prompt'),('仅追加','append_base'),('改口','change'),('改口后追加','append')]:
                out.append('<dt>'+label+'</dt><dd>'+escape(d.get(key,d['append']))+'</dd>')
            out.append('</dl>')
            for n,tag in enumerate(['input','reference','negative']):
                if n==1:out.append('<details><summary>查看组合要求和对照样件</summary><p>'+escape(d['verify'])+'</p>')
                out.append('<p><b>'+['原始材料','正例','旧目标对照'][n]+'　</b>'+''.join(link(f.relative_to(HERE))for f in sorted((scene(k)/tag).iterdir())if not f.name.startswith('.'))+'</p>')
            out.append('</details></article>')
    out.append('</main></body></html>')
    (HERE/'index.html').write_text(''.join(out),encoding='utf-8')
if __name__=='__main__':page()
