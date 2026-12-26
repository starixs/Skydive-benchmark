from html import escape as e
from pathlib import Path
import json
base=Path(__file__).resolve().parent
summary=json.loads((base/'selftest.json').read_text())
negative=json.loads((base/'negative-cases.json').read_text())
seeds=[json.loads(x) for x in (base/'selected.jsonl').read_text().splitlines()]
records={(j['seed_id'],j['variant']):j for j in summary['reports']}
def link(p,label):
    assert (base/p).is_file(),p
    return f'<a href="{e(str(p))}">{e(label)}</a>'
s=summary['summary']
html=['''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>办公与剪辑 · 本地验收样件</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f6f4;color:#182d3c;font-family:system-ui,"PingFang SC",sans-serif;line-height:1.65}main{max-width:1080px;margin:auto;padding:42px 5% 72px}header{padding:30px 0 28px;border-top:5px solid #105e62}small,dt{color:#49606d}h1,h2,p{margin:0 0 .65em}h1{font-size:clamp(29px,4vw,42px);line-height:1.28;letter-spacing:-.025em}h2{font-size:21px;margin-top:0}a{color:#00635e;text-underline-offset:.25em;display:inline-block;margin:0 15px 5px 0}article{border-top:1px solid #bccbc9;padding:24px 0}nav{padding-bottom:18px}nav a,code{font:600 14px ui-monospace,monospace}dt{float:left;width:5.5em}dd{margin:0 0 7px 5.5em}dl{margin:.5em 0 1em}details{background:#e6eeeb;border-radius:5px;padding:12px 17px;margin-top:10px}summary{cursor:pointer;font-weight:600}details p{margin:12px 0 6px}.pair{display:flex;flex-wrap:wrap;gap:18px;margin:15px 0 5px}video{display:block;max-width:100%;margin-top:6px}header p{max-width:770px}h2 code{margin-right:12px;color:#096864} @media(max-width:550px){main{padding:24px 6%}dt{float:none}dd{margin-left:0;margin-bottom:.7em}h2 code{display:block;margin-bottom:6px}}
</style></head><body><main><header><small>StarDiveBench　/　独立文件检查</small><h1>办公与剪辑验收样件</h1>''']
html.append(f"""<p>本地自检接受了 {s['references_accepted']} 个参考解，拒绝了 {s['negatives_rejected']} 个故意做错的交付件。结果仅用于核对验收器，未运行产品。各题按首次语音、中途改口、文字补充的完整路径检查。</p>""")
html.append(link('README.md','复现说明')+link('selftest.json','逐项自检结果')+link('render-audit.json','办公文件渲染记录')+'</header><nav>')
for item in seeds:html.append('<a href="#'+item['id']+'">'+item['id']+'</a>')
html.append('</nav>')
for item in seeds:
    k=item['id'];p=Path('cases',k);a=records[k,'reference'];b=records[k,'negative']
    html.append('<article id="'+k+'"><h2><code>'+k+'</code>'+e(item['family'])+'</h2><dl>')
    for key,title in [('prompt','首次语音'),('change','改口'),('append','文字补充')]:
        html.append('<dt>'+title+'</dt><dd>'+e(item[key])+'</dd>')
    html.append('<dt>本地材料</dt><dd>')
    files=[f for f in sorted((base/p/'input').glob('*')) if f.name!='task.md' and not f.name.startswith('.')]
    html.append(''.join(link(f.relative_to(base),f.name) for f in files)+link(p/'input/task.md','完整剧本')+'</dd></dl>')
    ref=next((base/p/'reference').glob('result.*'));neg=next((base/p/'negative').glob('result.*'));pdf=Path('previews',k+'-reference.pdf')
    html.append('<details><summary>查看交付件和验收结果</summary><p>'+e(item['verify'])+'</p>')
    html.append(link(ref.relative_to(base),'参考解 '+ref.suffix[1:].upper())+link(neg.relative_to(base),'错误解 '+neg.suffix[1:].upper()))
    if (base/pdf).is_file():html.append(link(pdf,'参考解 PDF 预览'))
    if ref.suffix=='.mp4':
        html.append('<div class="pair">'+''.join(f'<div>{t}<video src="{f.relative_to(base)}" controls preload="metadata" width="320" height="180"></video></div>' for f,t in [(ref,'参考剪辑'),(neg,'错误剪辑')])+'</div>')
    html.append('<p><strong>错误设计　</strong>'+e(negative[k])+'</p><p><strong>验收器发现　</strong>'+e('、'.join(b['failed']))+'</p></details></article>')
html.append('</main></body></html>')
(base/'index.html').write_text(''.join(html),encoding='utf-8')
