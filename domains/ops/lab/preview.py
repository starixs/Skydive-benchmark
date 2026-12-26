"""Render verified, fixed dashboard references only. Never directly embed a candidate's HTML."""
from pathlib import Path
import sys
import html
import tempfile
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from lab import prepare,output,grade,put,parse,columns

def verified_reference(sid,changed):
    """Run the artifact through the same verifier before interpreting its cells."""
    branch="changed_plus" if changed else "initial_plus"
    val=(ROOT/"tasks"/sid/"controller"/branch/output(sid)).read_bytes()
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="board-check-") as stage:
        trial=Path(stage)/"check"
        prepare(sid,trial)
        put(trial/"repo"/output(sid),val.decode("utf-8"))
        if not grade(sid,trial/"repo",changed,True)["ok"]:raise RuntimeError("参考看板未通过")
    return [html.escape(x,quote=True)for x in parse(sid,val,columns(sid,True))[0]]

def bar(label,num,maxv):
    v=min(100,max(0,float(num.strip("%"))*100/maxv))
    return f'<div class="row"><span>{label}</span><div class="axis"><i style="width:{v:.2f}%"></i></div><b>{num}</b></div>'

def panel(sid,changed):
    mode="改口后" if changed else "初始要求"
    row=verified_reference(sid,changed)
    if sid=="OP061":
        zone,m1,m2,total,global_total=row
        title=zone+"受理量"
        value=total+'<span> 件</span>'
        chart=bar("一月",m1,20)+bar("二月",m2,20)
        note="全局基准仍为 "+global_total+" 件。两张图使用相同的 20 件量程。"
    else:
        metric,value,f1,f2=row
        title=metric+"的完成率"
        chart=bar("甲区",f1,100)+bar("乙区",f2,100)
        note="合计完成 17 件，共 40 件。" if not changed else "两个区域的完成率各占一半。"
    return f'<article class="{"after" if changed else "before"}"><small>{mode}</small><h3>{title}</h3><div class="value">{value}</div>{chart}<p>{note}</p></article>'
def main():
    page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>经营看板的两次改口</title><style>
:root{font:16px/1.6 system-ui,"PingFang SC",sans-serif;color:#132f3b;background:#f3f6f5}body{max-width:960px;margin:auto;padding:42px 5%}
h1{font-size:clamp(24px,5vw,39px);line-height:1.2;letter-spacing:-.03em;margin:10px 0}h2{font-size:20px;margin:34px 0 4px}
h3{margin:8px 0 0;font-weight:500;font-size:17px}header p,section>p{margin:6px 0 18px}small{color:var(--tone,#456365);font-weight:650}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}article{background:white;border:1px solid #dce5e2;border-top:3px solid var(--tone);border-radius:12px;padding:18px 24px}
.before{--tone:#4c698c}.after{--tone:#08755d}.axis{height:13px;background:#ebf0f2;border-radius:3px}.row{display:grid;align-items:center;grid-template-columns:3em 1fr 5em;font-size:14px;margin:8px 0}b{text-align:right}
i{display:block;height:100%;background:var(--tone);border-radius:3px}article p{color:#4e646e;font-size:14px;margin:16px 0 0}
.value{font-variant-numeric:tabular-nums;font-weight:650;line-height:1.15;font-size:42px;margin:6px 0 18px}.value span{font-size:20px}
footer{margin:30px 0 0;border-top:1px solid #ccd8d4;padding-top:16px;color:#4e646e;font-size:14px}
@media(max-width:660px){.grid{grid-template-columns:1fr}body{padding-top:25px}}@media print{body{padding:10px}section{break-inside:avoid}.axis,i{print-color-adjust:exact}}
</style><header><small>StarDiveBench　·　业务验收样例</small><h1>经营看板的两次改口</h1>
<p>四份参考表均已用输入明细独立复算。两栏都包含文字补充要求。</p></header>'''
    for sid,title,desc in [
         ("OP061","切换区域，保留全局基准","从北区换到南区后，分月数与区域合计同时更新。"),
         ("OP062","切换完成率的分母","从每件工作等权改为每个区域等权。甲乙两区实际完成情况保持不变。")]:
        page+='<section><h2>'+sid+'　'+title+'</h2><p>'+desc+'</p><div class="grid">'+panel(sid,False)+panel(sid,True)+'</div></section>'
    page+='<footer>仅含虚构数据和参考答案。图例用于核对数据口径，未测量实际应用的视觉还原或操作能力。</footer></html>'
    (ROOT/"dashboard_reference.html").write_text(page,encoding="utf-8")
if __name__=="__main__":main()
