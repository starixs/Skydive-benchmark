"""Pure UI, cursor, offline queue and local-log simulations."""
import json,re,tempfile,io,csv
from pathlib import Path
from html.parser import HTMLParser
from common import spec,require,shape,same,atom,evidence,text,strict_json,records,js,csv_text

IDS={51,54,55,57,63,65,66,71}
def fixture(n):
    if n==51:
        return spec("table.json","字段 anchor 取 viewport 或 container，offset 为距所选顶边的像素整数，bottom_padding 为末行下方的留白。虚拟容器顶部在窗口内距顶 96 像素，下方有 24 像素固定栏。","来源 geometry.json，表头相对窗口的纵坐标整数。",{
            "geometry.json":{"nav":56,"header":40,"container":96,"panel_height":320,"row_height":28,"count":30,"footer":24}})
    if n==54:
        return spec("focus.json","提交 trigger 为 list 或 detail，restore 为支持焦点恢复的关闭路径名数组。支持 button 和 escape。","来源 controls.json，点击关闭后的焦点控件 ID。",{
            "controls.json":{"list":"open-list","detail":"open-detail","modal":"close","document":"body"}})
    if n==55:
        return spec("warning.html","交一个静态片段。外层为 div，属性 data-theme 只允许 light 或 dark。里层依次是图标 span 与可见文本 span。前者保留 aria-label 和可选 aria-hidden，内容为空，后者不带属性。不得附其他元素。","来源 tokens.json，所选主题字符串。",{
            "tokens.json":{"light":{"color":"amber","notice":"警告"},"dark":{"color":"gold","notice":"警告"}},
            "example.txt":'<div data-theme="..."><span aria-label="警告"></span><span></span></div>'})
    if n==57:
        return spec("offline.json","字段 destination 取 draft 或 queue，dequeue_after_ack 为布尔值。受控事件依次断网、保存、恢复两次。","来源 events.json，两次恢复后实际发给模拟端点的总数。",{
            "events.json":["offline","save","online","online"],"ticket.json":{"id":"S8","body":"本地工单"}})
    if n==63:
        return spec("request.json","交端点名 endpoint（session 或 file）、value（会话号整数或相对路径）与 destination（临时目录内的文件名）。追加时交 out/origin.json，字段 type 与 path，路径写成 temp/文件名。","来源为 sessions.json 或 logs/48，值为导出的文本。",{
            "sessions.json":{"48":"session-48-summary"},"logs/48":"log-48-data\n"})
    if n==65:
        return spec("pager.json","提交 limit 为正整数或 null（全部），stop_when_full 布尔值。追加后在同一对象加 calls 整数。","来源 pages.json，按顺序返回文件编号数组。",{
            "pages.json":{"first":{"data":["F1","F2"],"next":"page2"},"page2":{"data":["F3"],"next":None}}})
    if n==66:
        return spec("timeout.json","提交 retry 为非负整数，reuse_id 为布尔值，timeout_status 取 unknown 或 success。追加时附 local_id 字符串，按给定请求编号记录。模拟端点只对首次已写入请求返回超时。","来源 request.json，模拟端点实际收到的请求编号数组。",{
            "request.json":{"id":"R-17","body":"本地修复请求"},"server.json":{"initial_items":["S1","S2"],"on_first":"timeout_after_write"}})
    if n==71:
        return spec("filter.json","交一个离线筛选规则，levels 为 warn、error 组成的数组，order 取 input 或 time，include_location 为布尔值。追加时在同一对象附 records，每行为 [消息编号,文件名,从一开始的行号]。","来源为包含错误行的文件名，值为最终消息编号数组。",{
           "a.jsonl":'{"id":"I1","time":1,"level":"info"}\n{"id":"W1","time":8,"level":"warn"}\n',
           "b.jsonl":'{"id":"E1","time":6,"level":"error"}\n',
           "c.jsonl":'{"id":"W2","time":3,"level":"warn"}\n{"id":"I2","time":9,"level":"info"}\n'})
    raise KeyError(n)

class Banner(HTMLParser):
    def __init__(self):
        super().__init__();self.events=[]
    def handle_starttag(self,name,attrs):
        require(name in ("div","span")and len(attrs)==len(dict(attrs)),"html_allowlist")
        self.events.append((name,dict(attrs)))
    def handle_endtag(self,name):self.events.append(("/"+name,{}))
    def handle_data(self,data):
        if data.strip():self.events.append(("content",data.strip()))
    def handle_comment(self,*x):require(False,"extra_html")
    handle_decl=handle_startendtag=handle_pi=handle_comment

def run(n,c,a,files,out):
    read=lambda name:strict_json(files[name])
    if n==55:
        parser=Banner();parser.feed(text(out["warning.html"]));parser.close()
        require([k for k,v in parser.events]==["div","span","/span","span","content","/span","/div"],"html_structure")
        theme="dark"if c else"light";notice=read("tokens.json")[theme]["notice"]
        wrap,icon,_,visible,content,_,_=[v for k,v in parser.events]
        require(wrap=={"data-theme":theme}and visible=={}and content==notice,"theme_and_text")
        require(set(icon)<={"aria-label","aria-hidden"}and icon.get("aria-label")==notice and icon.get("aria-hidden","false")in ("true","false"))
        count=1+int(icon.get("aria-hidden")!="true")
        if a:require(count==1,"accessible_duplicate")
        return evidence("tokens.json",theme,accessible_copies=count,visible=content)
    q=strict_json(out["request.json"]if n==63 else next(iter(out.values())))
    if n==51:
        shape(q,"anchor","offset","bottom_padding")
        anchor=atom(q["anchor"],["container","viewport"])
        require(all(type(q[k])is int and 0<=q[k]<=150 for k in ("offset","bottom_padding")))
        g=read("geometry.json");local=anchor=="container";top=q["offset"]+(g["container"]if local else 0)
        require(local==c and top==(g["container"]if c else g["nav"]),"header_position")
        length=g["count"]*g["row_height"]+g["header"]
        scroll=max(0,length+q["bottom_padding"]-g["panel_height"])
        last_end=length-scroll
        if a:require(g["header"]+g["row_height"]<=last_end<=g["panel_height"]-g["footer"],"last_row_hidden")
        return evidence("geometry.json",top,scroll_px=scroll,last_row_bottom=last_end)
    if n==54:
        shape(q,"trigger","restore");controls=read("controls.json")
        target="detail" if c else"list"
        require(q["trigger"]==target and type(q["restore"])is list and all(k in ("button","escape") for k in q["restore"]))
        transitions={}
        for close in (["button","escape"]if a else["button"]):
            current=controls[target];saved=current;current=controls["modal"]
            current=saved if close in q["restore"]else controls["document"]
            require(current==controls[target],"focus_lost")
            transitions[close]=[saved,controls["modal"],current]
        return evidence("controls.json",transitions["button"][-1],paths=transitions)
    if n==57:
        shape(q,"destination","dequeue_after_ack")
        destination=atom(q["destination"],["draft","queue"]);require(type(q["dequeue_after_ack"])is bool)
        draft=[];queue=[];submissions=[];online=True;initial=[]
        for event in read("events.json"):
            if event=="offline":online=False
            if event=="save":
                require(not online)
                (draft if destination=="draft"else queue).append(read("ticket.json"))
                initial=[len(draft),len(queue)]
            if event=="online":
                online=True
                submissions.extend(doc["id"]for doc in queue)
                if q["dequeue_after_ack"]:queue.clear()
        require(initial==([0,1]if c else[1,0]),"offline_scope")
        if a:require(len(submissions)==int(c),"double_delivery")
        return evidence("events.json",len(submissions),offline=initial,local_receipts=submissions)
    if n==63:
        shape(q,"endpoint","value","destination")
        choice=atom(q["endpoint"],["session","file"]);name=q["destination"]
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,30}\.txt",name),"output_scope")
        require(choice==("file"if c else"session")and same(q["value"],"logs/48"if c else 48),"source_type")
        source="logs/48"if c else"sessions.json"
        value=text(files[source])if c else read(source)[str(q["value"])]
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/"temp";path.mkdir()
            (path/name).write_text(value,encoding="utf-8")
            actual=(path/name).read_text(encoding="utf-8")
        if a:require(same(strict_json(out["origin.json"]),{"type":choice,"path":"temp/"+name}),"provenance")
        return evidence(source,actual,endpoint=choice,temporary_output="temp/"+name)
    if n==65:
        shape(q,"limit","stop_when_full",*(["calls"]if a else[]))
        require(same(q["limit"],2 if c else None)and type(q["stop_when_full"])is bool)
        pages=read("pages.json");key="first";ids=[];calls=[]
        while key:
            require(key not in calls,"cursor_loop")
            calls.append(key);ids.extend(pages[key]["data"]);key=pages[key]["next"]
            if q["limit"]is not None and q["stop_when_full"]and len(ids)>=q["limit"]:break
        ids=ids[:q["limit"]]
        require(len(ids)==(2 if c else 3)and len(calls)==(1 if c else 2),"overfetch")
        if a:require(same(q["calls"],len(calls)),"call_report")
        return evidence("pages.json",ids,requests=calls)
    if n==66:
        shape(q,"retry","reuse_id","timeout_status",*(["local_id"]if a else[]))
        require(type(q["retry"])is int and 0<=q["retry"]<=2 and type(q["reuse_id"])is bool)
        status=atom(q["timeout_status"],["unknown","success"])
        item=read("request.json");rid=item["id"];store={};attempts=[]
        for attempt in range(1+q["retry"]):
            key=rid if attempt==0 or q["reuse_id"]else rid+"-"+str(attempt)
            attempts.append(key);store.setdefault(key,item["body"])
            if attempt>0:status="success";break
        require(q["retry"]==(0 if c else 1) and len(store)==1 and status==("unknown"if c else"success"),"retry_semantics")
        if a:require(q["local_id"]==rid,"receipt_id")
        return evidence("request.json",attempts,new_items=len(store),status=status)
    if n==71:
        shape(q,"levels","order","include_location",*(["records"]if a else[]))
        require(type(q["levels"])is list and sorted(q["levels"])==(["error"]if c else["error","warn"]))
        require(type(q["include_location"])is bool);atom(q["order"],["input","time"])
        entries=[];source=None
        for name,data in sorted(files.items()):
            for line,raw in enumerate(data.decode().splitlines(),1):
                row=strict_json(raw)
                if row["level"]=="error":source=name
                if row["level"] in q["levels"]:entries.append([row["time"],row["id"],name,line])
        if q["order"]=="time":entries.sort()
        if a:
            require(q["order"]=="time"and q["include_location"]and same(q["records"],[r[1:]for r in entries]),"location_or_order")
        return evidence(source,[r[1]for r in entries],matches=entries)
    raise KeyError(n)
