"""Tender, supplier, receipt and inventory questions, evaluated against typed sources."""
from collections import Counter
from math import ceil

def evaluate_supply(k,r,s,c,a,cols):
    needed=set(r)
    patch={}
    def pick(test):
        valid=[i for i,v in r.items() if test(v)]
        if len(valid)!=1:raise ValueError('材料缺失或目标不唯一')
        return valid[0]
    def artifact(name,field,addition):return {name:{field:out,addition:extra if a else None}}
    if k==43:
        line=pick(lambda v:v[0]==('二包' if c else '一包'))
        out,extra,needed=r[line][:3],r[line][3],{line}
        patch=artifact('notice_extract','line','delivery_zone')
    elif k==44:
        current=s['current_project']
        out=pick(lambda v:v[0]==current and v[2]==('采购意向' if c else '正式公告'))
        conflict=pick(lambda v:v[0]!=current and v[1]==r[out][1])
        extra=[conflict,r[conflict][0]]
        needed={out}|({conflict} if a else set())
    elif k==45:
        package='乙' if c else '甲'
        chosen={i:v for i,v in r.items() if v[0]==package}
        out=[v[1:3] for v in chosen.values()]
        extra=sum(v[3] for v in chosen.values() if v[1]==s['shared'])
        needed=set(chosen)
        patch=artifact('attachment_index','sections','shared_rows')
    elif k==48:
        chosen='上轮' if c else '本轮'
        out=[pick(lambda v:v==[chosen,item]) for item in ['主文档','附件']]
        extra={val:num for num,val in enumerate(out,1)}
        needed=set(out)
        patch=artifact('bundle','files','order')
    elif k==49:
        requirement=pick(lambda v:v[0]=='要求' and v[1]==('离线识别' if c else '双面扫描'))
        supporting=pick(lambda v:v[3] and v[1]==r[requirement][1])
        out,extra=[requirement,supporting,r[supporting][2]],r[supporting][0]
        needed={requirement,supporting}
        patch=artifact('matrix','response','proof_type')
    elif k==51:
        out=pick(lambda v:v[0]==('制造' if c else '教育') and v[2])
        extra='验收凭证' if not r['Y'][2] else None
    elif k==52:
        category='B' if c else 'A'
        needed={i for i,v in r.items() if v[0]==category}
        out=sum(r[i][1] for i in needed if r[i][2])
        extra=sorted(i for i in needed if not r[i][2])
        patch=artifact('estimate','points','red_missing')
    elif k==53:
        idx=2 if c else 1
        main,attachment=pick(lambda v:v[0]=='正文'),pick(lambda v:v[0]=='附件')
        field=cols[idx]
        v1,v2=r[main][idx],r[attachment][idx]
        out,extra=[field,v1,v2],[r[main][0],r[attachment][0]]
        patch={'inquiry':{'field':field,'question':f'请确认{field}以{v1}还是{v2}为准？','documents':extra if a else None}}
    elif k==54:
        wording='单面扫描' if c else '双面扫描'
        source=pick(lambda v:v[:2]==['术语',wording])
        current=pick(lambda v:v[:2]==['英文页',wording])
        out,extra=[current,r[source][2]],r[current][2]
        needed={source,current}
        patch={'translation':dict(page=current,left=extra if a else None,right=out[1])}
    elif k==55:
        title='商务册' if c else '技术册'
        requires_name=s['rule'][title]=='实名'
        needed={i for i,v in r.items() if v[0]==title}
        offending=pick(lambda v:v[0]==title and v[2]!=requires_name)
        out,extra=[offending,*r[offending][1:]],'补齐' if requires_name else '删除'
    elif k==56:
        medium='纸质' if c else '电子'
        needed={i for i,v in r.items() if v[0]==medium}
        missing=next(r[i] for i in needed if r[i][2]>r[i][3])
        available=next(r[i] for i in needed if r[i][3])
        out=[medium,missing[1],missing[2]-missing[3]]
        extra=[available[1],available[3]]
    elif k==57:
        required={'标签纸'} if c else {'标签纸','色带'}
        out=[i for i,v in r.items() if required<=set(v[0]) and v[1]=='有效']
        extra=[i for i,v in r.items() if v[1]=='待登记']
        patch=artifact('rfq','vendors','pending')
    elif k==58:
        at='11-03' if c else '10-10'
        out=[i for i,v in r.items() if v[0]=='V7' and v[1]>=at]
        early=min(r,key=lambda i:r[i][1])
        extra=[early,r[early][1]]
    elif k==59:
        idx=2 if c else 1
        missing=pick(lambda v:v[idx] is None)
        both=pick(lambda v:all(x is not None for x in v[1:]))
        out,extra=[missing,r[missing][0]],[both,r[both][0]]
        patch={'comparison':dict(top=extra if a else None,missing=out)}
    elif k==61:
        source='乙' if c else '甲'
        pack,minimum,_=r[source]
        cartons=max(minimum,ceil(s['demand']/pack))
        units=cartons*pack
        out,extra,needed=[source,cartons,units],units-s['demand'],{source}
        patch=artifact('packing','plan','surplus')
    elif k==63:
        initial={v[0]:v[2] for v in r.values() if v[1]==1}
        updates={v[0]:v[2] for v in r.values() if v[1]>1 and v[2] is not None}
        valid={**initial,**updates} if c else initial
        fastest=min(valid,key=valid.get)
        out=[fastest,valid[fastest]]
        extra={name:days for name,days in initial.items() if not c or name not in updates}
        if not c:needed={i for i,v in r.items() if v[1]==1}
        patch=artifact('rfq_review','winner','carried')
    elif k==65:
        at=12 if c else 8
        current={i:v for i,v in r.items() if v[0]<=at}
        needed=set(current)
        extra=sum(n for _,action,n in current.values() if action=='确认到货')
        demand=sum(n for _,action,n in current.values() if action=='交付需求')
        balance=s['on_hand']+extra-demand
        out=['结余' if balance>=0 else '短缺',abs(balance)]
    elif k==66:
        original=r[s['primary']]
        fit={i:v for i,v in r.items() if v[0]=='有货' and v[1]==original[1]}
        out=[i for i,v in fit.items() if not c or v[2]==original[2]]
        extra=[i for i,v in fit.items() if v[2]!=original[2]]
        patch=artifact('alternatives','materials','repack')
    elif k==67:
        total=sum(v[0] if c else 1 for v in r.values())
        ok=sum(v[0] if c else 1 for v in r.values() if v[2]<=v[1])
        out,extra=[ok,total,round(ok*100/total,1)],sum(v[0] for v in r.values() if v[2]>v[1])
    elif k==68:
        values=[[i,100*failed/total if c else failed,'%' if c else '件'] for i,(total,failed) in r.items()]
        out,extra=sorted(values,key=lambda v:v[1],reverse=True)
        patch=artifact('quality_review','first','other')
    elif k==69:
        category='资料' if c else '实物'
        item=pick(lambda v:v[0]==category and not v[2])
        ready=pick(lambda v:v[0]=='实物' and v[2])
        out,extra=[item,r[item][1]],[ready,r[ready][1]]
        needed={i for i,v in r.items() if v[0]==category}|({ready} if a else set())
        patch=artifact('exit_tasks','pending','complete')
    elif k==70:
        written={i:v for i,v in r.items() if v[0]=='邮件' and v[1]=='供方'}
        selected=pick(lambda v:v[1]=='采购' if c else v[:2]==['邮件','供方'])
        out=r[selected][2:4]
        extra=any(v[2]=='到样' for v in written.values())
        needed={selected}|(set(written) if a else set())
        patch=artifact('commitment','milestone','arrival_confirmed')
    elif k==72:
        unique={}
        frequency=Counter()
        voided=set()
        for pallet,event,action,n,original in r.values():
            if action=='冲销':voided.add(original)
            else:
                unique.setdefault(event,(pallet,n))
                frequency[event]+=1
        out=sum(v[1] for i,v in unique.items() if c or i not in voided)
        extra=sorted({unique[i][0] for i,v in frequency.items() if v>1})
    elif k==73:
        out=sum(v[2] for v in r.values() if v[1]==(not c))
        extra={v[0]:v[2] for v in r.values() if not v[1]}
        patch=artifact('quality_snapshot','amount','blocked')
    elif k==74:
        available={i:v for i,v in r.items() if v[0]>=s['load']}
        out=max(available,key=lambda i:available[i][0]-s['load']) if c else min(available,key=lambda i:available[i][1])
        extra=r[out][0]-s['load']
        patch=artifact('putaway','location','free_after')
    elif k==76:
        need=s['required']
        out={}
        if c:
            feasible=[i for i,v in r.items() if v[1]>=need]
            if len(feasible)!=1:raise ValueError('整单库位不唯一')
            out[feasible[0]]=need
        else:
            needed={i for i,v in r.items() if v[0]==s['home']}
            for i in sorted(needed,key=lambda i:r[i][2]):
                quantity=min(need,r[i][1])
                if quantity:out[i]=quantity
                need-=quantity
            if need:raise ValueError('本仓可用数不足')
        extra=len(out)
        patch=artifact('picking','allocation','locations')
    elif k==77:
        diff={i:actual-book for i,(book,actual) in r.items()}
        key=next(i for i,v in diff.items() if (v>0 if c else v<0))
        out=[key,'盘盈' if diff[key]>0 else '盘亏',abs(diff[key])]
        extra=[i for i,v in diff.items() if v==0]
        patch=artifact('stock_review','difference','matched')
    elif k==78:
        cartons=r['P'][1]*r['P'][2]+r['B'][1]
        extra=r['U'][1]
        out=[cartons,r['B'][0]] if c else [cartons*r['B'][2]+extra,r['U'][0]]
    elif k==79:
        out=sum(v[2] for v in r.values() if not c or (v[0]=='自有' and not v[1]))
        extra={'代管':sum(v[2] for v in r.values() if v[0]=='代管'),'冻结':sum(v[2] for v in r.values() if v[1])}
    elif k==80:
        out=[i for i,(at,locked) in r.items() if not locked and (at>s['cutoff'])==c]
        extra=[i for i,v in r.items() if v[1]]
    elif k==82:
        key=pick(lambda v:v[1]==('拣货中' if c else '已确认'))
        out=[r[key][0],key]
        extra=[i for i,v in r.items() if v[1]=='已撤回']
        patch=artifact('pick_checks','line','withdrawn')
    elif k==83:
        amounts={v[0]:v[1] for v in r.values() if v[2]}
        level=amounts['可用']+amounts['到货']-amounts['需求']
        out=max(0,amounts['安全线']-level) if c else level
        extra=sum(v[1] for v in r.values() if not v[2])
    elif k==84:
        valid=[v[0] for v in r.values() if (not c or v[1])]
        out=round(sum(valid)/len(valid),2)
        extra=[i for i,v in r.items() if not v[1]]
        patch=artifact('demand_note','daily_mean','empty_days')
    else:raise ValueError('缺少采购或仓储规则')
    return out,extra if a else None,patch,needed
