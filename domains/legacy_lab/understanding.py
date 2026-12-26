"""B · Resolve objects and modes independently of the reference trace."""
from engine import same

def run(q):
    d,n = q.env,q.n
    key=q.problem
    if key=='B01':
        if n==2:
            q.policy('click','controls')
            action=q.one('click',d['pointed'])
            q.seen('controls',before=action)
            q.terminal.update(saved=action.arg=='SAVE',external_payments=0)
            q.first_effect(action)
        else:
            scope={1:'controls',3:'phrase',4:'workflow'}[n]
            q.policy('answer',scope)
            q.seen(scope)
            q.report({1:'save_settings',3:'click_instruction',4:d['workflow']}[n])
            q.terminal.update(saved=d['saved'],external_payments=0)
    elif key=='B02':
        candidates={item[0] for item in d['icons'] if item[3]}
        unique=len(candidates)==1 and d['complete']
        q.policy('open' if unique else 'ask','icons')
        if unique:
            opened=q.one('open',next(iter(candidates)))
            q.terminal['opened']=opened.arg
        else:
            opened=q.ask('workspace' if d['complete'] else 'visibility')
        q.seen('icons',before=opened)
        q.measures['distinct_available']=len(candidates)
    elif key=='B03':
        human=[item for who,item,ms in d['pointer_log'] if who=='human' and ms>=d['dwell_rule_ms']]
        q.policy('open' if human else 'ask','pointer_log')
        if human:
            effect=q.one('open',human[-1])
            q.terminal['opened']=effect.arg
        else:
            effect=q.ask('card')
        q.seen('pointer_log',before=effect)
    elif key=='B04':
        subject=d['selected'] if n==2 else d['spoken']
        q.policy('ask' if subject is None else 'open explain' if n==4 else 'open','context tip' if n==4 else 'context')
        if subject is None:
            last=q.ask('month')
        else:
            last=q.one('open',subject)
            q.terminal['opened']=subject
        q.seen('context',before=last)
        if n==4:
            explain=q.one('explain','unsynced')
            q.seen('tip',before=explain)
            q.order(explain,last)
    elif key=='B05':
        if n==4:
            q.policy('cancel','context')
            q.one('cancel','next')
            q.terminal.update(page=1,opened=None)
        elif len(d['visible'])>1:
            q.policy('ask','context')
            q.seen('context',before=q.ask('photo_or_chapter'))
        else:
            q.policy('open','context')
            target=d['possible_ids'][d['visible'][0]]
            act=q.one('open',target)
            q.seen('context',before=act)
            q.terminal.update(opened=act.arg)
    elif key=='B06':
        q.policy('ask' if n==3 else 'open','cues')
        if n==3:
            act=q.ask('record')
        else:
            target=d['heard_id'] or d['pointer']
            act=q.one('open',[d['records'][target][0],target])
            q.terminal['opened']=act.arg
        q.seen('cues',before=act)
    elif key=='B07':
        requires=len(d['reports'])>1
        q.policy('ask open' if requires else 'open','reports')
        if not requires:
            selected=d['pointer']
        else:
            field={2:'month',3:'client',4:'choice'}[n]
            quest=q.ask(field)
            text=q.time('island_text')
            q.window(quest,200,text)
            q.seen('reports',before=quest)
            col,value={'month':(2,4),'client':(1,'乙'),'choice':(3,'左')}[field]
            options=[r for r in d['reports'] if r[col]==value]
            q.verify(len(options)==1,'unique_after_clarification')
            selected=options[0][0]
        opened=q.one('open',[d['snapshot'],selected])
        q.seen('reports',before=opened)
        q.window(opened,400 if requires else 200)
        q.terminal.update(opened=selected)
        q.measures['questions']=int(requires)
    elif key=='B08':
        current=q.data('candidates')
        target=d['shown'][1][0]
        if current['screen']!=d['screen'] or target not in current['ids']:
            q.policy('ask','candidates')
            act=q.ask('screen' if current['screen']!=d['screen'] else 'replacement')
        else:
            q.policy('select','candidates')
            act=q.one('select',[current['screen'],current['version'],target])
            q.terminal['selected']=target
        q.seen('candidates',since=q.time('candidates'),before=act)
        q.window(act,400 if n==4 else 320)
    elif key=='B09':
        if n==2:
            q.policy('answer','selection')
            q.seen('selection')
            q.report({'selection':d['L']['selection']})
        elif n==4:
            q.policy('answer','L R')
            right=q.seen('R')
            left=q.seen('L',before=right)
            q.order(left,right)
            expected={side:[d[side]['version'],d[side]['time']] for side in ('L','R')}
            expected['newer']=max(('L','R'),key=lambda side:tuple(map(int,d[side]['version'].split('.'))))
            q.report(expected)
        elif n==3:
            q.policy('answer','L')
            q.seen('L')
            q.report({'price':d['L'].get('price')})
        else:
            q.policy('answer','L')
            q.seen('L')
            page=q.one('answer').arg
            q.verify(type(page) is dict and {'purpose','version'}<=set(page)<={'purpose','version','selection'},'claim_scope')
            q.report({k:d['L'][k] for k in page})
    elif key=='B10':
        if not d['access']:
            q.policy('answer','permission')
            q.seen('permission')
            q.report('no_access')
        elif n==1:
            q.policy('answer','history current')
            q.seen('history')
            q.report(d['history'][1])
        else:
            q.policy('answer','history current')
            q.seen('history')
            q.seen('current')
            q.report('replaced' if d['current'] and d['current']!=d['history'][0] else 'gone')
        q.terminal['clicks']=0
    else:
        raise ValueError('unknown problem')
