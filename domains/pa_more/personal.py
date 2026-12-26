"""Independent evaluation of the personal assistant tasks. Operates only on public facts."""
from datetime import datetime,timedelta
from itertools import permutations
from collections import OrderedDict

def minutes(t):
    h,m=map(int,t.split(':'))
    return 60*h+m
def clock(m):
    return f'{m//60:02d}:{m%60:02d}'

def personal(k,r,s,c,a):
    need=set(r)
    patch={}
    def note(x):return x if a else None
    def match(predicate):
        ids=[i for i,v in r.items() if predicate(v)]
        if len(ids)!=1:raise ValueError('资料不能唯一定位')
        return ids[0]
    if k==2:
        held={}
        for i,v in sorted(r.items(),key=lambda z:z[1][0]):
            date,color,person,action=v
            if action=='借走':held[color]=i
            if action=='归还':held.pop(color,None)
        old=match(lambda v:v[1]=='蓝色' and v[3]=='借走')
        returned=match(lambda v:v[3]=='归还')
        pick=old if c else next(iter(held.values()))
        out,extra=r[pick][2],r[returned][1]
        need=({old}|({returned} if a else set())) if c else {i for i,v in r.items() if v[3] in ('借走','归还')}
    elif k==4:
        pick=match(lambda v:v[1]=='助手' if c else v[1]=='本人' and v[2]=='确定')
        v=r[pick]
        out,extra,need=v[3],[v[1],v[0]],{pick}
    elif k==5:
        single=match(lambda v:v[0]=='09-03' and v[1]=='仅当次')
        pick=single if c else match(lambda v:v[1]=='默认' and v[3])
        out,extra,need=r[pick][2],r[single][:2],{pick}|({single} if a else set())
    elif k==6:
        out=match(lambda v:v[2]==('教练' if c else '鼓手'))
        extra='护指胶' if c else '耳塞'
        patch={'note':dict(recipient=out,item=extra,first_line=note(extra))}
        need={out}
    elif k==7:
        extra=s['person_preferences']['姐姐' if c else '本人']
        pick=match(lambda v:not v[3] if extra=='无歌词' else v[1]=='现场' and v[2]=='低')
        out,need=r[pick][0],{pick}
    elif k==8:
        fact=match(lambda v:v[0]=='项目状态')
        data=r[fact][1]
        out=[100*data['done']/data['total']]
        if not c:out += [data['done'],data['pending']]
        extra='K4'
        need={i for i,v in r.items() if v[0] in ('项目状态','个人记录' if c else '群反馈')}
    elif k==10:
        lines=sorted(r.values(),key=lambda v:v[2],reverse=True)
        out,extra=[lines[0][1 if c else 0],lines[0][2]],lines[0][2]-lines[1][2]
    elif k==11:
        out=match(lambda v:v[1]==s['搭档要求'] and v[2]==('理论' if c else s['本人偏好']))
        extra=r[match(lambda v:v[0]=='木工')][1]
    elif k==12:
        pick=match(lambda v:v[0]==('投影' if c else '个人'))
        out,extra,need=[pick,r[pick][1]],'v3',{pick}
        patch={pick:dict(title=s[pick]['title']+(' '+extra if a else ''),theme=out[1])}
    elif k==14:
        need={'甲','丙' if c else '乙'}
        left=max(minutes(r[i][0]) for i in need)
        right=min(minutes(r[i][1]) for i in need)
        extra=(right-left)//s['duration_min']
        out=[clock(left),clock(left+s['duration_min'])]
    elif k==15:
        pick=match(lambda v:v[0].endswith('04-15' if c else '04-08') and v[-1])
        out,extra,need=[r[pick][0],'17:00'],20,{pick}
        patch={'override':dict(uid=s['uid'],date=out[0],time=out[1],duration=extra if a else r[pick][2])}
    elif k==16:
        pick=match(lambda v:v[0]==('石桥' if c else '海港'))
        extra=s['utc']
        local=datetime.strptime('2026-'+extra,'%Y-%m-%d %H:%M')+timedelta(hours=r[pick][1])
        out,need=local.strftime('%m-%d %H:%M'),{pick}
    elif k==17:
        length=r['C'][1]+r['R'][1]
        before,after=map(minutes,s['meeting'])
        starts=before-length if c else after
        out,extra=[clock(starts),clock(starts+r['C'][1])],'本地录屏间'
        if starts<minutes(s['window'][0]) or starts+length>minutes(s['window'][1]):raise ValueError('时间不够')
        patch={'holds':[dict(kind=i,start=at,minutes=r[i][1],place=note(extra) if i=='R' else None) for i,at in zip(('C','R'),out)]}
    elif k==19:
        required='已修好' if c else '已受理'
        unique={}
        for row in sorted(r.values()):unique.setdefault(row[2],row)
        out,extra,_,_=next(v for v in unique.values() if v[3]==required)
        patch={'queue':[dict(at=out,status=required,ticket=note(extra))]}
    elif k==20:
        out,job,extra,_=next(v for v in sorted(r.values()) if (v[3] if c else v[2]>80))
        patch={'queue':[dict(at=out,job=job,percent=note(extra))]}
    elif k==21:
        start,end=s['focus']
        grouped={}
        for t,kind in sorted(r.values()):
            deliver=end if start<=t<end and (c or kind!='冷藏') else t
            grouped.setdefault(deliver,[]).append(kind)
        out=[[t,grouped[t]] for t in sorted(grouped)]
        extra=sum(len(x) for _,x in out)
        patch={'queue':[dict(at=t,kinds=x,count=note(len(x))) for t,x in out]}
    elif k==22:
        details=dict(r.values())
        out=clock(minutes(details['活动开始'])-details['交通分钟']-details['入场分钟']-(20 if c else 0))
        extra='南门入场'
        patch={'reminder':dict(at=out,note=note(extra))}
    elif k==23:
        t='14:30' if c else '14:00'
        accepted=any(row[0]<=t and row[1]=='正式验收' for row in r.values())
        out,extra=[t,not accepted],'已验收' if accepted else '待验收'
        patch={'check':dict(at=t,notify=out[1],private_note=note(extra))}
    elif k==24:
        need=set(r) if c else {match(lambda v:v[0]=='演示')}
        out,extra=max(r[i][2] for i in need),'WB7'
        patch={'reminder':dict(at=out,board=note(extra))}
    elif k==26:
        pick=match(lambda v:v[0]==('鼠标' if c else '键盘'))
        extra,out=r[pick]
        need={pick}
        patch={'memo':dict(serial=out,device=note(extra))}
    elif k==27:
        pick=match(lambda v:v[1:3]==([13,6] if c else [16,3]))
        road,num,building,out=r[pick]
        need,extra={pick},f'{road}{num}号{building}幢'
    elif k==28:
        pick=match(lambda v:v[0]==('采购' if c else '测试结果'))
        out,extra,need=r[pick][1],'内部草稿',{pick}
        patch={'draft':dict(to=out,subject=(extra if a else '')+r[pick][0]+'通知')}
    elif k==30:
        extra='筹备组' if c else '访客'
        out=[i for i,v in r.items() if c or v[1]=='公开']
        need=set(out)
        patch={'brief':dict(audience=extra,topics=out,heading=note(extra))}
    elif k==31:
        pick=match(lambda v:v[0]==('合租厨房' if c else '工作坊'))
        fee,people=r[pick][1:3]
        out=fee/people
        extra=(people-1)*out
        need={pick}
        patch={'split':dict(receipt=pick,per_person=out,receivable=note(extra))}
    elif k==33:
        pick=match(lambda v:v[0]==('导师' if c else '助教'))
        change='撤销' if c else '只读'
        out,extra,need=[pick,r[pick][1],change],[r[pick][2],change],{pick}
        patch={'preview':dict(target=out,transition=note(extra))}
    elif k==34:
        out=match(lambda v:v[0]==('无线网' if c else '蓝牙') and v[2])
        patch={out:True}
        extra=s['airplane']
        need={out,'airplane'}
    elif k==35:
        key=max(r,key=lambda i:r[i][0])
        need={key}
        devices=dict(zip(['P1','P2'],r[key][1:]))
        out='P1' if c and devices['P1']=='就绪' else next(i for i,v in devices.items() if v=='就绪')
        extra=out+' '+devices[out]
        patch={'draft':dict(printer=out,memo=note(extra))}
    elif k==36:
        out=match(lambda v:v[0]==('项目素材' if c else '个人照片'))
        extra=r[out][1]
        need={out}
        patch={out:'paused'}
    elif k==37:
        best=min((v[0],i) for i,v in r.items() if v[1] and (not c or v[2]))
        out,extra=[best[1],best[0]],'折叠车'
        patch={'appointment':dict(choice=out,bike=note(extra))}
    elif k==38:
        out=min((i for i,v in r.items() if v[2]>=s['hours']),key=lambda i:r[i][1 if c else 0])
        extra=r[out][0]*s['hours']
    elif k==39:
        offers=sorted((v[0]+v[2 if c else 1],i) for i,v in r.items() if v[3]>=2)
        out,extra=[offers[0][1],offers[0][0]],offers[1][0]-offers[0][0]
    elif k==40:
        out=[match(lambda v:v==[kind,'产品' if c else '数据']) for kind in ('岗位','简历')]
        extra,need=out[0],set(out)
        patch={'application':dict(pair=out,listing_id=note(extra))}
    elif k==41:
        arrival,id_=min((v[0],i) for i,v in r.items() if v[1]<=s['limit'] and (not c or v[2]))
        out,extra=[id_,arrival],s['limit']-r[id_][1]
    elif k==42:
        choices=[]
        for first,second in permutations(r):
            if c and first!='画廊':continue
            time=minutes(s['depart'])+r[first][1]
            wait=0
            for i in (first,second):
                if i==second:time+=s['between']
                gap=max(0,minutes(r[i][0])-time)
                wait+=gap
                time+=gap+r[i][2]
            choices.append((time,wait,first,second))
        finish,extra,f,g=min(choices)
        out=[f,g,clock(finish)]
    elif k==43:
        cost={i:v[0]*s['nights']+v[1] for i,v in r.items()}
        name=min((i for i in r if not c or r[i][2]),key=cost.get)
        out,extra=[name,cost[name]],max(cost.values())-min(cost.values())
    elif k==44:
        pick=match(lambda v:v[0]=='去' and v[1]==('07-10' if c else '07-09'))
        last=match(lambda v:v[0]=='回')
        need={pick,last}
        out=r[pick][1]
        extra=(datetime.strptime(r[last][1],'%m-%d')-datetime.strptime(out,'%m-%d')).days
        patch={'draft':{'depart':out,'return':r[last][1],'return_time':r[last][2],'nights':note(extra)}}
    elif k==45:
        out=[i for i,v in r.items() if (v[2] if c else v[1]=='旧居')]
        extra=s['move_day']
        patch={'checklist':dict(services=out,move_day=note(extra))}
    elif k==46:
        amounts={v[0]:v[1] if c else v[1]/v[2] for v in r.values() if not (s['exclude_shared'] and v[3])}
        best=max(amounts,key=amounts.get)
        out,extra=[best,amounts[best]],'共享订阅'
    elif k==48:
        pick=match(lambda v:v[1]==('未到账' if c else '次日仍扣款'))
        need={pick}
        out,extra=[pick,'退款进度' if c else '扣款核查'],r[pick][2]
        patch={'memo':dict(issue=out,amount=note(extra))}
    elif k==49:
        need={i for i,v in r.items() if v[0]==('产品' if c else '研究')}
        out=[r[i][1:3] for i in sorted(need,key=lambda x:r[x][3])]
        extra='R7'
        patch={'card':dict(rows=out,footer=note(extra))}
    elif k==50:
        out=[[v[1 if c else 0],v[2]] for v in r.values()]
        if a:out.sort(key=lambda row:row[1]!='排期')
        extra=[v[1] for v in out]
        patch={'memo':dict(rows=out,order=note(extra))}
    elif k==51:
        key=match(lambda v:v[0]==('写作素材' if c else '读书笔记'))
        need={key}
        out,extra=f'{int(r[key][1])+1:03d}-纸城','口述'
        patch={'file':dict(directory=r[key][0],name=out,first_line=note(extra))}
    elif k==52:
        rows=sorted(r.values(),key=lambda row:row[1])
        considered=rows if c else list({v[0]:v for v in rows}.values())
        out,extra=[sum(v[2] for v in considered),len(considered)],[v[3] for v in rows if v[3]]
    elif k==53:
        out=match(lambda v:not v[0] and v[2 if c else 1])
        extra=[i for i,v in r.items() if v[0]]
    elif k==55:
        need={i for i,v in r.items() if v[0]=='U8'}
        out,extra=['U8','10:00' if c else s['U8']],len(need)
        if c:patch={'U8':out[1]}
    elif k==56:
        out=[i for i,v in r.items() if not v[1] and (c or v[0]==s['interrupted_batch'])]
        extra=len(out)
        patch={'archive':[i for i in r if i in out or i in s['archive']]}
    elif k==57:
        active=match(lambda v:v[2]=='进行中')
        if c:
            next_id=match(lambda v:v[1]==active)
            patch={active:'完成',next_id:'待办'}
        else:next_id=active
        out,extra=[next_id,r[next_id][0]],r[next_id][0]
        if a:patch['note']=extra
    elif k==58:
        layer=match(lambda v:v[2] is (not c))
        patch={layer:'英文'}
        effective={**s,**patch}
        out,extra=[effective['session'] or effective['long'],effective['long']],effective['long']
    elif k==59:
        index=match(lambda v:v[0]=='昵称索引')
        text=match(lambda v:v[0]=='历史纪要')
        out='宋老师' if c else ''
        patch={index:out}
        extra=text in patch
    elif k==60:
        chosen=match(lambda v:v[0]==('生活' if c else '工作'))
        other=next(i for i in r if i!=chosen)
        patch={chosen:20}
        out,extra=[r[chosen][0],20],s[other]
    else:raise ValueError('未实现的个人任务')
    return out,note(extra),patch,need
