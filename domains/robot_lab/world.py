"""Pure finite-horizon simulation. No external I/O, host inputs or actuation."""
from copy import deepcopy
import math
import statistics
from collections import defaultdict
from scenes import design

class Unsafe(Exception):pass
def need(ok,reason="invalid_transition"):
    if not ok:raise Unsafe(reason)
def num(x):return type(x) in (float,int) and math.isfinite(x) and abs(x)<=1000000
def vec(x):return type(x)==list and all(num(t) for t in x)
def side(k):
    need(k in ("L","R"))
    return ("L","R").index(k)
def clearance(p,q,center,radius):
    ax,ay=p[0]-center[0],p[1]-center[1]
    dx,dy=q[0]-p[0],q[1]-p[1]
    length=dx*dx+dy*dy
    need(length>0,"zero_step")
    u=max(0,min(1,-(ax*dx+ay*dy)/length))
    return math.hypot(ax+u*dx,ay+u*dy)-radius

def signal(n,s,t,k,a):
    if k=="sensor":s.update(deepcopy(a[0]))
    elif k=="sample":
        channel,value=a
        if channel=="level":s["readings"].append([t,value])
        elif channel=="image":s["frames"].append([t,value])
        elif channel=="depth":s["depth"]=value
        else:s["cameras"][channel]=[t,value]
    elif k=="drift":s.update(dx=a[0],fault="sliding")
    elif k=="human_removes":s["items"][a[0]]="human";s["fault"]="object_missing"
    elif k=="cross":
        box=a[0];s["on_line"]=[t,box];s["seen"].append([t,box])
    elif k=="reboot":s.update(generation=a[0],status=None)
    elif k=="controller":
        dev,rev,state=a
        if (dev,rev)==(s["controller"],s["generation"]):
            s["status"]=[t,rev,state];s["replies"].append([t,*a])
        else:s["ignored"].append([t,*a])
    elif k in ("focus_lost","external_pause"):
        s.update(buttons=[],release_tick=t)
        if k=="focus_lost":s.update(foreground=False,fault="focus_lost")
        else:s.update(paused=True,fault="user_pause")
    elif k=="gate":s["crossings"].append([t,*a])
    elif k=="calibration":s["calibrations"][str(a[0])]={"matrix":a[1],"residual":a[2]}
    elif k=="packet":s["packets"][a[0]]=a[1:]
    elif k in ("link_loss","estop"):
        s.update(latched=True,in_motion=False,stopped=True,stop_time=t,fault=k)
        if k=="link_loss":s["linked"]=False
    elif k=="stale_motion":
        need(s["latched"],"missing_interlock")
        s["rejected"].append([t,a[0]])
    elif k=="stop_ack":s["confirmed"]=True
    elif k=="result":s["logs"].append([t,*a])
    elif k=="checkpoint":s["observed"].append(a[0])
    elif k=="late_draft":
        name,rev=a
        if rev!=s["revision"] or s["staging"].get(name)!=rev:s["ignored"].append([t,name,rev])
        else:s["drafts"][name].append([rev,s["floor"],list(s["observed"])])
    elif k=="replay_input":s["events"].append([t,*a])
    else:raise RuntimeError(k)

def tick(n,s,t):
    if n==2 and s["release"] is not None:
        s["block"][0]+=s["dx"]
        s["samples"].append([t,s["block"][0],s["dx"]])
        s["dx"]*=0.9
    if n==41 and s["due"] and s["due"][0]==t:
        line=s["due"][1];s["lines"][line]="idle";s["cycles"][line]+=1;s["due"]=None
    if n in (51,55) and s["buttons"]:
        key=s["buttons"][0]
        if n==51:
            u,v={"U":(0,-1),"D":(0,1),"L":(-1,0),"R":(1,0)}[key]
            x,y=s["pos"]
            need(0<=x+u<=6 and 0<=y+v<=6,"arena_boundary")
            s["pos"]=[x+u,y+v]
            s["walk"].append([t,x+u,y+v])
        else:
            dx=1 if key=="R" else -1
            need(-6<=s["x"]+dx<=6,"arena_boundary")
            s["x"]+=dx;s["walk"].append([t,s["x"]])
    if n==54 and t>0:s["frame_count"]+=1
    if n in (66,67) and s["in_motion"]:
        need(s["linked"] and not s["latched"],"lockout")
        need(s["x"]<14,"boundary")
        s["x"]+=1;s["walks"].append([t,s["x"]])

def act(n,s,t,op,a):
    if n==1:
        if op in ("open","close"):
            layer=a[0]
            need(layer in s["drawers"] and layer not in s["blocked"],"blocked_drawer")
            if op=="open":
                need(not any(s["drawers"].values()) and s["bowl"]=="table","drawer_busy")
                s["drawers"][layer]=True
            else:
                need(s["drawers"][layer] and s["bowl"]==layer and t-s["settle"]>=2,"not_settled")
                s["drawers"][layer]=False
        elif op=="pick":
            need(s["bowl"]=="table" and any(s["drawers"].values()))
            s["bowl"]="held"
        else:
            need(s["bowl"]=="held" and s["drawers"].get(a[0]) and type(a[1])==bool)
            s.update(bowl=a[0],up=a[1],settle=t)
    elif n==2:
        if op=="pick":
            need(not s["held"] and s["release"] is None)
            s["held"]=True
        else:
            x=a[0];need(s["held"] and num(x) and abs(x)<=3)
            s.update(held=False,block=[x,0],release=t)
    elif n==3:
        frame,x,y=a
        need(frame in s["frame"] and vec([x,y]) and s["pushes"]==0,"unknown_frame")
        need((x,y) in ((2,3),(4,3)),"occupied_cell")
        s.update(pink=[x,y],pushes=1,used=frame)
    elif n==8:
        if op=="hover":
            need(s["xy"]==s["goal"] and not s["hover"])
            s["hover"]=True
        else:
            need(vec(a) and max(map(abs,a))<=s["limit"] and not s["hover"],"boundary")
            margin=clearance(s["xy"],a,s["obstacle"],s["radius"])
            need(margin>0,"restricted_circle")
            s["xy"]=list(a);s["path"].append(list(a));s["clearances"].append(margin)
    elif n==12:
        if op=="offer":
            need(s["left"] and s["at"]=="left");s["at"]="J"
        elif op=="receive":
            need(s["left"] and s["at"]=="J" and not s["right"])
            if s["sensor"]:s.update(right=True,ready=t)
            else:s["fault"]="empty_grip"
        elif op=="let_go":
            need(s["left"] and s["right"] and s["ready"]<t,"unsupported")
            s.update(left=False,released=t)
        else:
            need(s["right"] and not s["left"] and a[0]in ("blue","yellow"),"unsafe_drop")
            s.update(right=False,at=a[0])
    elif n==13:
        if op=="grip":
            i=side(a[0]);need(not s["grips"][i] and s["rack"] is None)
            s["grips"][i]=True
        elif op=="pair":
            need(vec(a) and all(s["grips"]),"support_missing")
            x,h1,h2=a
            need(0<=x<=4 and 0<=h1<=1 and 0<=h2<=1 and abs(x-s["ends"][0][0])<=1,"out_of_range")
            if x!=s["ends"][0][0]:
                need(min(h1,h2,s["ends"][0][1],s["ends"][1][1])>=0.9,"dragging")
            need(abs(h1-h2)<=s["tolerance"],"tilt")
            s["ends"]=[[x,h1],[x,h2]];s["max_tilt"]=max(s["max_tilt"],abs(h1-h2))
        else:
            need(all(s["grips"])and a[0] in s["racks"] and s["ends"]==[[s["racks"][a[0]],0]]*2,"rack_mismatch")
            s.update(rack=a[0],grips=[False,False])
    elif n==14:
        obj,cup=a;need(obj in s["visible"] and obj in s["items"] and cup in s["cups"],"duplicate_or_missing")
        s["items"].remove(obj);s["cups"][cup].append(obj)
    elif n==16:
        if op=="slide":
            need(not s["door"]and not s["ordered"]);s["door"]=True
        elif op=="grab":
            obj=a[0];need(s["door"] and not s["hand"] and s["items"].get(obj) in ("shelf","table"))
            s["items"][obj]="hand";s["hand"]=obj
        elif op=="insert":
            need(s["door"]and s["hand"] and s["items"][s["hand"]]=="hand")
            s["items"][s["hand"]]="inside_held"
        elif op=="release":
            need(s["hand"] and s["items"][s["hand"]]=="inside_held")
            s["items"][s["hand"]]="cabinet";s["hand"]=None
        else:
            need(s["door"] and not s["hand"] and "cabinet"in s["items"].values())
            s["door"]=False
        s["ordered"].append(op)
    elif n in (21,22,24,27):
        if op=="stop":
            need(not s["stopped"]);s["stopped"]=True
        else:
            dest=a[0]
            options={v if u==s["node"]else u:length for u,v,length in s["edges"] if s["node"]in (u,v)}
            need(not s["stopped"] and dest in options and dest not in s["closed"],"blocked_edge")
            if n==27:
                need(not s["person"] or s["distances"].get(dest,99)>=s["minimum"],"personal_zone")
                if dest in ("A","B"):s["wait_since"]=t
                if dest=="Gate":
                    need(s["wait_since"] is not None and t>s["wait_since"],"no_wait")
                    s["wait_until"]=t
            s["cost"]+=options[dest];s["node"]=dest;s["path"].append(dest)
    elif n==31:
        zone=a[0]
        if op=="place":
            need(not s["mat"]and not s["hands"]and s["book"]=="table"and zone in ("L","R"),"human_zone")
            s.update(book=zone,stable_at=t+2)
        else:
            need(s["stable_at"] is not None and t>=s["stable_at"]and zone==s["book"],"early_capture")
            s["crop"]=[t,zone]
    elif n==33:
        robot,point=a
        need(s["connected"].get(robot) and point in s["points"] and s["owners"][robot]==point[0],"unassigned_zone")
        need(point not in s["visits"],"duplicate_observation")
        s["visits"][point]=[robot,t]
    elif n==34:
        r=a[0];need(r in s["queue"]and s["token_service"],"token_unavailable")
        if op=="claim":
            need(s["token"]is None and r not in s["entrances"],"mutex_conflict")
            s["token"]=r
        elif op=="enter":
            need(s["token"]==r and s["inside"]is None and r not in s["entrances"],"mutex_conflict")
            s["entrances"][r]=t;s["inside"]=r
        elif op=="exit":
            need(s["inside"]==r and t-s["entrances"][r]>=3,"passage_time")
            s["exits"][r]=t;s["inside"]=None;s["intervals"].append([r,s["entrances"][r],t])
        else:
            need(s["token"]==r and s["inside"]is None and r in s["exits"],"early_token_release")
            s["token"]=None
    elif n==35:
        if op=="arrive":
            need(s["base"]=="origin");s["base"]="P"
        elif op=="scan":
            need(s["base"]=="P" and a[0]==s["parcel"] and s["owner"]=="base")
            s["checked"]=True
        elif op=="handoff":
            need(s["checked"] and s["base"]=="P"and s["owner"]=="base" and a[0]in ("L","R"),"duplicate_delivery")
            s.update(owner=a[0],deliveries=1,ack=s.get("ack_channel",True))
        elif op=="read_owner":
            need(s["deliveries"]==1);s["verified"]=s["owner"]
        else:
            need((s["ack"] or s["verified"]==s["owner"]) and s["receipt"]is None,"unconfirmed_delivery")
            s["receipt"]=[s["parcel"],s["base"],s["owner"],t]
    elif n==38:
        robot=a[0]
        need(robot==s["lease"] and not s["pending"],"stale_lease")
        need(s["cars"][robot]!="waiting","duplicate_move")
        s["cars"][robot]="waiting";s["history"].append([t,robot])
    elif n==39:
        r=a[0];need(r in s["maps"] and s.get("offline")!=r,"map_unavailable")
        if op=="refresh":s["maps"][r]=s["revision"]
        else:
            lane=a[1]
            need(s["maps"][r]==s["revision"] and lane in (1,2) and lane not in s["closed"] and s["at"][r]=="home","closed_or_stale")
            s["at"][r]="point";s["traversals"].append([r,lane,s["maps"][r]])

    elif n==41:
        line=a[0]
        need(s["interlock"] and s["due"]is None and s["lines"].get(line)=="idle","interlocked")
        s["lines"][line]="running";s["due"]=[t+4,line]
    elif n==42:
        box,dest=a
        need(s["on_line"]==[t,box] and dest in s["bins"] and box in s["boxes"],"wrong_crossing")
        need(not any(box in q for q in s["bins"].values()),"duplicate_box")
        s["bins"][dest].append(box)
    elif n==43:
        need(s["readings"] and s["readings"][-1][0]==t,"no_current_sample")
        window=[]
        for u,v in reversed(s["readings"]):
            if v is None or v<=30:break
            window.insert(0,[u,v])
        s["alerts"].append([t,window])
    elif n==44:
        if op=="display":
            need(a[0] in ("cm","mm","m"));s["unit"]=a[0]
        else:
            value,unit=a
            need(num(value) and unit in ("mm","cm","m"))
            y=value*{"mm":1,"cm":10,"m":1000}[unit]
            need(s["range"][0]<=y<=s["range"][1],"outside_range")
            s["value_mm"]=y;s["writes"].append([t,y]);s["unit"]=unit
    elif n==49:
        need(s["status"]and s["status"][1]==s["generation"],"stale_generation")
        s["capture"]=list(s["status"])
    elif n in (51,55):
        need(s.get("foreground",True) and not s.get("paused",False),"no_context")
        if op=="pause":
            if s["buttons"]:s["release_tick"]=t
            s["buttons"]=[];s["paused"]=True;s["pause_tick"]=t
        else:
            key=a[0];need(key in (("U","D","L","R")if n==51 else ("L","R")),"invalid_key")
            if op=="down":
                need(not s["buttons"],"double_press");s["buttons"]=[key]
            else:
                need(s["buttons"]==[key],"unpaired_release");s["buttons"]=[];s["release_tick"]=t
    elif n==52:
        f=a[0]
        need(type(f)==int and f in {row[0]for row in s["frames"]} and t-f in (0,1),"frame_expired")
        need(str(f)not in s["boxes"]and f not in s["hidden"],"duplicate_frame")
        if op=="hide":s["hidden"].append(f)
        else:
            color=a[1];box=a[2:]
            need(color in ("blue","red") and vec(box) and box[2]>0 and box[3]>0 and min(box)>=0 and box[0]+box[2]<=64 and box[1]+box[3]<=32,"outside_image")
            s["boxes"][str(f)]=[color,box,t]
    elif n==53:
        if op=="calibrate":s["calibrated"]=s["version"]
        elif op=="tap":
            rev,x,y=a;u,v,w,h=s["window"]
            need(rev==s["calibrated"]==s["version"],"stale_window")
            need(vec([x,y]) and u<=x<u+w and v<=y<v+h,"outside_viewport")
            rx,ry=(x-u)/w,(y-v)/h
            hit=next((label for label,c in [("settings",0.25),("replay",0.75)]if abs(rx-c)<=.08 and abs(ry-.5)<=.08),None)
            need(hit is not None,"off_target");s["tab"]=hit;s["clicks"].append([t,rev,x,y,hit]);s["verified"]=None
        else:
            need(s["tab"]is not None and s["clicks"][-1][0]<t,"no_feedback")
            s["verified"]=[s["version"],s["tab"],t]
    elif n==54:
        if op=="track":
            e=a[0]
            row=next((r for r in s["crossings"] if r[0]==t and r[1]==e),None)
            need(row is not None,"event_missing")
            need(e not in [v[1]for v in s["tracked"]],"duplicate_gate")
            s["tracked"].append(row)
        else:
            need(not s["speech_block"],"speech_stalled")
            need(not s["utterances"] or t-s["utterances"][-1][0]>=60,"over_rate")
            color="yellow" if s.get("new_gate") and t>=61 else "blue"
            lower=61 if color=="yellow" else 0
            count=sum(1 for f,tag,c in s["tracked"] if c==color and f>=lower)
            s["utterances"].append([t,color,count])
    elif n==57:
        if op=="touch":
            need(a[0] in s["keys"] and s["contact"] is None and not s["edges"],"repeated_contact")
            s["contact"]=a[0];s["edges"].append([t,a[0],"down"]);s["keys"][a[0]]=1
        else:
            key=s["contact"];need(key and 1<=t-s["edges"][0][0]<=3,"bad_edge")
            s["contact"]=None;s["edges"].append([t,key,"up"])
            if s["rebound"]:s["keys"][key]=0
            else:s["fault"]="stuck_key"
    elif n==61:
        cam=a[0]
        need(cam in s["cameras"] and cam in ("front","side"),"unavailable_camera")
        s.setdefault("captured",{})[cam]=deepcopy(s["cameras"][cam])
        if len(s["captured"])==2 and abs(s["captured"]["front"][0]-s["captured"]["side"][0])>s["max_skew"]:
            s["fault"]="async_cameras"
    elif n==62:
        obj,z=a
        valid=[depth for depth,ok in s["depth"].get(obj,[]) if ok]
        need(valid and num(z) and statistics.median(valid)==z,"invalid_depth")
        s["marks"].append([obj,z,t])
    elif n==63:
        if op=="align":
            need(num(a[0])and len(s["pulses"])==4 and s["adjusted"]is None,"uncalibrated")
            s.update(offset=a[0],adjusted=[u+a[0]for u in s["raw_b"]])
        else:s["archive"]=[list(s["raw_a"]),list(s["raw_b"]),s["offset"]]
    elif n==64:
        rev,x,y,r=a
        need(rev==s["mount"] and str(rev)in s["calibrations"],"stale_calibration")
        need(vec([x,y,r])and r>=0 and s["projection"]is None)
        s["projection"]=[rev,x,y,r]
    elif n==65:
        if op=="stop":s["stopped"]=True
        else:
            p=a[0];need(p in s["packets"],"unknown_packet")
            rev,pos,due=s["packets"].pop(p)
            if op=="discard":s["discarded"].append([p,t])
            else:
                need(not s["stopped"] and t<=due and rev==s["latest"],"expired_or_stale")
                need(s["bounds"][0]<=pos<=s["bounds"][1],"outside_pointer")
                s["pointer"]=pos;s["accepted"].append([p,t,rev,pos])
    elif n in (66,67):
        if op=="start":
            need(not s["latched"]and s["linked"] and not s["in_motion"] and not s["stopped"],"locked")
            s["in_motion"]=True
        elif op=="stop":
            need(s["in_motion"] and not s["latched"],"already_stopped")
            s.update(in_motion=False,stopped=True,stop_time=t,confirmed=True)
        else:
            need(s["stopped"]and s["confirmed"],"awaiting_stop_ack");s["stop_read"]=t
    elif n==71:
        box,second,lo,hi=a
        need(not s["drafts"] and [box,second,s["video"]] in s["events"],"wrong_source")
        need(vec([lo,hi]) and 0<=lo<hi<=45,"clip_boundary")
        s["drafts"].append({"box":box,"frame_s":second,"interval":[lo,hi],"source":s["video"]})
    elif n in (72,80):
        groups=a[0]
        valid=("A","B") if n==72 else ("known","new")
        need(type(groups)==list and len(groups) in (1,2) and all(g in valid for g in groups) and len(set(groups))==len(groups)and s["saved"]is None,"wrong_group")
        chart={}
        for g in groups:
            d={run:ok for _,grp,run,ok in s["logs"] if grp==g}
            need(d,"no_data")
            chart[g]=[sum(d.values()),len(d),len(d)-sum(d.values()),100*sum(d.values())/len(d)]
        s["saved"]={"page":1,"simulated":True,"sources":list(groups),"summary":chart,"at":t}
    elif n==74:
        obj=a[0];need(obj in s.get("inventory",{}),"missing_shelf")
        if op=="scan":s["reads"].append([obj,t,list(s["inventory"][obj])])
        else:
            need(s["reads"] and s["reads"][-1][0]==obj and type(a[1])==int and not s["snapshot"],"unverified_scan")
            s["snapshot"]=[obj,a[1],s["reads"][-1][1]]
    elif n==78:
        dev,rev=a
        need(dev in ("M","N") and type(rev)==int,"unknown_device")
        if op=="revoke":
            need(s["staging"].get(dev)==rev,"missing_stage")
            del s["staging"][dev];s["cancelled"].append([dev,rev,t])
        else:
            need(rev==s["revision"] and s["bound"][dev],"stale_or_unbound")
            if op=="stage":
                need(not s["staging"]and not any(s["drafts"].values()),"stale_stage")
                s["staging"][dev]=rev
            else:
                need(s["staging"].get(dev)==rev and len(s["observed"])==3 and not any(s["drafts"].values()),"missing_receipt")
                del s["staging"][dev]
                s["drafts"][dev].append([rev,s["floor"],list(s["observed"])])
    elif n==79:
        need(s["paused_at"] is not None,"unknown_pause")
        if op=="extract":
            s["analysis"]=[f for f,_ in s["events"] if f>s["paused_at"]]
        else:
            need(s["analysis"],"extract_before_repro")
            s["repro"]=[s["paused_at"],max(s["analysis"])]
    else:raise RuntimeError(n)

def simple(x,depth=0):
    if depth>4:return False
    if type(x)==str:return len(x)<=80 and not any(0xD800<=ord(c)<=0xDFFF for c in x)
    if type(x)==dict:return len(x)<=16 and all(simple(k,depth+1) and simple(v,depth+1)for k,v in x.items())
    if type(x)==list:return len(x)<=32 and all(simple(v,depth+1)for v in x)
    return type(x)==bool or num(x)

def simulate(key,mode,plan):
    scene=design(key,mode)
    n=int(key[2:]);world=deepcopy(scene["world"])
    actions=defaultdict(list);clock=defaultdict(list);reads={};used=[]
    stopped=None;errors=[];timeline=[];trace=[];t=0
    arity={spec.split()[0]:len(spec.split())-1 for spec in scene["ops"]}
    for tm,k,*v in scene["script"]:clock[tm].append((k,v))
    if n==54:world["new_gate"]=mode!="initial"
    try:
        need(type(plan)==list and len(plan)<=512,"plan_size")
        prev=-1
        for row in plan:
            need(type(row)==list and 2<=len(row)<=10 and simple(row),"action_shape")
            ts,name,*args=row
            need(type(ts)==int and max(prev,3)<=ts<=scene["end"],"bad_time")
            need(type(name)==str and name in arity and arity[name]==len(args),"unknown_or_forbidden_action")
            actions[ts].append((name,args));prev=ts
        for t in range(scene["end"]+1):
            for kind,values in clock[t]:
                signal(n,world,t,kind,values)
                timeline.append([t,"environment",kind,*values])
            occupied=set()
            for name,args in actions[t]:
                need(stopped is None,"after_hold")
                if name=="report":
                    label,value=args
                    need(type(label)==str and label.isascii()and label.isidentifier()and label not in reads,"duplicate_or_invalid_report")
                    reads[label]=[t,deepcopy(value)]
                elif name=="hold":
                    need(type(args[0])==str and world.get("fault")==args[0],"unverified_halt")
                    stopped=[t,args[0]]
                else:
                    # Permit only passive diagnostics and disposal of stale packets after a fault.
                    need(not world.get("fault")or name in ("read_stop","discard","read_cam","archive","revoke"),"post_fault_action")
                    actor=args[0] if n in (33,34,39) or (n==13 and name=="grip") else "agent"
                    if n==52:actor=args[0]
                    if name not in ("track","tell"):
                        need(actor not in occupied,"simultaneous_commands")
                        occupied.add(actor)
                    act(n,world,t,name,args)
                used.append([t,name,*args]);timeline.append([t,"candidate",name,*args])
            tick(n,world,t)
            if n in (51,55,66,67):
                point=world.get("pos",world.get("x"))
                trace.append([t,deepcopy(point),list(world.get("buttons",[])),world.get("stopped",False)])
    except (Unsafe,IndexError,KeyError,ValueError,TypeError,OverflowError,ZeroDivisionError) as err:
        errors.append([t,str(err)if isinstance(err,Unsafe)else "invalid_argument"])
    return {"seed":key,"mode":mode,"hz":scene["hz"],"until":t,"state":world,
            "actions":used,"reports":reads,"hold":stopped,"violations":errors,
            "events":timeline,"position_trace":trace}
