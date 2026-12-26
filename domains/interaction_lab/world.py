"""Generate current event streams without giving candidate processes the source labels."""
from pathlib import Path
from copy import deepcopy
import json
ROOT=Path(__file__).resolve().parent
PUBLIC=json.loads((ROOT/'dialogue.json').read_text(encoding='utf-8'))
FIXTURES=json.loads((ROOT/'fixtures.json').read_text(encoding='utf-8'))

def prepare_world(key,mode):
    src=PUBLIC[key]
    n=int(key[2:])
    d=deepcopy(FIXTURES[key])
    first,change,append=(1050,1250,1450) if n==10 else (100,300,500)
    events=d['events']
    events.append([first,'island_text' if n==16 else 'island_voice',src['prompt']])
    if mode=='change':
        events.append([change,'island_correction',src['change']])
        if n==3:events.append([change,'final',{'sequence':3,'amount':55}])
        if n==12:events.append([340,'island_spelling','mine'])
        if n==58:events.append([change,'version',['island',23,'定稿']])
        if n==50:
            events[:]=[ev for ev in events if ev[0]<=15000]
            events.append([15000,'deadline','到达用户指定截止时间'])
    events.append([append,'island_text',src['append']])
    d.update(id=key,mode=mode,setup=src['setup'],append_at=append)
    private_history={3:'报价草稿为空，等待灵动岛转写终稿。',14:'附件请求在弱网下分片到达。',50:'任务限时三十秒，系统在关键节点推送进度。'}
    if n in private_history:d['setup']=private_history[n]
    if n==74:d['protocol']+=' 输入各列依次为同初态任务键、冷热状态、版本号、计时起点、首帧时刻、稳定时刻和结果。'
    if n==4:d['protocol']+=' 末次回执发布前先给当前信息，等新回执后重新核实。'
    if n==15:d['protocol']+=' 若收到暂停，在 100 毫秒内执行，不等到后续补充。'
    if n==9:d['protocol']+=' 每满 100 毫秒按 speed_px 递增一次。'
    if n==5:d['protocol']+=' 先读历史，在 100 至 299 毫秒内展示，收到收起请求才折回，文字补充后更新锚点。'
    if n==25:d['protocol']+=' 来源 ID 是十进制字符串。按所选范围使用独立的开始和完成事件。'
    if n==36:d['protocol']+=' 仅改口后的预览不进入模拟待审队列。'
    if n==64:d['protocol']+=' 实际执行恢复未获授权。'
    if n==70:d['protocol']+=' 只计算两份核心证据之差。预算充足时补齐可用的增强资料。'
    if n==13:d['protocol']+=' 根据最终要求进行一次呈现，随后隔离回采事件。'
    if n==50:d['protocol']+=' 截止询问以相应毫秒边界为准，若未完成请在到期时刻提交进展。'
    if mode=='edge':
        from boundaries import attach
        attach(d)
    elif mode not in ('base','change'):
        raise ValueError('未定义的场景模式')
    d['events'].sort(key=lambda e:e[0])
    return d
