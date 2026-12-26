"""Build an offline operator index after independently replaying every stored example."""
from pathlib import Path
import html
import sys
import json
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from lab import replay,safe_json,SEEDS,MODES,pretty

def generate():
    stats=safe_json(ROOT/"results.json")
    cases=[]
    for path in sorted((ROOT/"examples").iterdir()):
        if not path.is_dir(): continue
        key,m=path.name.split("-")
        plan=safe_json(ROOT/"fixtures"/"controller"/key/(m+".json"))
        verified=replay(key,m,path,plan)
        if not verified["ok"]:raise ValueError("示例重放不一致 "+path.name)
        cases.append(verified)
    (ROOT/"example_replays.json").write_text(pretty(cases),encoding="utf-8")
    modes={"initial":"首句","changed":"改口","edge":"异常"}
    by_seed={}
    for x in cases:
        by_seed.setdefault(x["seed"],[]).append(x["mode"])
    header='''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>虚拟任务审阅台</title>
<style>
*{box-sizing:border-box}body{font:16px/1.7 system-ui,"PingFang SC",sans-serif;background:#f1f2ec;color:#172f29;max-width:1040px;margin:0 auto;padding:34px 4% 80px}
h1,h2,p{margin:5px 0 14px}h1{font-size:clamp(24px,5vw,40px);letter-spacing:-1px}h2{font-size:21px;margin-top:32px}
small,a{color:#15624b}a{text-underline-offset:4px;margin-right:14px;display:inline-block}a:hover{color:#bd4d23}
.kpis,.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.kpis div,article{background:white;border:1px solid #d4dfd7;border-radius:12px;padding:15px 20px}
.kpis b{font-size:32px;display:block;line-height:1.4}.grid{grid-template-columns:repeat(2,1fr)}article h3{margin:3px 0 5px}
article p{font-size:15px}article a,details a{font-size:14px}.key{letter-spacing:1px;font:650 14px ui-monospace,monospace}
summary{cursor:pointer;font-weight:600;padding:13px 5px}details{border-top:1px solid #c4d2c9}
details p{font-size:15px;margin-left:5px}.line{display:flex;flex-wrap:wrap;margin:5px 0;gap:12px}
.line span{min-width:90px}.line a{margin-right:10px}footer{margin-top:30px;color:#4b5d55}
@media(max-width:690px){.grid{grid-template-columns:1fr}.kpis{gap:5px}.kpis div{padding:11px;font-size:13px}.kpis b{font-size:23px}}
</style><header><small>StarDiveBench　·　离线仿真自检</small><h1>虚拟任务审阅台</h1>
<p>每个种子包含首句、语音改口和异常三个情境，均附文字要求。只看环境中的事件、位置、权限和证据。没有产品或真机试次。</p></header>'''
    section=header+f'''<div class="kpis"><div><b>{stats["seeds"]}</b>独立种子</div>
<div><b>{stats["scenarios"]}</b>仿真情境</div><div><b>{len(cases)}</b>落盘重放</div></div>
<h2>先看一次状态变化</h2><div class="grid">'''
    samples=[
      ("RB034-changed","互斥通道","乙先取得令牌并在第 4 至 7 拍占用通道。归还后，甲在第 10 至 13 拍通过。","evidence/occupancy.csv"),
      ("RB038-changed","口述改向与延迟授权","第 1 拍更改要求。第 8 拍才收到新租约，第 9 拍移动乙车。","timeline.jsonl"),
      ("RB054-edge","画面继续，讲解暂缓","第 50 至 169 帧不允许讲解。185 帧持续推进，解除阻塞后在第 181 帧汇总 3 次黄门事件。","evidence/frames.csv"),
      ("RB064-changed","按新标定投影","第 3 拍切换支架。新版标定生效后把红点投到虚拟平面，并保留误差圈。","evidence/map.json"),
      ("RB066-edge","失联锁停","第 6 拍本地停住。丢弃三个过时输入，重新连通后不自动恢复。第 11 拍读回确认。","evidence/protection.json"),
      ("RB078-changed","跨设备撤销","先撤销 M 的旧意图。检查点齐全后在 N 存一份草稿，过时的 M 回执到达时不再落笔。","evidence/drafts.json"),
      ("RB078-edge","不能任意改投","N 解除绑定后，M 与 N 的草稿都保持为空。只能等待确认。","evidence/drafts.json"),
      ("RB080-edge","陌生布局复核","按运行编号去重。已知与陌生布局分别完成 8 次和 5 次，各有 10 次独立尝试。","evidence/summary.html")]
    for slug,title,details,target in samples:
        base="examples/"+slug+"/"
        if not (ROOT/base/target).exists():raise ValueError(target)
        section+=f'<article><small class="key">{slug}</small><h3>{title}</h3><p>{details}</p><a href="{base}{target}">原始证据</a><a href="{base}state.json">终态</a><a href="{base}grade.json">逐项判定</a></article>'
    section+='</div><h2>逐条核对原始场景与计划</h2><p>展开条目可看主持方输入与参考动作。正式测试请只交付当前场景，隐藏参考计划和未来指令。</p>'
    for key,row in SEEDS.items():
        section+=f'<details><summary><span class="key">{key}</span>　{html.escape(row["family"])}</summary><p>{html.escape(row["setup"])}</p>'
        for m in MODES:
            section+=f'<div class="line"><span>{modes[m]}</span><a href="fixtures/scenarios/{key}/{m}.json">场景</a><a href="fixtures/controller/{key}/{m}.json">参考动作</a>'
            if m in by_seed.get(key,[]):
                base=f"examples/{key}-{m}/"
                section+=f'<a href="{base}timeline.jsonl">时序</a><a href="{base}state.json">终态</a><a href="{base}grade.json">判据</a>'
            section+="</div>"
        section+="</details>"
    section+='''<footer><a href="README.md">使用说明</a><a href="results.json">自检汇总</a><a href="checks.jsonl">逐项判定</a><a href="example_replays.json">重放差异</a><p>时间单位来自虚拟时钟，不能解释为真实设备的性能。</p></footer></html>'''
    (ROOT/"index.html").write_text(section,encoding="utf-8")
if __name__=="__main__":generate()
