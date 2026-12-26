"""Transportation, execution history, event replay, and multi-system consistency checks."""
from decimal import Decimal
from datetime import datetime,timedelta
from itertools import product
from collections import defaultdict
def mins(t):
    h,m=map(int,t.split(':'))
    return h*60+m
def clock(n):return f'{n//60:02d}:{n%60:02d}'

def evaluate_ops(k,r,s,c,a,cols):
    needed=set(r)
    patch={}
    def pick(test):
        matches=[i for i,v in r.items() if test(v)]
        if len(matches)!=1:raise ValueError('目标不唯一')
        return matches[0]
    def plus(*items):return set(items) if a else set()
    def artifact(name,field,addition):return {name:{field:out,addition:extra if a else None}}
    if k==85:
        planned=min((v[2],i) for i,v in r.items() if v[2]<s['deadline'] and (not c or v[0]=='直送'))
        out,extra=[planned[1],planned[0]],mins(s['deadline'])-mins(planned[0])
        patch=artifact('route','selected','slack')
    elif k==87:
        at=mins(s['expected_arrival'])
        takeoff,limit=min((mins(t),mins(t)-advance) for t,advance in r.values() if at<=mins(t)-advance)
        out,extra=clock(takeoff),clock(limit)
    elif k==88:
        vehicles=list(r.values())
        options=[]
        ranges=[range((0 if c and label!='小车' else limit)+1) for label,capacity,limit in vehicles]
        for numbers in product(*ranges):
            occupied=sum(num*row[1] for num,row in zip(numbers,vehicles))
            if occupied>=s['demand']:
                options.append((sum(numbers),occupied-s['demand'],numbers))
        if not options:raise ValueError('当前车队不可行')
        _,extra,chosen=min(options)
        out={row[0]:count for row,count in zip(vehicles,chosen)}
        patch=artifact('loading','vehicles','empty')
    elif k==89:
        by_group=defaultdict(list)
        for i,(pallets,group) in r.items():by_group[group or i].append(i)
        groups=list(by_group.values())
        capacities=s['capacity']
        candidates=[]
        for allocation in product(capacities,repeat=len(groups)):
            vehicle_lines={key:[] for key in capacities}
            for tag,group in zip(allocation,groups):vehicle_lines[tag].extend(group)
            if all(sum(r[i][0] for i in lines)<=capacities[vehicle] for vehicle,lines in vehicle_lines.items()):candidates.append(vehicle_lines)
        if len(candidates)!=1:raise ValueError('组合不唯一')
        selected='乙' if c else '甲'
        out=candidates[0][selected]
        extra=sum(r[i][0] for i in out)
        patch={'loadlist':dict(vehicle=selected,lines=out,occupied=extra if a else None)}
    elif k==90:
        active={i:v for i,v in r.items() if c or v[2]}
        needed=set(active)
        out=float(sum(Decimal(str(v[0])) for v in active.values()))
        extra=sum(v[1] for v in active.values())
        patch={'manifest':dict(status='含待批估算' if c else '已批',volume=out,weight=extra if a else None)}
    elif k==92:
        out=[i for i,v in r.items() if v[0] and (not c or v[1])]
        extra=[i for i,v in r.items() if v[0] and not v[1]]
    elif k==93:
        deltas={i:mins(v[0])-mins(v[1]) for i,v in r.items() if v[2] is None}
        out=next(i for i,delta in deltas.items() if (delta<=0)==c)
        extra=['晚' if deltas[out]>0 else '早',abs(deltas[out])]
        patch=artifact('arrival','shipment','delta')
    elif k==94:
        line=pick(lambda v:v[0]==('换新' if c else '退回'))
        out,extra=[line,r[line][1]],r[line][2]
        needed={line}|plus(extra)
        patch=artifact('service_progress','shipment','original')
    elif k==95:
        use={'B','C'} if c else {'B'}
        ready=s['available']+sum(v[0] for i,v in r.items() if i in use and v[1])
        out=max(s['demand']-ready,0)
        excluded=pick(lambda v:not v[1])
        extra=[excluded,r[excluded][0]]
        needed=use|plus(excluded)
        patch=artifact('supply','gap','delayed')
    elif k==97:
        assembly={v[2]:(i,v[1]) for i,v in r.items() if v[0]=='组装'}
        shipments={v[1]:(i,v[2]) for i,v in r.items() if v[0]=='发运'}
        extra=[sku for sku in assembly if (shipments[sku][1]=='北店' if c else assembly[sku][1]=='A')]
        out=assembly[extra[0]][1] if c else [shipments[sku][1] for sku in extra]
        needed={information[sku][0] for information in (assembly,shipments) for sku in extra}
    elif k==98:
        issues={tuple(v[:3]) for v in r.values() if v[3]}
        received=[i for i,v in r.items() if v[:2]==['V1','标签纸']]
        out=received if c else len(issues)==1
        extra=[i for i in received if not r[i][3] and r[i][2]==r['东店'][2]]
    elif k==100:
        earliest,latest=s['valid']
        orders={i for i,v in r.items() if earliest<=v[0]<=latest}
        arrivals={i for i,v in r.items() if earliest<=v[1]<=latest}
        out=sorted(orders if c else arrivals)
        extra=sorted(orders^arrivals)
    elif k==101:
        full=min(r[i][2]//qty for i,qty in s['per_set'].items())
        out=r['I'][2] if c else full
        extra=r['B'][1]-r['B'][2]
    elif k==102:
        start=pick(lambda v:v[1]==('双方确认' if c else '初版'))
        signed=pick(lambda v:v[1]=='实际签收')
        days=(datetime.strptime(r[signed][0],'%m-%d')-datetime.strptime(r[start][0],'%m-%d')).days
        out=['晚' if days>0 else '早' if days<0 else '准时',abs(days)]
        extra=pick(lambda v:v[1]=='双方确认')
        needed={start,signed}|plus(extra)
    elif k==103:
        milestone='M2' if c else 'M1'
        local={i:v for i,v in r.items() if v[1]==milestone}
        needed=set(local)
        asked=[v[2] for v in local.values() if v[0]=='需求']
        present={v[2] for v in local.values() if v[0]=='现件'}
        out=[v for v in asked if v not in present]
        extra=[v for v in asked if v in present]
        patch=artifact('supplement','missing','ready')
    elif k==104:
        out=[month for month,_,executed,accepted in r.values() if executed and (accepted or not c)]
        extra=[month for month,reserved,executed,_ in r.values() if reserved and not executed]
    elif k==105:
        out=pick(lambda v:not v[2] and v[1]==c)
        extra=pick(lambda v:v[2])
        needed={out}|plus(extra)
        patch={'index_entry':dict(purpose='验收' if c else '交付',version=out,excluded=extra if a else None)}
    elif k==106:
        out={i:v[1 if c else 0] for i,v in r.items()}
        extra=[i for i,v in r.items() if not v[1]]
        patch=artifact('ledger_preview','dates','awaiting')
    elif k==108:
        target=pick(lambda v:v[1]==('落库' if c else '发起'))
        approve=pick(lambda v:v[1]=='批准' and v[0]==r[target][0])
        out=r[target][2]
        extra=[approve,r[approve][2]]
        needed={target}|plus(approve)
    elif k==109:
        key=pick(lambda v:v[0]=='配置' and v[1]==('地址' if c else '发货日期'))
        shipping=pick(lambda v:v[:2]==['配置','发货日期'])
        matching={i:v for i,v in r.items() if v[0]=='变更' and r[key][2] and v[1]==r[key][1] and v[2]>=r[key][2]}
        if not r[key][2]:out=None
        elif not matching:out=[False,None,None]
        else:out=[True,*max(matching.values(),key=lambda v:v[2])[3:]]
        extra=r[shipping][2]
        needed={key,*matching}|plus(shipping)
    elif k==110:
        key=pick(lambda v:v[:2]==['C2' if c else 'C1','008'])
        out,extra=r[key][2:]
        needed={key}
    elif k==112:
        by_content=defaultdict(list)
        for identifier,v in r.items():by_content[v[1]].append(identifier)
        out=len(by_content) if c else len(r)
        extra=next(items for items in by_content.values() if len(items)>1)
        patch=artifact('evidence_index','count','same_content')
    elif k==113:
        platform='ERP' if c else 'CRM'
        key=pick(lambda v:v[0]==platform and v[1]==s['source'])
        out,extra=r[key][2],s['source']
        needed={key}
        patch={'import_row':dict(system=platform,key=out,model=s['model'],original=extra if a else None)}
    elif k==114:
        target=pick(lambda v:v[:2]==['仓库' if c else '业务表',s['source']])
        closed=pick(lambda v:v[1]=='验收通过')
        out,extra=r[target][2],r[closed][2]
        needed={target}|plus(closed)
        patch=artifact('sync','code','excluded')
    elif k==116:
        initial=pick(lambda v:v[0]=='下单')
        zone=pick(lambda v:v[0]==('渠道' if c else '仓库') and v[1]==r[initial][1])
        stamp=datetime.strptime(r[initial][2],'%m-%d %H:%M')+timedelta(hours=r[zone][2])
        out,extra=stamp.strftime('%m-%d'),r[initial][1]
        needed={initial,zone}
    elif k==117:
        stored=pick(lambda v:v[0]=='业务表')
        extra=r[stored][2]
        top=extra
        stale=[]
        applied=[]
        for v in sorted(r.values(),key=lambda v:v[4]):
            if v[0]!='CRM' or v[1]!=r[stored][1]:continue
            if v[2]>top:
                top=v[2]
                applied.append(v)
            else:stale.append(v)
        row=stale[-1] if c else applied[-1]
        out=['忽略' if c else '采用',row[2],row[3]]
        patch=artifact('sync_actions','decision','previous')
    elif k==119:
        incoming={i:v for i,v in r.items() if v[0]=='本轮投递'}
        unique={(v[1],v[2]) for v in incoming.values()}
        extra=next(iter(incoming.values()))[1]
        if c:
            out=len(incoming)-len(unique)
            needed=set(incoming)
        else:
            existing=pick(lambda v:v[0]=='已存待办' and v[1]==extra)
            newest=max(v for k,v in unique if k==extra)
            out=['更新',r[existing][-1],newest]
        patch=artifact('todo_plan','action_or_count','business_key')
    elif k==120:
        ordered=sorted(r,key=lambda i:r[i][2])
        extra=[i for i in ordered if r[i][:2]==['甲','T9']]
        other=pick(lambda v:v[:2]==['乙','T9'])
        out=other if c else r[extra[-1]][3]
        needed=({other}|plus(*extra)) if c else set(extra)
        patch=artifact('ticket_draft','answer','chain')
    elif k==121:
        canonical=pick(lambda v:v[0]=='ERP')
        extra=r[canonical][-1]
        out=[v[0] for v in r.values() if v[1]==r[canonical][1] and (v[2]==extra)==c]
        patch=artifact('recovery','systems','order_key')
    elif k==122:
        out=[field for field,old,new,master in r.values() if new!=old and ((master!=old and master!=new)==c)]
        extra=[s['draft'],s['crm']]
        patch=artifact('merge_preview','fields','versions')
    elif k==123:
        source=pick(lambda v:v[0]=='权威源')
        extra=r[source][1:]
        current=pick(lambda v:v[0]!='权威源' and v[1]==extra[0] and (v[2]==extra[1] if c else v[2]<extra[1]))
        out=[r[current][0],r[current][2]]
        patch=artifact('refresh_plan','portal','canonical')
    elif k==124:
        failed=pick(lambda v:v[2]=='失败')
        dependent=pick(lambda v:v[1]==failed and v[2]=='阻塞')
        out=r[dependent if c else failed][0]
        previous=r[failed][1]
        if r[previous][2]!='成功':raise ValueError('缺少可信成功前序')
        extra=r[previous][0]
        patch=artifact('restart_plan','step','last_ok')
    elif k==126:
        verified=[i for i,v in r.items() if v[0] and v[1]=='可见']
        out=[i for i,v in r.items() if v[1]=='无权限'] if c else verified
        extra=len(verified)
        patch=artifact('reconciliation','orders','confirmed_count')
    else:raise ValueError('缺少运输履约规则')
    return out,extra if a else None,patch,needed
