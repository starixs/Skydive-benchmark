"""Business evidence snapshot renderer. All records and labels are local and fictional."""
import csv
import html
import io
import json
from urllib.parse import quote

CONNECTIONS={
  2:{'E1':['E2','E3']},4:{'L7':['M','E','H1'],'H1':['E']},8:{'T0':['T1'],'T1':['M2']},
  10:{'D1':['Q1'],'Q1':['Q2']},14:{'V1':['V2']},18:{'T1':['I1']},22:{'R4':['R1']},
  25:{'V1':['V2']},30:{'S6':['A','D9'],'D9':['B']},33:{'S':['W','F'],'W':['E']},
  35:{'K1':['K2'],'R1':['R2','R3']},40:{'W1':['W2'],'W2':['W3']},
  44:{'A0':['A1']},45:{'D':['L','I']},48:{'M3':['B'],'M2':['A']},49:{'R1':['P6'],'R2':['X','T4']},
  52:{'A1':['A2','A3'],'B1':['B2']},53:{'T':['F']},54:{'P3':['D1'],'P8':['D2']},
  63:{'A1':['A2'],'B1':['B2']},65:{'D8':['A7'],'D12':['A7','A10','D8']},
  66:{'M1':['M2','M3']},70:{'T1':['M'],'T2':['M']},72:{'S1':['S2'],'S5':['S4']},
  82:{'A':['B']},89:{'K1':['K2']},94:{'O8':['R8','N8'],'R8':['O8'],'N8':['O8']},
  97:{'A1':['D1'],'A2':['D2'],'B3':['D3'],'D1':['A1'],'D2':['A2'],'D3':['B3']},
  98:{'东店':['南店']},102:{'T':['H','R']},103:{'A':['E'],'C':['F']},105:{'V2':['V2-S','V3']},
  108:{'R5':['A5'],'A5':['C5']},109:{'G1':['E']},112:{'A':['B']},
  113:{'C':['E']},116:{'U':['W','C']},117:{'T':['M1','M2']},119:{'D7':['E1','E2','E3']},
  120:{'S1':['S2']},121:{'E':['D','C']},123:{'K':['I','C']},124:{'I':['M'],'M':['W'],'W':['N']}}
def text(value):
    if value is None:return '未提供'
    if type(value) is bool:return '是' if value else '否'
    return json.dumps(value,ensure_ascii=False) if type(value) in (list,dict) else str(value)
def report_line(k,i,v,cols):
    if k==2:return f'{v[0]} 参加{v[1]}，登记产品 {v[2]}，导入先后序号 {v[3]}，共填写 {v[4]} 项。'
    if k==3:return f'{v[2]}渠道对应的{v[1]}主体为{v[0]}。'
    if k==4:return f'{v[0]} · {v[1]}地区的{v[2]}记录，关联{v[3]}。'
    if k==5:return f'{v[0]} 的接触类型为{v[1]}，有效双向标记为{text(v[2])}。'
    if k==6:return f'决策人确认状态为{text(v[0])}，预算确认状态为{text(v[1])}。'
    if k==8:return f'{v[0]} · {v[1]}表述的规模是 {v[2]} 套。'
    if k==9:return f'{v[0]}提出{v[1]}，书面确认标识为{text(v[2])}。'
    if k==10:return f'商机 {v[0]} 的{v[1]}凭证状态为{v[2]}。'
    if k==11:return f'距离上次客户互动 {v[0]} 天，内部编辑 {v[1]} 天。关闭标志为{text(v[2])}。'
    if k==12:return f'{v[0]}入组，完成试用标记为{text(v[1])}，成交标记为{text(v[2])}。'
    if k==14:return f'{v[0]} 台主机配 {v[1]} 个托盘，客户确认状态为{text(v[2])}，内部编辑顺序为 {v[3]}。'
    if k==16:return f'{v[0]}口径统计人数为 {v[1]}。'
    if k==18:return f'{v[0]}对{v[1]}的记录是{v[2]}。'+(f'定位至第 {v[3]} 秒。' if v[3] is not None else '')
    if k==20:return f'最近四周用量为 {text(v[0])}，严重未结工单为 {text(v[1])}。'
    if k==22:return f'源访谈 {v[0]} · “{v[1]}”。'
    if k==23:return f'服务到期日 {v[0]}，书面续用标记为{text(v[1])}。'
    if k==25:return f'{v[0]}服务在 {v[1]} 起生效，可用渠道包括{"、".join(v[2])}。'
    if k==26:return f'{v[0]}的{v[1]}记录为{v[2]}。'
    if k==27:return f'{v[0]}问题的已解答标记为{text(v[1])}，知识页关联为{text(v[2])}。'
    if k==28:return f'{v[0]}的记录为“{v[1]}”。'+(f'建议间隔 {v[2]} 周。' if v[2] else '')
    if k==30:return f'{v[0]}记载{v[1]}。'+(f'对应{v[2]}。' if v[2] else '')
    if k==31:return f'{v[1]}出现{v[0]}问题，登记类型为{v[2]}。'
    if k==33:return f'支持单在 {v[1]} 进入{v[0]}节点。'
    if k==34:return f'到期时刻 {v[0]}，已回应标志为{text(v[1])}。'
    if k==35:return f'{v[0]}中的{v[1]}。'+(f'可替换 {v[2]}，当前有效库存 {v[3]} 件。' if v[2] else '')
    if k==36:return f'对应实物的本次情况为{v[0]}。'
    if k==38:return f'商品明细当前履约状态为{v[0]}。'
    if k==39:return f'{v[0]}{v[1]}。'
    if k==40:return f'工单 W9 第 {v[0]} 条过程凭证为{v[1]}。'
    if k==41:return f'回放至第 {v[0]} 秒。{v[1]}片段中记载“{v[2]}”。'
    if k==43:return f'公告 G7 的{v[0]}拟采购 {v[1]} 设备 {v[2]} 台，交至{v[3]}。'
    if k==44:return f'{v[3]} 发布{v[1]}项目 {v[0]} 的{v[2]}。'
    if k==45:return f'{v[0]}标段引用附件 {v[1]} 的{v[2]}区，共 {v[3]} 行。'
    if k==48:return f'归档目录将该文件列入{v[0]}的{v[1]}。'
    if k==49:
        if v[0]=='要求':return f'技术规格要求具备{v[1]}能力。'
        return f'{v[0]}第 {v[2]} 页提到{v[1]}，明确验证标志为{text(v[3])}。'
    if k==51:return f'{v[1]} 年的{v[0]}行业交付项目。已验收标记为{text(v[2])}。'
    if k==52:return f'{v[0]} 类指标权重 {v[1]} 分。材料齐全标记为{text(v[2])}。'
    if k==53:return f'{v[0]}记载，交货地点在{v[1]}，质保以{v[2]}为起点。'
    if k==54:return f'{v[0]}将{v[1]}写成 {v[2]}。'
    if k==55:return f'{v[0]}的{v[1]}位置，公司名存在标志为{text(v[2])}。'
    if k==56:return f'{v[0]}介质中的{v[1]}应交 {v[2]} 份，已完成 {v[3]} 份。'
    if k==57:return f'可供应{"、".join(v[0])}。当前名录状态为{v[1]}。'
    if k==58:return f'供应商 {v[0]} 的该生产点复核日登记为 {v[1]}。'
    if k==59:return f'{v[0]}对应 A 的报价为{text(v[1])}，B 为{text(v[2])}。'
    if k==61:return f'每箱 {v[0]} 套，至少采购 {v[1]} 箱。可拆箱标志为{text(v[2])}。'
    if k==63:return f'供应商 {v[0]} 的第 {v[1]} 轮记录，'+(f'交期为 {v[2]} 天。' if v[2] is not None else '暂未收到修订回复。')
    if k==65:return f'{v[0]} 日{v[1]} {v[2]} 套。'
    if k==66:return f'当前{v[0]}，尺寸代号 {v[1]}，包装代号 {v[2]}。'
    if k==67:return f'该批有 {v[0]} 件，计划 {v[1]} 日到达，实到 {v[2]} 日。'
    if k==68:return f'来料共 {v[0]} 件，验出 {v[1]} 件不合格。'
    if k==69:return f'交接项为{v[0]}中的{v[1]}，已回收完毕标记为{text(v[2])}。'
    if k==70:return f'{v[1]}在{v[0]}中提及{v[2]}，{v[4]}为 {v[3]} 日。'
    if k==72:return f'事件 {v[1]} · 托盘 {v[0]} {v[2]} {v[3]} 件。'+(f'对应原始事件 {v[4]}。' if v[4] else '')
    if k==73:return f'{v[0]}区内共 {v[2]} 件，配货可用标记为{text(v[1])}。'
    if k==74:return f'距离收货点 {v[1]} 米，当前可放 {v[0]} 箱。'
    if k==76:return f'{v[0]} 仓该库位可拣 {v[1]} 件，当前优先次序为{text(v[2])}。'
    if k==77:return f'账面数为 {v[0]} 件，实际盘到 {v[1]} 件。'
    if k==78:return f'现场有 {v[1]} {v[0]}，每{v[0]}相当于 {v[2]} {v[3]}。'
    if k==79:return f'货权为{v[0]}，冻结标记为{text(v[1])}，数量 {v[2]} 件。'
    if k==80:return f'仓库释放于 {v[0]}，挂起标记为{text(v[1])}。'
    if k==82:return f'任务关联订单行 {v[0]}，状态为{v[1]}。'
    if k==83:return f'{v[0]}数为 {v[1]} 件，已确认标记为{text(v[2])}。'
    if k==84:return f'全天有货标记为{text(v[1])}，销出 {v[0]} 件。'
    if k==85:return f'{v[0]}班次于 {v[1]} 发车，预计 {v[2]} 到达。'
    if k==87:return f'开班时间为 {v[0]}，至少提前 {v[1]} 分钟到场。'
    if k==88:return f'{v[0]}每辆最多载 {v[1]} 托，当前可用 {v[2]} 辆。'
    if k==89:return f'本行货量为 {v[0]} 托。'+(f'同车组 {v[1]} 必须保持在同一辆车。' if v[1] else '无额外同车约束。')
    if k==90:return f'记录体积 {v[0]} 立方米，实重 {v[1]} 千克，审批完成标记为{text(v[2])}。'
    if k==92:return f'承运系统妥投标记为{text(v[0])}，有效回单留存标记为{text(v[1])}。'
    if k==93:return f'预计 {v[0]} 到达，预约终点 {v[1]}，实际签收时刻为{text(v[2])}。'
    if k==94:return f'{v[0]}单据当前状态为{v[1]}。'+(f'最初关联出库记录为 {v[2]}。' if v[2] else '')
    if k==95:return f'承诺交付 {v[0]} 台，本周可交标记为{text(v[1])}。'
    if k==97:return f'{v[0]}凭证 · 上游 {v[1]}，下游 {v[2]}。'
    if k==98:return f'收到供方 {v[0]} 的{v[1]}，批次 {v[2]}。存在卡纸反馈的标记为{text(v[3])}。'
    if k==100:return f'订单下单日期为 {v[0]}，到货日期为 {v[1]}。'
    if k==101:return f'{v[0]}的目标数量为 {v[1]}，已经交付或完成 {v[2]}。'
    if k==102:return f'节点资料类型为{v[1]}，日期为 {v[0]}。'
    if k==103:return f'{v[0]}明细 · {v[2]}，对应节点为{text(v[1])}。'
    if k==104:return f'{v[0]} 月巡检，预约标志为{text(v[1])}，执行标记为{text(v[2])}，客户回执标志为{text(v[3])}。'
    if k==105:return f'{v[0]}的回签标记为{text(v[1])}，仅供内部使用标记为{text(v[2])}。'
    if k==106:return f'到货日期 {v[0]}，验收日期{text(v[1])}。'
    if k==108:return f'关联键 {v[0]}，状态事件为{v[1]}，操作主体记为{v[2]}。'
    if k==109:
        if v[0]=='配置':return f'{v[1]}字段的留痕设置为'+(f'{v[2]} 起启用。' if v[2] else '未启用。')
        return f'{v[2]} 的{v[1]}修改，从 {v[3]} 日调整到 {v[4]} 日。'
    if k==110:return f'租户 {v[0]} · 订单 {v[1]} 第 {v[3]} 版调整的字段为{v[2]}。'
    if k==112:return f'该文件来自{v[0]}，内容比对标记为 {v[1]}。'
    if k==113:return f'{v[0]} 映射表将文本编号 {v[1]} 对应到 {v[2]}。'
    if k==114:return f'映射字典中，{v[0]}的{v[1]}状态使用代号 {v[2]}。'
    if k==116:return f'{v[0]}记录对应事件 {v[1]}。'+(f'原始时间 {v[2]} UTC。' if v[0]=='下单' else f'当地日切使用 UTC 偏移 {v[2]} 小时。')
    if k==117:return f'{v[0]}的 {v[1]} 为版本 {v[2]}，内容是{v[3]}，序号 {v[4]}。'
    if k==119:return f'{v[0]}的业务键为 {v[1]}，版本 {v[2]}。'+(f'本次推送之前已存在待办 {v[3]}。' if v[3] else '')
    if k==120:return f'{v[0]}租户工单 {v[1]} 的第 {v[2]} 个事件为{v[3]}。'
    if k==121:return f'{v[0]} 的商机 {v[1]} 中，订单关联为'+(f'{v[2]}。' if v[2] else '空白。')
    if k==122:return f'{v[0]}原为“{v[1]}”，草稿中为“{v[2]}”，主表中为“{v[3]}”。'
    if k==123:return f'{v[0]}记录的知识键 {v[1]} 版本为 {v[2]}。'
    if k==124:return f'{v[0]}阶段状态为{v[2]}。'+(f'依赖步骤 {v[1]}。' if v[1] else '没有前序。')
    if k==126:return f'CRM 可见标志为{text(v[0])}，仓库端返回{v[1]}。'
    return '。'.join(f'{col}为{text(value)}' for col,value in zip(cols,v))+'。'

def pages(doc):
    n=int(doc['seed_id'][2:])
    rows=doc['sources']
    return [dict(id=i,anchor='sources.html#'+quote(i,safe=''),
                 text=doc['category']+' · '+i+'｜'+report_line(n,i,v,doc['columns']),
                 related=[target for target in CONNECTIONS.get(n,{}).get(i,[]) if target in rows])
            for i,v in rows.items()]

def source_html(doc,articles):
    esc=html.escape
    body=[]
    for entry in articles:
        link=' '.join(f'<a href="#{quote(k,safe="")}">{esc(k)}</a>' for k in entry['related'])
        link=('<nav>关联资料　'+link+'</nav>') if link else ''
        row=doc['sources'][entry['id']]
        fields=''.join('<div><dt>'+esc(col)+'</dt><dd>'+esc(text(value))+'</dd></div>' for col,value in zip(doc['columns'],row))
        body.append('<article id="'+esc(entry['id'])+'"><h2>'+esc(entry['id'])+'</h2><p>'+esc(entry['text'])+'</p><dl>'+fields+'</dl>'+link+'</article>')
    return ('''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>企业业务证据册</title>
<style>body{font:16px/1.7 system-ui,sans-serif;color:#193d3b;background:#f7f8f5;max-width:48rem;margin:auto;padding:4vh 5vw}small{color:#50726c}article{margin:1.35rem auto;background:white;border:1px solid #d0dcd7;border-radius:10px;padding:1rem 1.4rem;scroll-margin:2rem}article:target{border-color:#b56e31;background:#fff7e5}h2{font-size:20px;margin:0}dl{display:flex;gap:1.4rem;flex-wrap:wrap}dt,nav{font-size:13px;color:#58736d}dd{margin:0}pre,dd{overflow-wrap:anywhere;white-space:pre-wrap}a{color:#1e615d;padding:.3rem}</style>
<main><small>StarDiveBench　/　企业业务证据册　/　'''+esc(doc['seed_id'])+'</small><h1>业务证据</h1>'
            +'<p>本页包含合成记录。各条标题是可引用的资料 ID，关联链接仅在本页内跳转。</p>'
            +''.join(body)+'<h2>初始状态</h2><pre>'+esc(json.dumps(doc['state'],ensure_ascii=False,indent=2))
            +'</pre></main></html>\n')

def csv_snapshot(doc):
    text=io.StringIO()
    writer=csv.writer(text,lineterminator='\n')
    writer.writerow(['id',*doc['columns']])
    for i,row in doc['sources'].items():
        writer.writerow([i,*[x if type(x) is str else json.dumps(x,ensure_ascii=False) for x in row]])
    return text.getvalue()
