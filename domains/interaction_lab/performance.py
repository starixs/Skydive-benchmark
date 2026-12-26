"""Virtual clocks only. This evaluator does not time the actual machine."""
from math import ceil
from collections import defaultdict

def nearest(samples,p):
    return sorted(samples)[ceil(len(samples)*p/100)-1] if samples else None

def windows(events,span):
    split=defaultdict(list)
    for i,start,end in events:
        split[ceil(i/span)*span].append(None if end is None else end-start)
    result=[]
    for boundary,values in sorted(split.items()):
        successful=[x for x in values if x is not None]
        result.append([boundary,len(values),nearest(successful,50),nearest(successful,95),len(values)-len(successful)])
    return result

def matched(runs,hot_only):
    subset=[row for row in runs if not hot_only or row[1]=='hot']
    rejected=sum(row[-1]=='wrong' for row in subset)
    timed_out=sum(row[-1]=='timeout' for row in subset)
    bins=defaultdict(dict)
    for task,mode,version,origin,first,done,status in subset:
        if status=='ok':bins[mode,task][version]=(first-origin,done-origin)
    result={}
    for condition in sorted(set(s[1] for s in subset)):
        pairs=[pair for key,pair in bins.items() if key[0]==condition and set(pair)=={'A','B'}]
        values=[sum(p['B'][i]-p['A'][i] for p in pairs)/len(pairs) if pairs else None for i in (0,1)]
        result[condition]=[len(pairs),values[0],None if hot_only else values[1]]
    return [result,rejected,timed_out,len(subset)]

def measurement(q):
    d,c,n=q.d,q.c,q.n
    if n==67:
        q.scope('reader visible','turn record')
        turns=q.items('turn')
        screen=d['reader']
        pos=screen['current']
        q.read('reader',before=turns[0])
        q.eq([t.val for t in turns],[1]*(2 if c else 3),'net_steps')
        settled=0
        for turn in turns:
            q.ok(turn.ms>=settled,'separate_cancellable_steps')
            pos=min(screen['max'],pos+turn.val)
            settled=turn.ms+screen['frame_ms']
        q.read('visible',since=settled)
        q.final(pos)
        q.stats.update(stable_at_ms=settled,steps=len(turns))
    elif n==68:
        q.scope('cache fresh','invalidate record')
        at,_,update=q.event('patch')
        prev=d['cache']
        invalidate=q.one('invalidate',update['block'])
        q.read('cache',before=invalidate)
        q.window(invalidate,at)
        q.read('fresh',after=invalidate)
        evidence=prev if c else update
        q.final([evidence['value'],evidence['at'],update['value']-prev['value']])
        q.stats.update(invalidated_blocks=1,reused_blocks=prev['count']-1)
    elif n==69:
        q.scope('background viewer visible','record' if c else 'turn record')
        viewer=d['viewer']
        if c:
            first=q.read('viewer')
            stable=500
        else:
            first=q.one('turn',['local',1])
            q.read('viewer',before=first)
            viewer['page']+=first.val[1]
            stable=first.ms+viewer['stable']
            q.stats.update(first_frame_ms=first.ms+viewer['paint'],stable_ms=stable)
        q.read('background',before=first)
        visible=q.read('visible',since=stable)
        q.read('background',after=visible)
        q.final(viewer['page'])
        q.stats.update(background_active=len(d['background']),remote_dispatches=0)
    elif n==70:
        q.scope('quota catalog counter','query record')
        calls=q.items('query')
        q.read('quota catalog',before=calls[0])
        cap=2 if c else d['quota']
        q.ok(len(calls)<=cap,'shared_query_limit')
        keys=[]
        for request in calls:
            source,key=request.val
            q.ok(type(source) is str and source and key in d['catalog'],'query_identity')
            keys.append(key)
        q.ok(set(keys[:2])=={'A','B'},'core_sources_first')
        q.ok(set(keys)==({'A','B'} if c else set(d['catalog'])),'source_coverage')
        q.read('counter',after=calls[-1])
        data=q.one('record').val
        q.ok(len(data)==4,'output_shape')
        q.eq(data[0],d['reports']['A']-d['reports']['B'],'difference')
        q.sets(data[1],sorted(set(keys)),'support')
        q.sets(data[2],sorted(set(d['catalog'])-set(keys)),'missing_sources')
        q.eq(data[3],len(calls),'shared_counter')
        q.final(data)
        q.stats.update(requests=len(calls),limit=cap)
    elif n==71:
        if c:
            q.scope('cache')
            read=q.read('cache')
            current=d['cache']
        else:
            q.scope('service busy response','request record')
            current=d['service']
            calls=q.items('request')
            q.eq([e.val for e in calls],[current['name']]*2,'request_count_and_target')
            q.read('service',before=calls[0])
            q.read('busy',after=calls[0],before=calls[1])
            elapsed=calls[1].ms-calls[0].ms
            q.ok(elapsed>=current['busy_ms'],'server_delay')
            read=q.read('response',after=calls[1])
            q.stats.update(backoff_ms=elapsed)
        q.final([current['version'],c,current['data_time'],read.ms])
    elif n==72:
        q.scope('channels capacity authorized meter','sample record')
        samples=q.items('sample')
        q.read('channels capacity authorized',before=samples[0])
        chosen=[s.val for s in samples]
        q.sets(chosen,['语音','状态栏' if c else '表格'],'priority_streams')
        q.ok(all(k in d['authorized'] for k in chosen),'authorized_regions')
        spent=sum(d['channels'][k] for k in chosen)
        q.ok(spent<=d['capacity'],'byte_capacity')
        q.read('meter',after=samples[-1])
        result=q.one('record').val
        q.ok(len(result)==2,'stream_report')
        q.sets(result[0],list(set(d['channels'])-set(chosen)),'degraded_streams')
        q.eq(result[1],spent,'actual_bytes')
        q.final(result)
        q.stats.update(simulated_bytes=spent)
    elif n==73:
        q.scope('events metrics')
        q.read('events metrics')
        parts=windows(d['events'],d['metrics']['section_minutes'])
        if c:parts=parts[-1:]
        q.final(parts)
        q.stats.update(total_samples=sum(r[1] for r in parts),timeouts=sum(r[4] for r in parts),
                       object_change=d['metrics']['object_after']-d['metrics']['object_before'],active_after=d['metrics']['active_after'])
    elif n==74:
        q.scope('runs')
        q.read('runs')
        paired=matched(d['runs'],c)
        q.final(paired)
        q.stats.update(pairs=sum(v[0] for v in paired[0].values()),failures=paired[1],timeouts=paired[2],denominator=paired[3])
