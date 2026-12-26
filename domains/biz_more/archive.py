#!/usr/bin/env python3
"""Generate a navigable index of the first public observation in each task."""
from pathlib import Path
from collections import defaultdict
import html
import csv
import sys
sys.dont_write_bytecode=True
from lab import ROOT,TASKS,fixture,read
from material import source_html,pages

def build():
    previous=read(ROOT/'baseline.json')
    blanks=set(previous['missing_families'])
    target=ROOT/'archive'
    target.mkdir(exist_ok=True)
    by=defaultdict(list)
    domains=defaultdict(list)
    esc=html.escape
    with (ROOT/'coverage.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(['种子 ID','业务域','任务类型','原先空白类型','首句','资料数','初始证据册'])
        for key,t in TASKS.items():
            doc=fixture(key)
            docs=pages(doc)
            out=target/(key+'.html')
            out.write_text(source_html(doc,docs),encoding='utf-8')
            f=t['family']
            by[f].append(key)
            if f not in domains[t['domain']]:domains[t['domain']].append(f)
            writer.writerow([key,t['domain'],f,'是' if f in blanks else '否',t['prompt'],len(docs),'archive/'+out.name])
    intro='''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>StarDiveBench 离线资料索引</title>
<style>
body{background:#f5f7f5;color:#143931;font:16px/1.65 system-ui,sans-serif;margin:0}
main{max-width:65rem;margin:0 auto;padding:4rem 5vw}small{font-size:.86rem;color:#49685e}
h1{font-size:clamp(1.75rem,4vw,2.5rem);margin:.3em 0}h2{margin-top:2.5rem;font-size:1.5rem}
details{background:white;margin:.75rem 0;border:1px solid #d1ded9;border-radius:.7rem;overflow:hidden}
summary{cursor:pointer;list-style-position:inside;padding:.8rem 1rem;font-weight:630}
details[open] summary{background:#edf3ed}
a{color:#125346;text-underline-offset:4px}
a:focus-visible,summary:focus-visible{outline:3px solid #b56e31}
a:hover{text-decoration-thickness:2px}
span{margin-left:.7rem;color:#795122;font-size:.8rem}
ol{list-style:none;padding:0 .9rem;margin:.35rem 0}
li{padding:.45rem;border-bottom:1px dotted #d3e2de}
li:last-child{border:0}b{font-size:.8em;font-family:ui-monospace,monospace;margin-right:.75rem}
nav{display:flex;gap:.8rem;flex-wrap:wrap}article{scroll-margin:2rem}
</style><main><small>StarDiveBench　/　评测材料</small>'''
    n=len(TASKS)
    body=[intro,'<h1>离线证据册</h1>',f'<p>{n} 个场景，{len(by)} 类任务。每条链接展示初始材料，标记“首次覆盖”的类别此前没有独立实验。</p>',
          '<p>这是评测方的查阅目录。按轮次交付时，请使用命令行生成独立的当前任务目录。</p>',
          '<nav>'+''.join(f'<a href="#d{j}">{esc(domain)}</a>' for j,domain in enumerate(domains))+'</nav>']
    for j,(domain,families) in enumerate(domains.items()):
        body.append(f'<article id="d{j}"><h2>{esc(domain)}</h2>')
        for family in sorted(families,key=lambda f:f not in blanks):
            keys=by[family]
            badge=' · 首次覆盖' if family in blanks else ''
            body.append(f'<details open><summary>{esc(family)}<span>{len(keys)} 条{badge}</span></summary><ol>')
            for key in keys:
                body.append(f'<li><a href="archive/{key}.html"><b>{key}</b>{esc(TASKS[key]["prompt"])}</a></li>')
            body.append('</ol></details>')
        body.append('</article>')
    body.append('</main></html>')
    (ROOT/'index.html').write_text(''.join(body)+'\n',encoding='utf-8')

if __name__=='__main__':build()
