"""Human review page. Never include it in the active agent workspace."""
import json
from pathlib import Path
from html import escape
from itertools import groupby
r=Path(__file__).resolve().parent
m=json.loads((r/'manifest.json').read_text(encoding='utf-8'))
seeds=[json.loads(row) for row in (r/'selected.jsonl').read_text(encoding='utf-8').splitlines()]
groups=[(key,list(rows)) for key,rows in groupby(seeds,key=lambda x:x['domain'])]
t=json.loads((r/'selftest.json').read_text(encoding='utf-8'))
expected={(z['id'],z['kind']):z for z in t['results']}
def a(p,label):
    assert (r/p).is_file(),p
    return f'<a href="{escape(str(p))}">{escape(label)}</a>'
text=['''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>协作流程 · 本地验收样件</title>
<style>
*{box-sizing:border-box}html{background:#f6f7f5;color:#143644;font-family:system-ui,"PingFang SC",sans-serif;line-height:1.7}main{max-width:1040px;margin:auto;padding:44px 6% 90px}header{border-top:5px solid #096964;padding-top:26px}h1{font-size:clamp(29px,4vw,44px);line-height:1.3;margin:0 0 10px}header p{max-width:740px}small,dt{color:#4b6570}small,code{font:600 14px ui-monospace,monospace}a{color:#05625d;display:inline-block;margin:0 16px 4px 0;text-underline-offset:.28em}h2{margin:40px 0 0;border-top:2px solid #19695f;padding-top:13px;color:#0c635c;font-size:21px}h3{font-size:20px;margin:0 0 .6em}code{color:#116f66;margin-right:15px}article{padding:21px 0 24px;border-bottom:1px solid #cdd9d8}dt{float:left;width:5.5em}dd{margin:0 0 8px 5.5em}dl{margin:0 0 12px}details{background:#e7eeeb;padding:14px 18px;border-radius:7px;margin-top:14px}summary{font-weight:600;cursor:pointer}details p{margin:.7em 0}nav{margin:20px 0 0}nav a{font-weight:600;margin-bottom:8px} @media(max-width:560px){main{padding:27px 5% 50px}dt{float:none;width:auto}dd{margin-left:0}code{display:block;margin-bottom:7px}details{padding:12px}h2{margin-top:24px}}
</style></head><body><main><header><small>StarDiveBench　/　独立业务检查</small><h1>协作流程验收样件</h1>''']
s=t['summary']
text.append(f"<p>{s['cases']} 道题覆盖 {len(groups)} 类协作场景。自检中 {s['reference_as_expected']} 个参考解通过，{s['stale_as_expected']} 个沿用初始指令的文件和 {s['collateral_as_expected']} 个遗漏要求或误改其他记录的文件被拒绝。这是本地验收器的对照实验，未运行产品。</p>")
text.append(a('README.md','复现和字段约定')+a('selftest.json','逐项报告')+a('manifest.json','样件清单')+'</header><nav>')
text.append(''.join(f'<a href="#g{i}">{escape(domain)}</a>' for i,(domain,_) in enumerate(groups))+'</nav>')
for i,(domain,items) in enumerate(groups):
    text.append(f'<h2 id="g{i}">{escape(domain)}</h2>')
    for d in items:
        k=d['id'];p=Path('cases',k);filename=m['outputs'][k]
        text.append(f'<article id="{k}"><h3><code>{k} / {filename.split(".")[-1].upper()}</code>'+escape(d['family'])+'</h3><dl>')
        for tag,key in [('初始场景','setup'),('首次语音','prompt'),('改口','change'),('文字补充','append')]:
            text.append(f'<dt>{tag}</dt><dd>'+escape(d[key])+'</dd>')
        text.append('</dl>'+a(p/'script.md','完整剧本'))
        for f in sorted((r/p/'input').glob('*')):
            if f.is_file() and not f.name.startswith('.'):text.append(a(f.relative_to(r),f.name))
        text.append('<details><summary>查看交付件和错误定位</summary>')
        for kind,title in [('reference','参考交付'),('stale','沿用旧要求'),('collateral','附加条件或保留项错误')]:
            report=expected[k,kind]
            result='通过全部检查' if report['accepted'] else '未通过　'+'、'.join(report['failed'])
            text.append('<p>'+a(p/kind/filename,title)+'<span>'+escape(result)+'</span></p>')
        text.append('</details></article>')
text.append('</main></body></html>')
(r/'index.html').write_text(''.join(text),encoding='utf-8')
