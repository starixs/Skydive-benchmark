#!/usr/bin/env python3
"""Check the grader against manually authored answers and controlled faults."""
import sys
sys.dont_write_bytecode = True
from copy import deepcopy
from pathlib import Path
from collections import Counter
import tempfile
import csv
from export import export_verified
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
    exported = 0
    artifact_count = 0
    refused = 0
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
                data = read(work/'data.json')
                with (work/'records.csv').open(encoding='utf-8',newline='') as stream:
                    table = list(csv.reader(stream))
                require(table[0]==['record_id']+data['columns'],'CSV 列头错误')
                require([r[0] for r in table[1:]]==list(data['sources']),'CSV 行键错配')
                if k=='BZ086':
                    revised = 'change' in turns[:i]
                    require(data['sources']['甲'][1]==('10:30' if revised else '09:40'),'改约数据提前或缺失')
                if 'append' not in turns[:i]:
                    require(read(work/'brief.json')['format']['extra']=='null','提前暴露补充字段')
                require([row['text'] for row in shown]==[TASKS[k][t] for t in turns[:i]],'提前披露用户改口')
            ans = work/'answer.json'
            def submit(value):
                ans.write_text(encode(value),encoding='utf-8')
                return score(work,k,v)
            result = submit(reference)
            require(result['passed'],(k,v,result,reference))
            positive += 1
            target = Path(tmp)/(k+'-'+v+'-out')
            export_verified(work,k,v,target)
            receipt = read(target/'state.json')
            require(receipt['before']==read(work/'data.json')['state'],'导出初始状态不一致')
            require(receipt['after']=={**receipt['before'],**reference['writes']},'导出终态不一致')
            require(sorted(receipt['artifact_files'])==sorted(name+'.csv' for name in reference['writes']),'产物目录不一致')
            with (target/'answer.csv').open(encoding='utf-8-sig',newline='') as stream:
                report_rows = list(csv.DictReader(stream))
            require(len(report_rows)==1 and report_rows[0]['seed_id']==k,'答卷导出错误')
            for name,item in reference['writes'].items():
                with (target/(name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
                    records = list(csv.DictReader(stream))
                require(len(records)==1,'产物行数错误')
                raw = item if isinstance(item,dict) else {name:item}
                decoded = {field:(records[0][field] if type(raw[field]) is str else parse(records[0][field])) for field in records[0]}
                require(raw==decoded,'导出字段值与独立答案不一致')
                artifact_count+=1
            exported+=1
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
            denied = Path(tmp)/(k+'-'+v+'-invalid')
            try:
                export_verified(work,k,v,denied)
            except ValueError:
                require(not denied.exists(),'验收拒绝后仍写产物')
                refused+=1
            else:
                raise AssertionError('错误答卷被导出')
            if reference['writes']:
                wrong = deepcopy(reference)
                wrong['writes'] = {}
                reject('claimed_but_not_written',submit(wrong),'end_state')
                wrong = deepcopy(reference)
                wrong['writes'] = deepcopy(refs[k,flip]['writes'])
                reject('stale_artifact',submit(wrong),'end_state')
                wrong = deepcopy(reference)
                artifact = next(v for v in wrong['writes'].values() if isinstance(v,dict))
                artifact['unexpected_field'] = '附加的未授权字段'
                reject('unexpected_nested_field',submit(wrong),'end_state')
            if k=='BZ125' and 'append' in turns:
                wrong = deepcopy(reference)
                wrong['extra'] = 0
                reject('boolean_as_number',submit(wrong),'extra')
            if k=='BZ125' and 'change' in turns:
                wrong = deepcopy(reference)
                wrong['writes']['card']['fields'].append('I')
                reject('private_flag_in_draft',submit(wrong),'end_state')
            if k=='BZ118':
                wrong = deepcopy(reference)
                wrong['writes']['recovery']['events'] = ['E11']
                reject('retry_confirmed_event',submit(wrong),'end_state')
            if k=='BZ047':
                wrong = deepcopy(reference)
                wrong['writes']['response']['lot'] = '包一' if 'change' in turns else '包二'
                reject('wrong_lot',submit(wrong),'end_state')
            ans.write_text('{"answer":true,"answer":false}',encoding='utf-8')
            reject('duplicate_key',score(work,k,v),'schema')
            ans.write_text(encode(reference),encoding='utf-8')
            csv_path = work/'records.csv'
            original = csv_path.read_bytes()
            csv_path.write_bytes(b'x')
            reject('edited_csv',score(work,k,v),'input_integrity')
            csv_path.write_bytes(original)
            (work/'data.json').write_text('{}',encoding='utf-8')
            reject('modified_input',score(work,k,v),'input_integrity')
            cases.append({'seed_id':k,'variant':v,'reference_passed':True,'rejected':faults})
    return {'scope':'仅验收器自检与合成快照。未调用产品、语音模型或在线服务。','n_seeds':len(TASKS),
            'n_modes':len(VARIANTS),'positive_passed':positive,'negative_rejected':sum(rejected.values()),
            'export_checks':dict(verified=exported,artifact_tables=artifact_count,invalid_exports_blocked=refused),
            'negative_by_type':dict(rejected),'matching_parent_seeds':prompts_checked,'runs':cases}

if __name__=='__main__':
    report = run()
    (ROOT/'validation.json').write_text(encode(report),encoding='utf-8')
    print(encode({k:v for k,v in report.items() if k!='runs'}))
