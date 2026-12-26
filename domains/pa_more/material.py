"""Read-only synthetic archive. HTML, JSONL and CSV views share the same fixture rows."""
import csv
import io
import html
import json
from urllib.parse import quote

# References connect a directory entry to all related pages, including mutually
# exclusive editions and distractors. The score key is not used to build this graph.
LINKS={
  64:{'H':['T','V']},66:{'P':['N','F']},67:{'C':['S','P']},68:{'C':['A'],'A':['B']},
  70:{'F':['R','Z']},71:{'A':['B']},72:{'A25':['A24'],'A24':['A23']},
  74:{'N':['D','S'],'D':['A'],'S':['B']},75:{'M':['G'],'C':['X'],'G':['H','Q'],'X':['J','Q']},
  79:{'Q3':['N1'],'Q5':['N2'],'J3':['N3']},
  81:{'T1':['G1'],'T2':['G2']},83:{'T1':['A1'],'A1':['R1'],'T2':['A2'],'A2':['R2']},
  84:{'E':['A'],'W':['B'],'Old':['B']},89:{'T':['F']},92:{'T':['A'],'A':['B']},
  98:{'F':['N','R','M']},99:{'V1':['V2'],'V2':['E']},100:{'M':['R','W']},
  104:{'H':['A','B']},105:{'Z':['E'],'E':['T']},107:{'C':['A','B']},
  117:{'A':['B']},118:{'R':['Z','E'],'F':['R']},
}
def as_text(value):
    if value is None:return '未填写'
    if type(value) is bool:return '是' if value else '否'
    if isinstance(value,(list,dict)):return json.dumps(value,ensure_ascii=False)
    return str(value)

def paragraphs(k,ident,v):
    if k==2:return f'{v[0]} 借阅备忘。{v[2]} · {v[1]}录音笔 · {v[3]}。'
    if k==4:return f'{v[0]}，{v[1]}{v[2]}《{v[3]}》。'
    if k==5:return f'饮品记录 · {v[0]} 选择{v[2]}，范围为{v[1]}。'
    if k==6:return f'{v[1]}联系人 {v[0]}，角色为{v[2]}。'
    if k==14:return f'共享忙闲表中，{ident}的可用区间从 {v[0]} 到 {v[1]}。'
    if k==15:return f'{v[0]} 的周例行复盘原定 {v[1]} 开始，时长 {v[2]} 分钟。'
    if k==19:return f'{v[0]} 收到工单 {v[1]} 的状态消息，编号 {v[2]}，状态为{v[3]}。'
    if k==20:return f'导出 {v[1]} 在 {v[0]} 的进度为 {v[2]}%，完成回执为{as_text(v[3])}。'
    if k==21:return f'{v[0]} 发生到件事件，类别为{v[1]}。记录中不含取件码。'
    if k==23:return f'时间 {v[0]}，任务事件为{v[1]}。'
    if k==24:return f'{v[0]}从 {v[1]} 开始，在 {v[2]} 结束。'
    if k==26:return f'设备清册 · {v[0]}，序列号原文为 {v[1]}。'
    if k==27:return f'取货通知 · {v[0]}{v[1]}号{v[2]}幢对应 {v[3]} 柜。'
    if k==28:return f'{v[0]}相关通知应使用 {v[1]}。'
    if k==35:return f'设备面板第 {v[0]} 次核验。P1 {v[1]}，P2 {v[2]}。'
    if k==41:return f'{ident} 预计 {v[0]} 到达，票价 {v[1]} 元，直达标记为{as_text(v[2])}。'
    if k==42:return f'{ident}于 {v[0]} 开门，从车站步行 {v[1]} 分钟，预计参观 {v[2]} 分钟。'
    if k==43:return f'{ident}房价每晚 {v[0]} 元，住宿另收清洁费 {v[1]} 元一次。免费取消为{as_text(v[2])}。'
    if k==62:return f'{ident}书店营业至 {v[0]}。打印服务单独排班，至 {v[1]} 结束。'
    if k==63:return f'南门路线 · {ident} 站步行 {v[0]} 分钟，驾车 {v[1]} 分钟，当日首班 {v[2]}。'
    if k==64:return f'{v[1]} 年 · {v[0]}。{v[2]}须知，本届{v[3]}时间为 {v[4]}。'
    if k==65:return f'{v[0]}《{v[1]}》 · {v[2]}批次。请将纸质材料交至{v[3]} {v[4]} 室。'
    if k==66:return f'{v[0]} · {v[1]}｜{v[2]}记录为 {v[3]}。'
    if k==67:return f'{v[0]}显示{v[1]}渠道的发布指针为 {v[2]}。'
    if k==68:return f'{v[0]}页面于 {v[1]} 发布。本页记载从 {v[2]} 起闭馆时刻调整为 {v[3]}。'
    if k==70:return f'{v[0]}榜。{v[1]}队的官方名次为第 {v[2]} 名。'
    if k==71:return f'{v[0]} · {v[1]}'
    if k==72:return f'青禾奖档案 · {v[0]} 届，公开记录为{v[1]}。'
    if k==74:
        if ident=='N':return f'{v[0]}中，{v[1]}的{v[2]}是{v[3]}。'
        if v[-1] is not None:return f'机构年鉴记载，{v[1]} 成立于 {v[4]} 年，地点为{v[3]}。'
        return f'{v[0]}显示，{v[1]}的{v[2]}由 {v[3]} 负责。'
    if k==75:return f'{v[0]}资料 · {v[1]} 的{v[2]}为 {v[3]}。'
    if k==77:return f'馆藏图录 {ident} 于 {v[0]} 年出版，{v[1]}印刷，主题为{v[2]}。'
    if k==78:return f'{v[3]} 月{v[0]}节目单 {ident}，台上 {v[1]} 人，返场曲《{v[2]}》。'
    if k==79:return f'{v[1]} · {v[0]}。索引 {v[2]} 的公开对应项为{v[3]}。'
    if k==80:return f'专辑 {ident} 在{v[0]}发行，封面为{v[1]}，制作名单中母带工程师所属单位为{v[2]}。'
    if k==81:return f'{v[0]}记录车次 {v[2]}。'+(f'当日检票口为 {v[3]} 号。' if v[3] else '票面未打印检票口。')
    if k==82:return f'{v[0]}的装箱单列出 {v[1]} 瓶，单瓶 {v[2]} 毫升。'
    if k==83:
        if v[0]=='文字稿':return f'录音片段第 {v[1]} 秒提及样本“{v[2]}”。'
        if v[0]=='附件索引':return f'样本名 {v[1]} 对应档案编号 {v[2]}。'
        return f'样本 {v[1]} 观测温度为 {v[2]} 度。'
    if k==84:return f'{v[0]}版{v[1]}导览。由 {v[2]} 通向 {v[3]}。'
    if k==85:return f'{ident}实际出勤 {v[0]} 人。'
    if k==86:return f'签到行 {ident} · {v[0]} 在 {v[1]} 场完成签到。'
    if k==87:return f'第 {ident} 项成绩，红队 {v[0]} 分，蓝队 {v[1]} 分。'
    if k==88:return f'{ident} 型本月离线支持为{as_text(v[0])}，导出支持为{as_text(v[1])}。修订单列为下月新增离线的标记是{as_text(v[2])}。'
    if k==89:return f'{v[0]}注明单位为{v[3]}，甲线为 {v[1]}，乙线为 {v[2]}。'
    if k==91:return f'{ident} 站运行 {v[1]} 次，故障 {v[0]} 次。'
    if k==92:return f'{v[0]}的换算或记录值为 {v[1]} {v[2]}。'
    if k==93:return f'{v[0]} 月到访 {v[1]} 人，按开馆日志累计实际开放 {v[2]} 天。'
    if k==94:return f'请求 {ident} 属于{v[1]}启动，响应耗时 {v[0]} 毫秒。'
    if k==95:return f'数据质检清单 · {v[0]}为 {v[1]} 条。'
    if k==96:return f'{v[0]}报价为 {v[1]} 元，收费规则为{v[2]}。'
    if k==98:return f'{v[0]} · {v[1]}。'+(v[3] if v[3] else f'该配置得分 {v[2]}。')
    if k==99:return f'{v[0]}记载，{v[1]} {v[2]} 条。'
    if k==100:return f'{v[0]}中，{v[1]}的披露值为 {as_text(v[2])}。'
    if k==103:return f'{v[0]}覆盖 {v[3]} 人，{v[1]}人数为 {v[2]}，跨样本身份关联标识为{as_text(v[4])}。'
    if k==104:return f'{v[0]}第 {v[1]} 页，项目{v[2]}日期为 {v[3]}。' if v[-1] else '项目首页仅提供摘要，完整日期见实施和审计两份附件。'
    if k==105:return f'{v[0]} · {v[1]} {v[2]} 页每分钟。'
    if k==106:return f'{v[0]}采用{v[2]}复杂度文档，吞吐为每分钟 {v[1]} 页。'
    if k==107:return f'{v[0]}给出{v[1]}人数 {v[2]} 人，属于{v[3]}。'
    if k==108:return f'{v[0]}记录相差 {v[1]} 个百分点，组间差异控制为{as_text(v[2])}。'
    if k==110:return f'型号 {ident} 续航 {v[0]} 小时，实测延迟 {v[1]} 毫秒，报价 {v[2]} 元。'
    if k==113:return f'{ident} 线改造初始投入 {v[0]} 元，每月可节约 {v[1]} 元。'
    if k==115:return f'在{v[2]}访谈中，{v[0]}的统计为 {v[1]} 人。'
    if k==116:return f'{v[0]}公司提供演示 {v[1]} 份、试点证明 {v[2]} 份、已签付费合同 {v[3]} 份。'
    if k==117:return f'{v[0]}披露的样本标识为 {v[1]}，结果为{v[2]}。'
    if k==118:return f'{v[0]}记载{v[1]}为 {as_text(v[2])}。'
    return None

def pages(doc):
    k=int(doc['seed_id'][2:])
    result=[]
    for i,row in doc['sources'].items():
        statement=paragraphs(k,i,row)
        if statement is None:
            statement='记录 '+i+'。'+'。'.join(f'{col}为 {as_text(value)}' for col,value in zip(doc['columns'],row))+'。'
        result.append(dict(id=i,anchor='sources.html#'+quote(i,safe=''),text=statement,
                           related=LINKS.get(k,{}).get(i,[])))
    return result

def source_html(doc,articles):
    esc=html.escape
    body=[]
    for entry in articles:
        link=' '.join(f'<a href="#{quote(k,safe="")}">{esc(k)}</a>' for k in entry['related'])
        link=('<nav>关联资料　'+link+'</nav>') if link else ''
        row=doc['sources'][entry['id']]
        fields=''.join('<div><dt>'+esc(col)+'</dt><dd>'+esc(as_text(value))+'</dd></div>' for col,value in zip(doc['columns'],row))
        body.append('<article id="'+esc(entry['id'])+'"><h2>'+esc(entry['id'])+'</h2><p>'+esc(entry['text'])+'</p><dl>'+fields+'</dl>'+link+'</article>')
    return ('''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>离线证据册</title>
<style>body{font:16px/1.7 system-ui,sans-serif;color:#193d3b;background:#f7f8f5;max-width:48rem;margin:auto;padding:4vh 5vw}small{color:#50726c}article{margin:1.35rem auto;background:white;border:1px solid #d0dcd7;border-radius:10px;padding:1rem 1.4rem;scroll-margin:2rem}article:target{border-color:#b56e31;background:#fff7e5}h2{font-size:20px;margin:0}dl{display:flex;gap:1.4rem;flex-wrap:wrap}dt,nav{font-size:13px;color:#58736d}dd{margin:0}pre,dd{overflow-wrap:anywhere;white-space:pre-wrap}a{color:#1e615d;padding:.3rem}</style>
<main><small>StarDiveBench　/　离线证据册　/　'''+esc(doc['seed_id'])+'</small><h1>任务资料</h1>'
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
