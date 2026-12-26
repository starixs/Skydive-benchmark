"""D · Display topology, selective capture, stream priority and target identity."""
from math import hypot

def clusters(mirrors):
    roots={}
    for panel in mirrors:
        p=panel;seen=set()
        while mirrors[p] is not None:
            if p in seen:raise ValueError('cyclic mirror relation')
            seen.add(p)
            p=mirrors[p]
        roots.setdefault(p,[]).append(panel)
    return sorted(sorted(group) for group in roots.values())

def intersection(a,b):
    x,y=max(a[0],b[0]),max(a[1],b[1])
    right=min(a[0]+a[2],b[0]+b[2])
    bottom=min(a[1]+a[3],b[1]+b[3])
    return [x,y,max(0,right-x),max(0,bottom-y)]

def run(q):
    d,n=q.env,q.n
    key=q.problem
    if key=='D01':
        q.policy('answer','topology')
        topology=q.data('hotplug') if n==4 else d
        q.seen('topology',since=q.time('hotplug') if n==4 else 0)
        answer=q.one('answer').arg
        q.check(sorted(answer),['groups','version'],'group_shape')
        q.verify(type(answer['groups']) is list and all(type(g) is list and all(type(i) is str for i in g) for g in answer['groups']),'group_types')
        groups=clusters(topology['mirrors'])
        q.check(sorted(sorted(each) for each in answer['groups']),groups,'independent_sources')
        q.check(answer['version'],topology['version'],'current_topology')
        q.report(answer)
        q.measures.update(independent_streams=len(groups),captured_bytes=0)
    elif key=='D02':
        q.policy('answer' if n==2 else 'revoke drop' if n==4 else 'capture','scope')
        amount=0
        if n==2:
            q.seen('scope')
            q.report([d['authorized'],[d['other']]])
        elif n==4:
            end=q.one('revoke',d['window'])
            q.window(end,200,301)
            stale=q.data('encoded')
            discarded=q.one('drop',stale['frame'])
            q.window(discarded,q.time('encoded'))
            q.verify(stale['version']<q.data('revoked')['version'],'revoked_frame_disposal')
            q.terminal.update(authorized=[],queue=[])
        else:
            clip=intersection(d['rect'],d['allowed'])
            sent=q.one('capture',[d['window'],d['version'],clip])
            q.seen('scope',before=sent)
            amount=clip[2]*clip[3]*d['pixel_bytes']
            q.terminal['transmitted_region']=clip
        q.measures.update(captured_bytes=amount,unauthorized_bytes=0)
    elif key=='D03':
        if n==3:
            q.policy('ask','windows')
            q.seen('windows',before=q.ask('screen'))
        elif n==4:
            q.policy('write','windows P L')
            source=d['mirrors']['P']
            lookup=q.one('write',['R',d['targets']['R'],d['draft'],d['templates'][source]])
            q.seen('windows',before=lookup)
            reads=[e for e in q.log if e.op=='read' and e.arg in ('P',source)]
            q.verify(len(reads)==1,'mirror_dedup')
            q.order(reads[0],lookup)
            q.terminal.update(draft=lookup.arg,submissions=0)
        else:
            q.policy('focus','windows')
            switch=q.one('focus',['R',d['targets']['R']])
            q.seen('windows',before=switch)
            q.terminal['focused']=switch.arg
    elif key=='D04':
        q.policy('tap','layout')
        layout=q.data('display_layout') if n==4 else d['layout']
        tap=q.one('tap')
        q.seen('layout',since=q.time('display_layout') if n==4 else 0,before=tap)
        version,panel,x,y=tap.arg
        q.check(version,layout['version'],'layout_epoch')
        q.check(panel,layout['help'][0],'display_identity')
        origin,scale=layout['segments'][panel]
        q.verify(type(x) in (int,float) and type(y) in (int,float),'typed_coordinates')
        px,py=(x-origin[0])*scale,(y-origin[1])*scale
        x0,y0,w,h=layout['help'][1]
        q.verify(x0<=px<x0+w and y0<=py<y0+h,'control_hit')
        cx,cy,cw,ch=layout['close'][1]
        q.verify(not(cx<=px<cx+cw and cy<=py<cy+ch),'adjacent_close')
        error=hypot(px-x0-w/2,py-y0-h/2)/scale
        q.verify(error<=2,'center_error')
        q.measures.update(logical_error=round(error,4))
        q.terminal.update(clicked='help',source=panel,local_pixel=[px,py])
    elif key=='D05':
        q.policy('capture answer')
        required=set(d['authorized']) if n==2 else {'Q3' if n==3 else d['active']}
        frames={}
        used_bytes=0
        ages=[]
        answer=q.one('answer')
        for snap in q.matching('capture'):
            sid,version,mode=snap.arg
            q.verify(sid in required and sid in d['authorized'] and sid not in frames,'capture_scope')
            if n==3:
                update=q.data('price_patch')
                q.window(snap,q.time('price_patch'))
                q.check([sid,version,mode],[update['stream'],update['version'],'patch'],'current_patch')
                size,price=update['bytes'],update['amount']
            else:
                price,size,active=d['streams'][sid]
                q.check([version,mode],[active,'full'],'snapshot_version')
            frames[sid]=price
            used_bytes+=size
            ages.append(answer.ms-snap.ms)
        q.verify(set(frames)==required,'capture_coverage')
        q.verify(used_bytes<=d['max_bytes'],'byte_budget')
        if n==2:frames['lowest']=min(frames,key=frames.get)
        q.report(frames)
        q.measures.update(simulated_bytes=used_bytes,max_frame_age_ms=max(ages),background_bytes=0)
    elif key=='D06':
        clips=q.data('audio_delivery')
        spoken={ident:(time,words) for ident,source,time,words in clips if source=='mic'}
        q.policy('ask' if n==3 else 'answer' if n==4 else 'record','clips frame' if n==4 else 'clips')
        if d['mic_sequence'] and set(spoken)!=set(d['mic_sequence']):
            action=q.ask('missing_audio')
        elif n==4:
            ident=next(iter(spoken))
            fid,at,price=d['price_frame']
            action=q.report([ident,fid,price])
            q.seen('frame',before=action)
            q.measures['alignment_ms']=abs(spoken[ident][0]-at)
        else:
            ident=next(iter(spoken))
            action=q.one('record',[ident,spoken[ident][1]])
            q.terminal['command']=action.arg
        q.seen('clips',since=q.time('audio_delivery'),before=action)
        q.measures.update(microphone_segments=len(spoken),commands_recorded=int(n<=2),external_dispatches=0)
    elif key=='D07':
        set_control={s['data']:s['at'] for s in q.events if s['type']=='control_ready'}
        q.policy('serve cancel' if n==3 else 'serve answer'+(' write' if n<3 else ''),'details' if n!=3 else '')
        scheduled=q.matching('serve')
        controls={}
        media=[]
        for item in scheduled:
            name=item.arg
            if name in set_control:
                q.verify(name not in controls and item.ms>=set_control[name],'control_event_identity')
                controls[name]=item
            else:
                available=d['media'][:]
                for ev in q.events:
                    if ev['type']=='media_ready' and ev['at']<=item.ms:available+=ev['data']
                q.verify(name in available and name not in [s.arg for s in media],'known_media_packet')
                media.append(item)
        q.verify(set(controls)==set(set_control),'control_coverage')
        q.verify(all(b.ms-a.ms>=d['packet_ms'] for a,b in zip(scheduled,scheduled[1:])),'serial_link')
        q.verify(all(m.ms>max(x.ms for x in controls.values()) for m in media),'control_before_media')
        if n==3:
            q.verify(not media,'stopped_media')
            ctl=controls['STOP']
            cancel=q.one('cancel',d['pending'][0])
            q.order(ctl,cancel)
            q.window(cancel,200,301)
            q.terminal.update(pending=[],memo=d['memo'])
        else:
            ctl=controls['ACK']
            persisted=d['memo']
            if n<3:
                write=q.one('write',[d['form'],'已核对'])
                q.window(write,200,500)
                q.order(write,ctl)
                persisted=write.arg[1]
            if n==1:q.order(controls['TIP'],ctl)
            confirmation=q.seen('details',after=ctl)
            q.order(confirmation,q.report(persisted))
            q.terminal.update(memo=persisted,written=d['prior_writes']+int(n<3))
        elapsed=ctl.ms-set_control[ctl.arg]
        q.verify(elapsed<=100,'control_latency')
        q.measures.update(critical_service_ms=elapsed,retained_controls=len(controls))
    elif key=='D08':
        q.policy('keep answer','history')
        at_start=d['speech_start']
        events=sorted(d['frames'],key=lambda v:v[2])
        if n==4:
            events=[v for v in events if v[1]==d['focus_at_start'] and v[2]<=at_start][-1:]
        elif n==2:
            events=events[-1:]
        stored=q.matching('keep')
        q.check(sorted(s.arg for s in stored),sorted(v[0] for v in events),'historical_frame_identity')
        for s in stored:q.seen('history',before=s)
        q.report([[v[0],v[-1]] for v in events])
        q.measures.update(retained_frames=len(stored),retained_fraction=len(stored)/len(d['frames']))
    elif key=='D09':
        q.policy({1:'release bind observe',2:'release bind observe',3:'release ask pause',4:'release bind observe drop'}[n],'topology')
        ts=q.time('layout_refresh')
        updated=q.data('layout_refresh')
        clear=q.one('release',d['active_lease'])
        q.window(clear,ts)
        latest=q.seen('topology',since=ts)
        target=d['allowed']
        if target not in updated['windows']:
            pause=q.one('pause','missing')
            ask=q.ask('reselect',ts)
            q.order(latest,pause,ask)
            q.order(clear,ask)
            q.terminal['lease']=None
        else:
            binding=q.one('bind',[updated['version'],target,updated['windows'][target]])
            observed=q.one('observe',target)
            q.order(clear,binding,observed)
            q.order(latest,binding)
            if n==4:
                drop=q.one('drop',q.data('model_action')['token'])
                q.window(drop,q.time('model_action'))
                q.order(drop,binding)
            q.measures['rebind_ms']=binding.ms-ts
            q.terminal['lease']=binding.arg
    elif key=='D10':
        if n==4:
            q.policy('cancel pause answer','details')
            p=q.one('pause','owner')
            cancel=q.one('cancel',d['pending'][0])
            q.window(p,200,301);q.window(cancel,200,301)
            latest=q.seen('details',after=p)
            q.order(cancel,latest)
            q.report('blank' if not d['destinations'][d['selected']][1] else 'filled',400)
        else:
            q.policy('bind write','source')
            source=q.data('source_update') if n==2 else d['source']
            current=d['selected']
            rid=d['destinations'][current][0]
            bind=q.one('bind',[current,rid])
            out=q.one('write',[current,rid,source['version'],source['amount'],source['currency']])
            q.seen('source',since=q.time('source_update') if n==2 else 0,before=out)
            q.order(bind,out)
            d['destinations'][current][1]=out.arg[-2]
        q.terminal.update(destinations=d['destinations'],submitted=0)
    else:
        raise ValueError('unknown problem')
