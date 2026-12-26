"""Independent ground truth calculated from the immutable, public fixture rows."""
from decimal import Decimal, ROUND_HALF_UP
from copy import deepcopy

def cash(n):
    return float(Decimal(str(n)).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))

def minute(t):
    h,m = map(int,t.split(':'))
    return h*60+m

def hhmm(t):
    return f'{t//60:02d}:{t%60:02d}'

def expected(doc, changed, appended):
    """Return answer, addition, requested write patch, required sources, optional sources."""
    k = int(doc['seed_id'][2:])
    rows = doc['sources']
    env = doc['state']
    c, a = changed, appended
    need, may, patch = set(rows), set(), {}
    if k == 1:
        asof = '03-31' if c else env['today']
        key = max((i for i,v in rows.items() if v[0]<=asof),key=lambda i:rows[i][0])
        out, extra = rows[key][1], max(v[0] for v in rows.values())
        need = {key} | ({'M7'} if a else set())
        may = set(rows)-need
    elif k == 3:
        completed = {ident:km for ident,km,status in rows.values() if status=='完成'}
        out = (max if c else sum)(completed.values())
        extra = len(completed)
        need,may = {'周一','周三'},{'转贴','周六'}
    elif k == 9:
        out = min(rows,key=lambda i: rows[i][0 if c else 1])
        times = [minute(v[0]) for v in rows.values()]
        extra = max(times)-min(times)
    elif k == 13:
        l,r = map(minute,env['window'])
        busy = [(minute(u),minute(v)) for u,v,_ in rows.values()]
        starts = [t for t in range(l,r-29) if all(t+30<=u or t>=v for u,v in busy)]
        t = (max if c else min)(starts)
        out,extra = hhmm(t),'private'
        patch = {'hold':{'start':out,'end':hhmm(t+30),'visibility':extra if a else 'default','title':'演示准备'}}
    elif k == 18:
        latest = max(rows,key=lambda i:rows[i][0])
        out,extra = hhmm(minute(rows[latest][1])-(5 if c else 15)),'text'
        need,may = {latest},set(rows)-{latest}
        patch = {'reminder':{'at':out,'channel':extra if a else 'default'}}
    elif k == 25:
        key = next(i for i,v in rows.items() if v[0].endswith('青' if c else '清'))
        out,extra = rows[key]
        need,may = {key},set(rows)-{key}
        patch = {'draft':{'name':out,'tail':extra if a else None}}
    elif k == 29:
        if c:
            out = next(i for i,v in rows.items() if v[1]=='下月' and v[0]=='续费')
        else:
            out = next(i for i,v in rows.items() if v[1:] == ['本周','待回复'])
        extra = out
        need,may = {out},set(rows)-{out}
        patch = {'todo':{'source':out,'link':'mail/'+out if a else None}}
    elif k == 32:
        seq = '最近播放' if c else '旅程收藏'
        starred = set(rows['星标'][0])
        out = list(dict.fromkeys(i for i in rows[seq][0] if (i in starred)!=c))
        extra = '路上听'
        patch = {'playlist':{'tracks':out,'name':extra if a else None}}
        need = {seq,'星标'}
        may = set(rows)-need
    elif k == 47:
        selected = {t:n for t,n,s in rows.values() if c or s=='已结算'}
        out,extra = sum(selected.values()), len(selected)
        need,may = {'R1','R3'}|({'R4'} if c else set()),{'R2'}
    elif k == 54:
        missing = {i:v for i,v in rows.values() if i not in env}
        out = ['missing' if c else 'imported',next(iter(missing))]
        patch = {} if c else missing
        extra = sum(i in (set(env)|set(patch)) for i,_ in rows.values())
        need,may = {'S3'},{'S1','S2'}
    elif k == 61:
        distance,start = (1000,'06:30') if c else (600,'07:00')
        keep = [i for i,(d,t) in rows.items() if d<=distance and (t<start if c else t<=start)]
        out = sorted(keep,key=lambda i:rows[i][0])
        extra = [rows[i][0] for i in out]
        need = set(keep)
        may = set(rows)-need
    elif k == 69:
        authoritative = {i:v for i,v in rows.items() if not v[2].startswith('转载')}
        pivot = '06-02' if c else '12-31'
        accepted = {i for i,v in authoritative.items() if v[0]<=pivot}
        selected = max(accepted,key=lambda i:rows[i][0])
        values = [v[1] for v in authoritative.values()]
        out,extra = rows[selected][1], max(values)-min(values)
        need = set(authoritative) if a else {selected}
        may = set(authoritative)-need
    elif k == 73:
        b = next(i for i,v in rows.items() if v[2]==('译者' if c else '插画师'))
        who = rows[b][-1]
        p = next(i for i,v in rows.items() if v[1:3]==[who,'首任'])
        out = rows[p][-1]
        extra,need = [who,out],{b,p}
    elif k == 76:
        key = next(i for i,v in rows.items() if v[0]==2024+int(c))
        _,name,city,num = rows[key]
        out,extra,need = city+'-'+num,name,{key}
    elif k == 90:
        ratios = [Decimal(rows[q][1])/Decimal(rows[q][0]) for q in ('上季','本季')]
        delta = ratios[1]-ratios[0]
        out = [cash(100*(delta/ratios[0] if c else delta)),'%' if c else '百分点']
        extra = [cash(x*100) for x in ratios]
    elif k == 97:
        subset = {i:v for i,v in rows.items() if v[1]==('测试' if c else '训练')}
        main = next(v for v in subset.values() if v[2] is not None)
        foot = next(v for v in subset.values() if v[3] is not None)
        out,extra,need = main[2]-foot[3],[main[0],foot[0]],set(subset)
    elif k == 101:
        pages = {i:v for i,v in rows.items() if v[1]==3}
        out = len({v[0] for v in pages.values()}) if c else len(pages)
        extra = sorted(i for i,v in rows.items() if i!=v[0])
    elif k == 102:
        terms = ['导出'] if c else ['导出','离线']
        out = {term:next(i for i,v in rows.items() if term in v[1]) for term in terms}
        extra = sorted(i for i,v in rows.items() if v[0]=='宣传文案')
        need = set(out.values())
    elif k == 109:
        ranked = sorted((v[0]+v[3 if c else 1],i) for i,v in rows.items() if v[2])
        out = [ranked[0][1],ranked[0][0]]
        extra = [ranked[1][1],ranked[1][0],'缺货']
        need = {i for _,i in ranked}|({'C'} if a else set())
        may = set(rows)-need
    elif k == 111:
        duration = 700 if c else 400
        rates = {i:cash(Decimal(str(base))+Decimal(str(price))*max(0,duration-inc)) for i,(base,inc,price) in rows.items()}
        pick = min(rates,key=rates.get)
        out,extra = [pick,rates[pick]],cash(max(rates.values())-min(rates.values()))
    elif k == 112:
        pick = next(i for i,v in rows.items() if v[1] and v[2]!=c)
        online = next(i for i,v in rows.items() if v[0]=='A')
        out,extra = rows[pick][0],[pick,'需联网']
        need = {pick}|({online} if a else set())
        may = set(rows)-need
    elif k == 114:
        hours = rows['S'][1]-rows['M'][1]
        capacity = hours*rows['L'][1]*(1 if c else env['machines'])*env['shifts_per_day']
        out,extra = [capacity,capacity>=300 if c else None],[hours,'S','M']
    elif k == 119:
        values = {i:cash(n*f/s if c else 100*s/n) for i,(n,s,f) in rows.items()}
        order = sorted(values,key=values.get,reverse=not c)
        out,extra = [[i,values[i]] for i in order]
    elif k == 120:
        key = next(i for i,v in rows.items() if v[0]==('正式路线图' if c else '发布说明'))
        out,extra = rows[key][1:],next(i for i,v in rows.items() if v[0]=='访谈')
        need = {key}
        may = {'N'} if c else set()
    else:
        raise ValueError('未实现的题号')
    return out, extra if a else None, patch, need, may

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
    # Equivalent sources share both the same logical key and the same fact.
    effective = set(submitted)
    if doc['seed_id'] in ('PA003','PA047'):
        for i in submitted:
            if i in doc['sources']:
                effective.update(j for j,v in doc['sources'].items() if v==doc['sources'][i])
    ev_ok = (valid_ids and len(evidence)==len(submitted) and need<=effective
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
