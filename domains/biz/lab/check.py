"""Calculate each business result from the public source rows, never from reference submissions."""
from copy import deepcopy
from itertools import permutations

def mins(value):
    hour,minute = map(int,value.split(':'))
    return hour*60+minute

def clock(minutes):
    return f'{minutes//60:02d}:{minutes%60:02d}'

def expected(doc,changed,appended):
    k = int(doc['seed_id'][2:])
    rows, state = doc['sources'],doc['state']
    need,may,patch = set(rows),set(),{}
    c,a = changed,appended

    def note(value):
        return value if a else None

    if k == 1:
        region = '北区' if c else '南区'
        lead = next(i for i,v in rows.items() if v[0]=='导入表' and region in v[1])
        code = rows[lead][2]
        customer = next(i for i,v in rows.items() if v[0]=='CRM' and v[2]==code)
        out,extra = [lead,customer],code
        need = set(out)
        patch = {'match_preview':dict(lead=lead,customer=customer,code=note(code))}
    elif k == 7:
        role = '销售' if c else '客户'
        which = next(i for i,v in rows.items() if v[1]==role)
        _,who,sec,n = rows[which]
        out,extra,need = [who,n],sec,{which}
        patch = {'demand_note':dict(role=who,units=n,second=note(sec))}
    elif k == 13:
        current_host,current_box = state['original']
        feasible = [(i,host,accessory) for i,(host,boxes) in rows.items() for accessory in boxes]
        valid = [t for t in feasible if (t[2]==current_box if c else t[1]==current_host)]
        if len(valid)!=1:
            raise ValueError('替代关系无法唯一确定')
        i,host,box = valid[0]
        out,extra,need = [host,box],'主机' if host!=current_host else '扩展盒',{i}
        may = set(rows)-need
        patch = {'solution':dict(host=host,box=box,changed=note(extra))}
    elif k == 15:
        ordered = sorted(rows,key=lambda i:rows[i][0])
        col = 2 if c else 3
        out = next(i for i in ordered if not rows[i][col])
        extra = [i for i in ordered if rows[i][2]!=rows[i][3]]
    elif k == 19:
        decline = {i:(prev-now)*100/prev if c else prev-now for i,(prev,now) in rows.items() if prev and prev>now}
        winner = max(decline,key=decline.get)
        out,extra = [winner,decline[winner],'%' if c else '次数'],rows[winner]
    elif k == 24:
        key = next(i for i,v in rows.items() if v[0]==('上门' if c else '远程'))
        _,total,complete,status,_ = rows[key]
        out,extra,need = total-complete,status,{key}
    elif k == 29:
        groups = {}
        for i,v in rows.items():
            groups.setdefault(tuple(v[:3]),[]).append(i)
        pair = next(ids for ids in groups.values() if len(ids)==2)
        master = max(pair,key=lambda i:rows[i][4]) if c else min(pair,key=lambda i:rows[i][3])
        linked = next(i for i in pair if i!=master)
        out,extra = [master,linked],sorted(set(rows)-set(pair))
        patch = {'merge_preview':dict(master=master,linked=linked,excluded=note(extra))}
    elif k == 32:
        intervals = sorted((mins(left),mins(right)) for left,right in rows.values())
        work = state['resolve_mins' if c else 'first_reply_mins']
        cursor = mins(state['created'])
        for left,right in intervals:
            start = max(cursor,left)
            if start>=right:
                continue
            length = min(right-start,work)
            cursor = start+length
            work -= length
            if work==0:
                break
        if work:
            raise ValueError('工作日历没有覆盖剩余时长')
        out = clock(cursor)
        extra = sum(intervals[i][0]-intervals[i-1][1] for i in range(1,len(intervals)))
    elif k == 37:
        received = '11:45' if c else '11:20'
        extra = next(t for label,t in rows.values() if label=='承运接单')
        out = '仓内改址预审' if received<extra else '承运方复核预审'
        patch = {'routing':dict(order=state['订单'],request_time=received,path=out,cutoff=note(extra))}
    elif k == 46:
        col = 2 if c else 1
        ordered = sorted(rows,key=lambda i:rows[i][0],reverse=True)
        source = next(i for i in ordered if rows[i][col] is not None)
        out,extra = rows[source][col],['更新' if source==ordered[0] else '沿用',source]
        patch = {'deadline':dict(kind='澄清' if c else '递交',at=out,source=note(source))}
    elif k == 47:
        lot = '包二' if c else '包一'
        readings = {scope:n for name,scope,n in rows.values() if name!='实测'}
        actual = next(n for name,_,n in rows.values() if name=='实测')
        extra = readings.get(lot,readings['所有包'])
        out = actual-extra
        patch = {'response':dict(lot=lot,delta=out,minimum=note(extra))}
    elif k == 50:
        category = '加分' if c else '必交'
        need = {i for i,v in rows.items() if v[0]==category}
        out = sorted(i for i in need if not rows[i][2])
        extra = sorted(need-set(out))
        patch = {'gap_list':dict(category=category,missing=out,available=note(extra))}
    elif k == 60:
        days = 10 if c else 7
        totals = sorted((unit*state['quantity']+freight,i) for i,(unit,freight,lead) in rows.items() if lead<=days)
        out,extra = [[i,cost] for cost,i in totals[:2]]
        patch = {'comparison':dict(window_days=days,best=out,second=note(extra))}
    elif k == 62:
        code = 'W2' if c else 'W1'
        weights = state[code]
        totals = {i:sum(x*w for x,w in zip(values,weights))/100 for i,values in rows.items()}
        out,extra = [[i,totals[i]] for i in sorted(totals,key=totals.get,reverse=True)]
        patch = {'simulation':dict(weights=code,first=out,other=note(extra))}
    elif k == 64:
        first = 'B' if c else 'A'
        deficit = state['demand']-state['available']
        out = {}
        for i in sorted(rows,key=lambda k:k!=first):
            out[i] = min(deficit,rows[i][0])
            deficit -= out[i]
        if deficit:
            raise ValueError('供货上限不足')
        extra = sum(v[0] for v in rows.values())-sum(out.values())
        patch = {'split_plan':dict(priority=first,allocations=out,spare=note(extra))}
    elif k == 71:
        by_type = dict(rows.values())
        forecast,order,count = by_type['本车预报'],by_type['原始采购单'],by_type['首车有效扫描']
        out,extra = (order if c else forecast)-count,order-forecast
        patch = {'discrepancy':dict(scope='全单' if c else '本车',short=out,next_load=note(extra))}
    elif k == 75:
        extra = [i for i,v in rows.items() if v[2]]
        valid = [i for i,v in rows.items() if not v[2] and v[1]>=state['today']]
        out = min(valid,key=lambda i:rows[i][0 if c else 1])
    elif k == 81:
        differences = {i:picked-planned for i,(planned,picked) in rows.items()}
        pick = next(i for i,d in differences.items() if (d>0 if c else d<0))
        out,extra = [pick,abs(differences[pick])],[i for i,d in differences.items() if not d]
        patch = {'pick_review':dict(action='超拣' if c else '补拣',line=pick,units=out[1],matched=note(extra))}
    elif k == 86:
        acceptable = []
        for first,second in permutations(rows):
            t1 = mins(state['depart'])+rows[first][0]
            t2 = t1+state['unload']+state['between']
            if t1<mins(rows[first][1]) and t2<mins(rows[second][1]):
                acceptable.append(([first,second],clock(t2)))
        if len(acceptable)!=1:
            raise ValueError('路线非唯一')
        out,extra = acceptable[0]
        patch = {'route':dict(stops=out,arrival=note(extra))}
    elif k == 91:
        col = 2 if c else 1
        chosen = max(rows.values(),key=lambda v:v[col])
        out = [chosen[0],chosen[col]]
        extra = next(mins(synced)-mins(happened) for name,happened,synced in rows.values() if name=='到站')
    elif k == 96:
        bounds = {material:(present+(incoming if c else 0))//units for material,units,present,incoming in rows.values()}
        extra = min(bounds,key=bounds.get)
        out = bounds[extra]
    elif k == 99:
        delivered,accepted = [sum(col) for col in zip(*rows.values())]
        out,extra = accepted if c else delivered,delivered-accepted
        patch = {'progress':dict(scope='验收' if c else '签收',units=out,pending=note(extra))}
    elif k == 107:
        sequence = sorted(rows,key=lambda i:rows[i][0])
        locations = [i for i in sequence if rows[i][1]=='交付地点']
        chosen = locations[0] if c else locations[-1]
        out = [chosen,*rows[chosen][2:]]
        extra = next(i for i in sequence if rows[i][1]=='内部备注')
    elif k == 111:
        other = {i:v[2] for i,v in rows.items() if v[2]!=state['target_order']}
        out = [i for i in rows if (i not in other)==c]
        extra = next(iter(other.values()))
        patch = {'archive_check':dict(scope='同单' if c else '错件',files=out,other_order=note(extra))}
    elif k == 115:
        _,sku,n,unit = next(v for v in rows.values() if v[0]=='订单表')
        extra = next(v[2] for v in rows.values() if v[0]=='包装表' and v[1]==sku)
        target = state['target_units']['承运' if c else '仓库']
        out = [sku,n if unit==target else n*extra,target]
        patch = {'csv_row':dict(sku=sku,quantity=out[1],unit=target,factor=note(extra))}
    elif k == 118:
        out = sorted(i for i,(status,present) in rows.items() if status=='超时' and present==c)
        extra = sorted(i for i,(status,present) in rows.items() if status=='成功' and present)
        patch = {'recovery':dict(kind='已落表' if c else '补跑',events=out,normal=note(extra))}
    elif k == 125:
        col = 2 if c else 1
        out = [i for i,v in rows.items() if v[col]]
        extra = any(rows[i][0]=='内部质检标志' for i in out)
        patch = {'card':dict(audience='客户' if c else '内部调度',fields=out)}
        if a:
            patch['review_contains_I'] = extra
    else:
        raise ValueError('未实现的题号')
    return out,note(extra),patch,need,may

def same(value,expected_value):
    if type(expected_value) in (int,float):
        return type(value) in (int,float) and value==expected_value
    if type(value) is not type(expected_value):
        return False
    if isinstance(value,dict):
        return value.keys()==expected_value.keys() and all(same(value[x],expected_value[x]) for x in value)
    if isinstance(value,list):
        return len(value)==len(expected_value) and all(same(v,e) for v,e in zip(value,expected_value))
    return value==expected_value

def evaluate(doc, changed, appended, work):
    out,extra,patch,need,may = expected(doc,changed,appended)
    valid = isinstance(work,dict) and set(work)=={'answer','extra','evidence','writes'}
    if not valid:
        return {'passed':False,'checks':{'schema':False}}
    evidence = work['evidence']
    write = work['writes']
    valid_ids = isinstance(evidence,list) and all(type(x) is str for x in evidence)
    submitted = set(evidence) if valid_ids else set()
    ev_ok = (valid_ids and len(evidence)==len(submitted) and need<=submitted
             and submitted<=need|may)
    # The submitted write set is a single proposed transaction. No physical side effects.
    permitted = isinstance(write,dict) and set(write)<=set(patch)
    end = deepcopy(doc['state'])
    target = deepcopy(end)
    target.update(patch)
    if permitted:
        end.update(write)
    checks = {'schema':valid,'answer':same(work['answer'],out),'extra':same(work['extra'],extra),
              'evidence':ev_ok,'write_scope':permitted,'end_state':permitted and same(end,target)}
    return {'passed':all(checks.values()),'checks':checks}
