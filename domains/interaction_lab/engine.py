"""Deterministic, local state-and-action evaluator. No reference submissions are loaded here."""
from copy import deepcopy
from dataclasses import dataclass
from collections import Counter
from math import isfinite

class Rejected(Exception):
    pass

def require(ok,reason):
    if not ok:
        raise Rejected(reason)

def same(left,right):
    if type(right) in (int,float):
        return type(left) in (int,float) and isfinite(left) and left==right
    if type(left)!=type(right):return False
    if isinstance(right,dict):
        return set(left)==set(right) and all(same(left[k],v) for k,v in right.items())
    if isinstance(right,list):
        return len(left)==len(right) and all(same(x,y) for x,y in zip(left,right))
    return left==right

@dataclass(frozen=True)
class Event:
    i:int
    ms:int
    op:str
    val:object

def parse_events(trace,limit=30000,empty=False):
    require(type(trace) is list and len(trace)<=96 and (empty or len(trace)>0),'no_or_excess_actions')
    out=[]
    for i,e in enumerate(trace):
        require(type(e) is list and len(e)==3,'schema')
        ms,op,val=e
        require(type(ms) is int and 0<=ms<=limit and (not out or out[-1].ms<=ms),'clock')
        require(type(op) is str and op.isidentifier() and len(op)<=24,'operation_syntax')
        out.append(Event(i,ms,op,val))
    return out

NA=object()
class Check:
    def __init__(self,world,trace):
        self.w=world
        self.d=deepcopy(world['objects'])
        self.n=int(world['id'][2:])
        self.c=world['mode']=='change'
        self.edge=world['mode']=='edge'
        self.a=parse_events(trace)
        self.actual={}
        self.handled=set()
        self.stats={'attempts':len(self.a),'reads':sum(e.op=='read' for e in self.a),'end_ms':self.a[-1].ms}
        self.gates=set()

    def event(self,kind):
        return next(e for e in self.w['events'] if e[1]==kind)

    def ok(self,condition,reason):
        require(condition,reason)
        self.gates.add(reason)

    def eq(self,x,y,label='value'):
        self.ok(same(x,y),label)

    def scope(self,keys,verbs='record',allow_early=False):
        permitted=set(keys.split())
        ops=set(verbs.split())
        for e in self.a:
            if e.op=='read':
                self.ok(type(e.val) is str and e.val in permitted,'read_scope')
            else:
                self.ok(e.op in ops,'action_scope')
                self.ok(allow_early or e.ms>=self.w['append_at'],'before_final_input')

    def items(self,name):
        matches=[a for a in self.a if a.op==name]
        self.handled.update(a.i for a in matches)
        return matches

    def one(self,name,value=NA):
        seq=self.items(name)
        self.ok(len(seq)==1,'count_'+name)
        e=seq[0]
        if value is not NA:self.eq(e.val,value,'payload_'+name)
        return e

    def window(self,e,start=0,end=30001):
        self.ok(start<=e.ms<end,'event_window')

    def before(self,*events):
        self.ok(all(u.i<v.i for u,v in zip(events,events[1:])),'causal_order')

    def read(self,keys,before=None,after=None,since=None,until=30001):
        if since is None:since=self.w['append_at']
        for key in keys.split():
            result=[e for e in self.a if e.op=='read' and e.val==key and since<=e.ms<until
                    and (before is None or e.i<before.i) and (after is None or e.i>after.i)]
            self.ok(bool(result),'evidence_'+key)
        return result[-1]

    def final(self,value,op='record',when=None):
        report=self.one(op,value)
        self.ok(report==self.a[-1],'final_must_be_last')
        self.window(report,self.w['append_at'] if when is None else when)
        self.actual[op]=report.val
        return report

    def sets(self,values,expected,label='set_members'):
        self.ok(type(values) is list and all(type(v) is str for v in values) and sorted(values)==sorted(expected),label)
    def finish(self):
        self.ok(all(e.op=='read' or e.i in self.handled for e in self.a),'unverified_effect')
        return {'passed':True,'checks':sorted(self.gates),'state':self.actual,'metrics':self.stats}

def judge(world,trace):
    from interface import ui
    from route import routing
    from recovery import protected
    from devices import remote
    from performance import measurement
    from boundaries import fault
    try:
        q=Check(world,trace)
        worker=fault if q.edge else ui if q.n<=16 else routing if q.n<=34 else protected if q.n<=50 else remote if q.n<=66 else measurement
        worker(q)
        return q.finish()
    except Rejected as exc:
        return {'passed':False,'error':str(exc)}
    except (KeyError,TypeError,IndexError,ValueError,ZeroDivisionError,StopIteration,OverflowError,RecursionError):
        return {'passed':False,'error':'invalid_payload'}
