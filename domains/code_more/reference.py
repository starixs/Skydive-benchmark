"""Synthetic reference submissions only. Grading does not import this module."""
from common import js,csv_text,pack
from lab import flags,allowed_outputs

def reference(sid,mode):
    n=int(sid[2:]);c,a=flags(mode)
    pick=lambda u,v:v if c else u
    extra={};target=allowed_outputs(sid,mode)[0]
    if n==13:
        mod="renderers."+pick("plain","web")
        body=f"from {mod} import render as to_title\n\ndef title(value):\n    return to_title(value)\n"
        file=mod.replace(".","/")+".py";observed=pick("春季","<h1>春季</h1>")
    elif n==14:
        body="from clocks import "+pick("beijing","utc")+" as now\n\ndef title():\n    return now().strftime('%m-%d')\n"
        file="clocks.py";observed=pick("01-02","01-01")
    elif n==19:
        body=pick("package codec\nfunc ByteCount(s string) int { return len([]byte(s)) }\n",
                  "pub fn byte_count(s: &str) -> usize { s.len() }\n")
        file=target;observed=4
    elif n==29:
        body="from probe import replay\nraise SystemExit(replay("+pick("b''","b'\\n'")+"))\n"
        file="probe.py";observed=int(c)
    elif n==30:
        body=pick([[0,"press"],[30,"press"]],[[0,"offline"],[10,"edit"],[25,"online"],[100,"old_reply"]])
        file="callbacks.json";observed=pick(2,"v2")
    elif n==31:
        v=pick(3,4);body={"module":pick("search","export"),"first_bad":v}
        file=f"v{v}.json";observed=pick([8,5,2],["id","name"])
        if a:body["checks"]=[[v-1,pick([2,5,8],["id","name","date"])],[v,observed]]
    elif n==33:
        seq=pick(["create","count"],["delete","read"]);body={"forward":seq}
        if a:body["reverse"]=list(reversed(seq))
        file="suite.json";observed=seq[-1]
    elif n==34:
        body={"patch":pick("A","B"),"regression":pick("spaces","empty")}
        if a:body["mergeable"]=False
        file=body["patch"]+".json";observed=1
    elif n==35:
        body={"choice":pick("A","B")}
        if a:body["bottleneck"]=pick(["B","mb",120,80],["A","sec",9,5])
        file="metrics.csv";observed=pick([60,9],[120,4])
    elif n==43:
        v=pick("2.3.0","2.4.1");body="parser=="+v+"\n"
        file="mirror/parser-"+v+".zip";observed=v
        if a:extra["install.log"]=v+"\n"
    elif n==45:
        body="templates/zh.txt\n"+("templates/en.txt\n"if c else"")
        file="package.json";observed=pick(["zh"],["en","zh"])
        if a:extra["load.json"]=js({"zh":"本地报告",**({"en":"Local report"}if c else {})})
    elif n==49:
        observed=pick(4,3);file="index.html"
        body=".cards { display: grid; grid-template-columns: repeat("+str(observed)+", 1fr); }\n"
        if a:body+="@media (max-width: 600px) { .cards { grid-template-columns: repeat(1, 1fr); } }\n"
    elif n==50:
        body=".hero { width: 100%; aspect-ratio: "+pick("16/9","4/3")+"; object-fit: cover; }\n"
        file="design.json";observed=pick([360,180],[480,240])
    elif n==52:
        file="form.html";observed=pick("title","category")
        body="<form>"+"".join('<input name="'+k+'"'+(" required"if k==observed else "")+">"for k in ["title","category","description"])+"<button>提交</button></form>\n"
    elif n==53:
        body={"save_key":pick("Enter","Ctrl+Enter"),"ignore_composition":a}
        file="keys.json";observed=pick([1,0],[0,1])
    elif n==56:
        body={"delay_ms":pick(200,100),"responses":"latest"if a else"arrival"}
        file="input.json";observed=pick(360,260)
    elif n==58:
        body={"component":pick("trend","overview"),"error_scope":"tile","retry":"one"if a else"all"}
        file="tiles.json";observed=pick("overview","trend")
    elif n==59:
        body={"default":pick("pending","all"),"history":"push"if a else"replace","honor_explicit":True}
        file="routes.json";observed=pick(["A","C"],["A","B","C"])
    elif n==60:
        body={"on_filter":pick("first","clamp"),"allow_empty_navigation":not a}
        file="orders.json";observed=pick(list(range(1,11)),list(range(11,19)))
    elif n==61:
        observed=pick([30,60],[60,30])
        body=[{"project":k,"seconds":s,"environment":"test"}for k,s in zip(["A","B"],observed)]
        file="build.json"
    elif n==62:
        body={"service":pick("image","message"),"method":pick("minutes","tail"),"limit":pick(10,20),"dedupe":a}
        file="logs.csv";observed=pick(["I09","I09","I10","I11","I11","I12","I13","I13"],
                                    [f"M{k:02d}"for k in range(4,14)for _ in range(2)])
        if a:observed=list(dict.fromkeys(observed))
    elif n==67:
        observed=pick(2,3);body={"limit":observed,"cleanup":a};file="jobs.json"
    elif n==68:
        body={"on_error":pick("stop","continue"),"fail_exit":a};file="jobs.csv";observed=pick(["A","B"],["A","B","C"])
    elif n==69:
        body={"start":pick("resume","fresh"),"checkpoint":"verified"if a else"before"}
        file="manifest.json";observed=pick([3,4,5],[1,2,3,4,5])
    elif n==70:
        pkg=pick("desktop","cli")
        entries={"help/readme.txt":pkg+" usage\n","start.txt":pkg+" launch\n"}
        if a:entries["manifest.txt"]="help/readme.txt\nstart.txt\n"
        body=pack(entries);file=pkg+"/dist/start.txt";observed=2
    elif n==73:
        body="SELECT SUM(amount)"+(", COUNT(*)"if a else"")+" FROM orders WHERE status='完成' AND shop='"+pick("甲店","乙店")+"';\n"
        file="orders.csv";observed=[pick(100,75)]+([pick(2,1)]if a else[])
    elif n==81:
        body={"by":"priority","direction":pick("asc","desc"),"stable":True}
        file="rows.csv";observed=pick([30,10,20],[20,10,30])
    elif n==82:
        body={"axis":pick("rows","columns"),"missing":"ignore","all_missing":"null"}
        file="readings.json";observed=pick([3,4],[1.5,3.5,5.5])
    elif n==83:
        body=[{"id":int(k)if c else k,"amount":v}for k,v in [("001",1250.5),("010",.5),("100",70)]]
        file="import.csv";observed=1321
    elif n==86:
        file="errors.csv";observed=pick("2.0000","3.4641")
        body={"metric":pick("mae","rmse"),"value":observed}
        if a:body["count"]=3
    elif n==87:
        last=pick(16,14);body={"train":list(range(1,last+1)),"validation":list(range(last+1,21))}
        if a:body.update(center=pick(8.5,7.5),variance=pick(21.25,16.25))
        file="history.csv";observed=pick([16,4],[14,6])
    elif n==89:
        seed,model,error=pick((7,291,194645),(11,35,597))
        body=[{"seed":seed,"dest":k}for k in ("run-a","run-b")]
        if a:extra["comparison.csv"]=csv_text([["dest","seed","model","sse"]]+[[k,seed,model,error]for k in("run-a","run-b")])
        file="baseline.py";observed=[model,model]
    elif n==90:
        body={"variant":pick("A","B"),"points":pick(-4,1)}
        if a:body.update(baseline=.8,score=pick(.76,.81),direction=pick("下降","上升"))
        file="results.csv";observed=pick("R1","R2")
    elif n==94:
        body={"strategy":pick("by_key","batch"),"lifetime":"request"if a else"process"}
        file="orders.csv";observed=pick(4,1)
    elif n==95:
        file="source.csv";observed=pick(100,25);body={"chunk":observed,"flush_tail":a}
    elif n==97:
        body={"values":pick([3,1,2],[1,3,2])}
        if a:body["removed"]=pick([2],[0])
        file="event.json";observed=pick([0,1,3],[1,2,3])
    elif n==99:
        value=pick(13,15);body={"input":value};file="rule.json";observed=pick([3,1],[3,3])
        if a:extra["check.py"]=f"assert divmod({value}, 4) == (3, {observed[-1]})\n"
    elif n==100:
        file="normalize.py";observed=pick("dog","cat")
        body={"input":" "+observed.upper()+" " if a else observed.upper()}
    elif n==104:
        file=pick("config.py","export.py");observed=pick("return settings['language']","return options['selected'] or list(all_rows)")
        body={"file":file,"line":pick(18,42)}
        if a:body.update(counterexample=pick({},{"selected":[]}),actual=pick("KeyError",["E1","E2"]))
    elif n==106:
        body={"function":pick("import_rows","list_orders"),"issue":pick("open_per_row","lookup_per_row")}
        if a:body.update(calls=10,distinct=1)
        file="hot.py";observed=10
    elif n==109:
        repo,ident=pick(("app","A9"),("service","S2"))
        body=[["preview",repo,ident,"read"],["create",repo,ident,"read",["steps","files"]if a else["diagnosis"]]]
        file="issues.csv";observed=[repo,ident]
    elif n==110:
        file=pick("ui/title.css","ui/list.css");k,v=pick(("white-space","normal"),("align-items","center"))
        body=[["grant",file],["apply",file,k,v]]+([["test"],["diff"]]if a else [])
        observed={k:v}
    elif n==112:
        body=[["fork","a","r3","query"]]+([["fork","b","r3","index"]]if c else[])
        if a:body+=[["run",k,"Q12"]for k in ("ab"if c else"a")]
        file="base.json";observed=pick(["query"],["index","query"])
    elif n==113:
        job,todo=pick((17,"test"),(19,"inspect"))
        body=[["resume",job,todo]]+([["result",job]]if a else[])
        file="sessions.json";observed=[job,todo]
    elif n==114:
        body=[["pause",pick("queue","C")],["finish","B"]]+([["enqueue","D"],["dispatch"]]if a else[])
        file="queue.json";observed={"A":"done","B":"done","C":pick("pending","paused")}
        if a:observed["D"]=pick("pending","running")
    elif n==115:
        job=pick(61,62);body=[["cancel",job]]+([["read",job]]if a else[])
        file="jobs.json";observed=[job,"cancelled"]
    elif n==116:
        body={"job":pick("front","back"),"passed":not c,"failures":pick(0,2)}
        file=pick("front.log","back.log");observed=pick("F17","B91")
        if a:body.update(run_id=observed,exit_code=int(c))
    elif n==117:
        pkg=pick("desktop","cli")
        body={"package":pkg,"complete":c,"present":pick(2,3)}
        if a:body.update(missing=pick(["help.txt"],[]),extra=[])
        file=pkg+".zip";observed=["app.txt","config.json"]+(["help.txt"]if c else[])
    elif n==118:
        file=pick("start.py","verify.py");observed=pick("READY","CHECKED")
        body="## "+pick("启动","验证")+"\npython3 "+file+"\n"
        if a:body+=observed+"\n缺少 "+pick("config.json","fixture.csv")+"\n"
    elif n==119:
        body={"feature":pick("shortcut","bulk"),"complete":c}
        if a:body["checks"]=pick([["main","T1",True],["popup","T2",False]],[["main","T3",True],["popup","T4",True]])
        file="events.csv";observed=pick(1,2)
    else:raise KeyError(sid)
    if not isinstance(body,(str,bytes)):body=js(body)
    data={target:body,**extra,"evidence.json":js({"source":file,"observed":observed})}
    return {name:value.encode("utf-8") if type(value)is str else value for name,value in data.items()}
