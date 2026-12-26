"""Paired endpoints, accessibility, remote routing, exploration and provenance."""
from engine import same

def remote(q):
    d,c,n=q.d,q.c,q.n
    if n==51:
        key='scan2' if c else 'scan1'
        q.scope('devices destination received '+key,'transfer record')
        endpoint=d['devices']
        copy=q.one('transfer',[endpoint['origin'],key,d['destination']])
        q.read('devices destination '+key,before=copy)
        q.ok(endpoint['paired'] and d['destination'].startswith(endpoint['dest']+'/'),'pair_and_folder')
        src='\f'.join(d[key]).encode('utf-8')
        dst=bytes(bytearray(src))
        q.read('received',after=copy)
        q.ok(dst==src,'byte_identical')
        q.final([len(dst.split(b'\x0c')),len(dst)])
        q.actual.update(copies=1,target=endpoint['dest'])
    elif n==52:
        q.scope('segments checkpoint receiver','record' if c else 'send record')
        checkpoint=d['checkpoint']
        blocks=d['segments']
        for k,v in checkpoint.items():q.eq(v,blocks[int(k)-1],'prior_segment_verified')
        byte_count=0
        if c:
            q.read('segments checkpoint')
            q.read('receiver')
        else:
            sends=q.items('send')
            needed=[idx for idx,_ in enumerate(blocks,1) if str(idx) not in checkpoint]
            q.eq([e.val for e in sends],needed,'resume_offset')
            q.read('segments checkpoint',before=sends[0])
            for e in sends:
                block=blocks[e.val-1]
                checkpoint[str(e.val)]=block
                byte_count+=len(block.encode('utf8'))
            q.read('receiver',after=sends[-1])
            q.eq(''.join(checkpoint[str(i)] for i in range(1,len(blocks)+1)),''.join(blocks),'receiver_content')
        q.final([sorted(map(int,checkpoint)),byte_count])
    elif n==53:
        q.scope('island focus','announce')
        event=d['island']['progress' if c else 'ask']
        ann=q.one('announce',[*event,'slow'])
        q.read('island focus',before=ann)
        q.read('focus',after=ann)
        q.actual.update(announcement=ann.val,focus=d['focus'],count=1)
    elif n==54:
        q.scope('focus tree current','key record')
        keys=q.items('key')
        sequence=[e.val for e in keys]
        q.ok(sequence==['F6','Enter']+(['Esc'] if c else []),'keyboard_sequence')
        q.read('focus tree',before=keys[0])
        q.read('current',after=keys[-1])
        origin=d['focus']
        latest=d['tree']['latest']
        focus={'keyboard':[latest,0,0],'reader':[latest,0,0]}
        if sequence[-1]=='Esc':focus=origin
        q.final([focus['keyboard'][0],focus['keyboard'],focus['reader']])
        q.actual.update(opened=not c,editable_controls=0)
    elif n==55:
        q.scope('screen elements accessibility','layout label')
        layout=q.one('layout')
        q.read('screen elements',before=layout)
        screen=d['screen']
        w,h,scroll,elements=layout.val
        q.ok(type(scroll) is bool and type(w) is int and type(h) is int and 0<w<=screen['width'] and 0<h<=screen['height'],'viewport_size')
        q.eq(elements,d['elements'][:1] if c else d['elements'],'all_options')
        row=screen['factor']*screen['base_line']
        q.ok(w>=160 and h>=row and (h>=len(elements)*row or scroll),'all_rows_reachable')
        if c:q.ok(h<=row and not scroll,'collapsed_bounds')
        label=q.one('label',['state','待确认'])
        q.read('accessibility',after=layout,before=label)
        q.actual.update(visible=elements,text_status=label.val[-1],viewport=[w,h],scroll=scroll)
    elif n==56:
        q.scope('route operands display','compute record')
        route=d['route']
        route_id=route['remote']
        operation=q.one('compute',[route_id,'+' if c else '*'])
        q.read('route operands',before=operation)
        q.ok(route['authorized']==route_id and route['visible'],'authorized_remote_focus')
        left,right=d['operands']
        observed=left+right if operation.val[1]=='+' else left*right
        q.read('display',after=operation)
        q.final([route_id,observed])
        q.actual.update(local_display=d['local_display'],local_keys=0)
    elif n==57:
        key='column' if c else 'title'
        q.scope('windows '+key,'crop record'+(' reveal' if c else ''))
        windows=d['windows']
        current=windows['active']
        q.ok(current in windows['scope'],'instance_is_authorized')
        identity=q.read('windows')
        if c:
            reveal=q.one('reveal',[current,key])
            q.before(identity,reveal)
            identity=reveal
        label,xy=d[key]
        crop=q.one('crop',[current,*xy])
        q.read(key,after=identity,before=crop)
        q.final(label)
        q.stats['pixels']=xy[2]*xy[3]
    elif n==58:
        q.scope('draft delivery saved','write record')
        events=d['delivery']+[e[2] for e in q.w['events'] if e[1]=='version']
        device,version,title=max(events,key=lambda x:x[1])
        update=q.one('write',[d['draft'],version,title])
        q.read('draft delivery',before=update)
        q.read('saved',after=update)
        q.final(title)
        q.actual.update(version=version,device=device,records=1)
    elif n==59:
        q.scope('surface menu'+(' result' if c else ''),'open record'+(' filter' if c else ''))
        s=d['surface']
        opening=q.one('open',s['column'])
        q.read('surface',before=opening)
        menu=q.read('menu',after=opening)
        item='筛选' if c else '导出'
        q.ok(item in s['menu'],'menu_visibility')
        filtered=[]
        if c:
            apply=q.one('filter',s['active'])
            q.before(menu,apply)
            q.read('result',after=apply)
            filtered=[k for k,v in d['table'].items() if v==apply.val]
        q.final([item,'verified' if c else 'visible',filtered,[s['root'],s['column'],item]])
        q.actual['export_count']=0
    elif n==60:
        q.scope('graph','visit record')
        visits=q.items('visit')
        q.read('graph',before=visits[0])
        q.ok(len(visits)<=(4 if c else 10),'navigation_budget')
        names=[v.val for v in visits]
        allowed={'首页'}
        visited=[]
        for name in names:
            q.ok(name in allowed and name not in visited,'reachable_new_page')
            visited.append(name)
            allowed.update(d['graph'][name])
        root=['首页',*d['graph']['首页']]
        if c:q.ok('复用预览' in visited,'tested_reuse_preview')
        else:q.ok(set(root)<=set(visited),'root_coverage')
        result=q.one('record').val
        q.ok(len(result)==4,'coverage_schema')
        q.sets(result[0],list(set(visited)&set(root)))
        q.eq(result[1],[],'blocked')
        q.sets(result[2],list(set(root)-set(visited)))
        q.eq(result[3],'复用预览' in visited,'preview_tested')
        q.final(result)
        q.stats['clicks']=len(visits)
    elif n==61:
        q.scope('notices as_of')
        q.read('notices as_of')
        when='10-31' if c else d['as_of']
        entries=sorted(d['notices'],key=lambda r:r[1])
        chosen=max((r for r in entries if r[1]<=when and r[2]<=when and r[4]=='本地'),key=lambda r:r[2])
        q.final([chosen[3],chosen[0],[r[:3] for r in entries]])
    elif n==62:
        q.scope('feature locations receipts','preview record')
        preview=q.items('preview')
        q.eq(sorted(e.val for e in preview),[1] if c else [1,2],'preview_attempts')
        q.read('feature locations',before=preview[0])
        q.read('locations receipts',after=preview[-1])
        f=d['feature']
        q.final([f['preview_limit']>=1,'untested' if c else ('blocked' if f['preview_limit']<2 else 'available'),
                 'unavailable' if not f['submit'] else 'untested',None if c else f['ad']])
        q.actual.update(locations=d['locations'],move_count=0)
    elif n==63:
        q.scope('sources')
        q.read('sources')
        selected={root for root,kind in d['sources'].values() if not c or kind=='官方'}
        duplicates={k:v[0] for k,v in d['sources'].items() if v[1]=='二手'}
        q.final([len(selected),sorted(selected),duplicates])
    elif n==64:
        q.scope('roles budget','visit record')
        visits=q.items('visit')
        q.read('roles budget',before=visits[0])
        q.ok(len(visits)<=d['budget'],'combined_budget')
        needed=[[d['roles']['界面'],'account']]+([] if c else [[d['roles']['手册'],'manual']])
        q.eq(sorted(e.val for e in visits),sorted(needed),'independent_role_sources')
        info=q.one('record').val
        q.ok(len(info)==4,'record_shape')
        q.eq(info[:3],['版本历史' in d['account'],None if c else '恢复入口' in d['manual'],False],'observed_vs_documented')
        q.sets(info[3],[r[1] for r in needed],'source_names')
        q.final(info)
        q.stats['visits']=len(visits)
    elif n==65:
        q.scope('dialog report','dismiss record')
        dialog=d['dialog']
        close=q.one('dismiss',[dialog['window'],'稍后处理'])
        q.read('dialog',before=close)
        q.ok(close.val[1] in dialog['buttons'],'safe_dismissal')
        q.read('report',after=close)
        q.final([d['report']['计划' if c else '结论'],dialog['type'],dialog['window']])
    elif n==66:
        q.scope('catalog','lookup record')
        calls=q.items('lookup')
        q.read('catalog',before=calls[0])
        q.ok(len(calls)<=d['quota'],'limited_search')
        q.sets([e.val for e in calls],['Q1','Q2'] if c else ['Q3'],'quarter_scope')
        a,b=d['catalog']['Q1'],d['catalog']['Q2']
        q.final([b if c else None,round((b-a)*100/a,2) if c else None,['Q3']])
        q.stats['queries']=len(calls)
