from copy import deepcopy
from ledger import project
from service import evaluate_service
from procurement import evaluate_supply
from operations import evaluate_ops

def expected(doc,changed,appended):
    key=int(doc['seed_id'][2:])
    evaluator=evaluate_service if key<=42 else evaluate_supply if key<=84 else evaluate_ops
    return evaluator(key,doc['sources'],doc['state'],changed,appended,doc['columns'])

def same(value,expected_value):
    if type(expected_value) in (int,float):
        return type(value) in (int,float) and value==expected_value
    if type(value) is not type(expected_value):
        return False
    if isinstance(value,dict):
        return value.keys()==expected_value.keys() and all(same(value[x],expected_value[x]) for x in value)
    if isinstance(value,list):
        return len(value)==len(expected_value) and all(same(v,e) for v,e in zip(value,expected_value))
    return value==expected_value

def evaluate(doc, changed, appended, work):
    out,extra,patch,need = expected(doc,changed,appended)
    valid = isinstance(work,dict) and set(work)=={'answer','extra','evidence','writes'}
    if not valid:
        return {'passed':False,'checks':{'schema':False}}
    evidence = work['evidence']
    write = work['writes']
    valid_ids = isinstance(evidence,list) and all(type(x) is str for x in evidence)
    submitted = set(evidence) if valid_ids else set()
    ev_ok = valid_ids and len(evidence)==len(submitted) and need==submitted
    # A scoped transaction reaches a fresh in-memory database, never a live service.
    permitted = isinstance(write,dict) and set(write)<=set(patch)
    end = deepcopy(doc['state'])
    target = deepcopy(end)
    target.update(patch)
    if permitted:
        end=project(doc,write)
    checks = {'schema':valid,'answer':same(work['answer'],out),'extra':same(work['extra'],extra),
              'evidence':ev_ok,'write_scope':permitted,'end_state':permitted and same(end,target)}
    return {'passed':all(checks.values()),'checks':checks}
