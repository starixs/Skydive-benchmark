"""Offline views for results already accepted by the scalar, state and evidence graders."""
from html import escape
from common import SEEDS,table,choice,id_list,doc_set

def e(x):return escape(str(x),quote=True)

CSS="""
:root{font:16px/1.65 system-ui,"PingFang SC",sans-serif;background:#eef3f1;color:#132e36}
*{box-sizing:border-box}body{margin:0 auto;padding:38px 5% 55px;max-width:990px}
h1{font-size:clamp(26px,4vw,38px);line-height:1.28;margin:12px 0}h2{font-size:19px;margin:0 0 12px}
section{background:#fff;border:1px solid #cbdcd8;border-radius:12px;padding:21px 24px;margin:20px 0}
small,.muted{color:#4e686d}small{font-weight:600}.meta{display:flex;gap:15px;flex-wrap:wrap}
p{margin:7px 0 12px}.num,b{font-variant-numeric:tabular-nums}.wrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th{text-align:left;background:#f0f7f5;color:#165255;font-weight:650}
td,th{font-size:15px;padding:10px 13px;border-bottom:1px solid #deebe9;overflow-wrap:anywhere;min-width:4em}
tr:last-child td{border-bottom:0}.bars{display:grid;gap:14px;margin:14px 0 4px}
.bar{display:grid;grid-template-columns:minmax(5em,24%) 1fr 4.8em;align-items:center;gap:10px}
.track{background:#e6efec;border-radius:5px;overflow:hidden;height:15px}
.fill{height:100%;background:#307b7a;border-radius:5px}.bar b{text-align:right}
.amount{font-size:40px;font-weight:680;color:#18695e;letter-spacing:-.025em;line-height:1.28}
.chips{display:flex;flex-wrap:wrap;gap:10px}.tag{border:1px dashed #9cb7b0;border-radius:8px;padding:12px 20px}
footer{margin-top:26px;font-size:14px;color:#506970}a{color:#116961}
@media(max-width:550px){body{padding:26px 4%}section{padding:16px}.bar{gap:7px;grid-template-columns:4.8em 1fr 4em}th,td{font-size:14px;padding:8px}}
@media print{:root{background:white}body{max-width:none;padding:1.5cm}section{break-inside:avoid}.track,.fill{print-color-adjust:exact}}
"""
def document(title,inside):
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            +'<title>'+e(title)+'</title><style>'+CSS+'</style></head><body>'+inside+'</body></html>\n')

def block(title,headers,rows):
    head="".join("<th scope='col'>"+e(h)+"</th>"for h in headers)
    body="".join("<tr>"+"".join("<td>"+e(x)+"</td>"for x in r)+"</tr>"for r in rows)
    return f'<section><h2>{e(title)}</h2><div class="wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></section>'

def bars(title,items,max_value=None):
    top=max_value or max(float(v)for k,v in items) or 1
    cells=[]
    for label,num in items:
        width=100*float(num)/top
        cells.append(f'<div class="bar"><span>{e(label)}</span><div aria-hidden="true" class="track"><div class="fill" style="width:{width:.3f}%"></div></div><b>{e(num)}</b></div>')
    return f'<section><h2>{e(title)}</h2><div class="bars">'+''.join(cells)+'</div></section>'

def chart(n,cfg,answer,extra):
    data=table(cfg["inputs"]["source.csv"]);main=answer["main"];detail=answer["detail"]
    if n==63:
        top=main[0][0][:2]
        sites=[[r["站点"],r["件数"]]for r in data if r["区域"]==top]
        return bars(top+"受理量",sites)
    if n==64:
        marked={row[0]:row[1]for row in main}
        return bars("周处理量",[[f"第{r['周次']}周"+(" "+marked[r["周次"]]if r["周次"]in marked else""),r["处理量"]]for r in data])
    if n==65:return bars("渠道构成",main)
    if n==66:return bars("按期比较",[[r["月份"],r["数量"]]for r in data if r["月份"]in answer["basis"]])
    if n==67:return ""
    if n==68:return bars("各阶段人数",[[k,sum(int(r[k])for r in data)]for k in ("提交","补齐","登记")])
    if n==69:return bars("等待时长（小时）",[[r["单号"],r["小时"]]for r in data])
    if n==70:return bars(main[0][0]+"归档完成情况",[["目标",answer["state"]["target"]],["完成",answer["state"]["done"]]])
    if n==71:return bars("纳入工单的处理时长（小时）",[[r["工单"],r["时长"]]for r in data if r["工单"]in answer["basis"]])
    if n==72:
        total=0;points=[]
        for row in data:
            if row["编号"]in answer["basis"]:
                total+=int(row["数值"]);points.append([row["时刻"]+" 时",total])
        return bars("完整快照与增量",points)
    if n==73:
        title,unit=main[0];a,b=map(int,answer["state"]["values"])
        if title=="柱图":return bars("完成件数（"+unit+"）",[["甲",a],["乙",b]])
        y1,y2=120-a,120-b
        return f'<section><h2>完成率（{unit}）</h2><svg viewBox="0 0 320 155" role="img" aria-label="甲为{a}%，乙为{b}%"><path d="M30 20V120H306" stroke="#b8cfc9" fill="none"/><path d="M68 {y1}L252 {y2}" stroke="#226965" stroke-width="3"/><circle cx="68" cy="{y1}" r="4" fill="#226965"/><circle cx="252" cy="{y2}" r="4" fill="#226965"/><g text-anchor="middle" font-size="13"><text x="68" y="{y1-12}">{a}%</text><text x="252" y="{y2-12}">{b}%</text><text x="68" y="143">甲</text><text x="252" y="143">乙</text></g></svg></section>'
    if n==74:return bars("上报覆盖",[["实报",len(answer["basis"])],["应报",4]])
    if n==75:
        events=answer["state"].get("snapshots",[])
        return bars("当前筛选结果",[[main[0][0],main[0][1]]],max_value=answer["state"]["global_total"])
    return ""

def render(sid,mode,cfg,answer,extra):
    seed=SEEDS[sid];n=int(sid[2:]);title=seed["family"];main=answer["main"];detail=answer["detail"]
    phase={"initial":"初始要求","change":"改口","append":"原目标与补充","both":"改口与补充"}[mode]
    body='<header><small>'+e(seed["domain"])+'　·　'+sid+'</small><h1>'+e(title)+'</h1><div class="meta"><span>'+phase+'</span><span class="muted">本地模拟数据</span></div></header>'
    if n==114 and extra:
        body+='<section><h2>分发预览</h2><p>'+e(detail[0][0])+" 组　·　"+e(detail[0][1])+" 个不同岗位别名</p></section>"
    if 63<=n<=75:
        if len(main)==1:
            body+='<section><small>'+e(main[0][0])+'</small><div class="amount">'+e(main[0][1])+'</div></section>'
        body+=chart(n,cfg,answer,extra)
    if n==84 and extra:
        body+='<section><h2>标签预览</h2><div class="chips">'+"".join('<div class="tag"><b>'+e(k)+'</b>　'+e(v)+'</div>'for k,v in detail)+'</div></section>'
    body+=block("核对结果",cfg["main"],main)
    if extra:body+=block("补充明细",cfg["detail"],detail)
    if 48<=n<=60:body+='<p><a href="result.xlsx">打开工作簿副本</a></p>'
    body+='<footer>只读演练。未触发审批、发送、打印、实际系统写入或自动化任务。</footer>'
    return document(title,body)
