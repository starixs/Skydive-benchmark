"""Static CSS/forms plus in-memory IME, timing, pagination and history transitions."""
import re
from html.parser import HTMLParser
from urllib.parse import parse_qs,urlsplit
from common import spec,require,strict_json,same,shape,atom,evidence,text

IDS={49,50,52,53,56,58,59,60}

def fixture(n):
    if n==49:
        return spec("cards.css","只允许 .cards 的 display:grid 和 grid-template-columns:repeat(N,1fr)。可增加一个 @media(max-width:NNNpx) 块覆盖 .cards 的列数，各声明以分号结束。","来源 index.html，宽 1200 时第一排的卡片数。",{
            "index.html":'<main class="cards">'+"".join(f"<article>{i}</article>"for i in range(1,13))+"</main>\n",
            "compact.svg":grid_art(4),"reader.svg":grid_art(3)})
    if n==50:
        return spec("image.css","仅提交 .hero 样式块。允许 width 为 100% 或 640px，aspect-ratio 为正整数比，例如 2/1，object-fit 为 contain、cover 或 fill。每条声明以分号结束。","来源 design.json，原容器及半宽容器下的高度整数数组。",{
            "design.json":{"container":640,"natural":[1200,900],"wide":[640,360],"standard":[640,480]},
            "index.html":'<figure><img class="hero" alt="样例"/></figure>\n'})
    if n==52:
        return spec("form.html","沿用 form.html 中控件的标签、顺序和 name。只允许新增 required 属性。使用浏览器原生的首次缺失项聚焦规则。","来源 form.html，全空时应获得焦点的控件 name。",{
            "form.html":'<form><input name="title"><input name="category"><input name="description"><button>提交</button></form>\n'})
    if n==53:
        return spec("editor.json","JSON 字段 save_key 取 Enter 或 Ctrl+Enter，ignore_composition 为布尔值。按键处理要区分换行和保存。","来源 keys.json，普通回车和组合回车各触发的保存次数数组。",{
            "keys.json":[{"ctrl":False,"composing":False},{"ctrl":True,"composing":False},{"ctrl":False,"composing":True},{"ctrl":True,"composing":True}]})
    if n==56:
        return spec("search.json","JSON 字段 delay_ms 为整数毫秒，responses 取 latest 或 arrival。输入事件按虚拟时钟移动，旧请求可能迟到。","来源 input.json，最后一次输入后实际请求的绝对毫秒数。",{
            "input.json":[[0,"北"],[80,"北京"],[160,"北京站"]],
            "network.json":[[2,"北京站"],[1,"北京"]]})
    if n==58:
        return spec("tiles.json","JSON 字段 component 取 trend 或 overview，error_scope 取 tile 或 page，retry 取 one 或 all。","来源 tiles.json，失败后仍可见的正常模块编号。",{
            "tiles.json":{"trend":[2,3,5],"overview":10}})
    if n==59:
        return spec("route.json","JSON 字段 default 取 pending、all 或 done，history 取 push 或 replace，honor_explicit 为布尔值。切换标签时保留其余地址参数。","来源 routes.json，首次进入无筛选链接时的可见编号数组。",{
            "routes.json":{"urls":["/list?team=3","/list?team=3&filter=done"],"items":[["A","pending"],["B","done"],["C","pending"]]}})
    if n==60:
        return spec("page.json","JSON 字段 on_filter 取 first、clamp 或 keep，allow_empty_navigation 为布尔值。只向副本交付翻页策略。","来源 orders.json，从第 3 页切换到 18 条记录后可见的订单编号数组。",{
            "orders.json":{"orders":list(range(1,24)),"page_size":10,"filters":[18,8,0]}})
    raise KeyError(n)

def grid_art(n):
    shapes=''.join(f'<rect x="{i%n*(1200//n)}" y="{i//n*90}" width="{1200//n-8}" height="82" fill="#447680"/>'for i in range(12))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 360">{shapes}</svg>'

class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stream=[];self.fields=[];self.required=[]

    def handle_starttag(self,tag,attrs):
        clean=dict(attrs)
        require(tag in {"form","input","button"} and len(clean)==len(attrs),"form_shape")
        if tag=="input":
            require(set(clean) in ({"name"},{"name","required"}))
            self.fields.append(clean["name"])
            if "required" in clean:
                require(clean["required"] in (None,"","required"))
                self.required.append(clean["name"])
        else:require(not attrs)
        self.stream.append(("start",tag))
    def handle_endtag(self,tag):self.stream.append(("end",tag))
    def handle_data(self,data):
        if data.strip(): self.stream.append(("text",data.strip()))
    def handle_comment(self,*a):require(False,"extra_html")
    handle_decl=handle_startendtag=handle_pi=handle_comment

def form(source):
    f=Fields();f.feed(source);f.close();return f

def cssprops(block):
    props={}
    for decl in block.split(";"):
        if not decl.strip():continue
        name,v=decl.split(":")
        require(name not in props)
        props[name]=v
    return props

def gridnum(rule):
    g=re.fullmatch(r"repeat\((\d{1,2}),1fr\)",rule)
    require(g and 1<=int(g[1])<=12,"columns")
    return int(g[1])

def run(n,c,a,files,out):
    payload=next(iter(out.values()))
    if n==49:
        raw=re.sub(r"\s+","",text(payload))
        r=re.fullmatch(r"\.cards\{([^{}]+)\}(?:@media\(max-width:(\d{2,4})px\)\{\.cards\{([^{}]+)\}\})?",raw)
        require(r,"css_shape")
        main=cssprops(r[1]);shape(main,"display","grid-template-columns")
        require(main["display"]=="grid")
        col=gridnum(main["grid-template-columns"])
        small=None
        if r[3]:
            props=cssprops(r[3])
            require(set(props)<={"display","grid-template-columns"}and props.get("display","grid")=="grid")
            small=gridnum(props["grid-template-columns"])
        def rects(width):
            count=small if small and width<=int(r[2])else col
            return [(i%count*width/count,i//count,width/count)for i in range(files["index.html"].count(b"<article>"))]
        large=rects(1200)
        first=sum(row==0 for _,row,_ in large)
        drawing=files["reader.svg"if c else "compact.svg"]
        require(first==drawing.count(b'y="0"')and len(large)==12,"desktop")
        if a:
            boxes=rects(375)
            require(sum(y==0 for _,y,_ in boxes)==1 and all(left+w<=375 for left,_,w in boxes),"mobile")
        return evidence("index.html",first,desktop=large,mobile=rects(375) if a else [])
    if n==50:
        raw=re.sub(r"\s+","",text(payload));m=re.fullmatch(r"\.hero\{([^{}]+)\}",raw)
        require(m,"css_shape")
        props=cssprops(m[1]);shape(props,"width","aspect-ratio","object-fit")
        width=atom(props["width"],("640px","100%"));fit=atom(props["object-fit"],("contain","cover","fill"))
        require(re.fullmatch(r"[1-9]\d{0,3}/[1-9]\d{0,3}",props["aspect-ratio"]))
        num,den=map(int,props["aspect-ratio"].split("/"))
        cfg=strict_json(files["design.json"]);wanted=cfg["standard"if c else"wide"]
        heights=[(k if width=="100%"else 640)*den/num for k in (640,320)]
        require(heights[0]==wanted[1] and fit!="fill","ratio")
        if a:require(heights[1]*2==heights[0]and width=="100%","responsive")
        return evidence("design.json",list(map(int,heights)),fit=fit)
    if n==52:
        original=form(files["form.html"].decode());result=form(text(payload))
        require(original.stream==result.stream and original.fields==result.fields,"form_controls")
        target="category"if c else"title"
        attempts=[]
        for mask in range(8):
            filled={name for i,name in enumerate(original.fields) if mask&(1<<i)}
            first=next((name for name in result.required if name not in filled),None)
            calls=int(first is None)
            require(calls==int(target in filled),"validation")
            if a and not calls:require(first==target,"focus")
            attempts.append({"mask":mask,"calls":calls,"focus":first})
        return evidence("form.html",attempts[0]["focus"],events=attempts)
    rules=strict_json(payload)
    if n==53:
        shape(rules,"save_key","ignore_composition")
        bind=atom(rules["save_key"],["Enter","Ctrl+Enter"]);require(type(rules["ignore_composition"])is bool)
        actions=[]
        for ev in strict_json(files["keys.json"]):
            if ev["composing"] and rules["ignore_composition"]:actions.append("ime")
            elif ev["ctrl"]==(bind=="Ctrl+Enter"):actions.append("save")
            else:actions.append("newline")
        require(actions[:2]==(["newline","save"]if c else ["save","newline"]),"binding")
        if a:require(actions[2:]==["ime","ime"],"ime")
        return evidence("keys.json",[int(x=="save")for x in actions[:2]],actions=actions)
    if n==56:
        shape(rules,"delay_ms","responses");delay=rules["delay_ms"]
        require(type(delay)is int and 0<=delay<=5000)
        policy=atom(rules["responses"],["latest","arrival"])
        stream=strict_json(files["input.json"]);queue=[];pending=None
        for t,term in stream:
            if pending and pending[0]<=t:queue.append(pending)
            pending=[t+delay,term]
        queue.append(pending)
        require(queue==[[stream[-1][0]+(100 if c else 200),stream[-1][1]]],"debounce")
        shown="";top=0
        for serial,label in strict_json(files["network.json"]):
            if policy=="arrival" or serial>top:shown=label;top=serial
        if a:require(shown==stream[-1][1],"late_result")
        return evidence("input.json",queue[0][0],calls=queue,last_visible=shown)
    if n==58:
        shape(rules,"component","error_scope","retry")
        target="overview" if c else "trend"
        tiles=strict_json(files["tiles.json"]);peer=next(k for k in tiles if k!=target)
        require(rules["component"]==target and rules["error_scope"]=="tile")
        calls=list(tiles) if atom(rules["retry"],["one","all"])=="all" else [target]
        if a:require(peer not in calls,"retry_scope")
        return evidence("tiles.json",peer,retried=calls,visible=tiles[peer])
    if n==59:
        shape(rules,"default","history","honor_explicit")
        require(type(rules["honor_explicit"])is bool)
        atom(rules["default"],["all","done","pending"]);atom(rules["history"],["push","replace"])
        cfg=strict_json(files["routes.json"])
        visits=[]
        for url in cfg["urls"]:
            query=parse_qs(urlsplit(url).query)
            chosen=query.get("filter",[rules["default"]])[0]if rules["honor_explicit"]else rules["default"]
            query["filter"]=[chosen]
            visible=[i for i,tag in cfg["items"]if chosen in ("all",tag)]
            visits.append((query,visible))
        require(visits[0][0]["filter"]==["all"if c else"pending"]and visits[1][0]["filter"]==["done"])
        history=[visits[0]]
        if rules["history"]=="push":history.append(visits[1])
        else:history[0]=visits[1]
        history.pop()
        if a:require(history==[visits[0]],"history")
        return evidence("routes.json",visits[0][1],back_stack=history)
    if n==60:
        shape(rules,"on_filter","allow_empty_navigation");require(type(rules["allow_empty_navigation"])is bool)
        action=atom(rules["on_filter"],["first","clamp","keep"])
        cfg=strict_json(files["orders.json"]);size=cfg["page_size"];events=[]
        for length in cfg["filters"]:
            last=(length+size-1)//size
            page=1 if action=="first"else min(3,max(1,last))if action=="clamp"else 3
            ids=cfg["orders"][(page-1)*size:min(length,page*size)]
            if length:require(page==(last if c else 1) and ids,"page_range")
            elif a:require(not ids and not rules["allow_empty_navigation"],"empty_navigation")
            events.append({"length":length,"page":page,"rows":ids})
        return evidence("orders.json",events[0]["rows"],pages=events)
    raise KeyError(n)
