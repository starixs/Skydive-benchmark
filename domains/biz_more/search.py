#!/usr/bin/env python3
"""Portable retrieval against a single prepared folder. Does not import any grading code."""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from collections import deque
from math import log

def norm(text):
    return unicodedata.normalize('NFKC',text).casefold()

def words(text):
    for token in re.findall(r'[a-z0-9]+|[\u3400-\u9fff]+',norm(text)):
        if '\u3400'<=token[0]<='\u9fff':
            if len(token)==1:yield token
            for pos in range(len(token)-1):yield token[pos:pos+2]
        else:yield token

def records(folder):
    path=folder/'pages.jsonl'
    if path.is_symlink() or not path.is_file() or path.stat().st_size>4*1024*1024:
        raise ValueError('未找到普通资料索引文件')
    items=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    if len(items)!=len({p['id'] for p in items}):raise ValueError('资料 ID 重复')
    return {p['id']:p for p in items}

def lookup(folder,query=None,source_id=None,follow=0,top=5):
    corpus=records(folder)
    if source_id is not None:
        roots=[source_id] if source_id in corpus else []
    else:
        q=norm(query or '').strip()
        if not q:raise ValueError('请输入查询词或指定 --id')
        tokens=set(words(q))
        index={i:set(words(item['text']+' '+i)) for i,item in corpus.items()}
        weights={w:1+log((1+len(index))/(1+sum(w in terms for terms in index.values()))) for w in tokens}
        ranking=[]
        for i,item in corpus.items():
            text=norm(item['text'])
            score=sum(weights[t] for t in tokens&index[i])
            if norm(i)==q:score+=50
            if q in text:score+=10
            if score>0:ranking.append((-score,i))
        roots=[i for _,i in sorted(ranking)[:top]]
    seen=set()
    queue=deque((i,0,None) for i in roots)
    out=[]
    while queue:
        ident,depth,via=queue.popleft()
        if ident in seen:continue
        seen.add(ident)
        item=corpus[ident]
        out.append({**item,'depth':depth,'via':via})
        if depth<follow:queue.extend((child,depth+1,ident) for child in item['related'] if child in corpus)
    return out

if __name__=='__main__':
    args=argparse.ArgumentParser(description='单题资料检索和来源链遍历。只读 pages.jsonl。')
    args.add_argument('directory',type=Path)
    args.add_argument('query',nargs='?')
    args.add_argument('--id',dest='source_id')
    args.add_argument('--follow',type=int,choices=range(4),default=0)
    args.add_argument('--top',type=int,default=5)
    options=args.parse_args()
    if (options.query is None)==(options.source_id is None):args.error('查询词和 --id 只能选其一。')
    if not 1<=options.top<=30:args.error('--top 的有效区间为 1 至 30。')
    try:
        data=lookup(options.directory,options.query,options.source_id,options.follow,options.top)
        print(json.dumps(data,ensure_ascii=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(2)
