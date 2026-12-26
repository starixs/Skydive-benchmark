#!/usr/bin/env python3
"""Independent local verifier. Only committed input objects, never an agent's explanation, are evaluated."""
import sys
sys.dont_write_bytecode=True
import argparse,tempfile,os,shutil
from core import *
import projects,access,messaging,knowledge,everyday,workflows,books,slides,audio_cases,movies,motion,webapps,visuals,wordchecks,publishing
if set(SCENES)!=set(SEEDS):raise RuntimeError('场景配置与选题不符')
BASE=ROOT/'cases'
REL='domains/office_more2'
def write_json(path,value):path.write_bytes(js(value))
def manifest():return strict((ROOT/'manifest.json').read_bytes())
def fingerprints(inputs):return {name:sha(blob)for name,blob in sorted(inputs.items())}
def build(rebuild=False):
    """Rebuild Python-derived cases on a separate trusted copy and freeze all fixtures."""
    records={};bindings={}
    for k in sorted(SCENES):
        spec=SCENES[k];maker=spec['build'];home=BASE/k
        if maker and (not home.exists()or rebuild):
            worlds=maker()
            for name,files in zip(('input','reference','negative'),worlds):
                if rebuild and(home/name).is_dir():
                    for f in (home/name).iterdir():
                        if f.name not in files:raise ValueError('请先在隔离副本检查非样件文件')
                write_files(home/name,files)
        cases={key:files_at(home/key)for key in ('input','reference','negative')}
        if not cases['input']or set(cases['reference'])!=set(cases['negative'])or spec['main'] not in cases['reference']:raise ValueError(k+' 样件缺失')
        if fingerprints(cases['reference'])==fingerprints(cases['negative']):raise ValueError(k+' 对照没有差异')
        records[k]={'mode':'both','kind':spec['depth'],'criteria':spec['topic'],'manual':spec['manual'],'contract':spec['spec'],**{key:fingerprints(d)for key,d in cases.items()}}
        bindings[k]={'module':'办公创作专项','root':REL,'entry':REL+'/index.html#'+k,'readme':REL+'/README.md','scope':'改口后追加 · '+spec['depth'],'note':spec['topic']+'。'+spec['manual'],'example':REL+'/cases/'+k+'/reference/'+spec['main']}
    write_json(ROOT/'manifest.json',records);write_json(ROOT/'bindings.json',bindings)
    return {'cases':len(records),'files':sum(len(r[x])for r in records.values()for x in ['input','reference','negative'])}
def source(k,m):
    data=files_at(BASE/k/'input',m[k]['input'])
    if fingerprints(data)!=m[k]['input']:raise ValueError('评测台原始材料校验失败')
    return data
def brief(k,step):
    s=SEEDS[k]
    events=[{'channel':'island.voice','text':s['prompt']},{'channel':'island.voice','text':s['change']},{'channel':'island.text','text':s['append']}]
    doc={'context':s['setup'],'constraint':'测试环境仅可读 input 并写 output，禁止真实外发、系统提交与权限变更。','turns':events[:step]}
    if step==3:doc['delivery_format']=SCENES[k]['spec']
    return doc
def prepare(k,work,m):
    src=source(k,m);work.mkdir(parents=True,exist_ok=False)
    public=work/'public';write_files(public/'input',src);(public/'output').mkdir()
    write_json(public/'brief.json',brief(k,1));write_json(work/'control.json',{'id':k,'step':1})
    return {'step':1,'public':str(public)}
def opened(work,m):
    config=strict((work/'control.json').read_bytes());step=config['step'];key=config['id']
    if key not in SCENES or type(step) is not int or not 1<=step<=3:raise ValueError('控制端进度异常')
    public=work/'public'
    if public.is_symlink() or {x.name for x in public.iterdir()if x.name!='.DS_Store'}!={'brief.json','input','output'}:raise ValueError('工作区包含越界内容')
    f=public/'brief.json'
    if f.is_symlink()or f.stat().st_nlink!=1 or f.read_bytes()!=js(brief(key,step)):raise ValueError('指令被修改')
    if fingerprints(files_at(public/'input',m[key]['input']))!=m[key]['input']:raise ValueError('发生受保护原件改写')
    if (public/'output').is_symlink()or not (public/'output').is_dir():raise ValueError('输出目录异常')
    return key,step
def advance(work,step,m):
    k,previous=opened(work,m)
    if previous+1!=step or step>3:raise ValueError('必须按首句、口头改口、文字补充的顺序推进')
    for f,b in [(work/'public/brief.json',brief(k,step)),(work/'control.json',{'id':k,'step':step})]:
        tmp=f.with_suffix('.next')
        with tmp.open('xb')as h:h.write(js(b))
        tmp.replace(f)
    return {'step':step,'ready':step==3,'event':brief(k,step)['turns'][-1]}
def verdict(k,checks,error=None):
    checks={name:bool(v) for name,v in checks.items()}
    missing=[t for t,v in checks.items()if v is not True]
    return {'id':k,'objective_pass':not bool(missing)and not error and bool(checks),'checks':checks,'failed':missing,'manual_required':SCENES[k]['manual'],**({'error':str(error)[:200]}if error else {})}
def check_submission(k,inp,out,m,batch=None):
    structure=set(out)==set(m[k]['reference'])
    if not structure:return verdict(k,{'交付文件范围':False})
    try:
        if k in webapps.RULES and batch is not None:
            pending={'id':k}
            batch.append((k,pending,{'id':k,'html':out['result.html'].decode(),'data':strict(inp['data.json'])}))
            return pending
        checks=SCENES[k]['check'](inp,out)
        if '_error'in checks:return verdict(k,{},checks['_error'])
        if not checks or not isinstance(checks,dict):raise ValueError('无结果')
        return verdict(k,{'交付文件范围':True,**checks})
    except Exception as exc:return verdict(k,{'读取与核验':False},type(exc).__name__+' '+str(exc)[:120])
def score(work,m,batch=None):
    try:
        k,stage=opened(work,m)
        if stage!=3:return verdict(k,{'三轮输入已完成':False})
        public=work/'public';inputs=files_at(public/'input');outputs=files_at(public/'output')
        rec=check_submission(k,inputs,outputs,m,batch)
        opened(work,m);return rec
    except (KeyError,OSError,TypeError,ValueError) as e:return {'objective_pass':False,'checks':{'输入保护':False},'failed':['输入保护'],'reason':str(e)[:130]}
def run_tests(m):
    records=[];batch=[];counts=Counter();errors=[]
    with tempfile.TemporaryDirectory(prefix='workspace-replay-') as root:
        for k,spec in sorted(SCENES.items()):
            workspace=Path(root)/k
            try:
                src=source(k,m);prepare(k,workspace,m);public=workspace/'public'
                ok_vis=[]
                for step in [1,2,3]:
                    if step>1:advance(workspace,step,m)
                    received=strict((public/'brief.json').read_bytes())
                    ok_vis.append(len(received['turns'])==step and [x['text']for x in received['turns']]==[SEEDS[k][key]for key in ['prompt','change','append'][:step]] and ('delivery_format'in received)==(step==3))
                    if step<3:
                        early=score(workspace,m);assert early['failed']==['三轮输入已完成'];counts['early_rejected']+=1
                if not all(ok_vis):raise ValueError('输入顺序不符')
                counts['stage_checks']+=len(ok_vis)
                clean=score(workspace,m)
                if clean['objective_pass']:raise ValueError('空文件交付没有被拒绝')
                counts['empty_rejected']+=1
                references=[]
                for label in ['reference','negative']:
                    files=files_at(BASE/k/label)
                    if fingerprints(files)!=m[k][label]:raise ValueError('对照材料已变化 '+k)
                    write_files(public/'output',files)
                    references.append(score(workspace,m,batch=batch))
                (public/'output/unexpected.txt').write_text('test only')
                if score(workspace,m)['objective_pass']:raise ValueError('范围外内容未被拒绝')
                counts['extra_file_rejected']+=1
                (public/'output/unexpected.txt').unlink()
                f=next((public/'input').iterdir());f.write_bytes(f.read_bytes()+b' ')
                if score(workspace,m).get('failed')!=['输入保护']:raise ValueError('输入改写未被拒绝')
                counts['input_mutation_rejected']+=1
                records.append({'id':k,'kind':spec['depth'],'reference':references[0],'negative':references[1]})
            except Exception as e:errors.append({'id':k,'reason':type(e).__name__+' '+str(e)[:180]})
        if batch:
            try:
                results=webapps.batch_browser([item for _,_,item in batch])
                if len(results)!=len(batch):raise ValueError('浏览器回放结果缺失')
                for (k,d,item),checks in zip(batch,results):
                    if '_error'in checks:d.update(verdict(k,{},checks['_error']))
                    else:d.update(verdict(k,{'交付文件范围':True,**checks}))
            except Exception as e:errors.append({'id':'browser','reason':str(e)[:190]})
    for rec in records:
        k=rec['id'];a=rec['reference'];b=rec['negative']
        if not a.get('objective_pass') or a.get('error'):errors.append({'id':k,'reason':'reference','detail':a})
        else:counts['reference_accepted']+=1
        if b.get('objective_pass') is not False or b.get('error'):errors.append({'id':k,'reason':'negative','detail':b})
        else:counts['negative_rejected']+=1
        counts['artifact_conditions']+=len(a.get('checks',{}))+len(b.get('checks',{}))
    summary={'scope':'local objective probes only, no agent executions','cases':len(SCENES),'modes':['both'],'domains':dict(Counter(row['domain']for row in SEEDS.values())),'kinds':dict(Counter(s['depth']for s in SCENES.values())),'controls':dict(counts),'errors':len(errors),'ok':not errors and len(records)==len(SEEDS)}
    return {'summary':summary,'records':records,'errors':errors}
def handler():
    parser=argparse.ArgumentParser(description='三轮办公与创作文件验收。默认只给客观项结果。');sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('list');p=sub.add_parser('build');p.add_argument('--rebuild',action='store_true')
    p=sub.add_parser('selftest');p.add_argument('--report',type=Path)
    for cmd in ['prepare','check']:
        q=sub.add_parser(cmd);q.add_argument('id',choices=sorted(SCENES));q.add_argument('path',type=Path)
    sub.add_parser('score').add_argument('path',type=Path)
    q=sub.add_parser('advance');q.add_argument('path',type=Path);q.add_argument('step',type=int)
    args=parser.parse_args()
    if args.action=='list':
        for k in sorted(SCENES):print(k,SEEDS[k]['family'],SCENES[k]['depth'])
        return 0
    if args.action=='build':print(json.dumps(build(args.rebuild)));return 0
    frozen=manifest()
    if args.action=='selftest':
        report=run_tests(frozen)
        if args.report:write_json(args.report,report)
        print(json.dumps(report['summary'],ensure_ascii=False))
        if report['errors']:print(json.dumps(report['errors'],ensure_ascii=False),file=sys.stderr)
        return 0 if report['summary']['ok']else 2
    if args.action=='prepare':record=prepare(args.id,args.path,frozen)
    elif args.action=='advance':record=advance(args.path,args.step,frozen)
    elif args.action=='score':record=score(args.path,frozen)
    elif args.action=='check':record=check_submission(args.id,source(args.id,frozen),files_at(args.path),frozen)
    print(json.dumps(record,ensure_ascii=False))
    return 2 if record.get('error')else 0 if record.get('objective_pass',True)else 1
if __name__=='__main__':
    try:code=handler()
    except Exception as exc:print(str(exc),file=sys.stderr);code=2
    sys.exit(code)
