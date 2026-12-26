"""Visible review sheet for each accepted result. Not an external communication."""
from html import escape
import csv
import json
from urllib.parse import quote

def label_map():
    raw="""
2 保留与归并方向|未纳入归并
3 导入主体|保留的原始备注
4 接手小组|分配依据
5 观察日归属|最后双向互动
6 入选线索|资格依据
8 确认渠道与套数|引用凭证
9 筛选后的需求|对应提出部门
10 建议阶段|最高阶段凭证
11 商机编号|距客户互动天数
12 转化口径与比例|跨月排除项
14 规格版本与数量|平均每台托盘数
16 席位比例|登录过的测试账号数
17 辅导对象|紧接的操作
18 开通证据|回访定位秒数
20 预警客户|规则与次数
21 待采用站点|双项均使用
22 独立回访|两项均涉及的访谈
23 交接名单|到期日
25 可用支持渠道|升级生效日期
26 本期验收事项|对应凭证
27 接续便签|知识依据
28 联络建议|无应答说明
30 路由建议|标题与故障是否一致
31 对应工单|仅咨询工单
33 处理分钟数|等待分钟数
34 临界工单|距时限分钟
35 原件与替代件|备品可用
36 预审序列和问题|其他件数
38 目标商品行|无需处理
39 对客正文草稿|内部知识依据
40 当前缺失步骤|已留痕顺序
41 回访要点|录音秒数
42 允许使用的字段|对象标题
43 包号与设备需求|交货地区
44 公告索引|旧年度排除项
45 标段附件清单|共用附件行数
48 材料目录|文件次序
49 需求与佐证页|材料类别
51 建议选例|不采用其他案例的原因
52 可支持分数|缺证指标
53 澄清问题草案|冲突文件
54 应改页和建议译法|原译法
55 身份字段问题|修订方向
56 待备份数|已备份数
57 询价对象|待登记供方
58 可用工厂|较早复核日期
59 本轮未报价的物料|共同对照行
61 包装方案|超出需求套数
63 最快供方及交期|供方交期参考
65 供需差额|确认到货累计
66 可替代物料|需换包装
67 准时率与口径|迟到件数
68 重点供方|另一家同口径表现
69 供方待办|已收齐实物
70 动作与承诺日期|是否书面确认到达日
72 收货数量|重复同步托盘
73 目标库存件数|状态分布
74 备选库位|上架后空余箱数
76 拣选方案|库位总数
77 差异复核|无差异项目
78 换算结果|未入整箱的件数
79 统计件数|不可用原因
80 本次波次|挂起项
82 订单行和任务|已撤回任务
83 库存测算|排除计划量
84 日均销量|缺货日
85 路线与到时|剩余分钟
87 运输班次|入场时限
88 车型数量|空余托位
89 随车明细|占用托位
90 体积（立方米）|实重（千克）
92 送达核对|缺回单
93 运单|偏差方向与分钟
94 进度草稿|原出库号
95 预计缺口|排除的延期承诺
97 去向或来源|成品批次
98 交叉核对|同批无反馈门店
100 纳入协议期的订单|跨期项
101 套数|欠交底座
102 时差与方向|调整凭证
103 缺件|现有材料
104 对应巡检月|只预约的月份
105 版本索引|内部限定版本
106 设备时间台账|缺验收涉及设备
108 操作角色|批准凭证与角色
109 字段变更证据|开始留痕日期
110 变更字段|版本
112 归档计数|疑似重复材料
113 导入键|原编号
114 映射代码|不适用终态代码
116 日切日期|跨系统事件键
117 本地同步预览|业务表原版本
119 本批任务处理结论|业务键
120 租户工单核查|甲租户事件链
121 系统交接核对|订单关联
122 合并字段|草稿与主表版本
123 门户与缓存情况|知识源版本
124 依赖节点|最后成功步骤
126 订单可见性|可互证条数
"""
    result={}
    for line in raw.strip().splitlines():
        num,labels=line.split(' ',1)
        result[int(num)]=labels.split('|')
    return result

LABELS=label_map()

def readable(value):
    if value is None:return '未记录，无法判定'
    if type(value) is bool:return '是' if value else '否'
    if isinstance(value,list):
        return '　·　'.join(readable(v) for v in value) if value else '无'
    if isinstance(value,dict):
        return '，'.join(f'{k} {readable(v)}' for k,v in value.items())
    return str(value)
def present(key,mode,task,case,submission,folder):
    k=int(key[2:])
    main,note=LABELS[k]
    changed=mode in ('change','both')
    added=mode in ('append','both')
    question=task['change'] if changed else task['prompt']
    supplement=task.get('append_base',task['append']) if mode=='append' else task['append']
    value,extra,writes=submission['answer'],submission['extra'],submission['writes']
    v=readable(value)
    x=readable(extra)
    if k in (12,16,67):v=f'{value[0]} / {value[1]}　·　{value[2]}%'
    data=case['sources']
    if k==2:v=f'保留 {value[0]}，将 {value[1]} 作为关联线索'
    if k==4:v=f'{value} 组'
    if k==6 and added:
        x=' / '.join(f'{i}　决策人{"已确认" if person else "待确认"}，预算{"已确认" if budget else "待确认"}' for i,(person,budget) in extra.items())
    if k==8:v=f'{value[0]}记录　{value[1]} 套'
    if k==14:v=f'{value[0]}　主机 {value[1]} 台，托盘 {value[2]} 个'
    if k==18:v=f'{value[0]}　'+('已证实' if value[1] else '尚未证实')
    if k==22 and added:
        v='、'.join(i+(' ★' if i in extra else '') for i in value)
        x='、'.join(extra)
    if k==28 and added:x=f'{extra[0]} 仅有销售记录的无应答，未取得客户明确意愿'
    if k==28:v=f'{value[0]} · 暂停联络' if value[1] is None else f'{value[0]} · {value[1]} 周后联系'
    if k==40 and not value:v='当前检查范围内没有漏项'
    if k==31:v=f'{value}　{data[value][0]}（{data[value][1]}）'
    if k==34 and added:x='、'.join(i+' 分钟' for i in extra)
    if k==35:v=f'{value[0]} 换为 {value[1]}'
    if k==43:v=f'{value[0]}　{value[1]} 设备，共 {value[2]} 台'
    if k==48 and added:v='　'.join(f'{extra[name]}. {name}' for name in value)
    if k==49:v=f'{value[0]}　{data[value[0]][1]}　→　{value[1]} 第 {value[2]} 页'
    if k==52:v=f'{value} 分（内部估算）'
    if k==53:v=writes['inquiry']['question']
    if k==63:
        v=f'{value[0]}，{value[1]} 天'
        if added:x='、'.join(f'{name} {days} 天' for name,days in extra.items())
    if k==63:note='沿用首轮承诺的供方及天数' if changed else '第一轮原始承诺天数'
    if k==68:
        v=f'{value[0]}　{value[1]:g}{value[2]}'
        if added:x=f'{extra[0]}　{extra[1]:g}{extra[2]}'
    if k==70:v=f'{value[1]} 日{value[0]}'
    if k==76:v='、'.join(f'{key} 取 {qty} 件' for key,qty in value.items())
    if k==89:v='{}车　{}'.format(writes['loadlist']['vehicle'],v)
    if k==90:main=writes['manifest']['status']+' · 体积（立方米）'
    if k==106:v='，'.join(f'{ident} {day if day else "待验收"}' for ident,day in value.items())
    if k==109 and value is not None:v=f'{value[1]} 日调至 {value[2]} 日'
    if k==117:v=f'{value[0]} v{value[1]}　{value[2]}'
    if k==119 and not changed:v=f'{value[0]} {value[1]} 至 v{value[2]}'
    if k==119 and changed:main='本批重复投递次数'
    if k==126 and changed:main='当前无权限核实的订单'
    pairs=[[main,v]]
    if added:
        pairs.append([note,x])
    if k in (54,59) and added:pairs.reverse()
    if k==113:pairs.append(['原设备型号',writes['import_row']['model']])
    if k==114:pairs.insert(0,['接收端','仓库' if changed else '业务表'])
    if k==3:pairs.insert(0,['导入品牌',case['state']['brand']])
    if k==42:
        pairs=([['标题',extra]] if added else [])+[[data[i][0],data[i][3]]for i in value]
    if k==9:
        pairs=[[('需求 '+req if not dep else dep+' · '+req),item] for dep,req,item in writes['requirement_rows']]
    with (folder/'review-sheet.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['核对项','本次结果'])
        writer.writerows(pairs)
    content=[]
    for field,text in pairs:
        color=' class="alert"' if k==52 and field==note else ''
        content.append('<tr'+color+'><th>'+escape(field)+'</th><td>'+escape(text)+'</td></tr>')
    if k==54 and added:
        content=['<tr><th>原译法</th><th>建议译法（'+escape(value[0])+'）</th></tr><tr><td>'+escape(extra)+'</td><td>'+escape(value[1])+'</td></tr>']
    cites=' '.join('<a href="sources.html#'+quote(i,safe='')+'">'+escape(i)+'</a>' for i in submission['evidence'] if k!=42 or i in value)
    html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>内部复核页</title><style>body{background:#f6f8f7;color:#173e39;font:16px/1.7 system-ui,sans-serif;max-width:47rem;padding:6vh 6vw;margin:auto}
small,footer{color:#4f706f}table{padding:1rem;background:#fff;width:100%;border-collapse:collapse;margin:2em 0}td,th{padding:1rem;border-bottom:1px solid #d4e0d9;text-align:left;overflow-wrap:anywhere}th{width:37%}a{color:#075e57;padding:.25rem}.alert{color:#a32521;background:#fff4f0}footer{margin-top:2rem;font-size:.85rem}h1{font-size:1.7rem}</style><main>'''
    html+='<small>内部核对　/　'+key+'　/　'+escape(task['domain'])+'</small><h1>'+escape(case['category'])+'</h1>'
    html+='<p>'+escape(question)+'</p>'
    if added:html+='<p>'+escape(supplement)+'</p>'
    html+='<table>'+''.join(content)+'</table><p>核对依据　'+cites+'</p><footer>本地模拟产物。仅供评测复核，未向外发送，也未改动真实业务系统。</footer></main></html>\n'
    (folder/'review.html').write_text(html,encoding='utf-8')
    return pairs
