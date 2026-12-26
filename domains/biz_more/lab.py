#!/usr/bin/env python3
"""Prepare isolated task views and verify final responses without a network connection."""
import argparse
import json
import math
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from check import evaluate
from material import pages, source_html, csv_snapshot

ROOT = Path(__file__).resolve().parent
VARIANTS = {'initial':('prompt',),'change':('prompt','change'),
            'append':('prompt','append'),'both':('prompt','change','append')}

def pairs(items):
    result = {}
    for key,value in items:
        if key in result:
            raise ValueError('JSON 包含重复键')
        result[key] = value
    return result

def finite(n):
    f = float(n)
    if not math.isfinite(f):
        raise ValueError('只允许有限数值')
    return f

def parse(text):
    return json.loads(text,object_pairs_hook=pairs,parse_float=finite,parse_constant=finite)

def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>1024*1024:
        raise ValueError('文件缺失、过大或非普通文件')
    return parse(path.read_text(encoding='utf-8'))

def encode(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+'\n'

TASKS = {q['seed_id']:q for q in read(ROOT/'tasks.json')}

def fixture(key,changed=False):
    if key not in TASKS:
        raise ValueError('未知题号')
    doc=read(ROOT/'data'/(key+'.json'))
    if changed:
        if key=='BZ004':doc['sources']['H1']=['补充确认','华东','教育','杭州客户']
        if key=='BZ010':doc['sources']['Q2']=['O5','报价','送达']
        if key=='BZ087':doc['state']['expected_arrival']='09:35'
        if key=='BZ039':doc['state']['confirmed_channel']='手机版'
    return doc

def user_message(info,variant,step):
    if variant=='append' and step=='append':
        return info.get('append_base',info['append'])
    return info[step]

def files(key, variant, count=None):
    info = TASKS[key]
    steps = VARIANTS[variant]
    if count is None:
        count = len(steps)
    if not 1<=count<=len(steps):
        raise ValueError('轮次超出本题范围')
    doc=fixture(key,'change' in steps[:count])
    documents=pages(doc)
    extra_format=info['format']['extra']
    if variant=='append':extra_format=info.get('base_extra_format',extra_format)
    brief = {
        'seed_id':key,
        'turns':[{'channel':'文字' if k=='append' else '语音转写','text':user_message(info,variant,k)} for k in steps[:count]],
        'format':dict(info['format'],extra=extra_format if 'append' in steps[:count] else 'null'),
        'protected':info['protected'],
        'rules':[
            '只读本场景的 data.json、records.csv、pages.jsonl 和 sources.html。它们展示同一批合成资料。来源用 ID 引用，禁止联网、操作外部应用、发消息、实际提交和下单。',
            '按目前收到的灵动岛指令完成本题。后续改口取代冲突部分，文字补充保留其他要求。',
            '唯一提交物是当前目录中的 answer.json。写入 answer、extra、evidence、writes 四个键，不附加说明。',
            'answer 按字段约定回答。收到文字补充时填写 extra，否则必须为 null。数字用 JSON 数字。',
            'evidence 用不重复的 ID 字符串数组。按本题 format.evidence 指定范围引用，不能多引、漏引或代用相邻行。状态元数据不另外引用。',
            '本地状态只采纳最后有效方案。未要求保存的字段不能动。时间一律用 24 小时制，数字字段不用额外单位。',
            'writes 用对象表达拟议的唯一原子更新，键为顶层状态字段，值是完整的新字段内容。只读任务用空对象。不得直接修改资料。'
        ]
    }
    return {'brief.json':encode(brief),'data.json':encode(doc),'sources.html':source_html(doc,documents),
            'records.csv':csv_snapshot(doc),
            'pages.jsonl':''.join(json.dumps(article,ensure_ascii=False,separators=(',',':'))+'\n' for article in documents)}

def clean(folder, expected):
    if folder.is_symlink() or not folder.is_dir():
        return False
    names = {p.name for p in folder.iterdir()}
    allowed = set(expected)|{'answer.json'}
    if not set(expected)<=names<=allowed:
        return False
    for name,value in expected.items():
        path = folder/name
        if (path.is_symlink() or not path.is_file() or path.stat().st_nlink!=1 or
            path.stat().st_size!=len(value.encode('utf-8')) or path.read_bytes()!=value.encode('utf-8')):
            return False
    submission = folder/'answer.json'
    if 'answer.json' in names and (submission.is_symlink() or not submission.is_file() or submission.stat().st_nlink!=1):
        return False
    return True

def prepare(folder,key,variant,count=None):
    content = files(key,variant,count)
    folder.mkdir(parents=True,exist_ok=False)
    for name,body in content.items():
        (folder/name).write_text(body,encoding='utf-8')

def advance(folder,key,variant,count):
    if not 2<=count<=len(VARIANTS[variant]):
        raise ValueError('只能从第二轮起逐次追加')
    before = files(key,variant,count-1)
    if not clean(folder,before):
        raise ValueError('上轮输入或工作目录不匹配')
    current=files(key,variant,count)
    for name in ('data.json','records.csv','pages.jsonl','sources.html','brief.json'):
        if current[name]!=before[name]:
            (folder/name).write_text(current[name],encoding='utf-8')

def score(folder,key,variant):
    clean_state = clean(folder,files(key,variant))
    result = {'seed_id':key,'variant':variant,'passed':False,'checks':{'input_integrity':clean_state}}
    if not clean_state:
        return result
    try:
        work = read(folder/'answer.json')
        grade = evaluate(fixture(key,'change' in VARIANTS[variant]),'change' in VARIANTS[variant],'append' in VARIANTS[variant],work)
        result['checks'].update(grade['checks'])
        result['passed'] = grade['passed']
    except (ValueError,RecursionError,OSError,OverflowError):
        result['checks']['schema'] = False
    return result

def main():
    parser = argparse.ArgumentParser(description='离线任务准备、逐轮发布与独立验收')
    sub = parser.add_subparsers(dest='command',required=True)
    sub.add_parser('list')
    for command in ('prepare','advance','score'):
        p = sub.add_parser(command)
        p.add_argument('seed_id',choices=sorted(TASKS))
        p.add_argument('variant',choices=sorted(VARIANTS))
        p.add_argument('directory',type=Path)
        if command!='score':
            p.add_argument('--turn',type=int,required=command=='advance')
    args = parser.parse_args()
    if args.command=='list':
        for key,t in TASKS.items():
            print(key,t['domain'],t['family'])
        return 0
    folder,key,variant = args.directory,args.seed_id,args.variant
    if args.command=='prepare':
        prepare(folder,key,variant,args.turn)
    elif args.command=='advance':
        advance(folder,key,variant,args.turn)
    else:
        result = score(folder,key,variant)
        print(encode(result),end='')
        return 0 if result['passed'] else 1
    print(folder/'brief.json')
    return 0

if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError,OSError) as err:
        print(str(err),file=sys.stderr)
        sys.exit(2)
