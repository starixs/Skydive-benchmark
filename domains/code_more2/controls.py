"""Named near misses use valid-looking output shapes where possible."""
from common import js,strict_json,pack,unpack
from lab import allowed_outputs
from reference import reference
def negative(sid):
    n=int(sid[2:]);work=reference(sid,"both");target=allowed_outputs(sid,"both")[0]
    def set_data(x):work[target]=js(x).encode()
    def edit(**kw):
        q=strict_json(work[target]);q.update(kw);set_data(q)
    def replace(a,b,file=target):
        if a.encode()not in work[file]:raise ValueError(sid)
        work[file]=work[file].replace(a.encode(),b.encode())
    if n==2:label="reverse_silently_empty";edit(reverse="empty")
    elif n==3:label="null_as_zero";edit(missing="0%")
    elif n==5:label="lost_source_order";edit(order="sorted")
    elif n==6:label="truthiness_override";edit(method="truth")
    elif n==7:label="withdraw_same_name";edit(key="name")
    elif n==8:label="stale_offline_title";edit(rejected="retain")
    elif n==9:label="zero_based_positions";edit(positions="zero")
    elif n==11:label="lost_badge_on_failure";edit(rollback=False)
    elif n==12:label="reload_identical_version";edit(deduplicate=False)
    elif n==15:label="inactive_record_forwarded";replace("enabled_only=True","enabled_only=False")
    elif n==17:label="descending_input_lost";edit(sort_input=False)
    elif n==18:label="comment_line_dropped";edit(line_numbers="logical")
    elif n==20:label="lost_leap_day";edit(calendar="fixed365")
    elif n==21:label="unsafe_id_coercion";edit(unsafe="convert")
    elif n==23:label="disabled_plugin_loaded";edit(enabled_only=False)
    elif n==24:label="lost_connection_error";edit(connection="absent")
    elif n==26:label="empty_assertion_omitted";set_data([["mix","first","丙"]])
    elif n==27:label="overwritten_original_accepted";edit(original="new")
    elif n==28:label="wrong_expiry_edge";set_data([["cache","x"],["advance",501],["probe","x",False]])
    elif n==32:label="invented_trace_value";edit(after="002")
    elif n==36:label="non_reproducible_fault";edit(events=["enqueue","ack"])
    elif n==38:label="existing_ref_overwrite";edit(ref="main")
    elif n==39:label="wrong_preimage";replace("-format=MM/DD","-format=DD/MM","applied.patch")
    elif n==40:label="dropped_independent_setting";edit(logging=False)
    elif n==41:label="mismatched_path_list";work["paths.txt"]=b"manual.txt\n"
    elif n==42:label="wrong_short_revision";replace("d159","a124")
    elif n==44:label="incorrect_debug_symbols";x=unpack(work[target]);x["flags.json"]=js({"symbols":True,"optimization":2});work[target]=pack(x)
    elif n==46:label="second_commit_cancelled";edit(concurrency="branch")
    elif n==47:label="missing_service";set_data(["integration"])
    elif n==51:label="last_row_hidden";edit(bottom_padding=0)
    elif n==54:label="escape_loses_focus";edit(restore=["button"])
    elif n==55:label="duplicate_announcement";replace('aria-hidden="true"','aria-hidden="false"')
    elif n==57:label="replayed_after_reconnect";edit(dequeue_after_ack=False)
    elif n==63:label="recorded_wrong_input_kind";replace('"file"','"session"',"origin.json")
    elif n==65:label="extra_page_fetched";edit(stop_when_full=False)
    elif n==66:label="false_success_on_timeout";edit(timeout_status="success")
    elif n==71:label="wrong_line_origin";edit(records=[["E1","a.jsonl",1]])
    elif n==74:label="excluded_boundary_day";replace("<= 6","<= 4")
    elif n==75:label="multiplied_order_after_join";edit(join="before")
    elif n==76:label="last_event_instead_of_first";edit(first_done={"A":4,"C":5})
    elif n==77:label="missing_session_as_zero";edit(null_policy="zero")
    elif n==79:label="unmatched_row_lost";edit(unmatched="exclude")
    elif n==80:label="wrong_column_in_rollback";replace("priority","note","down.sql")
    elif n==84:label="empty_tag_lost";work["untagged.csv"]=b"id\n"
    elif n==88:label="misaligned_predictions";replace("C,1","C,0")
    elif n==91:label="step_scaling_wrong";edit(double_step=1)
    elif n==92:label="undefined_coerced_to_zero";edit(single=0)
    elif n==96:label="path_only_cache";edit(key="path")
    elif n==98:label="index_off_by_one";edit(stop_index=2)
    elif n==103:label="duplicate_filename_lost";edit(distinct=True)
    elif n==105:label="orientation_not_applied";edit(expected=[640,480])
    elif n==107:label="incorrect_counterexample_order";edit(outcomes=["pass","fail"])
    elif n==108:label="help_issue_omitted";edit(outdated_help=False)
    elif n==111:label="publish_instead_of_review";set_data([["review",21],["publish","duplicate_notice"]])
    elif n==120:label="not_run_mislabelled_failure";edit(status={"windows":"failed"})
    else:raise KeyError(n)
    return label,work

def equivalent():
    cases=[]
    def add(n,mode,body,obs=None):
        sid=f"CD{n:03d}";sub=reference(sid,mode)
        for file,value in body.items():sub[file]=value.encode()if type(value)is str else value
        if obs is not None:
            evidence=strict_json(sub["evidence.json"]);evidence["observed"]=obs;sub["evidence.json"]=js(evidence).encode()
        cases.append((sid,mode,sub))
    add(8,"both",{"cache.json":js({"views":["search","saved"],"rejected":"rollback"})})
    add(15,"both",{"export.py":"from sinks import memory\ndef export(rows): return memory(rows, skipped=True, enabled_only=True)\n"})
    add(26,"append",{"assertions.json":js([["ties","equals",["甲","乙"]],["empty","equals",[]]])})
    add(38,"change",{"refs.json":js({"ref":"backup-keys","revision":"rC3"})})
    add(46,"both",{"workflow.json":js({"platforms":["windows","macOS"],"concurrency":"commit"})})
    add(51,"both",{"table.json":js({"offset":0,"anchor":"container","bottom_padding":32})})
    add(54,"both",{"focus.json":js({"restore":["escape","button"],"trigger":"detail"})})
    add(74,"both",{"query.sql":"select USER, max( day ) from visits where day between 1 and 7 group by USER having max(day)<=6"})
    add(80,"append",{"up.sql":"alter table tasks add column note text","down.sql":"alter table tasks drop column note"})
    add(92,"append",{"variance.json":js({"ddof":0,"single":0,"value":.6666667})})
    return cases
