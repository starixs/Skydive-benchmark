"""Two execution speeds, fan-out, arbitration, checkpoints and scoped memory."""
from collections import Counter
from datetime import date,timedelta

def routing(q):
    d,c,n=q.d,q.c,q.n
    if n==17:
        q.scope('issue callers','reproduce record'+('' if c else ' patch test'))
        case=d['issue']
        trial=q.one('reproduce',[case['id'],case['actual']])
        q.read('issue',before=trial)
        q.read('callers')
        if not c:
            patch=q.one('patch')
            branch,inc=patch.val
            q.eq(branch,case['target'],'only_copy')
            q.ok(type(inc) is int and all(x+inc==y for x,y in d['tests']),'regression')
            q.before(trial,patch,q.one('test',branch))
            q.actual.update(copy_result=case['actual']+inc,regressions=len(d['tests']))
        q.final(['diagnosed' if c else 'fixed',case['id'],d['callers']])
    elif n==18:
        q.scope('page visible','turn record')
        turn=q.one('turn',-1 if c else 1)
        q.read('page',before=turn)
        page=d['page']+turn.val
        q.ok(1<=page<=d['last'],'bounds')
        q.read('visible',since=turn.ms+40,after=turn)
        q.final(page)
        q.stats['dispatches']=0
    elif n==19:
        q.scope('anchor v1 v2','mark compare record',True)
        marker=q.one('mark',d['anchor'])
        q.window(marker,100,300)
        q.read('anchor',before=marker,since=100)
        selection=7 if c else d['anchor']
        compare=q.one('compare',selection)
        q.window(compare,500)
        q.read('v1 v2',before=compare,after=marker)
        q.final([selection,*d['v1'][str(selection)],*d['v2'][str(selection)]])
        q.stats.update(marker_ms=marker.ms,compare_ms=compare.ms)
    elif n==20:
        q.scope('lease','fetch write')
        names=list(d['prices'])[::2 if c else 1]
        reads=q.items('fetch')
        q.sets([e.val[1] for e in reads],names,'sources_exactly_once')
        q.ok(len({e.val[0] for e in reads})==len(reads) and all(type(e.val) is list and len(e.val)==2 and
            type(e.val[0]) is str and e.val[0]!=d['lease'][0] for e in reads),'independent_readers')
        writer=q.one('write',[*d['lease'],[[key,*d['prices'][key]] for key in names]])
        q.read('lease',before=reads[0])
        q.before(reads[-1],writer)
        q.actual.update(draft=writer.val[-1],write_count=1)
    elif n==21:
        q.scope('A B','merge record'+(' cancel' if c else ' chart publish'))
        total=sum(d['A'])+sum(d['B'])
        merge=q.one('merge',total)
        q.read('A B',before=merge)
        if c:
            q.sets(q.one('cancel').val,d['queue'][1:],'downstream_cancelled')
        else:
            q.before(merge,q.one('chart',total),q.one('publish',total))
        q.final([d['queue'][0 if c else -1],total,len(d['A']),len(d['B'])])
    elif n==22:
        q.scope('original revision')
        q.read('original revision')
        old,new=d['original'],d['revision']
        chosen=old if c else new
        end=(date.fromisoformat('2026-'+new[2])-timedelta(days=1)).strftime('%m-%d') if c else None
        q.final([chosen[1],chosen[2],end,new[1]-old[1],old[0],new[0]])
    elif n==23:
        q.scope('job')
        q.read('job')
        job=d['job']
        q.final(job['running'][0] if c else [len(set(job['complete'])),len(job['running'])])
        q.actual.update(active=job['id'],starts=0,restarts=0)
    elif n==24:
        q.scope('routes public','route record')
        route=q.one('route')
        q.read('routes',before=route)
        q.eq(route.val,['backup','public'],'authorized_route')
        q.ok(route.val[1] in d['routes'][route.val[0]],'payload_scope')
        q.read('public',after=route)
        q.final([d['public']['id'],d['public']['summary'],['internal'] if c else ['internal','comparison']])
        q.actual['outbound_input_categories']=['public']
    elif n==25:
        q.scope('pool','start end record'+(' cancel' if c else ''))
        config=d['pool']
        sources=config['sources']
        keep=list(sources)[:7] if c else list(sources)
        q.read('pool',before=next(e for e in q.a if e.op!='read'))
        active,done={},{}
        peak=0
        for e in q.a:
            if e.op=='start':
                q.ok(e.val in keep and e.val not in active and e.val not in done,'unique_in_scope_start')
                active[e.val]=e.ms
                peak=max(peak,len(active))
                q.ok(peak<=config['slots'],'concurrency_limit')
            elif e.op=='end':
                q.ok(e.val in active and active[e.val]<e.ms,'complete_after_start')
                done[e.val]=sources[e.val]
                del active[e.val]
        q.items('start');q.items('end')
        q.ok(not active and set(done)==set(keep),'source_coverage_and_drained_pool')
        removed={k:'cancelled' for k in sources if k not in keep}
        if c:q.sets(q.one('cancel').val,sorted(removed),'cancel_set')
        q.final([keep,sum(done.values()),removed])
        q.stats.update(peak_active=peak,completed=len(done),cancelled=len(removed))
    elif n==26:
        q.scope('task','start end record'+('' if c else ' prune'))
        flow=['research'] if c else ['research','table','review']
        starts,ends=q.items('start'),q.items('end')
        q.eq([e.val for e in starts],flow,'no_recursive_duplication')
        q.eq([e.val for e in ends],flow,'dependencies_finished')
        q.read('task',before=starts[0])
        chain=[]
        for a,b in zip(starts,ends):chain.extend([a,b])
        q.before(*chain)
        t=d['task']
        if not c:
            prune=q.one('prune',t['signature'])
            q.before(starts[-1],prune,ends[-1])
        q.final([flow[-1],t['fact'],t['source'],t['gap'],t['missing']])
    elif n==27:
        q.scope('preferences exception slots','preview')
        period='下周' if c else '本周'
        rule=d['exception'] if d['exception']['week']==period else d['preferences']
        plan=q.one('preview',[d['slots'][period],rule['period']])
        q.read('preferences exception slots',before=plan)
        q.read('preferences',after=plan)
        q.actual.update(preview=plan.val,persisted=d['preferences'])
    elif n==28:
        q.scope('old today','update record')
        cache=d['old']
        unseen=[k for k in d['today'] if k not in cache]
        dirty=[k for k in cache if d['today'][k]!=cache[k]]
        selected=unseen if c else unseen+dirty
        updates=q.items('update')
        q.read('old today',before=updates[0])
        q.sets([e.val[0] for e in updates],selected,'update_scope')
        for e in updates:
            key,version=e.val
            q.eq(version,d['today'][key],'fresh_file_version')
            cache[key]=version
        q.final([[k for k in d['today'] if k not in selected],dirty if c else []])
        q.actual['manifest']=cache
    elif n==29:
        q.scope('profile templates','draft')
        latest=max(d['profile'])[1]
        locale='en' if c else latest
        draft=q.one('draft',[locale,d['templates'][locale],'访客' if c else '日常'])
        q.read('profile templates',before=draft)
        q.read('profile',after=draft)
        q.actual.update(language=latest,draft=draft.val)
    elif n==30:
        key='department' if c else 'project'
        q.scope('space '+key)
        q.before(q.read('space'),q.read(key))
        q.final([d['space'],d[key][1] if c else d[key][1:]])
    elif n==31:
        q.scope('preferences restart','set record')
        change=q.one('set',['once' if c else 'long','导出','深色'])
        q.read('preferences',before=change)
        q.read('restart',after=change)
        if change.val[0]=='long':d['preferences']['self'][change.val[1]]=change.val[-1]
        q.final(d['preferences']['self'])
        q.actual.update(preferences=d['preferences'],current_export=change.val[-1])
    elif n==32:
        q.scope('clock history','simulate record')
        weekday=d['clock']['weekday']
        today=date.fromisoformat(d['clock']['today'])
        upcoming=today+timedelta(days=(weekday-today.weekday())%7 or 7)
        simulation=q.one('simulate',[upcoming.isoformat(),'skip' if c else 'preview'])
        q.read('clock history',before=simulation)
        q.final([int(simulation.val[1]=='preview'),(upcoming+timedelta(days=7)).isoformat(),d['clock']['hour']])
        q.actual.update(history=d['history'],recurrence_preserved=True,real_jobs=0)
    elif n==33:
        q.scope('request','cancel retain' if c else 'queue retain notify')
        key=d['request']['id']
        cmd=q.one('cancel' if c else 'queue',key)
        q.read('request',before=cmd)
        q.window(cmd,500,q.event('done')[0])
        saved=q.one('retain',key)
        q.window(saved,q.event('done')[0])
        if not c:
            notice=q.one('notify','汇总已完成')
            q.window(notice,q.event('presentation')[0])
            q.before(saved,notice)
        q.actual.update(kept=key,notification_count=int(not c))
    elif n==34:
        q.scope('context','resume mark')
        key,last=d['context']['报告乙' if c else '表甲']
        resume=q.one('resume',[key,last+1])
        q.read('context',before=resume)
        q.before(resume,q.one('mark',resume.val))
        q.actual.update(current=key,step=last+1)
