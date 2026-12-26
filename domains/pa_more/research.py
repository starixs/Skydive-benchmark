"""Reconstruct the requested answers from frozen facts and trace them to source IDs."""
from decimal import Decimal,ROUND_HALF_UP
from statistics import mean,median
from collections import defaultdict
from personal import minutes

def research(k,r,s,c,a,columns):
    need=set(r)
    def match(condition):
        ids=[i for i,v in r.items() if condition(v)]
        if len(ids)!=1:raise ValueError('未能唯一定位来源')
        return ids[0]
    def add_if(*evidence):return set(evidence) if a else set()
    if k==62:
        col=0 if c else 1
        out=[i for i,v in r.items() if v[col]>s['requested_at']]
        extra=[r[i][col] for i in out]
    elif k==63:
        remaining={i:minutes(v[2])-minutes(s['now'])-v[1 if c else 0] for i,v in r.items()}
        out=next(i for i,n in remaining.items() if n>=0)
        extra=remaining[out]
    elif k==64:
        out_id=match(lambda v:v[1]==s['year'] and v[2]==('参展商' if c else '观众'))
        out,extra,need=r[out_id][4],out_id,{out_id}
    elif k==65:
        extra=match(lambda v:v[0]=='研究生院' and v[2]==('秋季' if c else '春季'))
        out,need=r[extra][3:],{extra}
    elif k==66:
        source=match(lambda v:v[0]=='项目索引' and v[1]=='P9')
        organizer=r[source][-1]
        page=match(lambda v:v[1]==organizer and v[2]==('实际结项' if c else '启动'))
        out,extra,need=r[page][-1],[organizer,page],{source,page}
    elif k==67:
        extra=match(lambda v:v[0]=='正式索引' and v[1]==('预览' if c else '稳定'))
        out,need=r[extra][-1],{extra}
    elif k==68:
        due='04-16' if c else '04-10'
        need={i for i,v in r.items() if v[0]=='馆方'}
        data=[r[i] for i in need]
        out=max((v for v in data if v[2]<=due),key=lambda v:v[2])[3]
        extra=max(v[2] for v in data)
    elif k==70:
        row=match(lambda v:v[0]==('复核' if c else '最终'))
        baseline=match(lambda v:v[0]=='初赛')
        need={row}|add_if(baseline)
        out,extra=r[row][2],r[baseline][2]-r[row][2]
    elif k==71:
        content=[v[-1] for v in r.values()]
        if c:
            import re
            trial=re.search(r'试用(\d+)天',''.join(content))
            out=int(trial.group(1)) if trial else None
        else:
            out=False if any('键盘版仅离线' in t for t in content) else None
        extra=list(r)
    elif k==72:
        current=match(lambda v:v[0]==s['year']-(2 if c else 1))
        previous=match(lambda v:v[0]==2023)
        out,extra,need=r[current],r[previous],{current}|add_if(previous)
    elif k==74:
        alias=match(lambda v:v[0]=='桥梁旧名表' and v[1]=='盐桥')
        detail=match(lambda v:v[1]==r[alias][3] and v[2]==('施工' if c else '设计'))
        company=match(lambda v:v[0]=='机构年鉴' and v[1]==r[detail][3])
        out,extra,need=[r[company][1],r[company][3]],r[company][4],{alias,detail,company}
    elif k==75:
        def chain(role):
            person=match(lambda v:v[2]==role)
            initial=match(lambda v:v[1]==r[person][3] and v[2]=='首展')
            hall=match(lambda v:v[1]==r[initial][3] and v[0]=='场馆')
            return [r[hall][1],r[hall][3]],{person,initial,hall}
        original,old=chain('主策展')
        alternate,new=chain('联合策展')
        out=alternate if c else original
        need=old|new if a else new if c else old
        extra=abs(original[1]-alternate[1])
    elif k==77:
        out=match(lambda v:v==[2021 if c else 2019,'双语','木刻'])
        extra,need=r['D'][-1],{out}|add_if('D')
    elif k==78:
        extra=match(lambda v:v[:3]==['北馆',3 if c else 4,'见山'])
        out,need=[extra,r[extra][3]],{extra}
    elif k==79:
        article=match(lambda v:v[:3]==['短评','桥刊','周五' if c else '周三'])
        extra=r[article][-1]
        registry=match(lambda v:v[:3]==['笔名册','桥刊',extra])
        out,need=r[registry][-1],{article,registry}
    elif k==80:
        out=match(lambda v:v==['冬季','银色','弦木' if c else '树音'])
        extra,need=r[out],{out}
    elif k==81:
        trip=match(lambda v:v[1]==('回程' if c else '去程'))
        train=r[trip][2]
        notice=match(lambda v:v[0]=='站内公告' and v[2]==train)
        out=r[notice][3].zfill(2)
        extra,need=[train,out],{trip,notice}
    elif k==82:
        package=match(lambda v:v[0]==('小箱' if c else '大箱'))
        extra=r[package][1]*r[package][2]
        out,need=extra/1000,{package}
    elif k==83:
        spoken=sorted((i for i,v in r.items() if v[0]=='文字稿'),key=lambda i:r[i][1])
        selected=spoken[-1] if c else spoken[0]
        index=match(lambda v:v[:2]==['附件索引',r[selected][-1]])
        record=match(lambda v:v[:2]==['观测表',r[index][-1]])
        out,extra,need=r[record][1:],r[selected][1],{selected,index,record}
    elif k==84:
        entrance=match(lambda v:v[:3]==['新','入口','西' if c else '东'])
        extra=r[entrance][-1]
        end=match(lambda v:v[0]=='新' and v[2]==extra)
        if c and r[end][1]!='电梯':raise ValueError('无法确认电梯')
        out,need=r[end][-1],{entrance,end}
    elif k==85:
        values=[v[0] for v in r.values()]
        wrong=next((i for i,v in r.items() if v[0]<s['min_daily']),None)
        out=[mean(values)>=s['min_daily'],None,mean(values)] if c else [wrong is None,wrong,r[wrong][0] if wrong else None]
        extra=sum(values)
    elif k==86:
        people=defaultdict(set)
        for who,venue in r.values():people[who].add(venue)
        total=len(r) if c else len(people)
        out,extra=[total>=4,total],sorted(i for i,v in people.items() if len(v)==2)
    elif k==87:
        red,blue=map(sum,zip(*r.values()))
        extra=[int(i) for i,(x,y) in r.items() if x>y]
        out=len(extra) if c else [red>blue,red,blue]
    elif k==88:
        active={i for i,v in r.items() if v[0] or (c and v[2])}
        failures=sorted(set(r)-active)
        out,extra=[not failures,failures],[i for i,v in r.items() if i in active and v[1]]
    elif k==89:
        def quantity(v):
            return int(sum(Decimal(str(x)) for x in v[1:3]) * (10000 if v[3]=='万台' else 1))
        extra=quantity(r['F'])
        out=quantity(r['T'])-(extra if c else 0)
    elif k==91:
        values=list(r.values())
        extra=[100*failed/runs for failed,runs in values]
        out=mean(extra) if c else 100*sum(f for f,_ in values)/sum(n for _,n in values)
    elif k==92:
        extra=r['A'][1]
        mib=int(r['T'][1]*extra)
        out=[mib*r['B'][1],r['B'][-1]] if c else [mib,r['A'][-1]]
        need={'T','A','B'} if c else {'T','A'}
    elif k==93:
        out,extra=sorted(([m,n/d if c else n] for m,n,d in r.values()),key=lambda v:v[1],reverse=True)
    elif k==94:
        need={i for i,v in r.items() if not c or v[1]=='热'}
        values=[r[i][0] for i in need]
        out,extra=(median if c else mean)(values),len(values)
    elif k==95:
        extra=r['A'][1]+r['B'][1]
        out=extra-r['D'][1]-(r['E'][1] if c else 0)
        need=set(r) if c else {'A','B','D'}
    elif k==96:
        extra=max(0,(3 if c else 1)-1)
        out=sum(v[1]*(extra if v[2]=='次年起按年' else 1) for v in r.values())
    elif k==98:
        baseline=match(lambda v:v[1]=='完整')
        tested=match(lambda v:v[1]==('去重排' if c else '去检索'))
        method=match(lambda v:v[1]=='评测条件')
        out,extra=r[baseline][2]-r[tested][2],'显著性已证实' in r[method][3]
        need={baseline,tested}|add_if(method)
    elif k==99:
        article=match(lambda v:v[0]==('预印本表2' if c else '正式版表2'))
        erratum=match(lambda v:v[0]=='勘误')
        out,extra,need=r[article][-1],r[erratum][1:],{article}|add_if(erratum)
    elif k==100:
        published={v[1]:v[2] for v in r.values()}
        out=published.get('训练小时' if c else '设备数')
        extra=[bool(published.get(key)) for key in ['推理脚本','权重说明','完整训练流程']]
        if not c and not a:need={match(lambda v:v[1]=='设备数')}
    elif k==103:
        current=match(lambda v:v[1]==('使用' if c else '意愿'))
        facts=r[current]
        percent=100*facts[2]/facts[3]
        out,extra=[percent>=60,current,percent],all(v[4] for v in r.values())
        if not a:need={current}
    elif k==104:
        source=match(lambda v:v[2]==('验收' if c else '上线'))
        out,extra,need=r[source][-1],[source,r[source][1]],{source}
    elif k==105:
        source='T' if c else 'E'
        rule={'up to':'最多','at least':'至少','实测':'实测'}
        out=[rule[r[source][1]],r[source][2]]
        extra=[rule[r['E'][1]],r['Z'][1]]
        need={source}|add_if('E','Z')
    elif k==106:
        source=match(lambda v:v[0]==('实验室' if c else '客户现场'))
        out,extra=r[source][:2],[columns[i] for i in (0,2) if r['V'][i]!=r['P'][i]]
        if not a:need={source}
    elif k==107:
        source=match(lambda v:v[1]==('报名' if c else '到场') and v[-1]=='精确')
        approx=match(lambda v:v[-1]=='约数')
        out,extra,need=r[source][2],[r[approx][1],r[approx][3]],{source}|add_if(approx)
    elif k==108:
        source=match(lambda v:v[2]==(not c))
        other=next(i for i in r if i!=source)
        out,extra,need=[source,r[source][1]],[other,'试验内因果' if r[other][2] else '仅关联'],{source}|add_if(other)
    elif k==110:
        accepted=[i for i,v in r.items() if v[2]<=s['budget']]
        key=(min if c else max)(accepted,key=lambda i:r[i][1 if c else 0])
        out=[key,r[key][1 if c else 0]]
        extra=next(v[2]-s['budget'] for v in r.values() if v[2]>s['budget'])
    elif k==113:
        rankings=[[i,24*monthly-upfront if c else upfront/monthly] for i,(upfront,monthly) in r.items()]
        out,other=sorted(rankings,key=lambda v:v[1],reverse=c)
        extra=other+[24 if c else None]
    elif k==115:
        out=r['S'][1]-r['B'][1]+(0 if c else r['E'][1])
        extra=[r['N'][2],r['N'][2]=='全体用户随机样本']
    elif k==116:
        rank={i:next(level for level in (3,2,1) if v[level]) for i,v in r.items()}
        out=next(i for i,n in rank.items() if n==(2 if c else 3))
        extra={3:'付费',2:'试点',1:'演示'}[rank['A']]
    elif k==117:
        positive=[v for v in r.values() if v[2]=='正向']
        out=len(positive) if c else len({v[1] for v in positive})
        groups=defaultdict(list)
        for i,v in r.items():groups[v[1]].append(i)
        sample=next(i for i,v in groups.items() if len(v)>1)
        extra=[groups[sample],sample]
    elif k==118:
        source=match(lambda v:v[1]=='版本映射')
        page=r[source][2]['1.0' if c else '2.0']
        out,extra,need=r[page][2],[source,page],{source,page}
    else:raise ValueError('未实现的检索任务')
    return out,extra if a else None,{},need
