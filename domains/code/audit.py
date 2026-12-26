import json,collections,re,pathlib
from pathlib import Path
def read(name): return list(map(json.loads, Path(name+'.jsonl').read_text().splitlines()))
sr=read('sources')
se=read('seeds')
for rows,width,cols in [(sr,2,"id name url track scope sample scoring adaptation access sample_url"),(se,3,"id domain family source setup prompt target change alternate append extra protect verify edge guard")]:
 for i,row in enumerate(rows,1):
  assert set(row)==set(cols.split()),row
  assert row['id']==f"CD{i:0{width}d}",row['id']
  assert all((isinstance(x,str)and x.strip()==x and x) or (isinstance(x,list) and x) for x in row.values()),row
  if width==3:
   assert row['target']!=row['alternate'] and row['domain']=='编程与工程'
   assert all(r in {j['id'] for j in sr} for r in row['source'])
  else:assert all(row[u].startswith('https://') for u in ['url','sample_url'])
  for k,v in row.items():
   if isinstance(v,str) and k not in ['url','sample_url']: assert not any(t in v for t in ['：','；',';','不是这个，改']), (row['id'],k,v)
for k in ['prompt','change','setup','verify','edge']:assert len(set(j[k]for j in se))==len(se),k
links=Path('links.log').read_text().splitlines()
assert len(links)==len(sr)*2 and all(row.split()[1]=='200'for row in links)
assert all(row[u] in links[2*i+d]for i,row in enumerate(sr)for d,u in enumerate(['url','sample_url']))
counts=collections.Counter(r for j in se for r in j['source'])
assert len(counts)==len(sr)
report=dict(sources=len(sr),unique_seeds=len(se),families=len(set(j['family']for j in se)),links_http_200=len(links),unique_prompts=len(set(j['prompt'] for j in se)),source_mentions=dict(sorted(counts.items())),family_counts=dict(collections.Counter(j['family'] for j in se)))
Path('audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(str(report)[:168])
