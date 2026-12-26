from pathlib import Path
import json,collections
p=Path(__file__).resolve().parent
src,seed=[[json.loads(t) for t in (p/f).read_text().splitlines()] for f in ('sources.jsonl','seeds.jsonl')]
for rows,fields,width in [(src,'id kind name url track scope sample scoring adaptation access sample_url',2),(seed,'id domain family source setup prompt target change alternate append extra protect verify edge guard',3)]:
 for i,d in enumerate(rows,1):
  assert d['id']==f'WK{i:0{width}d}' and set(d)==set(fields.split()) and all(d.values()),d
  for k,v in d.items():
   if k in ['url','sample_url']: assert v.startswith('https://')
   elif isinstance(v,str): assert '；' not in v and '：' not in v and '不是' not in v and '而是' not in v, v
assert all(d['target']!=d['alternate'] and len(set(d['source']))==len(d['source']) for d in seed)
assert all(len({d[n] for d in seed})==len(seed) for n in ['family','prompt','change','verify'])
assert {d['id'] for d in src}=={x for d in seed for x in d['source']}
print(len(src),collections.Counter(d['kind'] for d in src),len(seed),collections.Counter(d['domain'] for d in seed))
