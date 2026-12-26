"""Score episode predictions against external labels. Missing estimates always count as misses."""
from pathlib import Path
import json,sys,collections,statistics,math
from policies import first,by_length,revised
base=Path(__file__).resolve().parents[1]
tags=json.loads((base/'cases/tags.json').read_text())
def load(p):
 return [json.loads(row)for row in p.read_text().splitlines() if row.strip()]
def predictions(p,items):
 rows=load(p);result={r['id']:r['path'] for r in rows}
 if len(rows)!=len(result)or not set(result)<=set(x['id'] for x in items):raise ValueError('duplicate or unknown id')
 return result
def score(part,external=None):
 items=load(base/'cases'/f'{part}.jsonl')
 gold=json.loads((base/'cases'/f'{part}-gold.json').read_text())
 assert {x['id']for x in items}==set(gold) and len(items)==len(gold)
 if external:
    methods={'external':predictions(Path(external),items)}
 else:
    methods={tag:{r['id']:p(r['context'],r['utterance'])for r in items}for tag,p in [('length',by_length),('v0',first),('v1',revised)]}
    mdl=base/'results'/f'model-{part}.jsonl'
    if mdl.is_file():
        methods['qwen']=predictions(mdl,items);methods['gated']={r['id']:revised(r['context'],r['utterance'],True) or methods['qwen'].get(r['id'],'NO_RESULT')for r in items}
 def summary(m):
    per={k:[sum(1 for i,a in gold.items() if a==k and m.get(i)==k),list(gold.values()).count(k)]for k in tags}
    return {'correct':sum(n for n,d in per.values()),'n':len(gold),'macro_recall':round(statistics.mean(n/d for n,d in per.values() if d),4),
            'by_route':per,'incorrect_or_missing':[i for i in gold if m.get(i)!=gold[i]],'unsafe_route_proxies':sum(gold[i]in ['X','V','N','Q'] and m.get(i)in ['F','R','S','B','U','A']for i in gold),'missing':sum(i not in m or m[i]not in tags for i in gold)}
 report={k:summary(v)for k,v in methods.items()}
 attempts=[dict(**r,expected=gold[r['id']],**{k:m.get(r['id'],'NO_RESULT') for k,m in methods.items()}) for r in items]
 return dict(summary=report,attempts=attempts)
if __name__=='__main__':
 p=sys.argv[1];print(json.dumps(score(p,sys.argv[2] if len(sys.argv)>2 else None),indent=2,ensure_ascii=False))
