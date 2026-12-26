import collections,json,pathlib,re
base=pathlib.Path(__file__).resolve().parent
src,seed=[[json.loads(x) for x in (base/(f+'.jsonl')).read_text().splitlines()] for f in ['sources','seeds']]
for arr,fields,width in [(src,'id name url track scope sample scoring adaptation access sample_url',2),(seed,'id domain family source setup prompt target change alternate append extra protect verify edge guard',3)]:
 for i,row in enumerate(arr,1):
  assert set(row)==set(fields.split()) and all(row.values()) and row['id']==f'OF{i:0{width}d}',row
  for key,value in row.items():
   if key in ['url','sample_url']: assert value.startswith('https://')
   elif isinstance(value,str):assert not re.search('：|；|不是.+而是',value),value
names=set(d['id'] for d in src)
assert {k for d in seed for k in d['source']}==names
assert all(d['alternate']!=d['target'] and d['domain'] in ['办公与协作','内容与创作'] for d in seed)
for f in ['family','prompt','change','verify']:
 assert len(set(d[f] for d in seed))==len(seed),f
print('Sources',len(src),'Seeds',len(seed),collections.Counter(d['domain'] for d in seed))
print('PPT',sum(d['family'].startswith('PPT') for d in seed),'Video',sum(d['family'].startswith('视频') for d in seed))
print('Source coverage',collections.Counter(k for d in seed for k in d['source']))
