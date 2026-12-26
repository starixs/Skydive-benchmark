"""Reconcile CRM and customer-service facts from their current immutable sources."""
from collections import defaultdict
from datetime import datetime

def evaluate_service(k,r,s,c,a,cols):
    needed=set(r)
    patch={}
    def evidence(*nodes):return set(nodes) if a else set()
    def pick(test):
        valid=[i for i,v in r.items() if test(v)]
        if len(valid)!=1:raise ValueError('不能唯一定位')
        return valid[0]
    def artifact(name,field,addition):
        return {name:{field:out,addition:extra if a else None}}
    def minute(t):
        hr,m=map(int,t.split(':'))
        return hr*60+m
    if k==2:
        groups=defaultdict(list)
        for key,v in r.items():groups[tuple(v[:3])].append(key)
        pair=next(ids for ids in groups.values() if len(ids)>1)
        keep=(max if c else min)(pair,key=lambda i:r[i][4 if c else 3])
        out=[keep,next(i for i in pair if i!=keep)]
        extra=sorted(set(r)-set(pair))
        patch=artifact('merge','direction','excluded')
    elif k==3:
        out=pick(lambda v:v[2]==('小程序' if c else '品牌官网'))
        extra=s['memo']
        needed={out}
        patch={'owner':out}
    elif k==4:
        customer=s['lead']
        basis=pick(lambda v:v[0]=='补充确认') if c else customer
        extra=[r[customer][1],r[basis][2]]
        out=pick(lambda v:v[0]=='路由' and v[1:3]==extra)
        needed={customer,basis,out}
        patch=artifact('assignment','team','basis')
    elif k==5:
        asof=datetime.strptime('05-05' if c else '04-25','%m-%d')
        confirmed=max(datetime.strptime(v[0],'%m-%d') for v in r.values() if v[2] and datetime.strptime(v[0],'%m-%d')<=asof)
        out=s['owner'] if (asof-confirmed).days<=s['protection_days'] else '公共池'
        extra=confirmed.strftime('%m-%d')
    elif k==6:
        out=[i for i,(decision,budget) in r.items() if budget and decision==(not c)]
        extra={i:r[i] for i in out}
        patch=artifact('qualification','candidates','reasons')
    elif k==8:
        extra=pick(lambda v:v[1]==('试点确认' if c else '终稿'))
        out=[r[extra][0],r[extra][2]]
        needed={extra}
        patch=artifact('followup','result','source_id')
    elif k==9:
        out=[i for i,v in r.items() if v[0]!='销售' and (not c or v[2])]
        extra=[r[i][0] for i in out]
        patch={'requirement_rows':[[r[i][0] if a else None,i,r[i][1]] for i in out]}
    elif k==10:
        needed={i for i,v in r.items() if v[0]==s['active']}
        statuses={'演示':('已签收','已演示',1),'报价':('送达','已报价',2)}
        choices=[(statuses[v[1]][2],i,statuses[v[1]][1]) for i,v in r.items() if i in needed and v[2]==statuses[v[1]][0]]
        _,extra,out=max(choices)
        patch=artifact('suggestion','stage','evidence_id')
    elif k==11:
        out=[i for i,(elapsed,_,closed) in r.items() if not closed and (elapsed<=s['threshold_days'])==c]
        extra=[r[i][0] for i in out]
    elif k==12:
        cohort=[v for v in r.values() if v[0]=='本月' and (c or v[1])]
        won=sum(v[2] for v in cohort)
        out=[won,len(cohort),round(100*won/len(cohort),1)]
        extra=[i for i,v in r.items() if v[0]!='本月' and v[2]]
    elif k==14:
        source=max(r,key=lambda i:r[i][3]) if c else pick(lambda v:v[2])
        hosts,trays=r[source][:2]
        out=[source,hosts,trays]
        extra=trays/hosts
        patch=artifact('spec_preview','configuration','ratio')
    elif k==16:
        by_name={v[0]:i for i,v in r.items()}
        numerator,denominator=(by_name['业务活跃'],by_name['购买']) if c else (by_name['登录'],by_name['分配'])
        u,v=r[numerator][1],r[denominator][1]
        out=[u,v,round(100*u/v,1)]
        extra=r[by_name['登录']][1]-r[by_name['业务活跃']][1]
        needed={numerator,denominator}|evidence(by_name['登录'],by_name['业务活跃'])
    elif k==17:
        index=1 if c else 2
        out=[i for i,v in r.items() if v==[pos<index for pos in range(len(v))]]
        extra={i:cols[r[i].index(False)] for i in out}
        patch=artifact('coach','accounts','next_step')
    elif k==18:
        subject='首次登录' if c else '账号送达'
        record=pick(lambda v:v[0]=='回访' and v[1]==subject)
        system={i for i,v in r.items() if v[0]=='后台'}
        delivered=any(r[k][1]==subject and r[k][2] in ('已送达','成功') for k in system)
        out,extra=[subject,delivered],r[record][3]
        needed=system|{record}
        patch=artifact('acceptance','result','second')
    elif k==20:
        metric='严重未解' if c else '连降'
        counts={}
        for key,(visits,issues) in r.items():
            declines=0
            for before,after in zip(visits,visits[1:]):
                declines=(declines+1) if after<before else 0
            counts[key]=len(set(issues)) if c else declines
        out=[i for i,num in counts.items() if num>=s[metric]]
        extra=[metric,counts[out[0]]]
    elif k==21:
        ix=0 if c else 1
        out=[i for i,v in r.items() if v[ix] and not v[ix+2]]
        extra=[i for i,v in r.items() if all(v)]
    elif k==22:
        grouped=defaultdict(set)
        terms=['入口难找','夜间响应慢']
        for identifier,text in r.values():grouped[identifier].update(t for t in terms if t in text)
        out=[key for key,topics in grouped.items() if terms[int(c)] in topics]
        extra=[i for i in out if grouped[i]==set(terms)]
    elif k==23:
        now=datetime.strptime(s['as_of'],'%m-%d')
        candidates={i:v for i,v in r.items() if 0<(datetime.strptime(v[0],'%m-%d')-now).days<=s['window_days']}
        out=[i for i,v in candidates.items() if v[1]==c]
        extra=[r[i][0] for i in out]
    elif k==25:
        now=datetime.strptime(s['today'],'%m-%d')
        asof=now.replace(month=now.month+1,day=1).strftime('%m-%d') if c else s['today']
        applicable=max((row for row in r.values() if row[1]<=asof),key=lambda row:row[1])
        out=applicable[2]
        extra=next(v[1] for v in r.values() if v[0]=='高级')
    elif k==26:
        extra=pick(lambda v:v[2]==('书面移出' if c else '待使用方确认'))
        out=r[extra][0]
        patch=artifact('handover','item','proof')
    elif k==27:
        case=pick(lambda v:v[1]==c)
        out=[case,r[case][0]]
        extra=r[case][2] or '待补依据'
        needed={case}
        patch=artifact('continuity','question','basis')
    elif k==28:
        record=pick(lambda v:v[0]=='客户' and v[1]==('之后联系' if c else '暂停联络'))
        ignored=pick(lambda v:v[1]=='无应答')
        out=[record,r[record][2]]
        extra=[ignored,r[ignored][0]=='客户' and r[ignored][1]!='无应答']
        patch=artifact('contact_plan','next_contact','unconfirmed')
    elif k==30:
        title=pick(lambda v:v[0]=='工单标题')
        latest=pick(lambda v:v[0]=='最新诊断')
        chosen=latest if c else title
        rule=pick(lambda v:v[0]=='路由规则' and v[1]==r[chosen][1])
        out=r[rule][2]
        extra=r[title][1]==r[latest][1]
        needed={chosen,rule}|evidence(title,latest)
        patch=artifact('routing','team','consistent')
    elif k==31:
        out=pick(lambda v:v[2]=='故障' and s['level'][v[1]]==(2 if c else 1))
        extra=[i for i,v in r.items() if v[2]=='咨询']
        patch=artifact('support_sheet','case','consultations')
    elif k==33:
        ts={node:minute(at) for node,at in r.values()}
        extra=ts['结束等待']-ts['开始等待']
        out=ts['办完']-ts['建立']-(extra if c else 0)
    elif k==34:
        remaining={i:minute(v[0])-minute(s['now']) for i,v in r.items() if not v[1]}
        out=[i for i,x in remaining.items() if (0<=x<=10 if c else x<0)]
        extra=[f'{remaining[i]:+d}' for i in out]
    elif k==35:
        item=pick(lambda v:v[:2]==['T9','接收器' if c else '键盘'])
        substitute=pick(lambda v:v[0]=='备品' and v[2]==item and v[1]==r[item][1])
        out,extra=[item,substitute],r[substitute][3]>0
        needed=set(out)
        patch=artifact('replacement','pair','in_stock')
    elif k==36:
        serial=pick(lambda v:v[0]==('错发颜色' if c else '外壳损伤'))
        out=[serial,r[serial][0]]
        extra=len(r)-1
        patch=artifact('review','line','remaining')
    elif k==38:
        out=[i for i,v in r.items() if s['route'][v[0]]==('拦截评估' if c else '取消申请')]
        extra=[i for i,v in r.items() if s['route'][v[0]]=='无']
    elif k==39:
        extra=pick(lambda v:v[0]==('手机版' if c else '桌面版'))
        out=''.join(r[extra])+'。'
        needed={extra}
        patch=artifact('response','body','internal_ref')
    elif k==40:
        ordered=[v[1] for v in sorted(r.values())]
        required=s['close_requires'] if c else s['initial']
        out=[name for name in required if name not in ordered]
        extra=[name for name in ordered if name in s['initial']]
    elif k==41:
        source=pick(lambda v:v[1]==('结果' if c else '不满'))
        out,extra=r[source][2],r[source][0]
        needed={source}
        patch=artifact('case_note','summary','second')
    elif k==42:
        out=[i for i,v in r.items() if v[2 if c else 1]]
        extra='客户回复' if c else '内部交接'
        patch=artifact('draft','fields','title')
    else:
        raise ValueError('缺少服务类规则')
    return out,extra if a else None,patch,needed
