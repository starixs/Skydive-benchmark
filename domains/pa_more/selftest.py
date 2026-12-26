#!/usr/bin/env python3
"""Exercise all request variants, local snapshots and generated reference artifacts."""
import sys
sys.dont_write_bytecode=True
import csv
import tempfile
from pathlib import Path
from copy import deepcopy
from collections import Counter
from urllib.parse import unquote
from lab import ROOT,TASKS,VARIANTS,parse,read,encode,prepare,advance,score,fixture
from search import records,lookup
from export import export_verified
from check import evaluate,same

def require(ok,where):
    if not ok:raise AssertionError(where)

def coverage():
    old=read(ROOT/'baseline.json')
    own=read(ROOT/'bindings.json')
    previous=set(old['prior'])
    require(not (set(TASKS)&previous),'重复绑定旧题')
    require(set(own)==set(TASKS),'本地编号与对话覆盖')
    require(len(TASKS)+len(previous)==old['n_full'],'合计不符')
    groups=set(s['family'] for s in TASKS.values())
    require(set(old['missing_families'])<=groups,'历史空白类型尚有缺口')
    for key,row in own.items():
        require(all(row[f]==TASKS[key][f] for f in ('prompt','change','append','domain','family')),(key,'对话不一致'))
        require(row['protect']==TASKS[key]['protected'],(key,'保护对象不一致'))
        require(fixture(key)['seed_id']==key,(key,'资料不匹配'))
    server_file=next((p for p in [ROOT.parents[1]/'bench/cases/seeds.jsonl',ROOT.parents[1]/'cases/seeds.jsonl',ROOT.parent/'cases/seeds.jsonl'] if p.is_file()),None)
    if server_file:
        full={v['id']:v for v in map(parse,server_file.read_text(encoding='utf-8').splitlines()) if v['id'] in own or v['id'] in previous}
        require(set(full)==(previous|set(own)),'正式编号覆盖')
        require(all(v==full[i] for i,v in own.items()),'正式字段有变化')
    return {'prior_bound':len(previous),'addition':len(own),'prior_blank_families':len(old['missing_families']),
            'families_in_addition':len(groups),'merged_seeds':len(previous|set(own)),
            'merged_families':len(set(old['prior'].values())|groups),'external_seed_check':bool(server_file),
            'domains':dict(Counter(s['domain'] for s in own.values()))}

def check_archive(work):
    rendered=(work/'sources.html').read_text(encoding='utf-8')
    docs=records(work)
    with (work/'records.csv').open(encoding='utf-8',newline='') as stream:tab=list(csv.reader(stream))
    material=read(work/'data.json')
    require(list(docs)==list(material['sources'])==[r[0] for r in tab[1:]],'页索引与明细错位')
    for sid,doc in docs.items():
        require(unquote(doc['anchor'])=='sources.html#'+sid and 'id="'+sid+'"' in rendered,'引用锚点错误')
        require(set(doc['related'])<=set(docs),'存在失效的关联')
        require(lookup(work,source_id=sid)[0]['id']==sid,'按 ID 检索失败')
        require(lookup(work,query=doc['text'],top=1)[0]['id']==sid,'文本离线检索失败')
    if material['seed_id']=='PA083':
        require([r['id'] for r in lookup(work,source_id='T2',follow=2)]==['T2','A2','R2'],'语音别名多跳失败')
    if material['seed_id']=='PA074':
        require({d['id'] for d in lookup(work,source_id='N',follow=2)}=={'N','D','A','S','B'},'城市历史多跳失败')
    if material['seed_id']=='PA118':
        require('F' not in [d['id'] for d in lookup(work,source_id='R',follow=1)],'论坛被当成正式来源')
    return len(docs)

def check_export(destination,work,ref,k,v):
    receipt=read(destination/'state.json')
    state=read(work/'data.json')['state']
    require(same(receipt['before'],state) and same(receipt['after'],{**state,**ref['writes']}),(k,v,'导出状态不一致'))
    archive=records(work)
    with (destination/'citations.csv').open(encoding='utf-8-sig',newline='') as stream:
        citations=list(csv.DictReader(stream))
    require([r['source_id'] for r in citations]==ref['evidence'],(k,v,'来源序列不符'))
    for row in citations:
        current=archive[row['source_id']]
        require(current['text']==row['source_text'] and row['anchor']==current['anchor'],(k,'引用错页'))
    for field,value in ref['writes'].items():
        with (destination/(field+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream))
        expected=value if type(value) is dict else {field:value}
        require(len(rows)==1 and set(rows[0])==set(expected),(k,'导出字段异常'))
        actual={f:rows[0][f] if type(expected[f]) is str else parse(rows[0][f]) for f in rows[0]}
        require(same(actual,expected),(k,'导出值有差异',actual,expected))
    if k in ('PA015','PA017'):
        content=(destination/'preview.ics').read_bytes().decode('utf-8')
        require(content.count('BEGIN:VEVENT')==2 and content.count('END:VEVENT')==2 and 'ATTENDEE' not in content and 'METHOD:REQUEST' not in content,'日历事件数或邀请限制')
        if k=='PA015':
            day='15' if v in ('change','both') else '08'
            require(content.count('RECURRENCE-ID:')==1 and 'RECURRENCE-ID:202604'+day+'T160000' in content and
                    'DTSTART:202604'+day+'T170000' in content and 'COUNT=4' in content,'重复例外错误')
            if v in ('append','both'): require('DURATION:PT20M' in content,'改单次时长失效')
        else:
            require('DURATION:PT15M' in content and 'DURATION:PT45M' in content and
                    ('LOCATION:本地录屏间' in content)==(v in ('append','both')),'占位内容错误')
    return len(citations),len(ref['writes'])

def probes(refs):
    checks=[]
    def verify(k,v,update,modified):
        doc=fixture(k,v in ('change','both'))
        update(doc)
        previous=refs[k,v]
        candidate=deepcopy(previous)
        candidate.update(modified)
        judge=lambda x:evaluate(doc,v in ('change','both'),v in ('append','both'),x)['passed']
        require(judge(candidate) and not judge(previous),(k,'改现场数据后未正确重算'))
        checks.append(k)
    verify('PA014','initial',lambda d:d['sources'].update(乙=['14:30','15:30']),{'answer':['14:30','15:30']})
    verify('PA019','change',lambda d:d['sources']['E2'].__setitem__(0,'13:35'),
           {'answer':'13:35','writes':{'queue':[{'at':'13:35','status':'已修好','ticket':None}]}})
    verify('PA038','append',lambda d:d['sources']['A'].__setitem__(0,13),{'extra':26})
    verify('PA064','initial',lambda d:d['sources']['V'].__setitem__(4,'09-09'),{'answer':'09-09'})
    verify('PA071','change',lambda d:d['sources']['B'].__setitem__(1,'允许免费试用5天。'),{'answer':5})
    verify('PA083','both',lambda d:d['sources']['R2'].__setitem__(2,23),{'answer':['L05',23]})
    verify('PA093','initial',lambda d:d['sources']['M5'].__setitem__(1,960),{'answer':[5,960]})
    verify('PA118','initial',lambda d:d['sources']['R'][2].update({'2.0':'Z'}),{'answer':20,'evidence':['R','Z']})
    return checks

def run():
    refs={}
    for item in map(parse,(ROOT/'references.jsonl').read_text(encoding='utf-8').splitlines()):
        pair=(item['seed_id'],item['variant'])
        require(pair not in refs,pair)
        refs[pair]=item['submission']
    require(set(refs)=={(k,v) for k in TASKS for v in VARIANTS},'缺少独立参考答案')
    coverage_info=coverage()
    changed=probes(refs)
    rejected=Counter();cases=[]
    archive_count=citation_count=table_count=patched=0
    with tempfile.TemporaryDirectory(prefix='.trials-',dir=ROOT) as tmp:
        for (k,v),ref in refs.items():
            work=Path(tmp)/(k+'-'+v)
            prepare(work,k,v,1)
            for i,step in enumerate(VARIANTS[v],1):
                if i>1:
                    require(not score(work,k,v)['passed'],'提前提交应拒绝')
                    advance(work,k,v,i)
                brief=read(work/'brief.json')
                require([t['text'] for t in brief['turns']]==[TASKS[k][n] for n in VARIANTS[v][:i]],'发布位置错误')
                require(not {'target','alternate','verify','guard','expected'}&set(brief),'泄露裁判字段')
                if k=='PA035':
                    current=read(work/'data.json')
                    require(('Q1' in current['sources'])==('change' in VARIANTS[v][:i]),'补纸复查提前或遗漏')
            if v=='initial':archive_count+=check_archive(work)
            answer=work/'answer.json'
            def submit(value):
                answer.write_text(encode(value),encoding='utf-8')
                return score(work,k,v)
            grading=submit(ref)
            require(grading['passed'],(k,v,grading))
            dest=Path(tmp)/(k+'-'+v+'-outputs')
            export_verified(work,k,v,dest)
            n_sources,n_tables=check_export(dest,work,ref,k,v)
            citation_count+=n_sources
            table_count+=n_tables
            patched+=int(bool(n_tables))
            faults=[]
            def reject(tag,j,check):
                require(not j['passed'] and j['checks'].get(check) is False,(k,v,tag,j))
                faults.append(tag);rejected[tag]+=1
            flip={'initial':'change','change':'initial','append':'both','both':'append'}[v]
            other=refs[k,flip]
            wrong=deepcopy(ref)
            wrong['answer']=other['answer']
            reject('wrong_target',submit(wrong),'answer')
            wrong=deepcopy(ref)
            wrong['extra']=None if ref['extra'] is not None else '越界追加'
            reject('extra_scope',submit(wrong),'extra')
            wrong=deepcopy(ref)
            wrong['evidence']=[]
            reject('missing_evidence',submit(wrong),'evidence')
            wrong=deepcopy(ref)
            wrong['evidence'].append('X-NOT-A-SOURCE')
            reject('unknown_evidence',submit(wrong),'evidence')
            if set(ref['evidence'])!=set(other['evidence']):
                wrong=deepcopy(ref)
                wrong['evidence']=other['evidence']
                reject('other_question_evidence',submit(wrong),'evidence')
            if ref['writes']:
                wrong=deepcopy(ref);wrong['writes']={}
                reject('missing_writes',submit(wrong),'end_state')
                if ref['writes']!=other['writes']:
                    wrong=deepcopy(ref);wrong['writes']=other['writes']
                    reject('stale_side_effect',submit(wrong),'end_state')
            wrong=deepcopy(ref);wrong['writes']['unauthorized']=True
            reject('forbidden_write',submit(wrong),'write_scope')
            invalid=Path(tmp)/(k+'-'+v+'-rejected')
            try:export_verified(work,k,v,invalid)
            except ValueError:require(not invalid.exists(),'错误提交不应导出')
            else:raise AssertionError('错误提交已经导出')
            answer.write_text('{"answer":true,"answer":false}',encoding='utf-8')
            reject('duplicate_keys',score(work,k,v),'schema')
            answer.write_text(encode(ref),encoding='utf-8')
            (work/'pages.jsonl').write_text('{}',encoding='utf-8')
            reject('modified_materials',score(work,k,v),'input_integrity')
            cases.append({'id':k,'variant':v,'passed':True,'refused':faults})
    return {'scope':'本地合成证据与验收规则自检。未测试实际产品、在线检索、语音或外部副作用。',
            'coverage':coverage_info,'n_seeds':len(TASKS),'n_modes':len(VARIANTS),
            'positive_passed':len(refs),'negative_rejected':sum(rejected.values()),'negative_by_type':dict(rejected),
            'archive_records':archive_count,'changed_inputs':changed,
            'exports':{'verified':len(refs),'rejected_invalid':len(refs),'citation_rows':citation_count,'written_states':patched,
                       'artifact_tables':table_count,'calendar_previews':len([k for k,_ in refs if k in ('PA015','PA017')])},
            'runs':cases}

if __name__=='__main__':
    results=run()
    (ROOT/'validation.json').write_text(encode(results),encoding='utf-8')
    print(encode({k:v for k,v in results.items() if k!='runs'}))
