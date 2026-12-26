#!/usr/bin/env python3
"""Command-line host for 84 staged office/creative tasks. No network calls."""
import sys
sys.dont_write_bytecode=True
import argparse,shutil,os
from workspace import *
from state import grade
import audits

def fail(reason):
    return {'passed':False,'reason':reason}
def score_material(k,mode,source,received):
    goal=expected(k,source,mode)
    if not audits.verify(k,goal,mode):raise RuntimeError('参考模型与独立条件不符 '+k)
    r=grade(k,received,goal)
    if r['passed']:
        try:ok=bool(audits.verify(k,received,mode))
        except (ValueError,TypeError,KeyError,IndexError):ok=False
        r['criteria']['题内独立约束']=ok;r['passed']=ok
    return r
def score(job):
    try:
        k,mode,step,src=open_job(job)
        if step!=len(MODES[mode]):return fail('本轮尚未完成输入')
        result=score_material(k,mode,src,inventory(Path(job)/'public'/'output'))
        check_public(Path(job)/'public',k,src,mode,step)
        return result
    except (ValueError,OSError,KeyError,TypeError) as e:return fail('输入保护或交付格式检查未通过。'+str(e)[:160])
def build():
    """Do not replace existing cases. Materialize only on a clean research copy."""
    root=HERE/'cases';root.mkdir(exist_ok=False);manifest={}
    for k in ALL:
        src=build_source(k);src.save(scene(k)/'input')
        pair={}
        for variant,mode in [('reference','both'),('negative','append')]:
            answer=expected(k,src,mode);answer.save(scene(k)/variant);pair[variant]={n:sha(v) for n,v in answer.items.items()}
        manifest[k]={'inputs':{n:sha(v)for n,v in src.items.items()},**pair}
    (HERE/'manifest.json').write_bytes(js(manifest));(HERE/'bindings.json').write_bytes(js(caseslist()))
    return {'tasks':len(manifest)}
def run_controls():
    rows=[];total=Counter();errors=[]
    with tempfile.TemporaryDirectory(prefix='office-more-')as temp:
        area=Path(temp)
        for k in ALL:
            counts=Counter()
            def must(condition,code):
                if not condition:raise RuntimeError(k+' '+code)
                counts[code]+=1
            try:
                src=trusted(k);modes={name:expected(k,src,name)for name in MODES}
                for mode,truth in modes.items():
                    direction,extra=flags(mode);job=area/(k+'-'+mode)
                    prepare(k,mode,job);folder=job/'public'
                    seq=script(k,mode)
                    for i in range(1,len(seq)+1):
                        if i>1:advance(job,i)
                        shown=strict_json((folder/'brief.json').read_bytes())
                        must(shown['turns']==seq[:i]and not {'target','alternate','extra','guard','extra_base'}&set(shown),'visibility')
                        if i<len(seq):must(score(job).get('reason')=='本轮尚未完成输入','early_rejected')
                    truth.save(folder/'output')
                    must(score(job)['passed'],'positive')
                    opposite=modes[next(s for s in MODES if flags(s)==(not direction,extra))]
                    toggle=modes[next(s for s in MODES if flags(s)==(direction,not extra))]
                    must(not grade(k,opposite,truth)['passed'],'wrong_target')
                    must(not grade(k,toggle,truth)['passed'],'wrong_supplement')
                    must(not grade(k,Material(),truth)['passed'],'empty')
                    if mode=='both':
                        original=next((folder/'input').iterdir())
                        original.write_bytes(original.read_bytes()+b' ')
                        must(not score(job)['passed'],'modified_input')
                    shutil.rmtree(job)
                bundle=strict_json((HERE/'manifest.json').read_bytes())[k]
                ref=inventory(scene(k)/'reference');neg=inventory(scene(k)/'negative')
                must({n:sha(v)for n,v in ref.items.items()}==bundle['reference'] and {n:sha(v)for n,v in neg.items.items()}==bundle['negative'],'control_integrity')
                must(score_material(k,'both',src,ref)['passed'] and not score_material(k,'both',src,neg)['passed'],'published_pair')
                must(score_material(k,'append',src,neg)['passed'],'stale_is_valid_for_append')
                total.update(counts);rows.append({'id':k,'passed':True,'checks':dict(counts)})
            except Exception as e:
                errors.append({'id':k,'error':type(e).__name__+' '+str(e)[:160]});rows.append({'id':k,'passed':False,'checks':dict(counts)})
    details={'scope':'local fixture validation only','cases':len(ALL),'modes':list(MODES),'completed':sum(x['passed']for x in rows),'controls':dict(total),'positive':total['positive'],'negative':total['wrong_target']+total['wrong_supplement']+total['empty']+total['modified_input']+total['early_rejected'],'errors':len(errors),'ok':not errors}
    return dict(summary=details,results=rows,errors=errors)
def main():
    parser=argparse.ArgumentParser(description='本地办公实操验收器')
    sub=parser.add_subparsers(dest='cmd',required=True)
    sub.add_parser('list');sub.add_parser('build')
    p=sub.add_parser('selftest');p.add_argument('--report',type=Path)
    for cmd in ['prepare','reference','check']:
        p=sub.add_parser(cmd);p.add_argument('id',choices=sorted(ALL));p.add_argument('mode',choices=list(MODES));p.add_argument('path',type=Path)
    p=sub.add_parser('advance');p.add_argument('path',type=Path);p.add_argument('phase',type=int)
    p=sub.add_parser('score');p.add_argument('path',type=Path)
    a=parser.parse_args()
    try:
        if a.cmd=='build':x=build()
        elif a.cmd=='list':
            for k in sorted(ALL):print(k,LIBRARY[k]['domain'],LIBRARY[k]['family'])
            return 0
        elif a.cmd=='selftest':
            r=run_controls()
            if a.report:a.report.write_bytes(js(r))
            print(json.dumps(r['summary'],ensure_ascii=False))
            if r['errors']:print(r['errors'],file=sys.stderr)
            return 0 if r['summary']['ok']else 2
        elif a.cmd=='prepare':x=prepare(a.id,a.mode,a.path)
        elif a.cmd=='advance':x=advance(a.path,a.phase)
        elif a.cmd=='score':x=score(a.path)
        elif a.cmd=='reference':
            a.path.mkdir(parents=True,exist_ok=False)
            y=expected(a.id,trusted(a.id),a.mode);y.save(a.path)
            x={'path':str(a.path),'files':sorted(y.items)}
        elif a.cmd=='check':x=score_material(a.id,a.mode,trusted(a.id),inventory(a.path))
    except Exception as e:
        print(json.dumps({'error':type(e).__name__,'hint':str(e)[:220]},ensure_ascii=False),file=sys.stderr);return 2
    print(json.dumps(x,ensure_ascii=False,allow_nan=False));return 0 if x.get('passed',True)else 1
if __name__=='__main__':sys.exit(main())
