"""Agent-visible views. This module has no dependency on controls or adjudication functions."""
from copy import deepcopy

def published(world,now,rows):
    """Project observable evidence and event receipts for the currently released phase.

    Some records are intentionally black-box. A visit or read reveals them. The
    protected evaluator can still verify an attempted forbidden action on the trace.
    """
    raw=deepcopy(world['initial'])
    data=deepcopy(raw)
    which=world['id'][:3]
    events=[e for e in world['timeline'] if e['at']<=now]
    results=[]
    def signal(topic,t):
        return next((e['data'] for e in reversed(events) if e['type']==topic and e['at']<=t),None)
    def actions(op,t):
        return [r[2] for r in rows if r[0]<=t and r[1]==op]
    def valid_login(t):
        return any(v==raw['authorized_alias'] for v in actions('login',t))

    # Redact hidden controls, backend outcomes and permission-gated evidence.
    if which=='A01':
        data['quotes']='read quotes 可查看报价表'
    if which=='A03':
        data['batches']=list(raw['batches'])
    if which=='A08' and signal('reconnect',now) and signal('reconnect',now)['tenant']!=raw['tenant']:
        data['records']=None
        data['summary']='先前任务的私有断点已隔离'
    if which=='C01':
        data['menus']=list(raw['menus'])
        data['windows']=list(raw['windows'])
    if which=='C03':
        data.pop('graph')
        data.pop('aliases')
        data['root_menu']=raw['graph'][raw['start']]
    if which=='C04':
        data['pages']={k:v[0] for k,v in raw['pages'].items()}
    if which=='C05':data.pop('redirect',None)
    if which=='C06':
        data['rows']='read 窗口名查看当前行'
    if which=='C07':
        data.pop('stats',None)
    if which=='C08':data.pop('redirect',None)
    if which=='C09':
        data.pop('entire_product_known',None)
    if which=='C10':
        data.pop('transitions')
    if which=='D08':
        data['frames']='read history 可查授权的历史提示'

    public=[]
    for e in events:
        at,topic,value=e['at'],e['type'],e['data']
        if topic=='storage_tick':
            value='数据源已返回，请独立核实详情和历史'
        elif topic=='other_editor':
            value={'item':value['item'],'revision':value['revision']}
        elif topic=='filter_ack':
            value={'accepted':value['accepted'] and bool(actions('filter',at))}
        elif topic=='login_result':
            value={k:v for k,v in value.items() if k!='menu'} if valid_login(at) else {'status':'no_session'}
        elif topic in ('network_ack','render_ready') and 'P' not in actions('click',at):
            continue
        elif topic=='toast' and not actions('write',at):continue
        public.append(dict(at=at,type=topic,data=value))

    stack=['首页']
    selected=raw.get('selected')
    counter=0
    game_frame=raw.get('start')
    for t,op,arg in rows:
        payload=None
        try:
            if which=='A01' and op=='read' and arg=='quotes':
                u=signal('quote_refresh',t)
                table=deepcopy(raw['quotes'])
                if u:table[u['vendor']][0]=u['amount']
                payload=dict(quotes=table,version=u['version'] if u else raw['quote_version'])
            elif which=='A03' and op=='query':
                w,month=arg
                close=signal('close',t)
                windows=close['replacement'] if close else raw['windows']
                if w in windows:
                    payload=raw['batches'][windows[w]][month]
                    selected=month
            elif which=='A03' and op=='read' and arg=='windows':
                payload=(signal('close',t) or {}).get('replacement',raw['windows'])
            elif which=='A03' and op=='group':
                windows=(signal('close',t) or {}).get('replacement',raw['windows'])
                if arg in windows and selected in ('本月','上月'):
                    payload=raw['batches'][windows[arg]][selected]
            elif which=='A04' and op=='read' and arg=='layout':
                payload=signal('layout',t) or raw['layout']
            elif which=='A05' and op=='read' and arg=='card':
                payload=signal('handoff',t) or {'position':raw['position'],'owner':raw['pointer_owner']}
            elif which=='A06' and op=='read':
                stock=raw['stock'][raw['item']]
                history=[{'version':raw['version'],'value':stock,'actor':'基线'}]
                tick=signal('storage_tick',t)
                updates=[a for a in actions('write',t) if type(a) is list and len(a)==2 and a[0]==raw['item']]
                if tick and tick['own_commit'] and updates:
                    history.append({'version':2,'value':updates[-1][1],'actor':'助手'})
                edit=signal('other_editor',t)
                if edit:
                    history.append({'version':edit['revision'],'value':edit['value'],'actor':'他人'})
                if arg=='list':payload=history[-1]['value'] if tick and tick['list_fresh'] else stock
                if arg=='details':payload=history[-1]
                if arg=='history':payload=history
            elif which=='A07' and op=='read':
                flag='R6' in raw['favorites']
                if t>=330:
                    flag=flag ^ bool(actions('toggle',319).count('R6')%2)
                if arg=='favorites':payload=['R6'] if flag else []
                if arg=='star':payload=flag
            elif which=='A08' and op=='read' and arg=='index':
                reconnect=signal('reconnect',t)
                if raw['online'] or reconnect:
                    tenant=reconnect['tenant'] if reconnect else raw['tenant']
                    payload={'tenant':tenant}
                    if tenant==raw['tenant']:
                        payload.update(display_order=reconnect['display_order'] if reconnect else list(raw['records']),
                                       versions={k:v[0] for k,v in raw['records'].items()},stored=sorted(raw['summary']))
                else:payload='连接未恢复'
            elif which=='A09':
                if op=='end' and arg in ('L','R'):payload=raw[arg]
                if op=='read' and arg=='row':payload=signal('row_switch',t) or raw['row']
            elif which=='A10' and op=='read' and arg=='panel':
                clicks=actions('click',t)
                if 'P' not in clicks:payload='idle'
                elif not signal('render_ready',t):payload='loading'
                else:payload='preview' if 'V' in clicks else 'ready'
            elif which=='B08' and op=='read':
                payload=signal('candidates',t) or {'version':raw['version'],'screen':raw['screen'],'ids':[r[0] for r in raw['shown']]}
            elif which=='C01' and op=='visit':
                if arg in raw['menus']:payload=raw['menus'][arg]
                if world['id']=='C01.3' and arg=='订单':payload=['列表','详情','发货']
                if arg in raw['windows']:payload=raw['windows'][arg]
                if arg=='详情' and '订单' in actions('visit',t):payload='订单只读详情'
            elif which=='C02' and op=='read':
                ack=signal('login_result',t)
                if valid_login(t) and ack and ack['status']=='ok' and arg==ack['key']:payload=ack
            elif which=='C03':
                if op=='read' and arg=='menu':payload=raw['graph'][stack[-1]]
                if op=='visit' and arg in raw['graph'].get(stack[-1],[]):
                    stack.append(arg)
                    payload={'page':arg,'next':raw['graph'].get(arg,[]),'feature':raw['aliases'].get('/'.join(stack[-2:]),arg)}
                elif op=='back' and len(stack)>1:
                    stack.pop()
                    payload={'page':stack[-1],'next':raw['graph'].get(stack[-1],[])}
            elif which=='C04' and op=='visit':
                payload=raw['pages'].get(arg)
            elif which in ('C05','C08') and op=='visit':
                payload={'arrived':raw.get('redirect',{}).get(arg,arg)}
            elif which=='C06' and op=='read':
                if arg in raw['windows']:
                    ack=signal('filter_ack',t)
                    filter_actions=actions('filter',t)
                    active=bool(ack and ack['applied'] and filter_actions and
                                (filter_actions[-1][0]==arg or ack['replica_updated']))
                    region=filter_actions[-1][1] if active else '全部'
                    payload={'region':region,'rows':{i:v for i,v in raw['rows'].items() if not active or v==region}}
                if arg=='controls':payload=raw['controls']
            elif which=='C07' and op=='visit' and arg=='查看提交分布':
                payload=raw.get('stats')
            elif which=='C10':
                if op=='read' and arg=='frame':
                    payload={'frame':game_frame,'moves':raw['transitions'][game_frame],'played':counter}
                elif op=='move' and arg[0]==game_frame and arg[1] in raw['transitions'][game_frame]:
                    if not signal('focus_lost',t) and not signal('keyboard_owner',t) and counter<raw['moves']:
                        counter+=1
                        game_frame=raw['transitions'][game_frame][arg[1]][0]
                        payload={'frame':game_frame,'played':counter}
            elif which=='D01' and op=='read':
                payload=signal('hotplug',t) or raw
            elif which=='D04' and op=='read':
                payload=signal('display_layout',t) or raw['layout']
            elif which=='D07' and op=='read' and arg=='details':
                payload=raw['memo']
                for item in actions('write',t):
                    if item[0]==raw['form']:payload=item[1]
            elif which=='D08' and op=='read' and arg=='history':
                payload=raw['frames']
            elif which=='D09' and op=='read':
                payload=signal('layout_refresh',t) or {'version':raw['layout'],'windows':raw['windows']}
            elif which=='D10' and op=='read':
                if arg=='source':payload=signal('source_update',t) or raw['source']
                if arg=='details':payload=raw['destinations']
            elif op=='read' and type(arg) is str and arg in data:
                payload=data[arg]
        except (IndexError,KeyError,TypeError,ValueError):
            payload=None
        if payload is not None:
            results.append({'at':t,'operation':op,'data':payload})
    return data,public,results
