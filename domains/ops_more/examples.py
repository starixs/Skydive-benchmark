"""Generate the reviewer index from fresh, successfully graded hand-computed examples."""
import sys,tempfile
from pathlib import Path
from html import escape
from collections import defaultdict
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import lab,presentation
from common import SEEDS,strict,need,dump

def render_index(groups):
    body='<header><small>StarDiveBench　·　企业办公扩展</small><h1>104 份可复算的办公交付</h1>'
    body+='<p>8 个领域各新增 13 题。每题展示一次语音改口后追加文字要求的参考交付。材料为合成数据，页面只供主持人核对，不能提前交给候选程序。</p></header>'
    body+='<section><h2>从四份实例开始</h2><div class="wrap"><table><thead><tr><th>任务</th><th>应核对的差异</th><th>结果</th></tr></thead><tbody>'
    for sid,note in [("OP005","拆分入账合计 230 元，仍差 20 元。"),("OP054","三行都固定引用 F2，源金额引用逐行变化。"),
                     ("OP063","先确定接报量最高的区域，再在区域内部下钻。"),("OP118","只重试失败的 C，确认 D 的两项依赖已满足。")]:
        name=SEEDS[sid]["family"]
        body+=f'<tr><td>{escape(name)}</td><td>{note}</td><td><a href="examples/{sid}/report.html">{sid}</a></td></tr>'
    body+='</tbody></table></div></section><p>展开任务域查看素材、交付与独立验收记录。</p>'
    for domain,ids in groups.items():
        body+='<details><summary>'+escape(domain)+'　·　'+str(len(ids))+' 个场景</summary>'
        body+='<div class="wrap"><table><thead><tr><th>编号</th><th>任务</th><th>输入</th><th>参考产物</th><th>核对</th></tr></thead><tbody>'
        for sid in ids:
            base=f"examples/{sid}/";workspace=f"tasks/{sid}/repo/"
            body+=f'<tr><td>{sid}</td><td>{escape(SEEDS[sid]["family"])}</td><td><a href="{workspace}README.md">说明</a>　<a href="{workspace}input/source.csv">源表</a></td><td><a href="{base}report.html">报告</a>'
            if 48<=int(sid[2:])<=60:body+=f'　<a href="{base}result.xlsx">工作簿</a>'
            body+=f'</td><td><a href="{base}verification.json">判定</a></td></tr>'
        body+='</tbody></table></div></details>'
    body+='<footer><a href="README.md">使用说明</a>　<a href="validation.json">验证汇总</a>　<a href="checks.jsonl">逐项判定</a>　<a href="state_checks.jsonl">状态专项</a><p>这是标准库的离线验收自检，未测真实产品或外部系统。</p></footer>'
    return presentation.document("企业办公验收对照",body).replace("</style>","summary{font-weight:650;cursor:pointer;padding:16px 0}details{border-bottom:1px solid #c3d5d0}details .wrap{background:#fff}details td:first-child{white-space:nowrap}details td a{display:inline-block}details td{min-width:4.4em}</style>")

def main():
    folder=ROOT/"examples"
    if folder.exists():raise SystemExit("现有示例不覆盖。重新导出请使用未包含 examples 文件夹的副本。")
    folder.mkdir();rows=[];groups=defaultdict(list)
    with tempfile.TemporaryDirectory(prefix="review-",dir=ROOT)as temp:
        for sid,seed in SEEDS.items():
            trial=Path(temp)/sid
            lab.prepare(sid,trial)
            for file in (ROOT/"tasks"/sid/"controller"/"both").iterdir():
                lab.save(trial/"repo/out"/file.name,file.read_bytes())
            result=lab.grade(sid,"both",trial/"repo",folder/sid)
            need(result["passed"],"unverified_"+sid)
            html=(folder/sid/"report.html").read_text(encoding="utf-8")
            need("<script"not in html and "核对结果"in html and "补充明细"in html,"report_missing")
            if sid=="OP041":need("U4"not in html and "18日"not in html,"privacy_fields")
            if sid=="OP030":need("丙"not in html,"small_group_leak")
            if sid=="OP095":need("登记维护记录"not in html,"internal_steps")
            if sid=="OP067":need("U1"not in html and "U2"not in html,"user_id")
            groups[seed["domain"]].append(sid)
            rows.append({"seed":sid,"report":True,"workbook":(folder/sid/"result.xlsx").exists(),"verified":True})
    (ROOT/"index.html").write_text(render_index(groups),encoding="utf-8")
    (ROOT/"materialized.json").write_text(dump({"reports":len(rows),"workbooks":sum(x["workbook"]for x in rows),"cases":rows}),encoding="utf-8")
    print(len(rows),sum(x["workbook"]for x in rows))
if __name__=="__main__":main()
