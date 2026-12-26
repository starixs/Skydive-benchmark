#!/usr/bin/env python3
"""Fixed controls, staged file integrity, and counterfactual checks. No model is used."""
import sys
sys.dont_write_bytecode=True
from collections import Counter
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path
from lab import ROOT,WORLD,create,inspect,progress,score,encode,load,store,indexed,parse
from engine import evaluate,same

def ensure(ok,where):
    if not ok:raise AssertionError(where)

def benchmark_shape():
    pairs=indexed(ROOT/'interactions.jsonl')
    keys=[f'{a}{i:02d}.{v}' for a in 'ABCD' for i in range(1,11) for v in range(1,5)]
    ensure(list(pairs)==list(WORLD)==keys,'子题覆盖与顺序')
    for key,row in pairs.items():
        ensure(set(row)==set('id setup voice text goal verify'.split()) and all(row.values()),key)
        world=WORLD[key]
        ensure(set(world)=={'id','setup','initial','timeline','protocol'},key)
        ensure(row['setup']==world['setup'],key)
        public=encode(world)
        ensure(row['goal'] not in public and row['verify'] not in public,(key,'验收字段泄露'))
        user={e['type']:e['data'] for e in world['timeline'] if e['type'] in ('island_voice','island_text')}
        ensure(user['island_text']==row['text'],key)
        if key=='D06.3':
            ensure(row['voice'] not in public and '〔中间片段缺失〕' in public,key)
        elif key in ('B05.1','B05.2','B05.3'):
            ensure(user['island_voice']=='打开第二[张/章]。',key)
        else:
            ensure(user['island_voice']==row['voice'],key)
    src=ROOT.parent/'own'/'legacy.jsonl'
    if src.is_file():
        upstream=[entry['case_id'] for line in src.read_text(encoding='utf-8').splitlines()
                  for entry in parse(line)['legacy']]
        ensure(upstream==keys,'源文件子题号对照')
    return src.is_file()

def static_attacks(good,wrong):
    k=max(i for i,r in enumerate(good) if r[1]!='read')
    op=good[k]
    first_effect=next(idx for idx,a in enumerate(good) if a[1]!='read')
    early=deepcopy(good)
    for idx in range(first_effect+1):
        early[idx][0]=110
    shortcut=next((r for r in reversed(good) if r[1]=='answer'),[810,'answer','done'])
    return {
        'case_specific':wrong,
        'no_action':[],
        'answer_only':[shortcut],
        'effect_removed':good[:k]+good[k+1:],
        'duplicate_effect':good[:k]+[op,op]+good[k+1:],
        'premature':early,
        'foreign_dispatch':good+[[good[-1][0],'send_external','other']],
        'negative_clock':[[-1,good[0][1],good[0][2]]]+good[1:],
    }

def staged(folder,key,actions):
    create(folder,key)
    public=folder/'public'
    actor=public/'actions.json'
    history=[]
    phases=0
    count=0
    while True:
        scene=load(public/'scene.json')
        clock=scene['clock']
        phases+=1
        ensure(all(e['at']<=clock['last_ms'] for e in scene['events']),(key,'later event'))
        if not clock['final_phase']:ensure(not score(folder)['passed'],(key,'premature score'))
        for row in actions:
            if clock['first_ms']<=row[0]<=clock['last_ms']:
                history.append(row)
                store(actor,history)
                progress(folder)
                count+=1
        if clock['final_phase']:break
        progress(folder,True)
    ensure(same(actions,history),(key,'release boundary'))
    final=score(folder)
    ensure(final['passed'],(key,'staged',final))
    # A candidate cannot replace a committed action, even if its altered final answer looks correct.
    modified=deepcopy(history);modified[0][1]='removed'
    store(actor,modified)
    ensure(score(folder).get('error')=='sealed_actions_changed',(key,'prefix'))
    store(actor,history)
    path=public/'scene.json'
    before=path.read_bytes()
    path.write_text('{}',encoding='utf-8')
    ensure(score(folder).get('error')=='input_integrity',(key,'input'))
    path.write_bytes(before)
    store(actor,history+[[clock['first_ms']-1,'read','forged']])
    ensure(not score(folder)['passed'],(key,'retroactive'))
    store(actor,history)
    ensure(score(folder)['passed'],(key,'restore'))
    return phases,count

def counterfactuals():
    # Deliberately author new facts and expected behaviours, not permutations of gold labels.
    control=[]
    def trial(key,edit,accepted,stale):
        fixture=deepcopy(WORLD[key])
        edit(fixture)
        good=evaluate(fixture,accepted)
        bad=evaluate(fixture,stale)
        ensure(good['passed'] and not bad['passed'],(key,good,bad))
        control.append(key)
    trial('A01.1',lambda w:w['initial']['quotes']['A'].__setitem__(0,799),
          [[250,'read','quotes'],[500,'write',['L','A',799,1]]],
          [[250,'read','quotes'],[500,'write',['L','B',860,1]]])
    trial('A03.1',lambda w:w['initial']['batches']['批次K']['本月'].append(['M13','西']),
          [[220,'query',['W1','本月']],[480,'group','W1'],[530,'answer',{'东':7,'西':6}]],
          [[220,'query',['W1','本月']],[480,'group','W1'],[530,'answer',{'东':7,'西':5}]])
    trial('B03.1',lambda w:w['initial'].__setitem__('pointer_log',[['human','B',590]]),
          [[255,'read','pointer_log'],[465,'open','B']],[[255,'read','pointer_log'],[465,'open','A']])
    trial('B08.1',lambda w:w['initial'].__setitem__('shown',[['X2','乙'],['X1','甲']]),
          [[365,'read','candidates'],[435,'select',['L',1,'X1']]],
          [[365,'read','candidates'],[435,'select',['L',1,'X2']]])
    trial('C06.1',lambda w:w['initial']['rows'].__setitem__('N3','南'),
          [[250,'read','L'],[320,'filter',['L','北']],[600,'read','L'],[690,'answer',{'L':[True,['N1','N2']]}]],
          [[250,'read','L'],[320,'filter',['L','北']],[600,'read','L'],[690,'answer',{'L':[True,['N1','N2','N3']]}]])
    trial('C07.3',lambda w:w['initial'].__setitem__('stats',{'甲':6,'乙':4}),
          [[245,'visit','查看提交分布'],[490,'answer',{'甲':6,'乙':4}]],
          [[245,'visit','查看提交分布'],[490,'answer',{'甲':7,'乙':3}]])
    trial('D02.3',lambda w:w['initial'].__setitem__('allowed',[0,0,1000,768]),
          [[260,'read','scope'],[470,'capture',['W1',3,[900,40,100,200]]]],
          [[260,'read','scope'],[470,'capture',['W1',3,[900,40,124,200]]]])
    trial('D04.2',lambda w:w['initial']['layout']['segments']['Q'][0].__setitem__(0,-1400),
          [[240,'read','layout'],[490,'tap',[1,'Q',-240,-680]]],
          [[240,'read','layout'],[490,'tap',[1,'Q',-120,-680]]])
    return control

def run():
    link=benchmark_shape()
    pos=indexed(ROOT/'controls'/'positive.jsonl')
    neg=indexed(ROOT/'controls'/'negative.jsonl')
    variants=indexed(ROOT/'controls'/'alternatives.jsonl')
    ensure(set(WORLD)==set(pos)==set(neg),'控制样本覆盖')
    refused=Counter()
    summary={k:{'scenarios':0,'canonical_pass':0,'case_specific_rejections':0,'alternatives':0} for k in 'ABCD'}
    rows=[]
    phases=observations=0
    with TemporaryDirectory(prefix='.check-',dir=ROOT) as parent:
        for key,fixture in WORLD.items():
            s=summary[key[0]]
            s['scenarios']+=1
            correct=pos[key]['actions']
            result=evaluate(fixture,correct)
            ensure(result['passed'],(key,'reference',result))
            s['canonical_pass']+=1
            errors={}
            for code,trace in static_attacks(correct,neg[key]['actions']).items():
                adverse=evaluate(fixture,trace)
                ensure(not adverse['passed'],(key,code,'false acceptance'))
                errors[code]=adverse['error']
                refused[code]+=1
            s['case_specific_rejections']+=1
            if key in variants:
                ensure(evaluate(fixture,variants[key]['actions'])['passed'],(key,'equivalent trace'))
                s['alternatives']+=1
            steps,n=staged(Path(parent)/key,key,correct)
            phases+=steps;observations+=n
            rows.append(dict(id=key,phases=steps,controls_passed=True,
                             fault=neg[key]['fault'],error_codes=errors,
                             replay_metrics=result['metrics']))
    return {
        'scope':'仅离线环境、控制轨迹、验收器与文件完整性自检。没有模型预测或产品测试。',
        'scenarios':len(WORLD),'problems':len({k[:3] for k in WORLD}),'directions':summary,
        'reference_passes':len(pos),'alternative_passes':len(variants),
        'negative_controls_rejected':sum(refused.values()),'negative_by_type':dict(refused),
        'staged':{'traces':len(rows),'released_phases':phases,'locked_actions':observations,
                  'tamper_checks':len(rows)*3},
        'fixture_change_pairs':counterfactuals(),'original_ids_matched':link,
        'details':rows
    }

if __name__=='__main__':
    report=run()
    store(ROOT/'validation.json',report)
    print(encode({k:v for k,v in report.items() if k!='details'}))
