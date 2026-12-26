#!/usr/bin/env python3
"""Score user-supplied action traces against all original IDs. Missing runs remain failures."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import argparse
from collections import Counter
from math import ceil
from lab import WORLD,encode,parse
from engine import Failed,demand,evaluate

def nearest_rank(values,quantile):
    return sorted(values)[ceil(len(values)*quantile)-1] if values else None

def grade(files):
    all_runs=[]
    ids=list(WORLD)
    results=[]
    for path in files:
        submitted={}
        with path.open(encoding='utf-8') as stream:
            for line in stream:
                item=parse(line)
                demand(type(item) is dict and set(item)=={'id','actions'},'每行须且仅含 id 和 actions')
                key=item['id']
                demand(type(key) is str and key in WORLD,'未知子题号')
                demand(key not in submitted,'同一轮出现重复子题号')
                submitted[key]=item['actions']
        verdicts={}
        for code in ids:
            result=evaluate(WORLD[code],submitted[code]) if code in submitted else {'passed':False,'error':'missing'}
            verdicts[code]=result
            results.append({'round':len(all_runs)+1,'id':code,**result})
        all_runs.append(verdicts)
    domains={}
    for letter in 'ABCD':
        members=[i for i in ids if i.startswith(letter)]
        checks=[run[k] for run in all_runs for k in members]
        domains[letter]={'submitted':sum(x.get('error')!='missing' for x in checks),
                         'denominator':len(checks),'passed':sum(r['passed'] for r in checks),
                         'all_rounds_pass':sum(all(r[k]['passed'] for r in all_runs) for k in members)}
    timing={}
    for code in ids:
        if not code.startswith('A10.'):continue
        values=[run[code]['metrics']['completed_at_ms'] for run in all_runs if run[code]['passed']]
        timing[code]={'scheduled_rounds':len(all_runs),'qualified_samples':len(values),
                      'p50_fixture_clock_ms':nearest_rank(values,.5),'p95_fixture_clock_ms':nearest_rank(values,.95)}
    return {'scope':'仅评估外部传入的结构化轨迹。无法证明轨迹来源或真实设备时延。',
            'rounds':len(all_runs),'denominator':len(results),'passed':sum(r['passed'] for r in results),
            'all_rounds_pass':sum(all(r[k]['passed'] for r in all_runs) for k in ids),
            'directions':domains,'failures':dict(Counter(r['error'] for r in results if not r['passed'])),
            'A10_successful_virtual_time_only':timing,'results':results}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='每个输入文件算一轮，缺题不移出分母')
    parser.add_argument('files',nargs='+',type=Path)
    args=parser.parse_args()
    try:
        print(encode(grade(args.files)),end='')
    except (KeyError,OSError,ValueError,TypeError,Failed,RecursionError) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(2)
