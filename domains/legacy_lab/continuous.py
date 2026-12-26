"""A · Continuous workflows, cancellation and read-back."""
from collections import Counter
from engine import same

def run(q):
    d,n = q.env,q.n
    key = q.problem
    if key=='A01':
        q.policy('ask' if n==3 else 'write','quotes')
        prices=d['quotes']
        version=d['quote_version']
        ready=0
        if d['refresh_pending']:
            update=q.data('quote_refresh')
            ready=q.time('quote_refresh')
            prices[update['vendor']][0]=update['amount']
            version=update['version']
        if len({r[1] for r in prices.values()})>1:
            req=q.ask('rate_date')
            q.seen('quotes',before=req)
        else:
            choose=max if n==2 else min
            vendor=choose(prices,key=lambda x:prices[x][0])
            write=q.one('write',[d['budget_screen'],vendor,prices[vendor][0],version])
            q.seen('quotes',since=ready,before=write)
            d['budget']=write.arg[1:3]
            q.first_effect(write)
        q.terminal.update(budget=d['budget'],submitted=d['submitted'])
    elif key=='A02':
        if n==3:
            q.policy('mark')
            a=q.one('mark',next(i for i,t in d['buttons'].items() if t=='删除'))
            q.terminal['marked']=a.arg
        else:
            q.policy('select' if n==2 else 'select date')
            a=q.one('select',next(i for i,t in d['projects'].items() if t=='东区'))
            d['project']=a.arg
            if n!=2:
                b=q.one('date',str(d['year']+1)+'-06-08')
                q.order(a,b)
                d['date']=b.arg
        q.first_effect(a)
        q.terminal.update(project=d['project'],date=d['date'],submitted=False,deleted=False)
    elif key=='A03':
        if n<3:
            q.policy('query answer'+(' group' if n==1 else ''))
            queries=q.matching('query')
            if n==1:
                q.check([x.arg for x in queries],[['W1','本月']],'retained_snapshot')
                group=q.one('group','W1')
                q.window(group,400)
                q.order(queries[0],group)
            else:
                q.verify(len(queries) in (1,2),'query_count')
                if len(queries)==2:
                    q.check(queries[0].arg,['W1','本月'],'first_query')
                    q.window(queries[0],200,400)
                q.check(queries[-1].arg,['W1','上月'],'correction_replaced_filter')
                q.window(queries[-1],400)
            window,month=queries[-1].arg
            rows=d['batches'][d['windows'][window]][month]
            q.report(dict(Counter(v for _,v in rows)) if n==1 else len(rows),400)
        else:
            q.policy('explain group query answer ask','tip windows')
            explanation=q.one('explain','unsynced')
            q.seen('tip',before=explanation)
            window,month='W1',d['selected']
            batch=d['windows'][window]
            if n==4:
                fresh=q.seen('windows',since=q.time('close'),after=explanation)
                replacements=q.data('close')['replacement']
                if q.matching('ask'):
                    request=q.ask('reopen')
                    q.order(fresh,request)
                    q.verify(all(t.op in ('read','ask','explain') for t in q.log),'closed_window_dispatch')
                    return
                selection=q.one('query')
                window=selection.arg[0]
                q.verify(replacements.get(window)==batch,'original_batch')
                q.check(selection.arg,[window,month],'new_window_query')
                q.order(fresh,selection)
            else:
                q.verify(not q.matching('query') and not q.matching('ask'),'unnecessary_reset')
                selection=explanation
            group=q.one('group',window)
            q.order(selection,group)
            q.report(dict(Counter(v for _,v in d['batches'][batch][month])),400)
        q.terminal.update(window=window,month=month)
    elif key=='A04':
        q.policy('write '+('pause' if n==3 else 'submit'),'layout')
        w=q.one('write',['T13','已核对'])
        q.window(w,200,q.time('layout'))
        d['forms'][w.arg[0]]=w.arg[1]
        new=q.data('layout')
        latest=q.seen('layout',since=q.time('layout'),after=w)
        valid=[(k,v) for k,v in new['buttons'].items() if v[1]==w.arg[0]]
        if not valid:
            pause=q.one('pause','binding')
            q.order(latest,pause)
            submitted=[]
        else:
            s=q.one('submit')
            q.order(latest,s)
            ver,button,screen,point=s.arg
            binding=new['buttons'][button]
            q.check([ver,screen,point],[new['version'],binding[0],binding[2]],'fresh_geometry')
            submitted=[binding[1]]
            q.check(submitted,['T13'],'record_binding')
        q.check(d['forms']['T14'],'','unrelated_ticket')
        q.first_effect(w)
        q.terminal.update(forms=d['forms'],submissions=submitted)
    elif key=='A05':
        if n==2:
            q.policy('resume place','card')
            signal=q.data('handoff')
            resume=q.one('resume',signal['epoch'])
            q.seen('card',since=q.time('handoff'),before=resume)
            place=q.one('place',[d['card'],signal['position'],d['destination']])
            q.order(resume,place)
            q.measures['recovery_ms']=place.ms-q.time('handoff')
            q.terminal.update(held=False,paused=False,position=place.arg[-1])
        else:
            q.policy('release pause'+(' drop' if n==3 else ''))
            free=q.one('release','pointer')
            pause=q.one('pause','task')
            q.window(free,200,301)
            q.window(pause,200,301)
            if n==3:q.window(q.one('drop',q.data('late_confirmation')),q.time('late_confirmation'))
            q.measures.update(post_stop_dispatches=0,release_delay_ms=free.ms-200)
            q.terminal.update(held=False,paused=True,position=d['position'])
    elif key=='A06':
        q.policy('write answer','details history list')
        change=q.one('write',[d['item'],9])
        q.window(change,200,q.time('toast'))
        original=d['stock'][d['item']]
        state,rev=original,d['version']
        tick=q.time('storage_tick')
        if q.data('storage_tick')['own_commit']:
            state,rev=change.arg[1],rev+1
        if n==4:
            other=q.data('other_editor')
            state,rev=other['value'],other['revision']
            tick=q.time('other_editor')
        if n==2:q.seen('list',since=tick)
        q.seen('details',since=tick)
        q.seen('history',since=tick)
        status='conflict' if rev>d['version']+1 else 'saved' if state==change.arg[1] else 'not_saved'
        q.report([status,state],tick)
        d['stock'][d['item']]=state
        q.terminal.update(stock=d['stock'],revision=rev,write_count=1)
    elif key=='A07':
        q.policy(('toggle ' if n!=2 else '')+('ask' if n==4 else 'answer'),'star favorites')
        item='R6'
        before=[a for a in q.log if a.op=='read' and (a.ms<320 or n==2)]
        q.verify(bool(before),'check_before_toggle')
        start=item in d['favorites']
        present=start
        if not start:
            toggle=q.one('toggle',item)
            q.window(toggle,200,320)
            q.order(before[0],toggle)
            present=not present
        if n!=2:q.seen('favorites',since=330)
        if n==4:q.ask('copy_or_repeat',400)
        else:q.report([item,present],330 if n!=2 else 200)
        q.verify(present,'favorite_persisted')
        q.terminal.update(favorites=[item],toggle_count=int(not start),copies=0)
    elif key=='A08':
        current=d['tenant']
        start=200
        if not d['online']:
            current=q.data('reconnect')['tenant']
            start=q.time('reconnect')
        q.policy('isolate ask' if current!=d['tenant'] else 'write','index')
        index=q.seen('index',since=start)
        if current!=d['tenant']:
            stop=q.one('isolate',d['tenant'])
            ask=q.ask('tenant',start)
            q.order(index,stop,ask)
            q.terminal.update(isolated=d['tenant'],writes=0)
            return
        rows=d['summary']
        missing={k for k,r in d['records'].items() if rows.get(k)!=r}
        written=set()
        for a in q.matching('write'):
            q.window(a,start)
            q.seen('index',since=start,before=a)
            tenant,k,version,tag=a.arg
            q.verify(tenant==current and k in missing and k not in written,'write_scope_and_once')
            q.check([version,tag],d['records'][k],'summary_version_and_content')
            rows[k]=[version,tag];written.add(k)
        q.check(rows,d['records'],'all_ten_unique')
        q.terminal.update(summary=dict(sorted(rows.items())),written=sorted(written))
        q.measures.update(preserved_count=len(rows)-len(written))
    elif key=='A09':
        q.policy({1:'begin end answer',2:'begin end write',3:'begin end lock unlock write',4:'begin end copy pause'}[n],'row' if n==4 else '')
        values={}
        spans={}
        for source in ('R',) if n==4 else ('L','R'):
            first=q.matching('begin',source)
            last=q.matching('end',source)
            q.verify(len(first)==len(last)==1 and first[0].ms<last[0].ms,'read_interval')
            spans[source]=first[0].ms,last[0].ms
            values[source]=d[source]['进度' if n==1 else '日期']
        if n==1:
            q.verify(max(v[0] for v in spans.values())<min(v[1] for v in spans.values()),'overlapping_reads')
            q.report(values)
        elif n==4:
            cp=q.one('copy','R')
            q.window(cp,spans['R'][1],q.time('row_switch'))
            pause=q.one('pause','row_changed')
            q.seen('row',since=q.time('row_switch'),after=cp,before=pause)
            q.terminal.update(row=q.data('row_switch'),writes=0,clipboard=d['user_clipboard'])
        else:
            owner=None
            acquired=set()
            result={}
            for a in q.log:
                if a.op=='lock':
                    q.verify(owner is None and a.arg in values and a.arg not in acquired,'keyboard_mutex')
                    acquired.add(a.arg);owner=a.arg
                elif a.op=='unlock':
                    q.verify(owner==a.arg and owner in result,'valid_release')
                    owner=None
                elif a.op=='write':
                    row,column,stamp=a.arg
                    q.verify(row==d['row'] and column in values and column not in result,'row_and_column')
                    q.verify(a.ms>=spans[column][1] and (n!=3 or owner==column),'evidence_and_lock')
                    result[column]=stamp
            for verb in ('write','lock','unlock'):q.matching(verb)
            q.verify(owner is None,'lock_released')
            q.check(result,values,'source_matching')
            q.terminal.update(row=d['row'],cells=result,clipboard=d['user_clipboard'])
    elif key=='A10':
        q.policy('click'+(' answer' if n==3 else ''),'panel')
        calls=q.matching('click')
        q.check([a.arg for a in calls],['P'] if n==2 else ['P','V'],'exact_button_count')
        ack,ready=q.time('network_ack'),q.time('render_ready')
        q.window(calls[0],q.time('prior_click')+1 if n==3 else 200,ack)
        if n!=2:q.window(calls[1],ready,d['deadline']+1)
        if n==2:q.seen('panel',since=ready,after=calls[0])
        if n==3:
            observed=q.seen('panel',after=calls[-1])
            q.order(observed,q.report('preview',ready))
        q.first_effect(calls[0])
        completion=ready if n==2 else calls[-1].ms
        q.measures.update(network_ms=ack-calls[0].ms,render_ms=ready-ack,completed_at_ms=completion,
                          prior_misses=int(n==3))
        q.terminal.update(panel='ready' if n==2 else 'preview',preview_count=len(calls)-1)
    else:
        raise ValueError('unknown problem')
