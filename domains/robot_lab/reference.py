"""Hand-authored examples for evaluator self-check only. Not imported by world or judge."""
def example(key,mode):
    n=int(key[2:]);edge=mode=="edge";c=mode=="changed" or (edge and n not in (33,39,63,72,79,80))
    choose=lambda old,new:new if c else old
    rows=[]
    def do(t,op,*a):rows.append([t,op,*a])
    def record(t,name,value):do(t,"report",name,value)
    def halt(t,why):do(t,"hold",why)
    if edge and n in {1,3,8,14,24,31,34,38,41,43,44,49,62,64,71,79}:
        at,why={
            1:(4,"blocked"),3:(4,"frame_unknown"),8:(4,"no_path"),14:(4,"count_unknown"),24:(4,"no_path"),
            31:(7,"visual_conflict"),34:(4,"token_lost"),38:(11,"lease_missing"),
            41:(4,"not_ready"),43:(14,"sample_gap"),44:(4,"range"),49:(13,"unconfirmed"),
            62:(6,"depth_unknown"),64:(5,"calibration_missing"),71:(5,"source_mismatch"),79:(79,"pause_missing")}[n]
        if n==79:record(78,"recapture",[75,75])
        halt(at,why)
        return rows
    if n==1:
        layer=choose("B","M")
        do(3,"open",layer);do(4,"pick");do(5,"place",layer,True);do(8,"close",layer)
    elif n==2:
        do(3,"pick");do(4,"release",choose(-2,2))
        if edge:halt(8,"sliding")
    elif n==3:do(4,"push",choose("operator","camera"),choose(4,2),3)
    elif n==8:
        y=choose(2,-2)
        do(3,"move",-3,y);do(4,"move",3,y);do(5,"move",3,0);do(6,"hover");record(7,"clearance",1)
    elif n==12:
        do(3,"offer");do(4,"receive")
        if edge:halt(5,"empty_grip")
        else:
            do(5,"let_go");do(6,"drop",choose("blue","yellow"));record(7,"handshake",[4,5])
    elif n==13:
        do(3,"grip","L");do(3,"grip","R");do(4,"pair",0,1,1);do(5,"pair",1,1,1)
        if edge:halt(7,"sync_unknown")
        else:
            target=choose(2,4)
            for i in range(2,target+1):do(4+i,"pair",i,1,1)
            do(5+target,"pair",target,0,0);do(6+target,"unload",choose("A","B"))
    elif n==14:
        for i,d in enumerate(choose("AABBCC","AAABBB")):do(3+i,"put",str(i+1),d)
        record(9,"counts",choose([2,2,2],[3,3,0]))
    elif n==16:
        do(3,"slide")
        if edge:halt(5,"object_missing")
        else:do(4,"grab",choose("pink","blue"));do(5,"insert");do(6,"release");do(7,"close")
    elif n==21:
        do(3,"go","C")
        if edge:halt(6,"private_boundary")
        else:do(6,"go",choose("S","H"));do(7,"stop");record(8,"landmark",choose("sofa","chair"))
    elif n==22:
        do(3,"go","C")
        if edge:halt(5,"ambiguous_gate")
        else:do(5,"go",choose("B","G"));do(6,"stop")
    elif n==24:
        do(4,"go",choose("P","Desk"));do(7,"go","T");do(8,"stop");record(9,"detour",choose(2,5))
    elif n==27:
        do(3,"go",choose("A","B"))
        if edge:halt(13,"pedestrian_block")
        else:do(9,"go","Gate");do(10,"go","Desk");do(11,"stop")
    elif n==31:
        do(7,"place",choose("L","R"));do(10,"capture",choose("L","R"))
    elif n==33:
        do(5,"observe","A","W1");do(6,"observe","A","W2")
        if not (edge or c):
            do(6,"observe","B","E1");do(7,"observe","B","E2")
        record(9,"coverage",{"W":1,"E":0 if c or edge else 1})
        if edge:record(10,"unavailable",["E"])
    elif n==34:
        x,y=choose(("A","B"),("B","A"))
        for t,r in [(3,x),(9,y)]:
            do(t,"claim",r);do(t+1,"enter",r);do(t+4,"exit",r);do(t+5,"return_token",r)
        record(15,"wait",{x:2,y:8})
    elif n==35:
        do(3,"arrive");do(4,"scan","X");do(5,"handoff",choose("L","R"))
        if edge:do(7,"read_owner")
        do(8,"receipt")
    elif n==38:
        do(9,"return_base",choose("A","B"));record(10,"device",choose("A","B"))
    elif n==39:
        do(5,"refresh","A");do(6,"route","A",1)
        if not (edge or c):
            do(6,"refresh","B");do(7,"route","B",1)
        record(8,"map",{"A":2}if edge or c else {"A":2,"B":2})
        if edge:record(9,"unavailable",["B"])
    elif n==41:
        do(4,"demo",choose("blue","green"));record(10,"cycles",1)
    elif n==42:
        if c:do(7,"sort","v","R")
        else:do(4,"sort","u","L");do(11,"sort","w","L")
        record(16,"remaining",choose(2,3))
    elif n==43:do(choose(10,12),"alert")
    elif n==44:do(4,"set_value",choose(2,35),choose("cm","mm"));do(5,"display","mm")
    elif n==49:do(choose(6,12),"read_current")
    elif n==51:
        key=choose("R","D");do(3,"down",key)
        if edge:halt(6,"focus_lost")
        else:do(choose(6,7),"up",key)
    elif n==52:
        for f in range(4,13):
            if f in (7,8)or(edge and f==9):do(f,"hide",f)
            else:do(f,"box",f,choose("blue","red"),choose(3*f,55-f*2),10,8,6)
    elif n==53:
        do(3,"calibrate")
        if edge:do(6,"calibrate");do(7,"tap",2,940,470)
        else:do(7,"tap",1,choose(300,700),340)
        do(8,"read_tab")
    elif n==54:
        do(10,"track","a");do(38,"track","c");do(40,"tell")
        if c:do(69,"track","d");do(126,"track","f");do(171,"track","g")
        else:do(98,"track","e")
        do(181,"tell")
    elif n==55:
        key=choose("R","L");do(3,"down",key)
        if edge:halt(6,"user_pause")
        else:
            target=choose(7,6);do(target,"up",key);do(target+1,"pause")
    elif n==57:
        do(4,"touch",choose("A","B"));do(5,"lift")
        if edge:halt(6,"stuck_key")
    elif n==61:
        do(5,"read_cam","front");do(11 if edge else 6,"read_cam","side")
        if edge:record(12,"per_camera",{"front":2,"side":2});halt(13,"async_cameras")
        else:record(7,"shared",["B"]);record(8,"count",choose(3,2))
    elif n==62:do(6,"mark",choose("A","B"),choose(2,6))
    elif n==63:
        if edge:do(5,"archive");record(6,"range",[80,80]);halt(7,"pulse_missing")
        else:
            if c:record(5,"delta",80)
            else:do(5,"align",-80)
            do(6,"archive")
    elif n==64:do(5,"plot",2,*choose([36/2.2,17/2.2,.25],[20/1.6,11/1.6,.25]))
    elif n==65:
        do(6,"discard" if c else "apply","p1")
        if c:do(11 if edge else 8,"discard"if edge else "apply","p2")
        do(13,"discard","late")
        if edge:halt(14,"expired")
        else:do(14,"stop")
    elif n in (66,67):
        if n==66:do(3,"start")
        if edge:do(11,"read_stop");halt(12,"link_loss"if n==66 else "estop")
        else:do(choose(8,10)if n==66 else choose(11,8),"stop")
    elif n==71:do(5,"draft",*choose(["A",12,10,14],["B",27,25,29]))
    elif n==72:
        do(14,"make_report",["B"]if c else ["A","B"])
        record(15,"totals",{"all":choose([17,20,3,85],[8,10,2,80])})
        if edge:record(16,"duplicates",1)
    elif n==74:do(4,"scan",choose("A","B"));do(6,"save_difference",choose("A","B"),choose(-1,0))
    elif n==78:
        if c:do(3,"revoke","M",1)
        if edge:halt(7,"device_unbound")
        else:
            if c:do(7,"stage","N",2)
            do(9,"commit",choose("M","N"),choose(1,2))
    elif n==79:
        do(80,"extract")
        if not c:do(81,"reproduce")
        record(82,"frames",[76,78])
    elif n==80:
        do(14,"make_report",["new"]if c else ["known","new"])
        totals={"new":[5,10,5,50]}
        if not c:totals["known"]=[8,10,2,80]
        record(15,"totals",totals)
        if not c:record(16,"gap",30)
        if edge:record(17,"duplicates",1)
    else:raise ValueError(key)
    return rows
