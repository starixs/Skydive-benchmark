#!/usr/bin/env python3
"""Export only verified synthetic results, without delivering a message or order anywhere."""
import argparse
import csv
from copy import deepcopy
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from lab import TASKS, VARIANTS, score, encode, read, fixture
from check import evaluate, same
from search import records
from ledger import export_database
from review import present
from material import source_html, pages

def format_value(v):
    if isinstance(v,str):
        return v
    return json.dumps(v,ensure_ascii=False,allow_nan=False,sort_keys=True)

def write_table(path,headers,values):
    with path.open('x',encoding='utf-8-sig',newline='') as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerow([format_value(x) for x in values])

def export_verified(folder,key,variant,destination):
    result = score(folder,key,variant)
    if not result['passed']:
        raise ValueError('验收未通过，不导出产物')
    sub = read(folder/'answer.json')
    changed = 'change' in VARIANTS[variant]
    source = fixture(key,changed)
    passed = evaluate(source,changed,'append' in VARIANTS[variant],sub)
    if not passed['passed']:
        raise ValueError('读回提交内容与本次验收不符')
    initial = source['state']
    writes = sub['writes']
    result_state = deepcopy(initial)
    result_state.update(writes)
    untouched = [name for name in initial if name not in writes]
    if not all(same(result_state[q],initial[q]) for q in untouched):
        raise ValueError('非目标模拟状态发生变更')
    destination.mkdir(parents=True,exist_ok=False)
    write_table(destination/'answer.csv',['seed_id','mode','answer','extra','evidence'],
                [key,variant,sub['answer'],sub['extra'],sub['evidence']])
    output_names = []
    # Field names here have already been checked against a fixed, per-task mapping.
    for name,item in writes.items():
        artifact = destination/(name+'.csv')
        if isinstance(item,dict):
            columns = sorted(item.keys())
            write_table(artifact,columns,[item[q] for q in columns])
        else:
            write_table(artifact,[name],[item])
        output_names.append(artifact.name)
    articles=records(folder)
    with (destination/'citations.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['source_id','anchor','source_text'])
        for ident in sub['evidence']:
            writer.writerow([ident,articles[ident]['anchor'],articles[ident]['text']])
    (destination/'sources.html').write_text(source_html(source,pages(source)),encoding='utf-8')
    final=export_database(destination/'workspace.sqlite',source,variant,sub)
    if not same(result_state,final):raise ValueError('数据库实际状态与验收结果不一致')
    present(key,variant,TASKS[key],source,sub,destination)
    audit = {
        'seed_id':key,'mode':variant,'scope':'仅本地模拟副本，未操作实际软件或账号。',
        'checks':result['checks'],'protected':TASKS[key]['protected'],
        'unchanged_keys':untouched,'artifact_files':sorted(output_names),
        'before':initial,'after':result_state,
    }
    (destination/'state.json').write_text(encode(audit),encoding='utf-8')
    return audit

if __name__=='__main__':
    parser = argparse.ArgumentParser(description='只读验收后导出任务结果和状态对照')
    parser.add_argument('seed_id',choices=sorted(TASKS))
    parser.add_argument('variant',choices=sorted(VARIANTS))
    parser.add_argument('directory',type=Path)
    parser.add_argument('destination',type=Path)
    args = parser.parse_args()
    try:
        receipt = export_verified(args.directory,args.seed_id,args.variant,args.destination)
        print(encode({'directory':str(args.destination),'artifacts':receipt['artifact_files']}))
    except (OSError,ValueError) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(1)
