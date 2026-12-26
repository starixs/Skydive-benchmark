"""Synthetic amounts, independent joins, period selectors and eligibility arithmetic."""
from common import *

def fixture_for(n):
    if n==3:return fixture("申请一 申请二","申请号 票号 标记","每个疑点组一行，组内按申请编号排序。补充明细的标记统一写疑点。证据取命中组的申请编号。",
        "申请号|票号|日期|商家|金额~B1|F11|03-01|甲铺|25~B2|F11|03-01|甲铺|25~B3|F13|03-02|乙铺|18~B4|F14|03-02|乙铺|18")
    if n==4:return fixture("交易号 金额","一致金额","方向按本次要求判断，只列单边出现的记录。证据列所选交易号。对账表只读，未登记金额用空值表示。",
        "交易号|银行|账簿~A|200|200~B|340|340~C|80|~D||70")
    if n==5:return fixture("订单 到账 尚差","流水 金额","先按订单核对到账合计。明细按原流水顺序，证据列所选订单编号。",
        "订单|应收~J1|300~J2|250",{"payments.csv":"流水|订单|金额~F1|J1|100~F2|J2|80~F3|J1|200~F4|J2|150"})
    if n==6:return fixture("行程 缺件","已有文件","附件格式只表示文件索引，不附实际个人票据。按原文件顺序列明细。证据取行程名。",
        "行程|应有~甲|机票、酒店发票、登机凭证~乙|车票、行程单、酒店发票",
        {"attached.csv":"文件|行程|类别~甲机票.pdf|甲|机票~甲酒店.pdf|甲|酒店发票~乙车票.pdf|乙|车票~乙行程.pdf|乙|行程单"})
    if n==7:return fixture("科目 小计","费用号 金额 状态","映射缺失时状态写待归类。证据仅取纳入所选科目合计的行号。",
        "费用号|类型|元~X1|地铁|18~X2|出租车|42~X3|打印|25~X4|装订|15~X5|临时费|8",
        {"map.csv":"类型|科目~地铁|交通~出租车|交通~打印|办公~装订|办公"})
    if n==8:return fixture("口径 合计","申请号","口径用开票或提交。证据只取选中行。明细保持原顺序。",
        "申请号|开票|提交|金额~A|2026-03-12|2026-04-01|120~B|2026-04-10|2026-04-11|90~C|2026-04-25|2026-05-03|50")
    if n==9:return fixture("币种 小计","记录 币种 金额","币种用代码。金额均保留两位小数。证据取参与合计的费用编号。",
        "记录|币种|元~U1|USD|12.50~U2|USD|7.50~E1|EUR|18.00~C1|CNY|40.00")
    if n==10:return fixture("凭证 类型 数值","原行号 检查字段","类型为借贷差或缺附件，数值分别指借减贷或现有附件数。检查字段用借、贷或附件数。行号从首条数据算起。证据取凭证号。",
        "凭证|借|贷|附件数~P11|100|100|1~P12|80|75|1~P13|60|60|0")
    if n==11:return fixture("部门 执行率","剩余 未入账计入","执行率按整数百分比。未入账计入填是或否。证据只记选择的部门。",
        "部门|额度|已发生~行政|1000|760~培训|500|350",{"pending.csv":"编号|金额~U1|50"})
    if n==12:return fixture("编号 金额","合计 临界编号 临界天数","主表每行一笔并保持原序，明细将合计和被排除的临界项列在同一行。证据只取纳入的编号。",
        "编号|天数|金额~A|15|10~B|30|20~C|31|30~D|60|40~E|61|50")
    if n==13:return fixture("影响 金额","数量影响 单价影响 总额变化","第一列写用量或单价。按旧价计算用量影响，按新量计算单价影响。证据取两个月份。",
        "月份|数量|单价~上月|10|8~本月|12|9")
    if n==14:return fixture("编号 金额","总体数 抽中数 合计","按入选顺序列出抽样行。等距抽样从第一条开始每次向下三条。证据取抽中编号。",
        "编号|金额~A|10~B|60~C|30~D|20~E|80~F|40")
    if n==15:return fixture("项目 记录 约定 差额","结算月份 条号","项目写频次或耗材。耗材已包含时另列费用的约定值为 0。差额为实际减约定，格式为带正负号的整数。证据取月份。",
        "月份|频次|耗材~四月|3|0~五月|4|35",{"contract.csv":"条号|项目|约定~3|频次|4~5|耗材|0"})
    raise KeyError(n)

def solve(n,c,f):
    rows=table(f["source.csv"])
    if n==3:
        pairs=[]
        for i,r in enumerate(rows):
            for s in rows[i+1:]:
                same_flow=all(r[k]==s[k]for k in ["日期","商家","金额"])
                if (r["票号"]!=s["票号"]and same_flow)if c else(r["票号"]==s["票号"]):pairs.append((r,s))
        ids=[v["申请号"] for pair in pairs for v in pair]
        return result([id_list(pair)for pair in pairs],[[v["申请号"],v["票号"],"疑点"]for pair in pairs for v in pair],ids)
    if n==4:
        left,right=("账簿","银行")if c else("银行","账簿")
        selected=[[r["交易号"],r[left]]for r in rows if r[left] and not r[right]]
        total=sum(int(r[left]) for r in rows if r[left]and r[left]==r[right])
        return result(selected,[[total]],[r[0]for r in selected])
    if n==5:
        pay=table(f["payments.csv"])
        by_order=query({"orders":rows,"receipts":pay},"SELECT o.订单,sum(r.金额),o.应收-sum(r.金额) FROM orders o JOIN receipts r USING(订单) GROUP BY o.订单 HAVING count(*)>1 ORDER BY 1")
        lines=[r for r in by_order if (r[2]>0 if c else r[2]==0)]
        ids=[r[0]for r in lines]
        return result(lines,[[r["流水"],r["金额"]]for r in pay if r["订单"]in ids],ids)
    if n==6:
        k=choice(c,"甲","乙")
        actual=[r for r in table(f["attached.csv"])if r["行程"]==k];present={r["类别"]for r in actual}
        missing=[v for v in doc_set(next(r["应有"]for r in rows if r["行程"]==k))if v not in present]
        return result([[k,x]for x in missing],[[v["文件"]]for v in actual],[k])
    if n==7:
        cat=choice(c,"交通","办公");mapping={r["类型"]:r["科目"]for r in table(f["map.csv"])}
        used=[r for r in rows if mapping.get(r["类型"])==cat]
        pending=[[r["费用号"],r["元"],"待归类"]for r in rows if r["类型"]not in mapping]
        return result([[cat,sum(int(r["元"])for r in used)]],pending,id_list(used))
    if n==8:
        kind=choice(c,"开票","提交")
        selected=[r for r in rows if iso(r[kind]).month==4];ids=id_list(selected)
        return result([[kind,sum(int(r["金额"])for r in selected)]],[[k]for k in ids],ids)
    if n==9:
        code=choice(c,"USD","EUR")
        selected=[r for r in rows if r["币种"]==code]
        return result([[code,money(sum(Decimal(r["元"])for r in selected))]],[[r["记录"],code,money(r["元"])]for r in selected],id_list(selected))
    if n==10:
        selected=[];details=[]
        for i,r in enumerate(rows,1):
            amount=int(r["附件数"])if c else int(r["借"])-int(r["贷"])
            if (amount==0 if c else amount!=0):
                selected.append([r["凭证"],choice(c,"借贷差","缺附件"),amount])
                details.append([i,choice(c,"借、贷","附件数")])
        return result(selected,details,[v[0]for v in selected])
    if n==11:
        r=rows[int(c)];x=int(r["已发生"]);limit=int(r["额度"])
        return result([[r["部门"],pct(x,limit,0)]],[[limit-x,"否"]],[r["部门"]])
    if n==12:
        cut=60 if c else 30
        included=[r for r in rows if int(r["天数"])>cut];border=next(r["编号"]for r in rows if int(r["天数"])==cut)
        return result([[r["编号"],r["金额"]]for r in included],[[sum(int(r["金额"])for r in included),border,cut]],id_list(included))
    if n==13:
        (q1,p1),(q2,p2)=[(int(r["数量"]),int(r["单价"]))for r in rows]
        qty=(q2-q1)*p1;price=(p2-p1)*q2;delta=q2*p2-q1*p1
        need(qty+price==delta)
        return result([[choice(c,"用量","单价"),choice(c,qty,price)]],[[qty,price,delta]],id_list(rows))
    if n==14:
        selected=rows[::3]if c else sorted(rows,key=lambda r:-int(r["金额"]))[:2]
        return result([[r["编号"],r["金额"]]for r in selected],[[len(rows),len(selected),sum(int(r["金额"])for r in selected)]],id_list(selected))
    if n==15:
        key=choice(c,"频次","耗材");r=rows[int(c)]
        clause=next(v for v in table(f["contract.csv"])if v["项目"]==key)
        return result([[key,r[key],clause["约定"],signed(int(r[key])-int(clause["约定"]))]],[[r["月份"],clause["条号"]]],[r["月份"]])
    raise KeyError(n)
