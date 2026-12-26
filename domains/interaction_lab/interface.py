"""Synthetic input, system focus, transcript boundaries and UI outputs."""
def ui(q):
    d,c,n=q.d,q.c,q.n
    if n==1:
        q.scope('cursor paragraph','record restore')
        row=q.one('record')
        q.read('cursor paragraph',before=row)
        if c:
            q.sets(row.val,d['paragraph'],'three_keywords')
        else:
            text=row.val
            q.ok(type(text) is str and len(text)<42 and text.count('。')==1 and text.endswith('。')
                 and not any(s in text for s in ('？','！','\n')) and all(t in text for t in d['paragraph']),'one_sentence_and_required_terms')
        cursor=q.one('restore',d['cursor'])
        q.before(row,cursor)
        q.actual.update(history=[row.val],cursor=cursor.val,body=d['draft'],clipboard_writes=0)
    elif n==2:
        q.scope('material')
        q.read('material')
        q.final(d['material']['file' if c else 'title'])
        q.actual.update(sidebar=d['sidebar'],focus=d['focus'],announcements=0)
    elif n==3:
        q.scope('asr','write record')
        act=q.one('write')
        read=q.read('asr',before=act)
        events=[v for v in q.w['events'] if v[1]=='final' and v[0]<=read.ms]
        last=max(events,key=lambda v:v[2]['sequence'])[2]
        result=[last['amount'],d['timeline']['units'][1]]
        q.eq(act.val,[d['form'],*result],'current_final_amount')
        q.before(act,q.final([last['sequence'],*result]))
        q.actual.update(draft=act.val,history_entries=1,submitted=0)
    elif n==4:
        q.scope('milestones receipts','record finish')
        now=q.one('record')
        at,_,receipt=q.event('artifact')
        q.window(now,500,at)
        q.read('milestones receipts',before=now)
        complete=[name for name,k in d['milestones'] if k in d['receipts']]
        pending=[name for name,k in d['milestones'] if k not in d['receipts']]
        q.eq(now.val,pending if c else complete[-1],'current_progress')
        after=q.read('receipts',since=at)
        final=q.final([name for name,k in d['milestones'] if k in d['receipts']+[receipt[1]]],'finish',at)
        q.before(now,after,final)
        q.actual['progress']=now.val
    elif n==5:
        q.scope('timeline','show anchor'+(' hide' if c else ''),True)
        ids=[r[0] for r in sorted(d['timeline'],key=lambda r:r[1])]
        opened=q.one('show',ids)
        q.read('timeline',before=opened,since=100)
        q.window(opened,100,300)
        anchor=q.one('anchor',ids[-1])
        q.window(anchor,500)
        if c:
            close=q.one('hide','pane')
            q.window(close,300)
            q.before(opened,close,anchor)
        else:q.before(opened,anchor)
        q.actual.update(pane='closed' if c else 'open',timeline=ids,controls=d['allowed_controls'],anchor=anchor.val)
    elif n==6:
        q.scope('island_text saved','write record')
        bind=d['island_text']
        act=q.one('write',[bind['draft'],bind['version'],'林经理' if c else '林老师','产品组'])
        q.read('island_text',before=act)
        q.read('saved',after=act)
        d['drafts'][act.val[0]]=act.val[2:]
        q.actual.update(drafts=d['drafts'],sent=0)
        q.final([bind['draft'],bind['version']+1])
    elif n==7:
        k='E'+str(3 if c else 2)
        q.scope(k)
        q.read(k)
        src,para,op,x,y=d[k]
        value={'加':x+y,'减':x-y,'乘':x*y}[op]
        q.final([k,src,para,op,x,y,value])
    elif n==8:
        key=d['order'][-2 if c else -1]
        q.scope('order '+key,'display')
        displays=q.items('display')
        q.ok(len(displays)==2,'render_count')
        at=q.event('reopen')[0]
        q.window(displays[0],500,at)
        q.window(displays[1],at)
        q.read('order '+key,before=displays[0])
        for draw in displays:
            q.eq(draw.val,[key,*d[key]],'masked_at_every_render')
        q.actual.update(reopened=displays[-1].val,audio_events=0)
    elif n==9:
        q.scope('frame','start record'+(' freeze' if c else ''),True)
        begin=q.one('start','down')
        q.window(begin,100,300)
        now=q.read('frame')
        end=now.ms
        if c:
            freeze=q.one('freeze','motion')
            q.window(freeze,300,351)
            q.before(begin,freeze,now)
            q.stats['stop_delay_ms']=freeze.ms-300
            end=freeze.ms
        offset=d['offset']+d['speed_px']*((end-begin.ms)//100)
        q.final(offset)
        q.actual.update(frozen=c,frame=offset)
    elif n==10:
        q.scope('baseline current')
        q.read('baseline current')
        diff={k:[d['baseline'].get(k),v] for k,v in d['current'].items() if d['baseline'].get(k)!=v}
        q.final(diff)
        q.actual.update(submitted=False,saves=0)
    elif n==11:
        num=40 if c else 14
        key='row'+str(num)
        q.scope(key)
        q.read(key)
        q.final([num,d[key]])
    elif n==12:
        key='mine' if c else 'main'
        q.scope('prev '+key)
        q.read('prev '+key)
        q.final(sorted(i for i in set(d['prev'])|set(d[key]) if d['prev'].get(i)!=d[key].get(i)))
    elif n==13:
        out='record' if c else 'play'
        q.scope('help',out+' ignore')
        action=q.one(out,d['help'][-1] if c else d['help'])
        q.read('help',before=action)
        at,_,echo=q.event('echo')
        q.window(action,500,at)
        q.window(q.one('ignore',echo[0]),at)
        q.actual.update(delivery=out,value=action.val,echo_as_user_inputs=0,document=d['document'])
    elif n==14:
        q.scope('requested directory fragments','record' if c else 'draft record')
        exists=[f for f in d['requested'] if f in d['directory']]
        missing=[f for f in d['requested'] if f not in d['directory']]
        first=q.final([exists if c else [],missing])
        if not c:
            first=q.one('draft',exists)
            q.actual['drafts']=[first.val]
        q.read('requested directory fragments',before=first)
    elif n==15:
        q.scope('worker','pause' if c else 'finish',True)
        job=d['worker']
        endpoint=job['next_index']
        total=job['partial_sum']+sum(job['data'][endpoint:])
        command=q.one('pause',[job['id'],endpoint,job['source']]) if c else q.one('finish',[job['id'],total])
        q.window(command,300 if c else 500,401 if c else 30001)
        q.read('worker',before=command,since=100)
        q.actual.update(worker=job['id'],state='paused' if c else 'done',cursor=endpoint if c else len(job['data']),value=job['partial_sum'] if c else total)
    elif n==16:
        q.scope('notes')
        q.read('notes')
        q.final([text for _,text in d['notes'][1 if c else 0:]])
        q.actual.update(mic=d['mic'],announcement_count=0)
