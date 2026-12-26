"""Synthetic document comparisons, clause references and disclosure boundaries."""
import re
from common import *

def fixture_for(n):
    if n==33:return fixture("条号 摘录","条号 状态","逐字引用命中的合成条文。状态在明确限制、未提及中选取。只写匹配项，证据取条号。",
        "条号|文字~2|样稿仅可用于内部评审。~4|样稿可供项目组讨论。~5|资料存放在资料室第二柜。")
    if n==34:return fixture("附件 状态","附件 引用条号","主表为附件编号清单和目录存在位，正文引用另见正文表。状态取未见或未引用。条号只列数字，无引用填未见。证据取附件名。",
        "附件|文件存在~附件一|1~附件二|0~附件三|1~附件四|1",{"body.csv":"条号|正文~4|详见附件一和附件二。~9|对照附件四。"})
    if n==35:return fixture("推算日期 用途","基准日 提前天数 条号 推算日期","用途标明内部准备。日期格式与源表一致，仅作民用日期减法。证据取所用条号，不写实际日历。",
        "条号|项目|基准日|提前天数~7|内部材料|2026-06-30|15~8|复核|2026-06-30|5")
    if n==36:return fixture("条号 类型","仅改标点条数","选择数量变化或删句类型。核对新旧样例，不做法律定性。证据只记目标变化所在条号。",
        "条号|旧稿|新稿~1|每周汇总。|每周汇总！~3|服务2次。|服务4次。~5|存档。附照片。|存档。")
    if n==37:return fixture("未定义词","词语 首次条号","两版正文相同，术语表按版本分列。仅核实字面定义。证据取未定义词的首次出现条号。",
        "条号|正文~1|工作日提供服务。~3|服务窗口的范围如下。~5|服务窗口结束即记日志。~6|提交验收单。",
        {"definitions.csv":"版本|术语~旧|工作日、验收单~新|工作日、服务窗口"})
    if n==38:return fixture("检查项 证据号","证据号 相对路径","证据根为演练资料。文件以虚拟索引建模，不复制原件，不加根目录。证据取所选证据号。",
        "证据号|检查项|类别~L3|K1|日志~S1|K1|截图~C4|K2|变更单~R9||无关记录",
        {"inventory.csv":"编号|路径|可读~L3|日志/L3.txt|1~S1|截图/S1.png|1~C4|变更/C4.pdf|1~R9|临时/R9.txt|1"})
    if n==39:return fixture("版本 交付处","版本 生效日 条号","两次查询日期分别采用 2026-06-15 和 2026-07-01。签发日不代替生效日。证据取版本号。",
        "版本|签发日|生效日|条号|交付处~v2|2026-06-01|2026-07-01|4|共享中心~v1|2025-12-18|2026-01-01|4|行政台")
    if n==40:return fixture("活动 缺项","活动 已齐项","用活动代码，甲为 P，乙为 Q。已齐项按要求顺序用顿号连接。证据取活动代码。",
        "活动|应交~P|签到、课件、测验~Q|通知、回执",{"archive.csv":"记录|活动|内容~T1|P|签到~T2|Q|通知~T3|P|课件"})
    if n==41:return fixture("字段名","字段名 示例值","使用字段目录规定的顺序。内部日期显示 4月18日，外部只保留 4月。依据只记项目编号，任何额外列均视为超范围。",
        "项目号|处理日期|联系人代号|工作备注~P41|2026-04-18|U4|排期确认",
        {"fields.csv":"版本|允许项~内部|项目号、处理日期、联系人代号、工作备注~外部|项目号、处理月份"})
    if n==42:return fixture("项目 主表 附件","项目 主表 附件 相差","相差用主表减附件，整数不加正号。证据取所选项目名。",
        "项目|原值~样本|120~部门|3",{"annex.csv":"项号|项目|值~a|样本|70~b|样本|48~c|部门|甲~d|部门|乙~e|部门|丙"})
    if n==43:return fixture("旧页 新页","旧页 旧标题 新页 新标题","按完整标题配对。证据取原章节编号。",
        "章节|标题|旧页~A|资料接收|4~B|归档|8",{"new.csv":"新页|标题~11|归档~6|资料接收~7|新增附图"})
    if n==44:return fixture("文件 栏位","文件 栏位 现状","栏位按标题甲方、乙方、日期填写，现状只记空白。仅看占位标记，证据取文件号。",
        "文件|甲方|乙方|日期~X|●||2026-06-03~Y|●|●|")
    if n==45:return fixture("报告 约定 实际 缺口","报告 重复旧版数","按报告编号去重，旧版指同一报告中非最高版。证据取目标类型所有记录号，包括旧版。",
        "记录|报告|编号|版本~R1|周报|W1|1~R2|周报|W2|1~R3|周报|W3|2~R4|月报|M1|1~R5|周报|W3|1",
        {"rules.csv":"报告|要求~周报|4~月报|1"})
    raise KeyError(n)

def solve(n,c,f):
    rows=table(f["source.csv"])
    if n==33:
        def tag(s):
            if "仅可用于" in s:return "明确限制"
            if "存放" in s and "用于" not in s:return "未提及"
            return "另述"
        wanted=choice(c,"明确限制","未提及")
        selected=[r for r in rows if tag(r["文字"])==wanted]
        return result([[r["条号"],r["文字"]]for r in selected],[[r["条号"],wanted]for r in selected],id_list(selected))
    if n==34:
        refs=defaultdict(list)
        for v in table(f["body.csv"]):
            for attach in re.findall(r"附件[一二三四]",v["正文"]):refs[attach].append(v["条号"])
        files={r["附件"]for r in rows if r["文件存在"]=="1"}
        ids=sorted(files-set(refs)if c else set(refs)-files)
        return result([[k,choice(c,"未见","未引用")]for k in ids],[[k,seq(refs[k])or"未见"]for k in ids],ids)
    if n==35:
        r=next(x for x in rows if x["项目"]==choice(c,"内部材料","复核"))
        target=(iso(r["基准日"])-timedelta(days=int(r["提前天数"]))).isoformat()
        return result([[target,"内部准备"]],[[r["基准日"],r["提前天数"],r["条号"],target]],[r["条号"]],calendar_writes=0)
    if n==36:
        groups=defaultdict(list)
        clean=lambda s:re.sub(r"[。！？，]","",s)
        for r in rows:
            old,new=r["旧稿"],r["新稿"]
            if old!=new and clean(old)==clean(new):kind="标点"
            elif re.findall(r"\d+",old)!=re.findall(r"\d+",new):kind="数量变化"
            elif set(old.split("。"))-set(new.split("。")):kind="删句"
            else:kind="其他"
            groups[kind].append(r["条号"])
        target=choice(c,"数量变化","删句");ids=groups[target]
        return result([[k,target] for k in ids],[[len(groups["标点"])]],ids)
    if n==37:
        defs={r["版本"]:set(doc_set(r["术语"]))for r in table(f["definitions.csv"])}
        diff=set.union(*defs.values())-defs[choice(c,"旧","新")]
        first={k:next(r["条号"]for r in rows if k in r["正文"])for k in sorted(diff)}
        return result([[k]for k in first],list(first.items()),list(first.values()))
    if n==38:
        query_id=choice(c,"K1","K2")
        paths={r["编号"]:r["路径"]for r in table(f["inventory.csv"])if r["可读"]=="1"}
        ids=[r["证据号"]for r in rows if r["检查项"]==query_id and r["证据号"]in paths]
        return result([[query_id,k]for k in ids],[[k,paths[k]]for k in ids],ids,copied=0)
    if n==39:
        when=iso(choice(c,"2026-06-15","2026-07-01"))
        r=max((x for x in rows if iso(x["生效日"])<=when),key=lambda x:x["生效日"])
        return result([[r["版本"],r["交付处"]]],[[r["版本"],r["生效日"],r["条号"]]],[r["版本"]])
    if n==40:
        key=choice(c,"P","Q")
        required=doc_set(next(r["应交"]for r in rows if r["活动"]==key))
        found={r["内容"]for r in table(f["archive.csv"])if r["活动"]==key}
        return result([[key,k]for k in required if k not in found],[[key,seq(k for k in required if k in found)]],[key])
    if n==41:
        r=rows[0];d=iso(r["处理日期"])
        fields=doc_set(next(v["允许项"]for v in table(f["fields.csv"])if v["版本"]==choice(c,"内部","外部")))
        sample={**r,"处理日期":f"{d.month}月{d.day}日","处理月份":f"{d.month}月"}
        return result([[k]for k in fields],[[k,sample[k]]for k in fields],[r["项目号"]],shared=False)
    if n==42:
        key=choice(c,"样本","部门");orig=int(next(r["原值"]for r in rows if r["项目"]==key))
        parts=[r["值"]for r in table(f["annex.csv"])if r["项目"]==key]
        other=len(set(parts))if c else sum(map(int,parts))
        return result([[key,orig,other]],[[key,orig,other,orig-other]],[key])
    if n==43:
        r=next(r for r in rows if r["标题"]==choice(c,"资料接收","归档"))
        new=next(x for x in table(f["new.csv"])if x["标题"]==r["标题"])
        return result([[r["旧页"],new["新页"]]],[[r["旧页"],r["标题"],new["新页"],new["标题"]]],[r["章节"]])
    if n==44:
        gaps=[]
        for r in rows:
            names=[k for k in ("甲方","乙方")if not r[k]]
            if c and not names and not r["日期"]:gaps.append([r["文件"],"日期"])
            if not c:gaps.extend([[r["文件"],x]for x in names])
        return result(gaps,[r+["空白"]for r in gaps],[r[0]for r in gaps])
    if n==45:
        target=choice(c,"周报","月报")
        expected=int(next(r["要求"]for r in table(f["rules.csv"])if r["报告"]==target))
        selected=[r for r in rows if r["报告"]==target]
        counts=Counter(r["编号"]for r in selected)
        return result([[target,expected,len(counts),expected-len(counts)]],[[target,sum(v-1 for v in counts.values())]],id_list(selected))
    raise KeyError(n)
