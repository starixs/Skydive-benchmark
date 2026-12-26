#!/usr/bin/env python3
"""One JSONL file per round. Absent IDs count in the denominator."""
import sys
sys.dont_write_bytecode=True
import argparse
from collections import Counter
from pathlib import Path
from lab import parse,encode
from engine import judge
from world import PUBLIC,prepare_world

def assess(files):
    keys=[(key,mode) for key in PUBLIC for mode in ('base','change','edge')]
    counts=Counter()
    passed=Counter()
    reasons=Counter()
    per_key=Counter()
    details=[]
    for r,path in enumerate(files,1):
        seen={}
        for line in path.read_text(encoding='utf-8').splitlines():
            row=parse(line)
            if type(row) is not dict or set(row)!={'id','mode','actions'}:
                raise ValueError('每项必须且仅可提供 id、mode、actions')
            k=(row['id'],row['mode'])
            if k not in keys or k in seen:raise ValueError('题号、模式未知或重复')
            seen[k]=row['actions']
        for pair in keys:
            key,mode=pair
            counts[mode]+=1
            if pair in seen:res=judge(prepare_world(*pair),seen[pair])
            else:res={'passed':False,'error':'missing'}
            if res['passed']:
                passed[mode]+=1
                per_key[pair]+=1
            else:reasons[res['error']]+=1
            details.append(dict(round=r,id=key,mode=mode,**res))
    return {'scope':'仅根据外部动作文件检查模拟结果，不代表实测响应速度。','rounds':len(files),
            'all_denominator':len(details),'passed':sum(passed.values()),
            'all_rounds_pass':sum(per_key[pair]==len(files) for pair in keys),
            'by_mode':{m:{'scheduled':counts[m],'passed':passed[m]}for m in counts},
            'errors':dict(reasons),'cases':details}

if __name__=='__main__':
    arg=argparse.ArgumentParser(description='GP 三模式全量批评分。每文件一轮，每轮固定 222 组。')
    arg.add_argument('files',type=Path,nargs='+')
    try:print(encode(assess(arg.parse_args().files)),end='')
    except (TypeError,ValueError,OSError) as error:
        print(str(error),file=sys.stderr)
        sys.exit(2)
