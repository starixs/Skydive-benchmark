"""Controller-only reference data. Never run against an agent-owned directory."""
import difflib
from pathlib import PurePath
from cases import text, allowed, BASE, WORK, NAMES

def answer(sid,changed=False,extra=False):
    paths=allowed(sid)
    if sid=="CD004": p={"mode":"prefix" if changed else "exact","trim":extra,"fold_case":True}
    elif sid=="CD010": p={"separator":"-","width":3 if changed else 0,"overflow":"keep"}
    elif sid=="CD016": p={"full":"reject" if changed else "oldest","report":extra}
    elif sid=="CD022": p={"both":"error" if changed else "limit","equal_ok":extra,"fallback":10}
    elif sid=="CD064": p={"base":int(changed),"validate":extra}
    elif sid=="CD078": p={"keep":"latest" if changed else "earliest","key":"order","write":"upsert" if extra else "append"}
    elif sid=="CD085": p={"threshold":0.8 if changed else 0.5,"matrix":extra}
    elif sid=="CD102": p={"operation":"max" if changed else "sum","short":"empty" if extra else "error","stride":1}
    elif sid=="CD025":
        p=[{"total":99 if changed else 100,"expected":8 if changed else 0}]
        r={"fixed":"pass",("early" if changed else "over_only"):"fail"} if extra else {}
        return {paths[0]:text(p),paths[1]:text(r)}
    elif sid=="CD037":
        names=["tests/test_page.py"] if changed else ["src/pager.py","tests/test_page.py"]
        diff=[]
        for name in names:
            diff+=list(difflib.unified_diff(BASE[name].splitlines(True),WORK[name].splitlines(True),"a/"+name,"b/"+name))
        return {paths[0]:"".join(diff)}
    elif sid=="CD048":
        p={"passed":11 if changed else 7}
        if extra:p.update(failed=1,skipped=2 if changed else 0,failures=["test_empty_page"])
    elif sid=="CD072":
        p=[{"before":name,"after":PurePath(name).with_suffix(PurePath(name).suffix.lower()).name if changed else name.lower()} for name in NAMES]
    else:raise ValueError("未知任务")
    return {path:text(p) for path in paths}
