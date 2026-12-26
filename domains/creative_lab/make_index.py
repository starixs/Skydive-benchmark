"""Static local index generated from frozen task metadata and verifier results."""
from pathlib import Path
from itertools import groupby
from html import escape as e
import json
base=Path(__file__).resolve().parent
meta=json.loads((base/'manifest.json').read_text(encoding='utf-8'))
seeds=[json.loads(x) for x in (base/'selected.jsonl').read_text(encoding='utf-8').splitlines()]
report=json.loads((base/'selftest.json').read_text(encoding='utf-8'));summary=report['summary']
bykey={(d['id'],d['variant']):d for d in report['results']}
groups=[(domain,list(grp)) for domain,grp in groupby(seeds,key=lambda d:d['domain'])]
def link(p,label=None):
    f=base/p
    if not f.is_file():raise ValueError(f)
    return '<a href="'+e(str(p))+'">'+e(label or f.name)+'</a>'
text=['''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>营销与创作 · 本地验收样件</title>
<style>
*{box-sizing:border-box}body{background:#f5f7f4;color:#152f37;font:16px/1.7 system-ui,"PingFang SC",sans-serif;margin:0}main{max-width:1120px;margin:auto;padding:35px 5% 75px}header{border-top:5px solid #156664;padding:20px 0 10px}small,dt{color:#4c666a}h1{font-size:clamp(29px,4vw,43px);margin:5px 0;line-height:1.32}header p{max-width:800px}h2{border-top:2px solid #126c62;margin:38px 0 3px;padding-top:15px;color:#11645b;font-size:22px}h3{margin:0 0 12px;font-size:20px}article{border-bottom:1px solid #c6d5d2;padding:23px 0}article p{margin:6px 0 12px}code{font:600 15px ui-monospace,monospace;color:#09615a;margin-right:14px}a{color:#00615d;display:inline-block;margin:0 15px 5px 0;text-underline-offset:.22em}nav a{margin-right:17px;font-weight:600}dt{float:left;width:5.4em}dd{margin:0 0 .4em 5.4em}dl{margin:9px 0}details{margin:12px 0 0;padding:13px 17px;background:#e6efeb;border-radius:6px}summary{cursor:pointer;font-weight:600}section.set{margin:12px 0 6px;border-top:1px solid #c4d7d0;padding-top:11px}section.set b{margin-right:16px}.flag{font-size:15px;color:#49575d}.preview{display:flex;gap:16px;flex-wrap:wrap}figure{margin:0;max-width:100%}img{display:block;width:min(100%,420px);max-height:290px;object-fit:contain;background:white}audio{width:min(100%,340px);display:block}figcaption{font-size:14px;color:#455d67;margin:4px 0}
@media(max-width:580px){main{padding:20px 5%}dt{float:none;width:auto}dd{margin-left:0;margin-bottom:8px}details{padding:12px}code{display:block;margin-bottom:5px}h2{margin-top:22px}}
</style></head><body><main><header><small>StarDiveBench　/　独立交付检查</small><h1>营销与创作验收样件</h1>''']
text.append(f"<p>{summary['cases']} 个本地场景，覆盖八个领域。对照自检中 {summary['reference_as_expected']} 份参考解通过，{summary['stale_as_expected']+summary['collateral_as_expected']} 份错误交付被识别。验收器采用固定的合成数据，未连接真实店铺、用户或业务系统。</p>")
text.append(link('README.md','复现说明')+link('selftest.json','自检明细')+link('manifest.json','文件清单')+'</header><nav>')
text.append(''.join(f'<a href="#g{i}">{e(domain)}</a>' for i,(domain,_) in enumerate(groups))+'</nav>')
for j,(domain,items) in enumerate(groups):
    text.append(f'<h2 id="g{j}">'+e(domain)+'</h2>')
    for d in items:
        k=d['id'];p=Path('cases')/k
        text.append(f'<article id="{k}"><h3><code>{k}</code>'+e(d['family'])+'</h3><p>'+e(d['setup'])+'</p><dl>')
        for label,key in [('首次语音','prompt'),('改口','change'),('文字补充','append')]:
            text.append(f'<dt>{label}</dt><dd>'+e(d[key])+'</dd>')
        text.append('<dt>原始材料</dt><dd>'+''.join(link(p/'input'/f) for f in meta[k]['input_sha256'])+link(p/'script.md','完整剧本')+'</dd></dl><details><summary>查看成品与对照结果</summary>')
        text.append('<div class="preview">')
        for stage,label in [('input','原始'),('reference','参考交付')]:
            for item in sorted((base/p/stage).iterdir()):
                media=item.relative_to(base).as_posix()
                if item.suffix=='.wav':tag='<audio controls preload="none" src="'+media+'"></audio>'
                elif item.suffix=='.svg':tag='<img loading="lazy" alt="'+e(label+d['family'])+'" src="'+media+'">'
                else:continue
                text.append('<figure><figcaption>'+e(label+' · '+item.name)+'</figcaption>'+tag+'</figure>')
        text.append('</div>')
        for stage,name in [('reference','参考交付'),('stale','沿用旧要求'),('collateral','遗漏补充条件或其他错误')]:
            verdict=bykey[k,stage];explain='已通过本题全部文件条件' if verdict['accepted'] else '未通过　'+'、'.join(verdict['failed'])
            text.append('<section class="set"><b>'+name+'</b>'+''.join(link(p/stage/f) for f in meta[k]['deliverables'])+'<div class="flag">'+e(explain)+'</div></section>')
        text.append('</details></article>')
text.append('</main></body></html>')
(base/'index.html').write_text(''.join(text),encoding='utf-8')
