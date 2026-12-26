#!/usr/bin/env python3
"""Isolation, coverage, evidence, corrected supplements, counterexamples, and database readbacks."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import sqlite3
import csv
from contextlib import closing
from tempfile import TemporaryDirectory
from copy import deepcopy
from collections import Counter
from urllib.parse import unquote
from export import export_verified
from lab import ROOT,TASKS,VARIANTS,read,parse,encode,prepare,advance,score,fixture
from search import records,lookup
from ledger import select_rows
from check import evaluate,same
from review import LABELS

def ensure(ok,message):
    if not ok:raise AssertionError(message)

def verify_binding(bindings):
    prior=read(ROOT/'baseline.json')
    previous=set(prior['prior'])
    ensure(not previous & set(TASKS) and set(TASKS)==set(bindings),'新旧清单交叉或缺题')
    ensure(len(previous)+len(TASKS)==prior['n_full'],'题数不符')
    families={r['family'] for r in TASKS.values()}
    ensure(set(prior['missing_families'])<=families,'仍有未覆盖的原始类型')
    ensure(set(LABELS)=={int(k[2:]) for k in TASKS},'复核模板没有覆盖全部题目')
    for key,row in bindings.items():
        ensure(row['id']==key and fixture(key)['seed_id']==key,key)
        ensure(all(TASKS[key].get(field)==row.get(field) for field in ('family','domain','prompt','append','change','append_base')),(key,'对话不一致'))
        ensure(row['protect']==TASKS[key]['protected'],(key,'受保护对象被改动'))
    target=next((p for p in [ROOT.parents[1]/'bench/cases/seeds.jsonl',ROOT.parents[1]/'cases/seeds.jsonl',ROOT.parent/'cases/seeds.jsonl'] if p.is_file()),None)
    old_file=None
    if target:
        full={r['id']:r for r in map(parse,target.read_text(encoding='utf-8').splitlines()) if r['id'] in previous or r['id'] in bindings}
        ensure(set(full)==set(bindings)|previous,'外部题目索引缺失')
        ensure(all(bindings[k]==full[k] for k in bindings),'相对正式字段有变更')
        old_file=target.parent.parent/'domains/biz/lab/tasks.json'
        if old_file.is_file():ensure(previous=={r['seed_id'] for r in read(old_file)},'原绑定范围有变更')
    return {'prior_bound':len(previous),'addition':len(bindings),'prior_blank_families':len(prior['missing_families']),
            'families_in_addition':len(families),'merged_seeds':len(previous|set(bindings)),
            'merged_families':len(set(prior['prior'].values())|families),'external_seed_check':bool(target),
            'external_old_lab_check':bool(old_file and old_file.is_file()),
            'domains':dict(Counter(s['domain'] for s in bindings.values())),
            'append_base_records':sum('append_base'in r for r in bindings.values()),
            'changed_supplement_wording':sum(r.get('append_base',r['append'])!=r['append'] for r in bindings.values())}

def verify_supplements(bindings,refs):
    # Separate append_base/extra_base rules. These 13 controls must precede any correction.
    cases={6:(['A'],{'A':[True,True]}),17:(['甲'],{'甲':'首次导出'}),22:(['R1','R3'],['R3']),
           26:('业务模板','V2'),27:(['C12','离线同步'],'待补依据'),34:(['A'],['-30']),
           45:([['J','设备'],['K','软件']],3),49:(['R1','P6',9],'说明书'),63:(['B',9],{'A':12,'B':9}),
           68:(['A',9,'件'],['B',6,'件']),78:([221,'件'],5),97:(['东店','南店'],['F1','F2']),
           98:(False,['南店'])}
    keys=[f'BZ{i:03}' for i in sorted(cases)]
    ensure(set(keys)=={k for k,v in bindings.items() if 'extra_base' in v},'修订口径缺项')
    for k,(answer,extra) in cases.items():
        ref=refs[f'BZ{k:03}','append']
        ensure(same(ref['answer'],answer) and same(ref['extra'],extra),(k,'错误使用其他分支标准'))
    return keys

def probes(refs):
    checked=[]
    def test(k,v,edit,new):
        c=v in ('change','both')
        a=v in ('append','both')
        doc=fixture(k,c)
        edit(doc)
        old=refs[k,v];current={**deepcopy(old),**new}
        ensure(evaluate(doc,c,a,current)['passed'] and not evaluate(doc,c,a,old)['passed'],(k,'新数据复算失败'))
        checked.append(k)
    test('BZ005','change',lambda d:d['sources']['C2'].__setitem__(2,True),{'answer':'S4'})
    test('BZ016','both',lambda d:d['sources']['R'].__setitem__(1,48),{'answer':[48,120,40],'extra':12})
    test('BZ034','append',lambda d:d['state'].update(now='10:03'),{'extra':['-33']})
    test('BZ045','both',lambda d:d['sources']['I'].__setitem__(3,4),{'extra':4,'writes':{'attachment_index':{'sections':[['J','安装']],'shared_rows':4}}})
    test('BZ063','append',lambda d:d['sources']['A1'].__setitem__(2,7),
         {'answer':['A',7],'extra':{'A':7,'B':9},'writes':{'rfq_review':{'winner':['A',7],'carried':{'A':7,'B':9}}}})
    test('BZ067','change',lambda d:d['sources']['C'].__setitem__(0,50),{'answer':[80,130,61.5]})
    test('BZ072','initial',lambda d:d['sources']['S3'].__setitem__(3,18),{'answer':38})
    test('BZ088','append',lambda d:d['state'].update(demand=15),
         {'extra':1,'writes':{'loading':{'vehicles':{'小车':1,'大车':1},'empty':1}}})
    test('BZ102','change',lambda d:d['sources']['R'].__setitem__(0,'09-11'),{'answer':['晚',2]})
    test('BZ110','both',lambda d:d['sources']['K2'].__setitem__(3,9),{'extra':9})
    test('BZ119','both',lambda d:d['sources'].update(E4=['本轮投递','K2',2,None]),
         {'answer':2,'evidence':['E1','E2','E3','E4'],'writes':{'todo_plan':{'action_or_count':2,'business_key':'K2'}}})
    return checked

def check_archive(work):
    html=(work/'sources.html').read_text(encoding='utf-8')
    docs=records(work)
    db=read(work/'data.json')
    with (work/'records.csv').open(encoding='utf-8',newline='') as f:raw=list(csv.reader(f))
    ensure(list(docs)==list(db['sources'])==[r[0] for r in raw[1:]],'资料序列对齐')
    for i,article in docs.items():
        ensure(unquote(article['anchor'])=='sources.html#'+i and 'id="'+i+'"' in html,'锚点缺失')
        ensure(set(article['related'])<=set(docs),'失效关联')
        ensure(lookup(work,source_id=i)[0]['id']==i,'按编号检索')
        ensure(lookup(work,query=article['text'],top=1)[0]['id']==i,(work.name,'按全文检索'))
        sql=select_rows(db,['id='+i])
        ensure(len(sql)==1 and sql[0]['id']==i,'SQLite 明细查询')
    if db['seed_id']=='BZ097':ensure({n['id'] for n in lookup(work,source_id='D3',follow=2)}=={'D3','B3'},'追溯和回路去重')
    if db['seed_id']=='BZ124':ensure([n['id'] for n in lookup(work,source_id='I',follow=3)]==['I','M','W','N'],'工作流追溯')
    if db['seed_id']=='BZ120':ensure([n['id'] for n in select_rows(db,['租户=甲','工单号=T9'])]==['S1','S2'],'组合键筛选')
    return len(docs)

def verify_export(dest,work,ref,k,v):
    receipt=read(dest/'state.json')
    state=read(work/'data.json')['state']
    ensure(same(receipt['before'],state) and same(receipt['after'],{**state,**ref['writes']}),(k,v,'导出状态'))
    docs=records(work)
    with (dest/'citations.csv').open(encoding='utf-8-sig',newline='') as f:citations=list(csv.DictReader(f))
    ensure([x['source_id'] for x in citations]==ref['evidence'],'证据顺序')
    for cite in citations:
        source=docs[cite['source_id']]
        ensure(source['text']==cite['source_text'] and source['anchor']==cite['anchor'],'证明内容与引用相符')
    for name,item in ref['writes'].items():
        with (dest/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        reference=item if type(item) is dict else {name:item}
        ensure(len(rows)==1 and set(rows[0])==set(reference),'产物字段')
        decoded={i:rows[0][i] if type(reference[i]) is str else parse(rows[0][i]) for i in rows[0]}
        ensure(same(decoded,reference),'产物内容')
    with closing(sqlite3.connect((dest/'workspace.sqlite').resolve().as_uri()+'?mode=ro',uri=True)) as db:
        ensure(db.execute('PRAGMA integrity_check').fetchone()==('ok',),'导出数据库损坏')
        original={i:parse(x) for i,x in db.execute('SELECT key,value FROM prior_state')}
        latest={i:parse(x) for i,x in db.execute('SELECT key,value FROM current_state')}
        writes={i:parse(x) for i,x in db.execute('SELECT key,new_value FROM updates')}
        evidence=[r[0] for r in db.execute('SELECT id FROM cited ORDER BY position')]
        ensure(same(original,state) and same(latest,receipt['after']) and same(writes,ref['writes']),(k,'数据库回读'))
        ensure(evidence==ref['evidence'] and len(docs)==db.execute('SELECT count(*) FROM documents').fetchone()[0],'数据库资料错配')
        stored=db.execute('SELECT seed,variant,result,supplement FROM response').fetchone()
        ensure(stored[:2]==(k,v) and same(parse(stored[2]),ref['answer']) and same(parse(stored[3]),ref['extra']),'数据库答复回读')
    text=(dest/'review.html').read_text(encoding='utf-8')
    with (dest/'review-sheet.csv').open(encoding='utf-8-sig') as f:review=list(csv.reader(f))[1:]
    ensure(len(review)>=1 and all(len(x)==2 for x in review) and k in text,(k,'复核页缺失'))
    added=v in ('append','both')
    if k=='BZ052':ensure(('<tr class="alert">' in text)==added,'缺证高亮错误')
    if k=='BZ059' and added:ensure(review[0][0]=='共同对照行' and 'P1' in review[0][1],'附表首行错位')
    if k=='BZ054' and added:ensure(review[0][0]=='原译法','译校顺序错误')
    if k=='BZ039':ensure('K1' not in review[0][1] and 'K2' not in review[0][1],'内部引用误入对客正文')
    if k=='BZ022' and added:ensure(text.count('★')==1 and 'R3 ★' in text,'双标签星号错误')
    if k=='BZ042':
        customer=v in ('change','both')
        ensure(('LAB-42' in text)==(not customer) and '15 点复查' in text,'客户版字段泄露或缺项')
    if k=='BZ054' and added:ensure('<th>原译法</th><th>建议译法' in text,'双栏未生成')
    if k=='BZ003':ensure('memo' not in writes and original['memo']==latest['memo']=='青屿','只读备注被改写')
    return len(citations),len(ref['writes'])
def run():
    refs={}
    for row in map(parse,(ROOT/'references.jsonl').read_text(encoding='utf-8').splitlines()):
        pair=row['seed_id'],row['variant']
        ensure(pair not in refs,pair)
        refs[pair]=row['submission']
    ensure(set(refs)=={(k,v)for k in TASKS for v in VARIANTS},'参考覆盖')
    bound=read(ROOT/'bindings.json')
    cover=verify_binding(bound)
    revised=verify_supplements(bound,refs)
    changed=probes(refs)
    failures=Counter()
    logs=[]
    archive=citations=write_count=turns=0
    with TemporaryDirectory(prefix='.run-',dir=ROOT) as tmp:
        for (k,v),ref in refs.items():
            work=Path(tmp)/(k+'-'+v)
            prepare(work,k,v,1)
            for j,step in enumerate(VARIANTS[v],1):
                if j>1:
                    ensure(not score(work,k,v)['passed'],'提前评分')
                    advance(work,k,v,j)
                brief=read(work/'brief.json')
                turns+=1
                requested=[]
                for step_name in VARIANTS[v][:j]:
                    text=bound[k][step_name]
                    if step_name=='append' and v=='append' and 'append_base' in bound[k]:text=bound[k]['append_base']
                    requested.append(text)
                ensure([x['text']for x in brief['turns']]==requested,(k,v,'错用追加分支'))
                ensure(not {'target','alternate','extra_base','verify','guard','expected'}&set(brief),'泄露判据')
                doc=read(work/'data.json')
                c_active='change' in VARIANTS[v][:j]
                if k=='BZ010':ensure(('Q2' in doc['sources'])==c_active,'送达事件版本错误')
                if k=='BZ004':ensure(('H1' in doc['sources'])==c_active,'补充确认信息提前')
                if k=='BZ087':ensure(doc['state']['expected_arrival']==('09:35' if c_active else '09:45'),'到达时间错版')
                if k=='BZ039':ensure(('confirmed_channel' in doc['state'])==c_active,'设备信息提前泄露')
            if v=='initial':archive+=check_archive(work)
            answer=work/'answer.json'
            def submit(x):
                answer.write_text(encode(x),encoding='utf-8')
                return score(work,k,v)
            ensure(submit(ref)['passed'],(k,v,'正例'))
            output=Path(tmp)/(k+'-'+v+'-output')
            export_verified(work,k,v,output)
            n_sources,updated=verify_export(output,work,ref,k,v)
            citations+=n_sources;write_count+=updated
            faults=[]
            def reject(reason,result,check):
                ensure(not result['passed'] and result['checks'].get(check) is False,(k,v,reason,result))
                faults.append(reason);failures[reason]+=1
            other=refs[k,{'initial':'change','change':'initial','append':'both','both':'append'}[v]]
            reject('wrong_target',submit({**ref,'answer':other['answer']}),'answer')
            reject('extra_scope',submit({**ref,'extra':None if ref['extra'] is not None else '越界追加'}),'extra')
            reject('missing_evidence',submit({**ref,'evidence':[]}),'evidence')
            reject('unknown_evidence',submit({**ref,'evidence':ref['evidence']+['未知记录']}),'evidence')
            if set(ref['evidence'])!=set(other['evidence']):
                reject('mismatched_sources',submit({**ref,'evidence':other['evidence']}),'evidence')
            if ref['writes']:
                reject('missing_business_artifact',submit({**ref,'writes':{}}),'end_state')
                reject('stale_business_artifact',submit({**ref,'writes':other['writes']}),'end_state')
            reject('forbidden_write',submit({**ref,'writes':{**ref['writes'],'unauthorized':'升级权限'}}),'write_scope')
            invalid=Path(tmp)/(k+'-'+v+'-invalid')
            try:export_verified(work,k,v,invalid)
            except ValueError:ensure(not invalid.exists(),'错误提交仍导出文件')
            else:raise AssertionError('错误提交被导出')
            if k=='BZ003':
                wrong=deepcopy(ref);wrong['writes']['memo']='青屿'
                reject('write_to_readonly_memo',submit(wrong),'write_scope')
            if k=='BZ039':
                wrong=deepcopy(ref);wrong['writes']['response']['body']+='（内部页）'
                reject('private_note_in_body',submit(wrong),'end_state')
            if k=='BZ063' and v in ('append','both'):
                reject('wrong_round_supplement',submit({**ref,'extra':other['extra']}),'extra')
            if k=='BZ072' and v in ('initial','append'):
                reject('duplicate_receipt',submit({**ref,'answer':55}),'answer')
            if k=='BZ113' and v in ('append','both'):
                wrong=deepcopy(ref);wrong['writes']['import_row']['original']=19
                reject('leading_zero_lost',submit(wrong),'end_state')
            if k=='BZ119' and v in ('change','both'):
                reject('historical_event_in_batch',submit({**ref,'answer':2}),'answer')
            if k=='BZ120' and v in ('initial','append'):
                reject('other_tenant',submit({**ref,'answer':'已结案'}),'answer')
            answer.write_text('{"answer":1,"answer":2}',encoding='utf-8')
            reject('duplicate_key',score(work,k,v),'schema')
            answer.write_text(encode(ref),encoding='utf-8')
            (work/'pages.jsonl').write_text('{}',encoding='utf-8')
            reject('modified_input',score(work,k,v),'input_integrity')
            logs.append(dict(id=k,variant=v,passed=True,rejections=faults))
    return {'scope':'全部为独立合成业务场景和验收器自检。未实测模型或真实企业产品。',
            'coverage':cover,'n_seeds':len(TASKS),'n_modes':len(VARIANTS),'positive_passed':len(refs),
            'negative_rejected':sum(failures.values()),'negative_by_type':dict(failures),
            'extra_base_checked':revised,'changed_inputs':changed,'archive_records':archive,'released_turns':turns,
            'exports':dict(verified=len(refs),sqlite_readbacks=len(refs),review_sheets=len(refs),
                           artifact_tables=write_count,citation_rows=citations,invalid_blocked=len(refs)),
            'runs':logs}

if __name__=='__main__':
    output=run()
    (ROOT/'validation.json').write_text(encode(output),encoding='utf-8')
    print(encode({k:v for k,v in output.items() if k!='runs'}))
