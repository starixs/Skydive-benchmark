"""Hand-written reference artifacts. The judge has no dependency on this module."""
from common import js,csv_text,pack
from lab import flags,allowed_outputs

def patch(path,old,new):
    return f"--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n-{old}\n+{new}\n"

def reference(sid,mode):
    n=int(sid[2:]);c,a=flags(mode)
    val=lambda x,y:y if c else x
    target=allowed_outputs(sid,mode)[0]
    extras={};source=None
    if n==2:
        b={"end":val("include","exclude"),"reverse":"DATE_ORDER"if a else"empty"}
        source="range.json";obs=["2026-03-30","2026-03-31","2026-04-01"]+([]if c else["2026-04-02"])
    elif n==3:
        b={"field":val("priority","rate"),"zero":val("0","0%"),"missing":"—"}
        source="samples.json";obs=val(["0","—","2"],["0%","—","50%"])
    elif n==5:
        b={"keys":["sku"]if c else["sku","color"],"order":"input"}
        source="cart.csv";obs=val([5,1],[6])
    elif n==6:
        b={"field":val("autosave","retries"),"method":"presence","fallback":"defaults"}
        source="settings.json";obs=val(False,0)
    elif n==7:
        b={"key":"id","target":val(31,32),"idempotent":a};source="queue.json";obs=val([32],[31])
    elif n==8:
        b={"views":["saved"]+(["search"]if c else[]),"rejected":"rollback"if a else"retain"}
        source="views.json";obs=["新标题",val("旧标题","新标题")]
    elif n==9:
        b={"missing":val("placeholder","error"),"positions":"one"if a else"omit"}
        source="rules.json";obs=val(["甲",None,"乙"],"MISSING")
    elif n==11:
        b={"ticket":val("甲","乙"),"sync_list":True,"rollback":a}
        source="unread.json";obs=val(3,2)
    elif n==12:
        b={"worker_ids":val([1],[1,2]),"version":"v2","deduplicate":a}
        source="workers.json";obs=["v2",val("v1","v2")]
    elif n==15:
        b="from sinks import "+val("writer","memory")+" as receive\n\ndef export(rows):\n    return receive(rows, enabled_only=True, skipped="+str(a)+")\n"
        source="events.csv";obs=["L1","L3"]
    elif n==17:
        b={"adjacency":val("merge","separate"),"sort_input":a}
        source="spans.json";obs=val([[1,5],[8,9]],[[1,3],[3,5],[8,9]])
    elif n==18:
        b={"duplicate":val("first","last"),"line_numbers":"source"if a else"off"}
        source="settings.ini";obs=val("蓝色","绿色")
    elif n==20:
        b={"invalid":val("FormatException","false"),"calendar":"gregorian"}
        source="dates.json";obs=True
        if a:extras["tests.json"]=js([["2024-02-29",True],["2023-02-29",val("FormatException",False)]])
    elif n==21:
        b={"type":val("string","number"),"unsafe":"warn"if a else"convert"}
        source="ids.csv";obs=val("0007",7)
    elif n==23:
        b={"priority":val(["builtin","user"],["user","builtin"]),"enabled_only":a}
        source="plugins.json";obs=val(1,2)
    elif n==24:
        b={"absent":val("null","NotFound"),"connection":"propagate"if a else"absent"}
        source="records.json";obs=val(None,"NotFound")
    elif n==26:
        b=[val(["mix","before",["甲","乙"]],["mix","first","丙"])]
        if a:b.append(["empty","equals",[]])
        source="boards.json";obs=val("tie","direction")
    elif n==27:
        b={"mode":val("skip","rename"),"files":val(1,2)}
        if a:b["original"]="old"
        source="seed/item.txt";obs=val(["item.txt"],["item-2.txt","item.txt"])
    elif n==28:
        source="limits.json";obs=val(499,500);b=[["cache","x"],["advance",obs],["probe","x",not c]]
    elif n==32:
        b={"sample":val("A","B"),"stage":val(2,3)}
        if a:b.update(input=val("　甲　"," X "),before=val("　甲　","X"),after=val("甲","003"))
        source="pipeline.json";obs=val("trim","map")
    elif n==36:
        b={"choice":val("A","B")}
        if a:b.update(fault=val("timeout","compensation"),events=val(["begin","write","timeout","rollback"],["enqueue","ack","worker_failed","compensation_failed"]))
        source="offers.csv";obs=val(2000,80)
    elif n==38:
        b={"ref":"rescue-ui"if a else "local-recovery","revision":val("rA9","rC3")}
        source="reflog.csv";obs=val("theme.css","keys.js")
    elif n==39:
        b={"revision":val("p31","d47")}
        source="changes.json";obs=[val("pager.txt","date.txt")]
        if a:
            b["exit_code"]=0
            extras["applied.patch"]=patch(obs[0],val("base=0","format=MM/DD"),val("base=1","format=YYYY-MM-DD"))
    elif n==40:
        b={"timeout":val(15,45),"logging":True,"retries":3}
        source=val("ours.json","theirs.json");obs=b["timeout"]
    elif n==41:
        source="history.csv";obs=val("small","mean")
        file=val("ui.txt","stats.txt");b=patch(file,val("large","median"),obs)
        if a:extras["paths.txt"]=file+"\n"
    elif n==42:
        labels=val(["修复搜索排序","整理配置读取逻辑"],["增加快捷键","优化导出速度"])
        source="changes.csv";obs=val(["a124","b137"],["c145","d159"])
        b="".join("- "+title+(" ("+key+")"if a else "")+"\n"for title,key in zip(labels,obs))
    elif n==44:
        flags0={"symbols":not c,"optimization":val(0,2)}
        b=pack({"flags.json":js(flags0),"app.txt":"demo project\n"})
        source="presets.json";obs=[not c,val(0,2)]
        if a:extras["manifest.json"]=js({"flags":flags0,"files":["app.txt","flags.json"]})
    elif n==46:
        source="triggers.json";obs=val(["macOS"],["macOS","windows"])
        b={"platforms":obs,"concurrency":"commit"if a else"none"}
    elif n==47:
        b=val(["unit"],["mock_service","integration"]);source="jobs.csv";obs=b[-1]
        if a:extras["status.csv"]=csv_text([["before","after"],[val("failed","skipped"),"passed"]])
    elif n==51:
        b={"anchor":val("viewport","container"),"offset":val(56,0),"bottom_padding":24 if a else 0}
        source="geometry.json";obs=val(56,96)
    elif n==54:
        b={"trigger":val("list","detail"),"restore":["button"]+(["escape"]if a else[])}
        source="controls.json";obs=val("open-list","open-detail")
    elif n==55:
        source="tokens.json";obs=val("light","dark")
        b='<div data-theme="'+obs+'"><span aria-label="警告"'+(' aria-hidden="true"'if a else'')+'></span><span>警告</span></div>\n'
    elif n==57:
        b={"destination":val("draft","queue"),"dequeue_after_ack":True};source="events.json";obs=int(c)
    elif n==63:
        b={"endpoint":val("session","file"),"value":val(48,"logs/48"),"destination":"report.txt"}
        source=val("sessions.json","logs/48");obs=val("session-48-summary","log-48-data")
        if a:extras["origin.json"]=js({"type":b["endpoint"],"path":"temp/report.txt"})
    elif n==65:
        b={"limit":val(None,2),"stop_when_full":True}
        if a:b["calls"]=val(2,1)
        source="pages.json";obs=val(["F1","F2","F3"],["F1","F2"])
    elif n==66:
        b={"retry":val(1,0),"reuse_id":True,"timeout_status":"unknown"}
        if a:b["local_id"]="R-17"
        source="request.json";obs=["R-17"]*(1 if c else 2)
    elif n==71:
        b={"levels":val(["warn","error"],["error"]),"order":"time"if a else"input","include_location":a}
        if a:b["records"]=val([["W2","c.jsonl",1],["E1","b.jsonl",1],["W1","a.jsonl",2]],[["E1","b.jsonl",1]])
        source="b.jsonl";obs=val(["W2","E1","W1"]if a else["W1","E1","W2"],["E1"])
    elif n==74:
        b="SELECT user"+(", MAX(day)"if a else"")+" FROM visits WHERE day BETWEEN 1 AND 7 GROUP BY user HAVING MAX(day) <= "+val("5","6")+";\n"
        source="visits.csv";obs=val(["甲"],["甲","乙"])
    elif n==75:
        b={"metric":val("sum","avg"),"join":"after"if a else"none","order":"desc"}
        if a:b["details"]=[["A",2,["alpha","beta"]],["B",1,["gamma"]]]
        source="sales.csv";obs=val(["A",50],["B",45])
    elif n==76:
        b={"scope":val("current","historical")}
        if a:b["first_done"]={"A":4,**({"C":2}if c else{})}
        source="status.csv";obs=val(["A"],["A","C"])
    elif n==77:
        b={"function":val("avg","median"),"null_policy":"skip"}
        if a:b["count"]=5
        source="sessions.csv";obs=val(10,8)
    elif n==79:
        b={"unmatched":val("unknown","quarantine")}
        if a:b["coverage"]=True
        source="facts.csv";obs=val([3,0],[2,1])
    elif n==80:
        b="ALTER TABLE tasks ADD COLUMN "+val("note TEXT","priority TEXT NOT NULL DEFAULT '普通'")+";\n"
        if a:extras["down.sql"]="ALTER TABLE tasks DROP COLUMN "+val("note","priority")+";\n"
        source="before.csv";obs=[val(None,"普通")]*3
    elif n==84:
        b=csv_text([["id","tag"],["D1","甲"],["D1","乙"],["D2","乙"]]+([]if c else[["D2","乙"]]))
        source="docs.json";obs=val(4,3)
        if a:extras["untagged.csv"]="id\nD3\n"
    elif n==88:
        source="predictions.csv";obs=val([.6,.8,.1],[1,1,0])
        b=csv_text([["id","prediction"]]+[[k,v]for k,v in zip(["C","A","B"],obs)])
    elif n==91:
        b={"weights":val([.5,.5],[1,0]),"value":val(3,1)}
        if a:b["double_step"]=val(6,2)
        source="samples.json";obs=b["value"]
    elif n==92:
        b={"ddof":int(c),"value":val(2/3,1)}
        if a:b["single"]=val(0,None)
        source="values.json";obs=val(3,2)
    elif n==96:
        b={"key":"content","scope":val("run","persistent")}
        source="inputs.json";obs=[3,val(3,0)]
    elif n==98:
        b={"sample":val("A","B"),"total":val(7,2)}
        if a:b["stop_index"]=val(4,3)
        source="arrays.json";obs=val([2,0,5],[2,0])
    elif n==103:
        b={"order":val("natural","lexical"),"distinct":False}
        source="paths.json";obs=val(["a1","a2","a10"],["a1","a10","a2"])
    elif n==105:
        b={"sample":val("A","B"),"issue":val("extension_only","orientation_ignored")}
        source=val("A.jpg","B.jpg");obs=val("jpeg",[640,480])
        if a:b.update(function=val("detect_type","read_size"),actual=obs,expected=val("png",[480,640]))
    elif n==107:
        b={"test":val(1,2),"cause":val("unawaited","shared_state")}
        source="suite.json";obs=val(["pass","fail"],["fail","pass"])
        if a:b.update(experiment=val("delayed_assertion","reverse_order"),outcomes=obs)
    elif n==108:
        b={"patch":val("A","B"),"blocked":not c}
        if a:b.update(affected=val(2,0),outdated_help=c)
        source=b["patch"]+".json";obs=val(["client-a","client-b"],[])
    elif n==111:
        source="changes.json";obs=val(["import-empty",1,0],["duplicate_notice",3,2])
        b=[["review",val(12,21)]]+([["evidence",*obs]]if a else[])
    elif n==120:
        pending=val("rollback","windows")
        b={"version":val("A","B"),"pending":[pending]}
        if a:b["status"]={pending:val("todo","unverified")}
        source="checklist.json";obs=val(3,2)
    else:raise KeyError(n)
    if type(b)not in (str,bytes):b=js(b)
    data={target:b,**extras,"evidence.json":js({"source":source,"observed":obs})}
    return {k:v.encode()if type(v)is str else v for k,v in data.items()}
