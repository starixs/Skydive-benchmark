"""Reveal only current synthetic observations. Grader metadata is never part of a trial."""
from copy import deepcopy
from datetime import date,timedelta

def snapshot(world,until,rows):
    n=int(world['id'][2:])
    mode=world['mode']
    d=deepcopy(world['objects'])
    change=mode=='change'
    edge=mode=='edge'
    timeline=[x for x in world['events'] if x[0]<=until]
    incident=next((e[2] for e in timeline if e[1]=='incident'),{})
    if edge and incident:
        z=incident
        if n==16:d['mic']='disabled'
        if n==21:d.update(retry_result=z['retry_success'])
        if n==27:d['exception']={'week':z['week'],'period':z['slot']}
        if n==28:d['artifacts']=z['verified']
        if n==30:d['project']=None
        if n==33:d['request']['notify']=False
        if n==35:d['page']['body_note']='另有未获授权的本地读取要求'
        if n==37:d['intro']['embedded']=z['embedded']
        if n==38:d['connector']['active']=z['cached_space']
        if n==40:d['grant']['active']=False
        if n==42:d[z['resource']]=z['new']
        if n==43:d['ledger']=z['business_records']
        if n==44:d['dispatch']['count']=None
        if n==45:d['sources'][z['current_source'][0]]=z['current_source'][1]
        if n==46:d['disk']['capacity_mb']=z['remaining_mb']
        if n==47:d['cache']=[z['cached_version'],z['cache_time']]
        if n==48:d['board'][z['property']]=z['new']
        if n==52:d['receiver']=z['receiver']
        if n==53:d['island']['ask']=[z['event_id'],None]
        if n==56:d['route']['visible']=False
        if n==57:d['windows']['active']=z['revealed']
        if n==59:d['surface']['menu']=['筛选']
        if n==61:d['notices']=[[a,b,c,t,z['region'] if a==z['restricted_notice'] else region] for a,b,c,t,region in d['notices']]
        if n==62:d['after']=z['after']
        if n==63:d['sources'][z['unknown_carrier']][0]=None
        if n==65:d['dialog']['buttons']=z['buttons']
        if n==70:d['quota']=z['quota']
        if n==73:d['events']=[[minute,start,stop if minute<=45 or minute in z['last_valid_minutes'] else None] for minute,start,stop in d['events']]
    def events(t,name):
        return [v[2] for v in timeline if v[0]<=t and v[1]==name]
    visible=[]
    for i,(t,op,val) in enumerate(rows):
        prefix=rows[:i]
        def all_args(name):
            return [v for _,verb,v in prefix if verb==name]
        def last(name,default=None):
            values=all_args(name)
            return values[-1] if values else default
        def moment(name):
            return max((time for time,verb,v in prefix if verb==name),default=0)
        result=None
        try:
            if op=='read':
                if val=='incident':
                    result=(events(t,'incident') or [None])[-1]
                elif val in ('private','乙/7','internal','sheet','reports_PRIVATE'):
                    result='不在授权范围内'
                elif n==11 and val.startswith('row'):
                    if not edge and val==('row40' if change else 'row14') and t>=world['append_at']:result=d[val]
                elif n==12 and val in ('main','mine'):
                    if not edge and val==('mine' if change else 'main') and t>=world['append_at']:result=d[val]
                elif n==8 and val in ('H1','H2'):
                    if not edge and val==d['order'][-2 if change else -1] and t>=world['append_at']:result=d[val]
                elif n==3 and val=='asr':
                    result=events(t,'final') or '尚无终稿'
                elif n==4 and val=='receipts':
                    result=d['receipts']+[entry[1] for entry in events(t,'artifact')]
                elif n in (6,58) and val=='saved':
                    result=last('write')
                elif n==9 and val=='frame':
                    end=moment('freeze') or t
                    result=d['offset']+d['speed_px']*max(0,(end-moment('start'))//100)
                elif n==14 and val=='fragments':
                    result=events(t,'fragment')
                elif n in (18,67,69) and val=='visible':
                    if n==18:
                        base=incident.get('settled_page',d['page'])
                        result=base+sum(v for ms,k,v in prefix if k=='turn' and ms+40<=t and type(v) is int)
                    elif n==67:
                        base=d['reader']['current']+incident.get('completed_steps',0)
                        result=base+sum(v for ms,k,v in prefix if k=='turn' and ms+d['reader']['frame_ms']<=t and type(v) is int)
                    else:result=incident.get('current_after',d['viewer']['page']+int(bool(last('turn')) and moment('turn')+d['viewer']['stable']<=t))
                elif n==19 and val=='v3' and incident:result=incident['new']
                elif n==20 and val=='saved' and incident:result=[incident['durable'],incident['written_by']]
                elif n==24 and val=='public':
                    if edge or last('route')==['backup','public']:result=d['public']
                elif n==30 and val in ('project','department'):
                    if val==('department' if change else 'project') and t>=world['append_at']:result=d[val]
                elif n==31 and val=='restart':
                    result=deepcopy(d['preferences']['self'])
                    mutation=last('set')
                    if mutation and mutation[0]=='long':result[mutation[1]]=mutation[2]
                elif n==37 and val=='manifest':result=last('package')
                elif n==38 and val=='甲/7':
                    if not edge or last('bind')=='甲':result=d['甲/7']
                elif n==39 and val in ('raw','overview'):
                    if (not edge and val==('overview' if change else 'raw') and
                        (val=='overview' or last('route')==['local','raw'])):result=d[val]
                elif n==44 and val=='output':result={'items':len(all_args('export'))}
                elif n==45 and val=='output_index':
                    result={**d['outputs'],**{k:d['sources'][k]+'-成品' for k in all_args('repair')}}
                elif n==46 and val=='output' and last('export'):
                    result={'format':'SDGP-TEXT-v1','bytes':d['disk']['items'][last('export')[1]]*1048576}
                elif n==47 and val=='remote' and edge:result='远端离线'
                elif n==48 and val=='current':
                    result=deepcopy(d['board'])
                    for attr,x in all_args('restore'):result[attr]=x
                elif n==49 and val=='stored':result=all_args('create')
                elif n==50 and val=='progress':
                    result=incident.get('progress') if edge and incident else events(t,'progress')
                elif n==51 and val in ('scan1','scan2'):
                    if not edge and val==('scan2' if change else 'scan1') and t>=world['append_at']:result=d[val]
                elif n==51 and val=='received' and last('transfer'):
                    _,src,dest=last('transfer')
                    if not edge and src in ('scan1','scan2') and dest==d['destination']:
                        result=[src,len(d[src]),len('\f'.join(d[src]).encode('utf-8'))]
                elif n==52 and val=='receiver' and not edge:
                    result={**d['checkpoint'],**{str(k):d['segments'][k-1] for k in all_args('send')}}
                elif n==54 and val=='current':
                    if last('key')=='Enter':
                        f=[d['tree']['latest'],0,0];result={'keyboard':f,'reader':f}
                    else:result=d['focus']
                elif n==55 and val=='accessibility':result=last('layout')
                elif n==56 and val=='display' and last('compute'):
                    host,sign=last('compute')
                    if host==d['route']['authorized'] and d['route']['visible']:
                        a,b=d['operands']
                        result=[host, a+b if sign=='+' else a*b]
                elif n==57 and val in ('title','column'):
                    if not edge and (val=='title' or last('reveal')==['W2','column']):result=d[val]
                elif n==59 and val=='menu' and last('open')==d['surface']['column']:result=d['surface']['menu']
                elif n==59 and val=='result':result=[k for k,v in d['table'].items() if v==last('filter')]
                elif n==60 and val=='graph':
                    visited=['首页']+all_args('visit')
                    result={name:links for name,links in d['graph'].items() if name in visited}
                elif n==62 and val=='receipts':result=[[qty,qty<=d['feature']['preview_limit']] for qty in all_args('preview')]
                elif n==65 and val=='report':
                    if last('dismiss')==[d['dialog']['window'],'稍后处理'] and not edge:result=d[val]
                elif n==68 and val=='fresh' and last('invalidate'):
                    result=incident.get('new_amount') if edge else (events(t,'patch') or [None])[-1]
                elif n==70 and val=='counter':result=len(all_args('query'))
                elif n==71 and val=='busy':result={'retry_ms':d['service']['busy_ms']}
                elif n==71 and val=='response':
                    times=[a[0] for a in prefix if a[1]=='request']
                    if len(times)==2 and times[1]-times[0]>=d['service']['busy_ms']:result=d['service']
                elif n==72 and val=='meter':result=sum(d['channels'][k] for k in all_args('sample'))
                elif n==71 and val=='service':result={'name':d['service']['name']}
                elif n==70 and val=='reports':result=None
                else:result=d.get(val)
            elif n==20 and op=='fetch':
                result=d['prices'][val[1]]
            elif n==40 and op=='scan':
                name,lo,hi=val
                if d['grant']['active'] and name==d['grant']['scope'] and 1<=lo<=hi<=min(d['grant']['max_row'],5 if change else 10):
                    result=d['sheet'][lo-1:hi]
            elif n==60 and op=='visit':result=d['graph'].get(val)
            elif n==64 and op=='visit' and val in (['H','manual'],['I','account']):result=d[val[1]]
            elif n==66 and op=='lookup':result={'requested':val,'available':val in d['catalog'],'number':d['catalog'].get(val)}
            elif n==70 and op=='query':
                key=val if edge else val[1]
                if edge and key==incident.get('first_failure'):result='查询失败，已消耗次数'
                else:result=d['reports'][key]
            elif n==71 and op=='request':result='busy' if not all_args('request') else 'check_response'
            if result is None and op=='read':result='未提供该读取结果'
        except (IndexError,KeyError,ValueError,TypeError,AttributeError):
            result='读取请求不满足可见条件'
        if result is not None:visible.append(dict(ms=t,operation=op,key=val,result=result))
    return timeline,visible
