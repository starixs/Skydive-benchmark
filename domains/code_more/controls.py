"""Data-only targeted counterexamples. These are never executed as programs."""
from common import js,pack,strict_json,unpack
from reference import reference
from lab import allowed_outputs

def negative(sid):
    n=int(sid[2:]);work=reference(sid,"both")
    target=allowed_outputs(sid,"both")[0]
    def replace(file,old,new):
        if old.encode()not in work[file]:raise ValueError(file)
        work[file]=work[file].replace(old.encode(),new.encode())
    def edit(**args):
        current=strict_json(work[target]);current.update(**args)
        work[target]=js(current).encode()
    def replace_data(value):
        work[target]=js(value).encode()
    if n==13:label="legacy_unescaped";replace(target,"renderers.web","renderers.legacy")
    elif n==14:label="calendar_swapped";replace(target,"%m-%d","%d-%m")
    elif n==19:label="unicode_scalar_count";replace(target,"s.len()","s.chars().count()")
    elif n==29:label="not_minimal";replace(target,"b'\\n'","b'\\n\\n'")
    elif n==30:label="out_of_order";replace_data([[0,"offline"],[30,"edit"],[25,"online"],[100,"old_reply"]])
    elif n==31:label="invented_previous_version";edit(checks=[[2,["id","name","date"]],[4,["id","name"]]])
    elif n==33:label="not_reversed";edit(reverse=["delete","read"])
    elif n==34:label="allows_regression";edit(mergeable=True)
    elif n==35:label="wrong_constraint";edit(bottleneck=["A","mb",60,150])
    elif n==43:label="stale_install_log";work["install.log"]=b"2.3.0\n"
    elif n==45:label="includes_private_draft";work[target]+=b"templates/draft.txt\n"
    elif n==49:label="mobile_overflow";replace(target,"repeat(1,","repeat(2,")
    elif n==50:label="fixed_width_smaller_screen";replace(target,"100%","640px")
    elif n==52:label="extra_required";replace(target,'name="description"','name="description" required')
    elif n==53:label="ime_commits";edit(ignore_composition=False)
    elif n==56:label="stale_response_wins";edit(responses="arrival")
    elif n==58:label="duplicate_unrelated_request";edit(retry="all")
    elif n==59:label="history_overwritten";edit(history="replace")
    elif n==60:label="enabled_empty_pagination";edit(allow_empty_navigation=True)
    elif n==61:label="wrong_project_timeout";replace_data([{"project":"A","seconds":60,"environment":"test"},{"project":"B","seconds":60,"environment":"test"}])
    elif n==62:label="duplicate_request_ids";edit(dedupe=False)
    elif n==67:label="cancel_leak";edit(cleanup=False)
    elif n==68:label="green_exit_on_failure";edit(fail_exit=False)
    elif n==69:label="unverified_checkpoint";edit(checkpoint="before")
    elif n==70:label="extra_debug_log";work[target]=pack(dict(unpack(work[target]),**{"debug.log":"extra"}))
    elif n==73:label="unbounded_query";replace(target,"AND shop='乙店'","")
    elif n==81:label="unstable_ties";edit(stable=False)
    elif n==82:label="all_missing_coerced";edit(all_missing="zero")
    elif n==83:label="ids_kept_as_text";rows=strict_json(work[target]);rows[0]["id"]="001";replace_data(rows)
    elif n==86:label="misleading_sample_size";edit(count=2)
    elif n==87:label="validation_enters_training";edit(center=36.0)
    elif n==89:label="reused_run_directory";replace(target,"run-b","run-a")
    elif n==90:label="fraction_confused_with_points";edit(points=.01)
    elif n==94:label="cross_request_stale_cache";edit(lifetime="process")
    elif n==95:label="lost_final_chunk";edit(flush_tail=False)
    elif n==97:label="removed_wrong_occurrence";edit(removed=[2])
    elif n==99:label="constant_assertion";work["check.py"]=b"assert True\n"
    elif n==100:label="normalization_bypassed";edit(input="CAT")
    elif n==104:label="line_offset";edit(line=41)
    elif n==106:label="distinct_confused_with_calls";edit(calls=1)
    elif n==109:label="excess_delegation";replace(target,"read","write")
    elif n==110:label="test_missing";replace_data(strict_json(work[target])[:2]+[["diff"]])
    elif n==112:label="shared_folder";replace(target,'"b"','"a"')
    elif n==113:label="repeated_completed_step";replace(target,"inspect","preview")
    elif n==114:label="queue_globally_paused";replace_data([["pause","queue"],["finish","B"],["enqueue","D"],["dispatch"]])
    elif n==115:label="duplicate_cancel";replace_data([["cancel",62],["cancel",62],["read",62]])
    elif n==116:label="ignored_exit_code";edit(exit_code=0)
    elif n==117:label="invented_extra";edit(extra=["orphan.bin"])
    elif n==118:label="inaccurate_guide";replace(target,"CHECKED","READY")
    elif n==119:label="omitted_entry";edit(checks=[["main","T3",True]])
    else:raise KeyError(sid)
    return label,work

def equivalent():
    values=[]
    def add(n,mode,updates,obs=None):
        sid=f"CD{n:03d}";work=reference(sid,mode)
        for key,val in updates.items():work[key]=val.encode()if isinstance(val,str)else val
        if obs is not None:
            ev=strict_json(work["evidence.json"])
            ev["observed"]=obs;work["evidence.json"]=js(ev).encode()
        values.append((sid,mode,work))
    add(13,"both",{"report.py":"from renderers.web import render\ndef title(value): return render(value)\n"})
    add(19,"initial",{"client.go":"package codec\nfunc ByteCount(s string) int { return len(s) }\n"})
    add(19,"both",{"lib.rs":"pub fn byte_count(s: &str) -> usize { s.as_bytes().len() }\n"})
    add(30,"both",{"events.json":js([[1,"offline"],[3,"edit"],[17,"online"],[500,"old_reply"]])})
    add(50,"both",{"image.css":".hero { width:100%; aspect-ratio:8 / 6; object-fit:contain; }\n"})
    add(73,"both",{"query.sql":"select sum (amount), count(*) from orders where shop = '乙店' and status='完成'"})
    add(86,"initial",{"score.json":js({"metric":"mae","value":"2"})})
    add(94,"append",{"lookup.json":js({"strategy":"batch","lifetime":"request"})},1)
    add(95,"both",{"transform.json":js({"chunk":10,"flush_tail":True})},10)
    add(100,"both",{"input.json":js({"input":" cATalog "})})
    return values
