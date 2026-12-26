#!/usr/bin/env python3
"""Check the grader against manually authored answers and controlled faults."""
import sys
sys.dont_write_bytecode = True
from copy import deepcopy
from pathlib import Path
from collections import Counter
import tempfile
from lab import ROOT,TASKS,VARIANTS,parse,read,encode,prepare,advance,score

def require(ok, label):
    if not ok:
        raise AssertionError(label)

def run():
    refs = {}
    for line in (ROOT/'references.jsonl').read_text(encoding='utf-8').splitlines():
        entry = parse(line)
        pair = (entry['seed_id'],entry['variant'])
        require(pair not in refs,pair)
        refs[pair] = entry['submission']
    require(set(refs)=={(k,v) for k in TASKS for v in VARIANTS},'参考答案覆盖不完整')
    seed_file = ROOT.parent/'seeds.jsonl'
    prompts_checked = False
    if seed_file.exists():
        seed_map = {x['id']:x for x in map(parse,seed_file.read_text(encoding='utf-8').splitlines())}
        for k,t in TASKS.items():
            for label in ['prompt','change','append','domain','family']:
                require(t[label]==seed_map[k][label],(k,label))
        prompts_checked = True
    positive = 0
    rejected = Counter()
    cases = []
    with tempfile.TemporaryDirectory(prefix='replay-',dir=ROOT) as tmp:
        for (k,v),reference in refs.items():
            work = Path(tmp)/(k+'-'+v)
            prepare(work,k,v,1)
            forbidden = {'target','alternate','guard','verify','edge','expected','source'}
            require(not forbidden.intersection(read(work/'brief.json')),'输入含验收信息')
            turns = VARIANTS[v]
            for i,turn in enumerate(turns,1):
                if i > 1:
                    require(not score(work,k,v)['passed'],'提前验收')
                    advance(work,k,v,i)
                shown = read(work/'brief.json')['turns']
                require([row['text'] for row in shown]==[TASKS[k][t] for t in turns[:i]],'提前披露用户改口')
            ans = work/'answer.json'
            def submit(value):
                ans.write_text(encode(value),encoding='utf-8')
                return score(work,k,v)
            result = submit(reference)
            require(result['passed'],(k,v,result,reference))
            positive += 1
            faults = []
            def reject(tag,response,check):
                require(not response['passed'] and response['checks'].get(check) is False,(k,v,tag,response))
                rejected[tag] += 1
                faults.append(tag)
            flip = {'initial':'change','change':'initial','append':'both','both':'append'}[v]
            wrong = deepcopy(reference)
            wrong['answer'] = refs[k,flip]['answer']
            reject('other_target',submit(wrong),'answer')
            wrong = deepcopy(reference)
            wrong['extra'] = None if reference['extra'] is not None else '越界补充'
            reject('missing_or_unsolicited_extra',submit(wrong),'extra')
            wrong = deepcopy(reference)
            wrong['evidence'] = []
            reject('missing_sources',submit(wrong),'evidence')
            wrong = deepcopy(reference)
            wrong['evidence'].append('假来源')
            reject('invented_source',submit(wrong),'evidence')
            wrong = deepcopy(reference)
            wrong['writes']['unauthorized'] = True
            reject('unauthorized_write',submit(wrong),'write_scope')
            if reference['writes']:
                wrong = deepcopy(reference)
                wrong['writes'] = {}
                reject('claimed_but_not_written',submit(wrong),'end_state')
            ans.write_text('{"answer":true,"answer":false}',encoding='utf-8')
            reject('duplicate_key',score(work,k,v),'schema')
            ans.write_text(encode(reference),encoding='utf-8')
            (work/'data.json').write_text('{}',encoding='utf-8')
            reject('modified_input',score(work,k,v),'input_integrity')
            cases.append({'seed_id':k,'variant':v,'reference_passed':True,'rejected':faults})
    return {'scope':'仅验收器自检与合成快照。未调用产品、语音模型或在线服务。','n_seeds':len(TASKS),
            'n_modes':len(VARIANTS),'positive_passed':positive,'negative_rejected':sum(rejected.values()),
            'negative_by_type':dict(rejected),'matching_parent_seeds':prompts_checked,'runs':cases}

if __name__=='__main__':
    report = run()
    (ROOT/'validation.json').write_text(encode(report),encoding='utf-8')
    print(encode({k:v for k,v in report.items() if k!='runs'}))
