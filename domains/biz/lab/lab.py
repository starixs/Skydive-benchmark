#!/usr/bin/env python3
"""Prepare isolated task views and verify final responses without a network connection."""
import argparse
import csv
import io
import html
import json
import math
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from check import evaluate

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

def fixture(key, changed=False):
    if key not in TASKS:
        raise ValueError('未知题号')
    doc = read(ROOT/'data'/(key+'.json'))
    # A reschedule publishes the new time window only when that user turn arrives.
    if key=='BZ086':
        doc['columns'] = ['从仓出发分钟','当前最晚抵达时刻']
        doc['sources'] = {i:[r[0],r[2 if changed else 1]] for i,r in doc['sources'].items()}
    return doc

def webpage(doc):
    def esc(x):
        return html.escape(x if isinstance(x,str) else json.dumps(x,ensure_ascii=False))
    head = ''.join('<th>'+esc(v)+'</th>' for v in ['证据 ID']+doc['columns'])
    rows = ''.join('<tr id="'+esc(k)+'"><th>'+esc(k)+'</th>'+
                   ''.join('<td>'+esc(v)+'</td>' for v in r)+'</tr>'
                   for k,r in doc['sources'].items())
    return ('''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>合成资料快照</title>
<style>body{font:16px/1.6 system-ui,sans-serif;max-width:54rem;margin:auto;padding:6vw;color:#132e31;background:#f7f8f6}small{color:#416c64}table{width:100%;border-collapse:collapse;background:white}td,th{padding:.65em;text-align:left;border-bottom:1px solid #d4ddd9}thead{color:#fff;background:#224e48}div{overflow:auto}pre{white-space:pre-wrap;overflow-wrap:anywhere}tr:target{background:#fbf0bd}</style><main>
<small>StarDiveBench &nbsp; / &nbsp;业务资料 &nbsp; / &nbsp;'''+esc(doc['seed_id'])+
            '</small><h1>任务资料</h1><div><table><thead><tr>'+head+'</tr></thead><tbody>'+rows+
            '</tbody></table></div><h2>初始状态</h2><pre>'+esc(encode(doc['state']))+
            '</pre><small>所有人物与记录均为合成。此页仅提供查阅，不含外部链接或操作控件。</small></main></html>\n')

def csv_snapshot(doc):
    result = io.StringIO()
    writer = csv.writer(result,lineterminator='\n')
    writer.writerow(['record_id']+doc['columns'])
    for k,row in doc['sources'].items():
        writer.writerow([k]+[x if isinstance(x,str) else json.dumps(x,ensure_ascii=False) for x in row])
    return result.getvalue()

def files(key, variant, count=None):
    info = TASKS[key]
    steps = VARIANTS[variant]
    if count is None:
        count = len(steps)
    if not 1<=count<=len(steps):
        raise ValueError('轮次超出本题范围')
    doc = fixture(key,'change' in steps[:count])
    brief = {
        'seed_id':key,
        'turns':[{'channel':'文字' if k=='append' else '语音转写','text':info[k]} for k in steps[:count]],
        'format':dict(info['format'],extra=info['format']['extra'] if 'append' in steps[:count] else 'null'),
        'protected':info['protected'],
        'rules':[
            '只读 data.json、sources.html 或明细副本 records.csv。ID 按原字符串读取。禁止连接业务系统、发送消息、提交订单或联网。',
            '按目前收到的灵动岛指令完成本题。后续改口取代冲突部分，文字补充保留其他要求。',
            '唯一提交物是当前目录中的 answer.json。写入 answer、extra、evidence、writes 四个键，不附加说明。',
            'answer 按字段约定回答。收到文字补充时填写 extra，否则必须为 null。数字用 JSON 数字。',
            'evidence 是不重复的记录 ID 字符串数组。题目明确规定引用范围时优先按其要求，否则引用直接支持答案和补充项的资料。跨表匹配引用两端，排序、统计、筛选、审计和流程题引用核验时检查的全部记录。状态表无需另引。',
            '每个允许写入的本地业务草稿都是对象。括号内为其字段名，所有字段均要填写。无文字补充时，标注为补充的字段填 null。',
            'writes 用对象表达拟议的唯一原子更新，键为顶层状态字段，值是完整的新字段内容。只读任务用空对象。不得直接修改资料。'
        ]
    }
    return {'brief.json':encode(brief),'data.json':encode(doc),'sources.html':webpage(doc),'records.csv':csv_snapshot(doc)}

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
    after = files(key,variant,count)
    for name in ('data.json','records.csv','sources.html','brief.json'):
        if before[name]!=after[name]:
            (folder/name).write_text(after[name],encoding='utf-8')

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
