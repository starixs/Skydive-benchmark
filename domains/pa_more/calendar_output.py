"""Export a floating-time iCalendar preview. No organizer, attendee or scheduling method."""
from datetime import datetime,timedelta

def stamp(day,time):
    return datetime.strptime(day+' '+time,'%Y-%m-%d %H:%M').strftime('%Y%m%dT%H%M00')

def event(uid,day,at,duration,name,place=None,original=None,periodic=False):
    start=stamp(day,at)
    rows=['BEGIN:VEVENT','UID:'+uid+'@simulation.invalid','DTSTAMP:20260101T000000Z',
          'CLASS:PRIVATE','SUMMARY:'+name,'DTSTART:'+start,'DURATION:PT'+str(duration)+'M']
    if periodic:rows.append('RRULE:FREQ=WEEKLY;COUNT=4')
    if original:rows.append('RECURRENCE-ID:'+stamp(day,original))
    if place:rows.append('LOCATION:'+place)
    rows.append('END:VEVENT')
    return rows

def emit(key,state,doc,destination):
    lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//StarDiveBench//Offline snapshot//ZH']
    if key=='PA015':
        changed=state['override']
        first=min(doc['sources'].values(),key=lambda row:row[0])
        uid='PA015-'+state['uid']
        # Four simulated April instances. The override changes one occurrence only.
        series_start=(datetime.fromisoformat(first[0])-timedelta(days=7)).date().isoformat()
        lines+=event(uid,series_start,first[1],first[2],'周例行复盘',periodic=True)
        source=next(row for row in doc['sources'].values() if row[0]==changed['date'])
        lines+=event(uid,changed['date'],changed['time'],changed['duration'],'周例行复盘',original=source[1])
    elif key=='PA017':
        for movement in state['holds']:
            item=movement['kind']
            lines+=event('PA017-'+item,state['date'],movement['start'],movement['minutes'],doc['sources'][item][0],movement['place'])
    else:
        raise ValueError('该任务没有日历输出')
    lines.append('END:VCALENDAR')
    if any(len(s.encode('utf8'))>75 or '\n' in s or '\r' in s for s in lines):raise ValueError('事件字段长度超限')
    (destination/'preview.ics').write_bytes(('\r\n'.join(lines)+'\r\n').encode('utf-8'))
