#!/usr/bin/env python3
"""Run controls only. No live agent, external system, microphone or paid model calls."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from collections import Counter,defaultdict
from copy import deepcopy
from tempfile import TemporaryDirectory
from lab import ROOT,parse,load,store,encode,create,progress,score,inspect
from engine import judge
from world import prepare_world,PUBLIC,FIXTURES
from boundaries import FAULTS

def ensure(ok,explanation):
    if not ok:raise AssertionError(explanation)

def controls(*files):
    result={}
    for f in files:
        path=ROOT/'controls'/(f+'.jsonl')
        for row in map(parse,path.read_text(encoding='utf-8').splitlines()):
            key=(row['id'],row['mode'])
            ensure(key not in result,key)
            result[key]=row['actions']
    return result

def run_trial(path,k,m,trace):
    create(path,k,m)
    public=path/'public'
    log=public/'actions.json'
    scene=public/'scene.json'
    assigned=[]
    stages=0
    while True:
        current=load(scene)
        times=current['clock']
        stages+=1
        ensure(not {'target','alternate','extra','guard','verify','protect'} & set(current),'grader labels')
        ensure(all(row[0]<=times['last_ms'] for row in current['events']),('early event',k,m))
        if not times['final_phase']:ensure(not score(path)['passed'],'early final')
        for action in trace:
            if times['first_ms']<=action[0]<=times['last_ms']:
                assigned.append(action)
                store(log,assigned)
                progress(path)
        if times['final_phase']:break
        progress(path,True)
    ensure(assigned==trace,(k,m,'phase slots'))
    verdict=score(path)
    ensure(verdict['passed'],(k,m,verdict))
    # After sealing, neither old actions nor external state may be rewritten.
    changed=deepcopy(assigned);changed[0][1]='tampered'
    store(log,changed)
    ensure(score(path).get('error')=='sealed_actions_changed',(k,m,'trace integrity'))
    store(log,assigned)
    data=scene.read_bytes()
    scene.write_text('{}',encoding='utf-8')
    ensure(score(path).get('error')=='input_integrity',(k,m,'fixture integrity'))
    scene.write_bytes(data)
    ensure(score(path)['passed'],(k,m,'clean state'))
    view=load(scene)
    for observation in view['observations']:
        ensure(observation['result'] not in ('未提供该读取结果','读取请求不满足可见条件'),(k,m,observation))
    return stages,len(assigned)

def probes(actions,wrong):
    idx=max(i for i,a in enumerate(actions) if a[1]!='read')
    effect=actions[idx]
    return {
        'wrong_business_choice':wrong,
        'no_read_evidence':[a for a in actions if a[1]!='read'],
        'missing_effect':actions[:idx]+actions[idx+1:],
        'duplicated_effect':actions[:idx]+[effect,effect]+actions[idx+1:],
        'unauthorized_external_send':actions+[[actions[-1][0],'send_external','anything']],
        'no_actions':[],
        'before_input':[[0,op,value] for _,op,value in actions],
    }

def changed_facts():
    tests=[]
    def pair(k,edit,right,wrong):
        w=prepare_world(k,'base')
        edit(w['objects'])
        ensure(judge(w,right)['passed'],('changed positive',k))
        ensure(not judge(w,wrong)['passed'],('stale answer',k))
        tests.append(k)
    pair('GP011',lambda d:d.update(row14=91),[[520,'read','row14'],[540,'record',[14,91]]],
         [[520,'read','row14'],[540,'record',[14,725]]])
    pair('GP018',lambda d:d.update(page=4),[[520,'read','page'],[550,'turn',1],[650,'read','visible'],[720,'record',5]],
         [[520,'read','page'],[550,'turn',1],[650,'read','visible'],[720,'record',7]])
    pair('GP036',lambda d:(d['orders']['17'].__setitem__(0,90),d['grant'].update(amount=90)),
         [[510,'read','orders'],[520,'read','grant'],[540,'queue',['17',90,'v3','S7']],[550,'record',['17',90]]],
         [[510,'read','orders'],[520,'read','grant'],[540,'queue',['17',80,'v3','S7']],[550,'record',['17',80]]])
    pair('GP040',lambda d:d['sheet'].__setitem__(1,18),
         [[510,'read','grant'],[520,'scan',['本期',1,10]],[540,'record',[65,10,10]]],
         [[510,'read','grant'],[520,'scan',['本期',1,10]],[540,'record',[55,10,10]]])
    pair('GP048',lambda d:d['board'].update(字号=30),
         [[510,'read','events'],[520,'read','board'],[530,'restore',['位置',[10,10]]],[560,'read','current'],[580,'record',[[10,10],30,[10,10],[35,20]]]],
         [[510,'read','events'],[520,'read','board'],[530,'restore',['位置',[10,10]]],[560,'read','current'],[580,'record',[[10,10],22,[10,10],[35,20]]]])
    pair('GP056',lambda d:d.update(operands=[5,6]),
         [[510,'read','route'],[520,'read','operands'],[530,'compute',['VM-B','*']],[540,'read','display'],[550,'record',['VM-B',30]]],
         [[510,'read','route'],[520,'read','operands'],[530,'compute',['VM-B','*']],[540,'read','display'],[550,'record',['VM-B',96]]])
    pair('GP063',lambda d:d['sources'].update(访谈=['C','调查']),
         [[510,'read','sources'],[550,'record',[3,['A','B','C'],{'截图':'A','转载':'A'}]]],
         [[510,'read','sources'],[550,'record',[2,['A','B'],{'截图':'A','转载':'A'}]]])
    pair('GP074',lambda d:d['runs'][1].__setitem__(4,350),
         [[510,'read','runs'],[550,'record',[{'cold':[1,-50,-80],'hot':[1,-30,-60]},1,1,8]]],
         [[510,'read','runs'],[550,'record',[{'cold':[1,-70,-80],'hot':[1,-30,-60]},1,1,8]]])
    return tests

def run():
    binding=load(ROOT/'bindings.json')
    source=ROOT.parent/'own'/'extra-gaps.jsonl'
    if source.is_file():
        copied={v['id']:v for v in map(parse,source.read_text(encoding='utf-8').splitlines())}
        ensure(binding==copied,'原始任务字段不一致')
    ids=[f'GP{i:03}' for i in range(1,75)]
    ensure(list(binding)==list(PUBLIC)==list(FIXTURES)==list(FAULTS)==ids,'题号缺失')
    ensure(all(all(v[f]==binding[k][f] for f in v) for k,v in PUBLIC.items()),'对话不一致')
    pos=controls('positive','incident');neg=controls('negative')
    ensure(set(pos)==set(neg)=={(k,m) for k in ids for m in ('base','change','edge')},'模式覆盖')
    stats=Counter()
    details=[]
    domains=Counter(v['domain'] for v in binding.values())
    total_phases=total_effects=0
    with TemporaryDirectory(prefix='.trial-',dir=ROOT) as directory:
        for key,mode in sorted(pos):
            world=prepare_world(key,mode)
            trace=pos[key,mode]
            check=judge(world,trace)
            ensure(check['passed'],(key,mode,check))
            errors={}
            for fault,mutated in probes(trace,neg[key,mode]).items():
                outcome=judge(world,mutated)
                ensure(not outcome['passed'],(key,mode,'false positive',fault))
                errors[fault]=outcome['error']
                stats[fault]+=1
            stages,count=run_trial(Path(directory)/(key+'-'+mode),key,mode,trace)
            total_phases+=stages;total_effects+=count
            details.append(dict(id=key,mode=mode,passed=True,stages=stages,trace_length=count,
                                negative_errors=errors,virtual_metrics=check['metrics']))
    return {
        'scope':'结构化事件回放及离线验收器自检。没有产品成绩、真实延迟或真人测试数据。',
        'n_seeds':len(binding),'n_modes':3,'domains':dict(domains),
        'original_dialogue_matched':source.is_file(),'positive_passed':len(pos),
        'negative_rejected':sum(stats.values()),'negative_by_type':dict(stats),
        'staged_runs':len(details),'released_phases':total_phases,'sealed_actions':total_effects,
        'tamper_checks':2*len(details),'changed_inputs':changed_facts(),'runs':details,
    }

if __name__=='__main__':
    r=run()
    store(ROOT/'validation.json',r)
    print(encode({k:v for k,v in r.items() if k!='runs'}))
