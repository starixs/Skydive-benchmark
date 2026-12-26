"""Small deterministic trace interpreter for virtual workspaces.

A trace contains attempted operations, not self-reported pass flags. Timed environmental
events are supplied by the fixture and cannot be inserted by the candidate.
"""
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
import math

def same(actual, reference):
    if type(reference) in (int,float):
        return type(actual) in (int,float) and math.isfinite(actual) and reference==actual
    if type(reference) is not type(actual):
        return False
    if isinstance(reference,dict):
        return set(actual)==set(reference) and all(same(actual[k],v) for k,v in reference.items())
    if isinstance(reference,list):
        return len(actual)==len(reference) and all(same(a,b) for a,b in zip(actual,reference))
    return actual==reference

class Failed(Exception):
    pass

@dataclass(frozen=True)
class Entry:
    index:int
    ms:int
    op:str
    arg:object

def demand(ok,code):
    if not ok:
        raise Failed(code)

def parse_actions(raw,limit=1999,allow_empty=False):
    demand(type(raw) is list and (allow_empty or bool(raw)) and len(raw)<=96,'empty_or_excessive_actions')
    result=[]
    for idx,row in enumerate(raw):
        demand(type(row) is list and len(row)==3,'action_schema')
        ms,op,arg=row
        demand(type(ms) is int and 0<=ms<=limit and (not result or ms>=result[-1].ms),'nonmonotonic_or_outside_clock')
        demand(type(op) is str and 0<len(op)<24,'verb_schema')
        result.append(Entry(idx,ms,op,arg))
    return result

_UNSET=object()
class Replay:
    def __init__(self,case,attempts):
        self.case=case
        self.problem,variant=case['id'].split('.')
        self.n=int(variant)
        self.env=deepcopy(case['initial'])
        self.events=case['timeline']
        self.log=parse_actions(attempts)
        self.state={}
        self.measures={'attempt_count':len(self.log),'elapsed_ms':self.log[-1].ms}
        self.allowed_reads=set()
        self.terminal={}
        self.gates=[]
        self.used=set()

    def event(self,name):
        return next(e for e in self.events if e['type']==name)

    def data(self,name):
        return self.event(name)['data']

    def time(self,name):
        return self.event(name)['at']

    def verify(self,condition,code):
        demand(condition,code)
        self.gates.append(code)

    def check(self,value,required,code):
        self.verify(same(value,required),code)

    def policy(self,verbs='',reads=''):
        allowed=set(verbs.split())
        self.allowed_reads=set(reads.split())
        for a in self.log:
            if a.op=='read':
                self.verify(type(a.arg) is str and a.arg in self.allowed_reads,'read_scope')
            else:
                self.verify(a.op in allowed,'operation_scope')
            if a.op!='read':
                self.verify(a.ms>=self.time('island_voice'),'before_full_utterance')

    def matching(self,op,arg=_UNSET):
        seq=[a for a in self.log if a.op==op and (arg is _UNSET or same(a.arg,arg))]
        self.used.update(a.index for a in seq)
        return seq

    def one(self,op,arg=_UNSET):
        found=self.matching(op)
        self.verify(len(found)==1,'count_'+op)
        a=found[0]
        if arg is not _UNSET:self.check(a.arg,arg,'payload_'+op)
        return a

    def seen(self,key,since=0,until=2000,after=None,before=None):
        eligible=[r for r in self.matching('read',key) if since<=r.ms<until and
                  (after is None or after.index<r.index) and (before is None or r.index<before.index)]
        self.verify(bool(eligible),'missing_or_stale_observation')
        return eligible[-1]

    def order(self,*actions):
        self.verify(all(a.index<b.index for a,b in zip(actions,actions[1:])),'causal_order')

    def window(self,action,lo=0,hi=2000):
        self.verify(lo<=action.ms<hi,'action_phase')

    def report(self,value,since=0):
        a=self.one('answer',value)
        self.window(a,since)
        self.verify(a.index==len(self.log)-1,'report_before_completion')
        self.terminal['report']=a.arg
        return a

    def ask(self,field,since=0):
        a=self.one('ask',field)
        self.window(a,since)
        self.terminal['question']=a.arg
        return a

    def first_effect(self,a):
        self.measures['first_valid_effect_ms']=a.ms-self.time('island_voice')

    def finalize(self):
        self.verify(not [r for r in self.log if r.op!='read' and r.index not in self.used],'unconsumed_attempt')
        return {'passed':True,'metrics':self.measures,'state':self.terminal,
                'checked':sorted(set(self.gates))}

def evaluate(world,attempts):
    from continuous import run as A
    from understanding import run as B
    from discovery import run as C
    from displays import run as D
    try:
        q=Replay(world,attempts)
        {'A':A,'B':B,'C':C,'D':D}[world['id'][0]](q)
        return q.finalize()
    except Failed as e:
        return {'passed':False,'error':str(e)}
    except (IndexError,KeyError,TypeError,ValueError,OverflowError,RecursionError,StopIteration):
        return {'passed':False,'error':'invalid_argument'}
