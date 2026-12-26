"""Build local, readable HTML from Markdown. No external scripts, fonts or images."""

import html
import os
import re
import urllib.parse
from pathlib import Path as P

from markdown_it import MarkdownIt

ROOT = P(__file__).resolve().parents[1]


def slug(s):
    return re.sub(r"[^\w\s\-\u4e00-\u9fff]", "", s.lower()).strip().replace(" ", "-")


STYLE = """
:root{font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',Arial,sans-serif;color:#19362e;background:#f4f6f3;font-size:15px}
*{box-sizing:border-box}body{margin:0;line-height:1.82}a{color:#166d51;text-decoration:none}a:hover{text-decoration:underline}
header{background:#13332e;color:#f5faf7;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:15px max(3%,calc(50% - 642px));flex-wrap:wrap}header strong{font-size:19px;letter-spacing:-.4px}header b{color:#befbcf}header a{color:#ceefda;font-size:14px}main{margin:28px auto;width:min(1280px,94%);display:grid;grid-template-columns:235px minmax(0,1fr);gap:24px}
nav{align-self:start;position:sticky;top:16px;max-height:90vh;overflow:auto;font-size:13px}nav b{letter-spacing:.05em;display:block;color:#4a6a5c;margin:18px 0 8px}nav a{display:block;padding:5px 8px;border-left:2px solid #ccdbd2;color:#4a6259;line-height:1.65}nav a:hover{border-color:#207652;background:#e9f3ed;text-decoration:none;color:#135c42}nav .current{background:#e1f2e6;color:#15573e;border-color:#42966d;font-weight:650}
article{background:white;border-radius:16px;min-width:0;padding:30px clamp(18px,3.2vw,54px) 45px;border:1px solid #dce6df;overflow-wrap:anywhere}h1{font-size:28px;margin:0 0 20px;letter-spacing:-.03em;line-height:1.4}h2{font-size:21px;margin:32px 0 14px;border-top:1px solid #dde8dc;padding-top:23px;line-height:1.52}h3{font-size:17px;margin:26px 0 10px}p{margin:.7em 0}li{margin:6px 0}ul,ol{padding-left:22px}code,pre{font:13px/1.65 ui-monospace,'SFMono-Regular',monospace}code{border-radius:5px;padding:2px 5px;background:#eaf2eb;color:#145640}pre code{color:#e8fff4;background:transparent;padding:0}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#102f2c;color:#fbfffe;border-radius:10px;padding:18px 18px 18px 20px;position:relative}.copy{float:right;margin:0 0 7px 12px;background:#265348;border:1px solid #407265;border-radius:6px;padding:4px 9px;color:#e7fff4;font:12px system-ui;cursor:pointer}table{width:100%;font-size:14px;text-align:left;border-collapse:collapse}td,th{padding:10px 12px;min-width:84px;vertical-align:top;border-bottom:1px solid #e3e9e2}td:first-child{font-weight:540}th{background:#f0f6f1;color:#3f6451}tr:last-child td{border-bottom:0}.table{margin:18px 0;overflow:auto;border-radius:9px;border:1px solid #e1e9df}
blockquote{background:#f3f7f0;padding:8px 18px;margin:16px 0;border-left:4px solid #548e65}.buttons{display:flex;align-items:center;gap:20px}
@media(max-width:820px){main{display:block;margin:16px auto}nav{position:static;max-height:none;margin-bottom:14px}nav a{display:inline-block;border:0;background:#e9efe9;border-radius:6px;margin:3px 2px}nav .content,nav .contentTitle{display:none}nav b{margin-top:8px}article{padding-top:20px}h1{font-size:23px}h2{font-size:19px}header strong{font-size:17px}header .buttons{gap:12px}header a{font-size:13px}body{font-size:14px}table{min-width:600px}}
"""
JS = """document.querySelectorAll('pre').forEach(block=>{
 const btn=document.createElement('button');btn.textContent='复制';btn.className='copy';
 btn.onclick=async()=>{const code=block.querySelector('code');try{await navigator.clipboard.writeText(code.innerText);btn.textContent='已复制'}catch{const r=document.createRange();r.selectNodeContents(code);const sel=getSelection();sel.removeAllRanges();sel.addRange(r);btn.textContent='请复制选区'}};
 block.prepend(btn);
});"""


def compile_pages():
    docs = ROOT / "docs"
    pages = {ROOT / "README.md": docs / "入门.html"}
    for p in sorted(docs.glob("*.md")):
        pages[p] = p.with_suffix(".html")
    pages[ROOT / "评测预注册.md"] = docs / "预注册.html"
    for p in sorted((ROOT / "domains").rglob("README.md")):
        if not any(
            s in p.parts
            for s in ("tasks", "cases", "controller", "repo", "out", "examples", "fixtures", "output")
        ):
            pages[p] = p.parent / "guide.html"
    for p in sorted((ROOT / "domains").glob("*/brief.md")):
        pages[p] = p.parent / "brief.html"
    for origin, destination in pages.items():

        def link(t):
            u = urllib.parse.urlsplit(urllib.parse.unquote(t))
            if u.scheme or u.netloc or not u.path:
                return t
            p = (origin.parent / u.path).resolve()
            if p == destination:
                return "#"
            if ROOT not in p.parents:
                raise ValueError(f"link outside project {origin.name} {t}")
            q = pages.get(p, p)
            r = os.path.relpath(q, destination.parent).replace(os.sep, "/")
            return r + ("#" + u.fragment if u.fragment else "")

        def relative(p):
            return os.path.relpath(p, destination.parent).replace(os.sep, "/")

        parser = MarkdownIt("commonmark", {"html": False}).enable("table")
        toks = parser.parse(origin.read_text(encoding="utf8"))
        toc = []
        title = None
        anchors = set()
        for i, tok in enumerate(toks):
            if tok.type == "heading_open":
                label = toks[i + 1].content
                tag = slug(label)
                if not tag:
                    tag = "section"
                while tag in anchors:
                    tag += "-1"
                anchors.add(tag)
                tok.attrSet("id", tag)
                if tok.tag == "h1" and not title:
                    title = label
                if tok.tag == "h2":
                    toc.append((tag, label))
            for child in tok.children or []:
                if child.type == "link_open":
                    href = child.attrGet("href")
                    child.attrSet("href", link(href))
                    if href.startswith("http"):
                        child.attrSet("target", "_blank")
                        child.attrSet("rel", "noopener noreferrer")
        body = parser.renderer.render(toks, parser.options, {})
        body = body.replace("<table>", '<div class="table"><table>').replace(
            "</table>", "</table></div>"
        )
        nav = "<b>开发指南</b>"
        for name in (
            "入门",
            "运行与判分",
            "语音与双工流",
            "公开基准与原题",
            "实验结果",
            "缺口与回归优先级",
            "新增任务",
            "预注册",
        ):
            file = docs / (name + ".html")
            if file not in pages.values():
                continue
            cl = "current" if file == destination else ""
            nav += f'<a href="{relative(file)}" class="{cl}">{name}</a>'
        nav += '<b class="contentTitle">本文目录</b>' + "".join(
            f'<a class="content" href="#{html.escape(tag)}">{html.escape(label)}</a>'
            for tag, label in toc
        )
        header = f'<header><strong><b>✦</b> StarDive <b>Bench</b></strong><div class="buttons"><a href="{relative(docs / "出题.html")}">新增题目</a><a href="{relative(ROOT / "index.html")}">返回任务库 ↗</a></div></header>'
        page = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="referrer" content="no-referrer"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; form-action 'none'">
<title>{html.escape(title or origin.name)} · StarDive Bench</title><style>{STYLE}</style></head><body>{header}<main><nav>{nav}</nav><article>{body}</article></main><script>{JS}</script></body></html>"""
        destination.write_text(page, encoding="utf-8")
    print("Guides", len(pages))


if __name__ == "__main__":
    compile_pages()
