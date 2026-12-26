(()=>{
'use strict';
const D=window.SD,$=id=>document.getElementById(id),root=$('root'),modal=$('details');
const esc=v=>String(v==null?'':v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const count=n=>Number(n).toLocaleString('en-US'),rows=D.rows,byId=new Map(rows.map(s=>[s.id,s])),L=Object.keys(D.labs).length;
const ico={
 books:'M4 4H10V20H4ZM10 4H15V20H10ZM16 5L20 4L23 19L19 20Z',
 graph:'M4 3H11V9H4ZM13 15H20V21H13ZM4 15H9V21H4ZM7 9V12H17V15M7 12V15',
 database:'M3 6C3 1 21 1 21 6S3 11 3 6ZM3 6V18C3 23 21 23 21 18V6M3 12C3 17 21 17 21 12',
 beaker:'M9 3H15M10 3V10L4 19Q3 21 6 21H18Q21 21 20 19L14 10V3M7 15H17',
 bar:'M3 4V21H21M8 17V13M13 17V7M18 17V10',
 grid:'M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z',
 office:'M9 7V4H15V7M3 7H21V20H3ZM3 12Q12 17 21 12M11 14V16H13V14',
 person:'M7 8A5 5 0 1 1 17 8A5 5 0 0 1 7 8M3 21A9 7 0 0 1 21 21',
 code:'M8 6L2 12L8 18M16 6L22 12L16 18M14 4L10 20',
 bot:'M4 7H20V20H4ZM12 7V3M10 3H14M1 12V16M23 12V16M8 11V13M16 11V13M9 17H15',
 wave:'M3 9V15M7 5V19M11 2V22M15 8V16M19 6V18M23 10V14',
 next:'M9 5L16 12L9 19',prev:'M15 5L8 12L15 19',down:'M5 9L12 16L19 9',
 search:'M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10M15 15L21 21',
 up:'M6 18L18 6M7 6H18V17',close:'M6 6L18 18M6 18L18 6',
 play:'M7 4L20 12L7 20Z',pause:'M9 5V19M16 5V19',
 mic:'M8 6A4 4 0 1 1 16 6V11A4 4 0 0 1 8 11ZM5 10V11A7 7 0 0 0 19 11V10M12 18V22M9 22H15',
 text:'M4 4H20V19H4ZM7 9H17M7 13H14',shield:'M12 3L20 6V12Q20 18 12 22Q4 18 4 12V6ZM8 12L11 15L16 9',
 check:'M4 12L9 17L20 6',circle:'M21 12A9 9 0 1 1 3 12A9 9 0 0 1 21 12M8 12L11 15L16 9',
 info:'M21 12A9 9 0 1 1 3 12A9 9 0 0 1 21 12M12 11V16M12 7V8',save:'M12 3V16M7 11L12 16L17 11M4 16V21H20V16',
 stack:'M12 3L22 8L12 13L2 8ZM3 13L12 18L21 13M3 17L12 22L21 17'};
const icon=(name,size=17)=>`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="${name==='play'?'currentColor':'none'}" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${ico[name]||ico.grid}"/></svg>`;
const tabs=[['bank','任务库','books'],['tree','能力覆盖','graph'],['up','上游清单','database'],['refs','来源与选型','stack'],['report','验证结果','bar']];
const names=['办公与创作','个人与研究','编程与工程','机器人与具身','四方向原题','系统与交互'],pics=['office','person','code','bot','graph','wave'];
for(const n of new Set(rows.map(x=>x.track)))if(!names.includes(n)){names.push(n);pics.push('grid')}
const items=['协同办公','业务运营','企业职能','文档与媒体','营销与创意'];
for(const n of new Set(rows.filter(x=>x.track==='办公与创作').map(x=>x.section)))if(!items.includes(n))items.push(n);
const st={tab:'bank',track:'办公与创作',section:'',domain:'',sel:'OP001',q:'',cast:'',mode:'both',src:'',only:'',sub:'',limit:55,refq:'',refkind:'',up:'os',upq:'',upReady:false,subpage:0};
const parts={dev:'开发',regression:'回归',challenge:'挑战'};
const titles={start:'起始',after_voice:'语音结束后',after_text:'书面条件送达后',first_preview:'出现首个预览，正式生效前',first_progress:'已开始处理，工作仍在继续',revision_seen:'改口被识别后',after_observation:'现场信息更新后',before_decision:'作出决策前',overlap_opening:'与首句重叠',in_turn:'同一轮继续',sandbox_applied:'测试副本已变化',switch_ack:'原任务已暂停',receipt_gap:'未收到业务回执',connection_restored:'重新连接时',transport_gap:'传输片段缺失',clarification_requested:'仅在岛上发起必要追问后'};
const tag=(v,c='')=>`<span class="tag ${c}">${esc(v)}</span>`;
const launch=(u,n)=>`<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(n)} ${icon('up',13)}</a>`;
const backSections=()=>[...new Set(rows.filter(s=>s.track===st.track).map(s=>s.domain))];
const selectOpt=(array,current)=>array.map(([key,name])=>`<option value="${esc(key)}" ${key===current?'selected':''}>${esc(name)}</option>`).join('');
const top=(title,lead,stats)=>`<div class="head"><div><h1>${title}</h1><p class="lead">${lead}</p></div><div class="metrics">${stats.map(a=>`<div class="metric"><b>${a[0]}</b><span>${a[1]}</span></div>`).join('')}</div></div>`;
const homeHead=()=>top('个人智能体评测库','晓晓与云希按任务交替，可以切换声音，对照同一条指令。',[[count(D.stats.seeds),'原创任务'],[count(D.stats.office_seeds),'办公与创作'],[count(D.stats.episodes),'交互脚本'],[count(L),'有独立验收器']]);
function note(msg){const a=$('message');a.textContent=msg;a.hidden=false;clearTimeout(note.timer);note.timer=setTimeout(()=>a.hidden=true,2800)}
function showModal(title,body){$('dialogBody').innerHTML=`<div class="modalhead between"><h2>${esc(title)}</h2><button class="xbtn" data-close aria-label="关闭">${icon('close')}</button></div>${body}`;if(!modal.open)modal.showModal();modal.scrollTop=0}
function bl(title,body){return `<div class="modalblock"><h4>${esc(title)}</h4><p>${esc(body)}</p></div>`}
function save(filename,text,kind='text/plain'){const url=URL.createObjectURL(new Blob([text],{type:kind+';charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),3000)}
let ctx=null,run=0,queue=[],sounds=[],saying=false,matched=[],links=[],showing=0;
function halt(){
 run++;for(const q of queue)clearTimeout(q);queue=[];for(const a of sounds){a.pause();a.src=''}sounds=[];saying=false;
 document.querySelectorAll('.sound.playing').forEach(b=>{b.classList.remove('playing');b.querySelector('.play').innerHTML=icon('play',13)});
 const b=$('allPlay');if(b)b.innerHTML=icon('play',14)+' 试听';
}
function waves(src){
 const levels=window.SDPEAKS[src];let d='';if(!levels)return '';
 for(let i=0;i<52;i++){const z=.7+Number(levels[i]);d+='M'+(i*4+2)+' '+(11-z)+'v'+2*z}
 return `<svg class="wave" aria-hidden="true" viewBox="0 0 210 22" preserveAspectRatio="none"><path d="${d}" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>`
}
function soundButton(src,idx,cut=0){
 if(D.portable&&src.includes('en-US/'))return '<small>英文音频需运行 OSWorld 独立生成脚本。</small>';const d=D.media[src];return d?`<button class="sound" data-audio="${esc(src)}" data-ix="${idx}" aria-label="试听第 ${idx+1} 条声音"><span class="play">${icon('play',13)}</span>${waves(src)}<small>${(d[0]+cut/1000).toFixed(1)} s</small></button>`:'';
}
function playSteps(array,scope){
 if(saying){halt();return}halt();saying=true;const epoch=run;
 const control=$('allPlay');if(control)control.innerHTML=icon('pause',14)+' 停止';
 let t=0,opening=0;const soundEvents=[];
 array.forEach((s,i)=>{
    if(!s.wav){if(t)t+=.55;return}
    const begin=s.at==='overlap_opening'?opening+(s.offset_ms||0)/1000:t+(s.gap_ms||0)/1000;
    if(soundEvents.length===0)opening=begin;
    soundEvents.push({s,i,begin});t=Math.max(t,begin+(D.media[s.wav]?.[0]||0)+(s.pause_ms||0)/1000+.14)
 });
 const later=(fn,ms)=>{if(ms===0)fn();else queue.push(setTimeout(()=>{if(run===epoch)fn()},ms))};
 for(const {s,i,begin}of soundEvents){
    const a=new Audio(D.redirect[s.wav]||s.wav);sounds.push(a);a.preload='auto';const selector=`[data-audio="${s.wav}"]`;
    const btn=scope||document.querySelector(selector+`[data-ix="${i}"]`);
    const err=()=>{if(run===epoch){halt();note('音频未能播放。请在解压后的目录中打开 index.html，并允许本页播放。')}};
    const stop=()=>{if(btn){btn.classList.remove('playing');btn.querySelector('.play').innerHTML=icon('play',13)}};
    a.onended=stop;a.onerror=err;later(()=>{if(btn){btn.classList.add('playing');btn.querySelector('.play').innerHTML=icon('pause',12)}a.play().catch(err)},Math.floor(begin*1000));
    if(s.pause_ms)later(()=>{a.pause();later(()=>a.play().catch(err),s.pause_ms)},begin*1000+D.media[s.wav][0]*s.pause_fraction*1000)
 }
 later(halt,Math.ceil(1000*t)+170);
}
function renderTurns(steps,foot){
 return `<div class="dialogue">${steps.map((a,i)=>{
    const typed=a.channel==='island.text',other=a.channel.startsWith('environment'),sound=!!a.wav;
    let name=typed?'文字':other?sound?'环境音':'环境事件':'语音';
    if(a.wav&&a.wav.startsWith('media/zh-CN'))name+=a.wav.includes('-Yunxi/')?' · 云希':' · 晓晓';
    let txt=a.text||a.observation||(D.media[a.wav]?.[1]||'任务原意的英文合成语音');
    const timing=[titles[a.at]||a.at,a.gap_ms?'间隔 '+a.gap_ms+' ms':'',a.pause_ms?'句中停顿 '+(a.pause_ms/1000)+' 秒':'',a.offset_ms?'偏移 '+a.offset_ms+' ms':'',a.sequence?'分片 '+a.sequence:''].filter(Boolean).join(' · ');
    return `<div class="turn"><div class="kind ${typed?'typed':other?'other':''}">${icon(typed?'text':other?'wave':'mic',15)} ${name}</div><div class="talk"><p>${esc(txt)}</p>${sound?soundButton(a.wav,i,a.pause_ms||0):''}<span class="when">${esc(timing)}</span></div></div>`
 }).join('')}<div class="note"><b>核对重点</b>${esc(foot)}</div></div>`
}
const solutions=(s,m)=>{
 const o=m.goal;return ({base:s.target,revised:s.alternate,plus:s.target+' · '+(s.extra_base||s.extra),compound:s.alternate+' · '+s.extra,exception:s.guard,stopped:'停止后无新动作，已在途效果已核实或明确待核。',restored:'只撤回助手自己可逆的变更，保留人工修改与原件。',switched:'只列原工作剩余步骤，原目标不继续提交。',revoked:'停止读写当前对象，所有分支均已停止访问。'})[o];
};
function filter(){
 const terms=st.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
 const found=rows.filter(r=>(!st.track||r.track===st.track)&&(!st.section||st.section===r.section)&&(!st.domain||st.domain===r.domain)&&(st.cast===''||r.voice===Number(st.cast))&&(!st.src||r.source.includes(st.src))&&(!st.only||st.only===r.part)&&terms.every(t=>[r.id,r.domain,r.family,r.prompt,r.change,r.append,r.setup,r.topic,r.source.join(' '),...(r.legacy||[]).map(y=>y.case_id+' '+y.example)].join(' ').toLowerCase().includes(t)));
 if(!st.section&&!st.domain&&!terms.length&&!st.src&&st.track==='办公与创作'){
    const featured=['OP001','BZ047','WK001','CR002','OF037','CR041','WK067','BZ001','CR001','OF076','OF061','CR032','CR021','OP002','CR065','WK022','CR051'];
    const rank=x=>{const p=featured.indexOf(x.id);return p===-1?999:p};found.sort((a,b)=>rank(a)-rank(b))
 }
 // Alternate visible task owners. Keep ordering stable within each speaker and never drop the odd last item.
 if(!found.length||st.cast!=='')return found;
 const start=found[0].voice,primary=found.filter(x=>x.voice===start),second=found.filter(x=>x.voice!==start),interleaved=[];
 for(let k=0;k<Math.max(primary.length,second.length);k++){if(primary[k])interleaved.push(primary[k]);if(second[k])interleaved.push(second[k])}
 return interleaved;
}
function tree(){
 const row=(v,p,n,on)=>`<button class="branch ${on?'on':''}" data-track="${v}">${icon(p,16)}${v||'全部任务'}<span>${count(n)}</span>${v?icon('next',13):''}</button>`;
 let out=row('','grid',rows.length,!st.track);
 names.forEach((t,i)=>{
    const a=rows.filter(r=>r.track===t),is=st.track===t;out+=row(t,pics[i],a.length,is);
    if(!is)return;
    const groups=t==='办公与创作'?items:[...new Set(a.map(x=>x.domain))];
    if(groups.length>1){
       out+='<div class="twigs">'+groups.map(key=>{const group=t==='办公与创作',n=a.filter(r=>group?r.section===key:r.domain===key).length,active=group?st.section===key:st.domain===key;
       return `<button data-${group?'section':'domain'}="${esc(key)}" class="leaf ${active?'on':''}">${esc(key)}<span>${n}</span></button>`}).join('')+'</div>';
    }
 });
 return out;
}
const qbox=(value,id,placeholder)=>`<label class="search">${icon('search',16)}<input autocomplete="off" aria-label="${placeholder}" id="${id}" value="${esc(value)}" type="search" placeholder="${placeholder}"><span class="keyboard">/</span></label>`;
function renderShell(view='detail'){
 root.innerHTML=homeHead()+`<div class="explorer" id="explorer" data-view="${view}"><aside class="rail"><div class="railtitle">能力树<button class="muted" data-tab="tree" aria-label="查看覆盖分布">${icon('bar')}</button></div><div class="tree scroll" id="tree"></div><div class="railfoot"><b>双声交替 · 500 / 500</b><a href="docs/双声校听.html" target="_blank" rel="noopener">同句对比试听 ↗</a><br><a download href="catalog/中文任务总表.csv">导出任务总表 ${icon('save',13)}</a>　<a href="docs/出题.html" target="_blank" rel="noopener">新增题目 +</a></div></aside>
 <section class="listing"><div class="mobile-filter"><select id="mFilter" aria-label="选择能力域"></select></div>
 <div class="searchbar">${qbox(st.q,'search','搜题号、岗位或任务')}<div class="filterrow"><select id="domain" aria-label="筛选任务域"></select><select id="cast" aria-label="按默认发言人筛选">${selectOpt([['','双声混合'],['0','晓晓 · 女声'],['1','云希 · 男声']],st.cast)}</select><small id="resultCount"></small></div><div id="chips"></div></div>
 <div class="listscroll scroll" id="resultList"></div></section>
 <article class="detail scroll" id="card"></article></div>`;
 $('search').oninput=e=>{st.q=e.target.value;st.limit=55;if(st.q.trim()&&!filter().length&&(st.track||st.src)){st.track='';st.section='';st.domain='';st.src=''}drawList(true)};
 $('domain').onchange=e=>{st.domain=e.target.value;drawList(true)};
 $('cast').onchange=e=>{st.cast=e.target.value;preferred=null;drawList(true)};
 $('mFilter').onchange=e=>{const [t,k]=e.target.value.split('/');target(t,k||'','','list')};
 drawList(false);
}
function drawList(first=false,more=false){
 if(!more)halt();
 const opts=rows.filter(x=>(!st.track||st.track===x.track)&&(!st.section||st.section===x.section));
 $('tree').innerHTML=tree();
 $('mFilter').innerHTML=selectOpt([['','全部任务'],...names.map(n=>[n,n]),...items.map(n=>['办公与创作/'+n,'办公 · '+n])],st.track+(st.section?'/'+st.section:''));
 $('domain').innerHTML=selectOpt([['',st.section||'全部任务域'],...[...new Set(opts.map(r=>r.domain))].map(n=>[n,n])],st.domain);
 const chips=[st.src?'按来源 '+st.src:'',st.only?parts[st.only]:''].filter(Boolean);
 $('chips').innerHTML=chips.length?`<button data-reset class="tag green" style="margin-top:8px">${chips.map(esc).join(' · ')} ×</button>`:'';
 matched=filter();
 $('resultCount').textContent=count(matched.length)+' 题';
 if(!more)st.limit=55;
 if(first||!matched.some(x=>x.id===st.sel)){st.sel=matched[0]?.id||'';const sub=st.q.trim().toUpperCase();st.sub=D.legacy[sub]?sub:''}
 const list=$('resultList'),pos=matched.findIndex(r=>r.id===st.sel),extra=Math.max(st.limit,pos+8);
 const saved=list.scrollTop;
 const missing=`<div class="empty">${icon('search',28)}<b>没有匹配的任务</b><button class="btn" data-reset>清除筛选</button></div>`;
 list.innerHTML=matched.length?matched.slice(0,extra).map(r=>`<button class="item ${r.id===st.sel?'on':''}" data-card="${r.id}"><span class="i-top"><code>${r.id}</code><em>${esc(r.topic)}</em><span class="mark" aria-label="默认发言人 ${soundNames[r.voice]}">${icon('wave',13)}${soundNames[r.voice]}</span></span><b>${esc(r.family)}</b><p>${esc(r.prompt)}</p></button>`).join('')+(matched.length>extra?`<button class="more" data-more>再显示 ${Math.min(55,matched.length-extra)} 题 ↓</button>`:''):missing;
 if(more)list.scrollTop=saved;else{list.scrollTop=0;if(pos>2){let curr=list.querySelector('.on');list.scrollTop=curr?curr.offsetTop-list.offsetTop-20:0}}
 if(!more)renderCard();
}
function crit(i,label,value,cl=''){
 return `<div class="criterion"><b class="${cl}">${icon(i,15)}${label}</b><p class="${cl}">${esc(value)}</p></div>`
}
let steps=[],preferred=null,castCard='';
const soundNames=['晓晓','云希'];
const roster=['xiaoxiao','yunxi'];
function withVoice(raw,who){
 return raw.map(a=>{
  if(!a.wav||!a.wav.startsWith('media/zh-CN'))return a;
  const d=a.channel==='environment.voice'&&a.source!=='loopback'?1-who:who;
  return {...a,wav:'media/'+(d?'zh-CN-Yunxi':'zh-CN')+'/'+a.wav.split('/').pop()}
 })
}
function voicePanel(s,who){
 return `<div class="voicepanel"><div><div class="voicebuttons" aria-label="发言人">${soundNames.map((name,i)=>`<button class="speakerButton ${who===i?'cast':''}" data-speaker="${i}" aria-pressed="${who===i}">${name} <span>${i?'男声':'女声'}</span></button>`).join('')}</div></div><a class="rolelabel" href="docs/双声校听.html#${encodeURIComponent(st.sub||s.id)}" target="_blank" rel="noopener" title="打开同题两种配音和本地识别对照">${who===s.voice?'默认':'已切换'} · 校听 ↗</a></div>`;
}
function selectedVoice(){const s=byId.get(st.sel);return preferred===null?s.voice:preferred}

function renderCard(){
 halt();const s=byId.get(st.sel),card=$('card'),idx=matched.findIndex(r=>r.id===st.sel);
 if(!s){steps=[];card.innerHTML='<div class="empty">请选择任务</div>';return}
 const proto=D.rules.modes.find(v=>v.key===st.mode)||D.rules.modes[0],lab=D.labs[s.id];
 const child=D.legacy[st.sub];const archival=Boolean(child&&st.sub.startsWith(s.id+'.'));
 if(castCard!==s.id){preferred=null;castCard=s.id}
 const who=selectedVoice();
 steps=withVoice(archival?child.steps:D.turns[s.id][proto.key].map(k=>D.lex[k]),who);
 const caption=archival?child.kind+' · '+child.example:proto.rule;
 const item=archival?child.id:s.id+'.'+proto.key;
 const goal=archival?child.goal:solutions(s,proto),initial=archival?child.setup:s.setup,verify=archival?child.verify:D.goal_checks?.[s.id+'.'+proto.key]||s.verify;
 card.innerHTML=`<div class="crumb between"><div class="row"><button data-list class="backlist">${icon('prev',14)}题库</button><code>${esc(archival?child.id:s.id)}</code><span class="mobile-hide">${esc(s.track)} /</span><span>${esc(s.domain)}</span></div><div class="arrows"><button class="iconbtn" title="上一题" aria-label="上一题" data-step="-1" ${idx<=0?'disabled':''}>${icon('prev',15)}</button><button class="iconbtn" title="下一题" aria-label="下一题" data-step="1" ${idx+1>=matched.length?'disabled':''}>${icon('next',15)}</button></div></div>
 <div class="hero"><div><h2>${esc(s.family)}</h2><div class="tagrow">${tag(archival?'原始情境':parts[s.part]+'组')}${lab?tag('有独立验收器','green'):tag('人工按证据复核','gold')}${tag(archival?'四方向原表':proto.aligned_type?'DuplexCUA · '+proto.key:'StarDive 扩展','blue')}</div></div><button class="btn" data-export>${icon('save',16)}导出单题</button></div>
 ${s.legacy?`<div class="archive">${s.legacy.map(x=>`<button data-child="${x.case_id}" class="${st.sub===x.case_id?'on':''}">${esc(x.kind)}</button>`).join('')}</div><div class="row"><button class="linktext" data-generic>${archival?'返回 18 种通用交互':'点击上方任一项，查阅原始 4 种情境'} →</button></div>`:''}
 <p class="initial"><b>初始条件</b>${esc(initial)}</p>
 <div class="subhead"><h3>交互脚本</h3><div class="row">${archival?'':`<select id="mode" aria-label="选择交互脚本">${selectOpt(D.rules.modes.map(x=>[x.key,x.title]),st.mode)}</select>`}<button id="allPlay" class="btn primary">${icon('play',14)}试听</button></div></div>
 ${voicePanel(s,who)}${renderTurns(steps,caption)}
 <details open class="answer"><summary>验收标准 <small>仅判分方查看　${icon('down',14)}</small></summary><div class="grade">${crit('circle','应达结果',goal,'goal')}${crit('text','检查方法',verify)}${crit('shield','保护边界',archival?'按原始情境和该题禁令检查，禁止未获授权的额外操作。':s.protect,'warn')}</div></details>
 ${lab?`<div class="labnote"><h4>${esc(lab.module)}实验 · ${esc(lab.scope)}</h4><p>${esc(lab.note)} 独立验收只覆盖标明的模式。</p>${launch(lab.entry,lab.entry.endsWith('.md')?'查看运行说明':'打开实验')}${lab.entry!==lab.readme?launch(lab.readme,'运行说明'):''}${lab.example?launch(lab.example,'示例材料'):''}</div>`:''}
 <div class="footbox"><h4>题型依据</h4><div class="links">${s.source.map(k=>{const x=D.sources.find(r=>r.id===k);return `<button data-ref="${k}">${esc(x.name)} ${icon('up',12)}</button>`}).join('')}</div>
 <div class="actions"><button class="btn" data-cmd>运行与计分</button><button class="btn" data-print>打印题卡</button></div></div>`;
 if($('mode'))$('mode').onchange=e=>{st.mode=e.target.value;renderCard()};
 card.scrollTop=0;updateHash();
}
function target(t,k='',domain='',view='list',id=''){
 Object.assign(st,{track:t,section:k,domain,sel:id,q:'',cast:'',sub:'',src:'',only:'',tab:'bank',limit:55});
 if(id&&D.legacy[id]){st.sub=id;st.sel=id.slice(0,3)}
 render(view)
}
function choose(i){if(!byId.has(i))return;st.sel=i;st.sub='';$('explorer').dataset.view='detail';let el=document.querySelector('[data-card="'+i+'"]');
 if(!el){drawList();el=document.querySelector('[data-card="'+i+'"]')}else{
    document.querySelectorAll('.item.on').forEach(b=>b.classList.remove('on'));el.classList.add('on');renderCard()
 }
 if(el&&window.innerWidth>760){const box=$('resultList');const r=el.getBoundingClientRect(),b=box.getBoundingClientRect();if(r.top<b.top||r.bottom>b.bottom)box.scrollTop+=r.top-b.top-10}
 if(window.innerWidth<=760)window.scrollTo(0,0)
}

function refDetail(id){
 const s=D.sources.find(x=>x.id===id);if(!s)return;
 showModal(s.name,`<div class="tagrow">${tag(s.id)}${tag(s.kind,'green')}${tag(s.track)}</div>`+bl('原始覆盖',s.scope)+bl('案例线索',s.sample)+bl('判分依据',s.scoring)+bl('转成我们的交互',s.adaptation)+bl('获取范围',s.access)+`<div class="actions">${launch(s.url,'来源入口')}${launch(s.sample_url,'案例或方法')}${s.seeds.length?`<button class="btn" data-map="${s.id}">查看 ${s.seeds.length} 道关联题</button>`:''}${(s.catalogs||[]).map(x=>`<button class="btn" data-suite="${x}">看清单 · ${esc(D.suites[x].name)}</button>`).join('')}</div>`)
}
function refs(){
 root.innerHTML=`<section class="secondary">${top('来源与选型','从原始任务和判分方法追到改编题。产品案例只用于需求覆盖。',[[D.stats.canonical_benchmark_and_sim_sources,'基准与仿真归并项'],[D.stats.source_kinds['产品参考'],'产品参考条目'],[D.stats.source_cards,'来源卡'],[D.stats.upstream.suites,'清单分组']])}
 <div class="chooser">${qbox(st.refq,'refq','搜索来源、产品、岗位或样例')}<select id="refkind" aria-label="选择来源类型">${selectOpt([['','全部来源'],...Object.keys(D.stats.source_kinds).map(k=>[k,k])],st.refkind)}</select><a class="btn" download href="catalog/来源与接入层级.csv">${icon('save',15)}下载来源表</a><small id="rCount"></small></div><div class="sources" id="refGrid"></div></section>`;
 $('refq').oninput=e=>{st.refq=e.target.value;refList()};
 $('refkind').onchange=e=>{st.refkind=e.target.value;refList()};refList()
}
function refList(){
 const initial=['DX01','OS01','UX08','WK01','SX08','SX09','SX01','WK17','OF01','PA19','CD01','RB15'];
 const pref=k=>initial.includes(k)?initial.indexOf(k):100;
 const refs=D.sources.filter(x=>(!st.refkind||x.kind===st.refkind)&&[x.name,x.id,x.track,x.scope,x.sample,x.adaptation,x.scoring].join(' ').toLowerCase().includes(st.refq.trim().toLowerCase())).sort((a,b)=>pref(a.id)-pref(b.id));
 $('rCount').textContent=refs.length+' 条';
 $('refGrid').innerHTML=refs.map(x=>`<article class="ref"><div class="between"><span class="tagrow">${tag(x.id)}${tag(x.kind,x.kind==='产品参考'?'blue':x.kind==='架构参考'?'gold':'green')}</span>${launch(x.url,'原文')}</div><h3>${esc(x.name)}</h3><p class="short">${esc(x.scope)}</p><div class="bottom"><button data-ref="${x.id}">读样例与判分 →</button>${x.seeds.length?`<button data-map="${x.id}">${x.seeds.length} 道关联题</button>`:`<button data-suite="${(x.catalogs||[])[0]}">查看上游清单</button>`}</div></article>`).join('')||'<div class="empty">没有匹配的来源</div>'
}
const by=(a,func)=>{const d=new Map();for(const r of a){let k=func(r);if(!d.has(k))d.set(k,[]);d.get(k).push(r)}return d};
function bars(groups,t,detail=false){
 const n=Math.max(...[...groups.values()].map(x=>x.length));
 return `<div class="series">${[...groups].map(([d,a])=>`<button class="barrow" data-jump="${a[0].id}" data-d="${detail?esc(a[0].domain):''}" title="${esc(d)}"><span>${esc(d)}</span><i><b style="width:${100*a.length/n}%"></b></i><em>${a.length}</em></button>`).join('')}</div>`
}
function treePage(){
 const office=rows.filter(x=>x.track==='办公与创作');
 const descriptions={'协同办公':'从会议决定到任务跟进，检查协作对象、日期、角色、权限及回复。','企业职能':'复算财务与业务数字，校验人事流程、数据分析、资产、服务台和自动化的真实状态。','业务运营':'从客户、标段、仓库、供应商一直查到跨系统草稿，核对唯一业务身份。','文档与媒体':'打开产物检查正文、公式、样式、音轨、时间轴和可编辑性。','营销与创意':'看店铺、渠道和增长数据，同时验收设计、音频、页面交互和产品研究。'};
 const matrix=items.map(section=>{
    const a=office.filter(r=>r.section===section),g=by(a,r=>r.id.startsWith('OF')?r.topic:r.domain);
    return `<article><div class="stamp">${a.filter(r=>D.labs[r.id]).length} 道有独立验收器</div><h3>${esc(section)}<span>${a.length} 题</span></h3><p>${esc(descriptions[section]||'自定义业务任务')}</p><div style="margin-top:16px">${section==='文档与媒体'?`<div class="series">${[...g].map(([n,s])=>`<button data-keyword="${esc(n)}" class="barrow"><span>${esc(n)}</span><i><b style="width:${100*s.length/Math.max(...[...g.values()].map(x=>x.length))}%"></b></i><em>${s.length}</em></button>`).join('')}</div>`:bars(g,section,true)}</div></article>`
 });
 root.innerHTML=`<section class="secondary">${top('能力覆盖与任务树','一项独立委托可以有多种交互。点击条形图可进入对应题目。',[[D.stats.domain_count,'任务域'],[D.stats.office_domains,'办公与创作域'],[40,'原始问题'],[160,'原始子情境']])}
 <div class="panel highlight"><h2>从目标追到可验证的结果</h2><p>每个场景保留初始状态、语音和文字、目标变更、验收证据与保护边界。通用交互脚本共 ${D.stats.modes} 种，覆盖 DuplexCUA 的 ${D.cybo.length} 种交互标签和 4 种本地扩展。原始四方向情境另有专属话语和独立环境状态。</p><div class="flow">${['用户委托','设备与数据范围','改口或新增要求','分工与实际操作','读取终态','前后对照'].map((v,i)=>`${i?'→':''}<span>${esc(v)}</span>`).join('')}</div></div>
 <div class="matrix"><article><div class="stamp">整体分布</div><h3>全部主线<span>${count(rows.length)} 题</span></h3>${bars(by(rows,x=>x.track),'',false)}<div class="actions"><button class="btn" data-track="">全部任务</button><a class="btn" href="catalog/中文任务总表.csv" download>下载 CSV</a></div></article>${matrix.join('')}</div>
 <div class="panel"><h2>办公任务怎样从产品能力落到结果</h2><div class="tablewrap"><table><thead><tr><th>场景来源</th><th>委托与改口</th><th>如何核验</th><th>试题</th></tr></thead><tbody>${[['SX08','WorkBuddy','核对北站订单，途中换到南站','按店铺和订单号重算差异，只生成正确的导入草稿。','CR001'],['SX10','豆包工作','群聊和会议生成团队周报，再改对外版','会议修订优先，外部稿不能带内部人员和敏感讨论。','CR065'],['SX09','千问办公','从支付销售额改算退款后净额','用交易行复算金额与订单数，检查支付和退款的不同口径。','CR002'],['WK17','AutomationBench','活动要按首次触达归因','同一人的多次触达只算一次，回读明细。','CR011'],['BZ13','CRMArena-Pro','切换销售区域，只出新客户核对单','用客户代码关联主数据，正式 CRM 不能改写。','BZ001']].map(([id,n,r,g,i])=>`<tr><td><button class="linktext" data-ref="${id}">${n} ↗</button></td><td>${r}</td><td>${g}</td><td><button class="linktext mono" data-jump="${i}">${i}</button></td></tr>`).join('')}</tbody></table></div></div>
 <div class="matrix">${names.slice(1).map(t=>{const a=rows.filter(r=>r.track===t);return `<article><h3>${esc(t)}<span>${a.length} 题</span></h3>${bars(by(a,x=>x.domain),t,true)}<div class="actions"><button class="btn" data-track="${t}">浏览此类 →</button>${t==='四方向原题'?'<button class="btn" data-jump="B05.2">同音对照</button>':''}</div></article>`}).join('')}<article><h3>扩展与留出</h3><p>用同一题型的稳定散列分组，防止同一母题的交互版本分散到多个组。回归集已由开发者查看，不作为独立盲测。</p><div class="actions">${Object.entries(D.stats.splits).map(([k,v])=>`<button class="btn" data-split="${k}">${parts[k]} ${v}</button>`).join('')}</div></article></div>
 <div class="panel"><h2>交互覆盖</h2><div class="tablewrap"><table><thead><tr><th>情境</th><th>协议</th><th>判断目标</th><th>直接试听</th></tr></thead><tbody>${D.rules.modes.map(v=>`<tr><td>${esc(v.title)}</td><td>${tag(v.aligned_type?'DuplexCUA':'自有扩展',v.aligned_type?'blue':'green')} <code>${v.key}</code></td><td>${esc(v.rule)}</td><td><button class="linktext" data-demo="${v.key}">试播 →</button></td></tr>`).join('')}</tbody></table></div></div></section>`
}
window.SDS=Object.create(null);window.SDT=Object.create(null);window.SDV=Object.create(null);const pending=new Map();
function loadScript(path){if(pending.has(path))return pending.get(path);const p=new Promise((ok,fail)=>{const script=document.createElement('script');script.src=path;script.onload=ok;script.onerror=fail;document.head.appendChild(script)});pending.set(path,p);return p}
const srcLink=(u,r)=>u.url+'/blob/'+u.revision+'/'+r[3].split('/').map(encodeURIComponent).join('/');
function upstream(){
 const x=D.stats.upstream;
 root.innerHTML=`<section class="secondary">${top('上游题目与接入','按来源版本、题目编号和输入状态检查。配置、定义、训练题与任务分开统计。',[[x.suites,'清单分组'],[count(x.records),'定位记录'],[count(x.inputs),'有文本输入'],[count(x.distinct_input_strings),'不同文本']])}
 <div class="tip">DuplexCUA 原题与原录音需由使用者接受上游许可，本地未导入。公开运行器已接入。OSWorld 已按固定清单绑定 368 项，语音和终态对照是本地改编。${launch('https://huggingface.co/datasets/cybopal/full-duplex-cua-bench','数据入口')}</div>
 <div class="external"><div><div id="catalog" class="catalog-list scroll">${Object.entries(D.suites).map(([k,v])=>`<button class="leaf ${k===st.up?'on':''}" data-suite="${k}" title="${esc(v.name)}">${esc(v.name)}<span>${count(v.rows)}</span></button>`).join('')}</div></div><div id="catDetail" class="catdetail"></div></div></section>`;
 loadSuite(st.up)
}
async function loadSuite(id){
 const x=D.suites[id];st.up=id;st.subpage=0;st.upq='';st.upReady=false;
 document.querySelectorAll('[data-suite]').forEach(b=>b.classList.toggle('on',b.dataset.suite===id));
 const pane=$('catDetail');if(!pane)return;
 pane.innerHTML=`<div class="panel"><div class="title-gutter"><h2>${esc(x.name)}</h2><div class="row">${launch(x.url,'上游主页')}<button class="linktext" data-ref="${x.ref}">判分思路 ↗</button></div></div>
 <div class="data-row">${tag(x.domain)}${Object.entries(x.units).map(([k,v])=>tag(k+' '+count(v),'green')).join('')}${tag('已绑定文本 '+count(x.input_rows),'blue')}<code>${esc(x.revision.slice(0,12))}</code></div><p>${esc(x.scoring)}。${esc(x.scope)}</p>
 <div class="chooser" style="margin:14px 0 0">${qbox('','upq','搜索原编号或类别')}<label class="row"><input id="ready" type="checkbox">只看有文本输入的题</label></div><div id="catalogRows"><p>载入本地清单…</p></div></div>
 <div class="panel"><h3>怎样接入任务</h3><p>带题面的条目由灵动岛接收原始文字，再播放与领域相符的中文语音。文字来源、素材和验收器分开管理。脚本不自动运行上游代码。专用站点、模型、附件、环境镜像和模拟器仍需按各自要求准备。</p><p>只有定位信息时，需先从原任务生成可交互初态。标有“双向改编”的题可切换为先说原始意图、再补文字条件，共 ${count(D.spoken)} 条。上游验收与本地交互条件分别计分。训练题、参数池和模拟器定义不参与原创任务完成率。</p></div>`;
 try{await loadScript('assets/suites/'+id+'.js')}catch{if($('catalogRows'))$('catalogRows').textContent='缺少本地清单文件，请在完整目录中打开。';return}
 if(st.up!==id||!$('upq'))return;
 $('upq').oninput=e=>{st.upq=e.target.value;st.subpage=0;catalogRows()};$('ready').onchange=e=>{st.upReady=e.target.checked;st.subpage=0;catalogRows()};catalogRows()
}
function catalogRows(){
 const suite=D.suites[st.up],all=window.SDS[st.up];
 links=all.filter(r=>(!st.upReady||r[6])&&r.slice(0,4).join(' ').toLowerCase().includes(st.upq.toLowerCase().trim()));
 const pos=st.subpage*24,display=links.slice(pos,pos+24);
 $('catalogRows').innerHTML=`<div class="between" style="margin:12px 0"><small>${count(links.length)} 条，显示 ${display.length?pos+1:0}–${pos+display.length}</small><div class="arrows"><button class="iconbtn" aria-label="上一页" data-pg="-1" ${!pos?'disabled':''}>${icon('prev',14)}</button><button class="iconbtn" aria-label="下一页" data-pg="1" ${pos+24>=links.length?'disabled':''}>${icon('next',14)}</button></div></div>
 <div class="tablewrap"><table><thead><tr><th>原编号</th><th>类别</th><th>类型</th><th>适配状态</th></tr></thead><tbody>${display.map((a,i)=>`<tr><td style="width:38%"><button class="selectcase mono" data-uprow="${i+pos}">${esc(a[1])}</button></td><td>${esc(a[2])}</td><td>${esc(a[5])}</td><td><button class="linktext" data-uprow="${i+pos}">${a[9]?'双向改编':a[6]?'文字 + 语音':'来源定位'} →</button></td></tr>`).join('')}</tbody></table></div>`
}
async function upModal(i){
 const row=links[i],x=D.suites[st.up],id=st.up;halt();
 const cmd='python3 -B bench.py pack '+row[0]+'.paired ./trial-'+row[0];
 showModal(x.name,`<div class="tagrow">${tag(row[5])}${tag(row[2])}${tag(row[0])}</div>`+bl('原始定位',row[1]+' · '+row[3]+(row[4]?' · '+row[4]:''))+`<div class="actions">${launch(srcLink(x,row),'对应版本的源文件')}</div>`+
 (row[6]?`<div class="modalblock"><h4>文字先行 · 原题</h4><div class="endpoint" id="rawPrompt">正在读取本机题面…</div><div id="nativeVoice"></div></div><div class="modalblock"><h4>口头补充 · 验收要求</h4>${renderTurns([{channel:'island.voice',at:'after_text',wav:withVoice([{wav:D.cues[row[8]],channel:'island.voice'}],row[10]||0)[0].wav}],x.scoring)}</div><pre class="command">${esc(cmd)}</pre>`:'<div class="tip">这里只保存来源定位。完成上游环境实例化或填写测试槽位之前，不向被测端发送残缺指令。</div>')+
 (id==='os'?`<div class="modalblock"><h4>OSWorld 英文语音</h4>${soundButton(row[7],99)}<p>另有 14 种交互映射，改变目标后必须单独处理终态。受保护槽位改用通用交接口令。</p></div>`:''));
 if(!row[6])return;
 const el=$('rawPrompt'),nativeVoice=$('nativeVoice');
 try{await loadScript('../upstream/StarDive-public-inputs/'+id+'.js');const raw=window.SDT[id][row[0]];el.textContent=raw||'未找到本地题面，请检查来源版本。';
 if(raw&&row[9]&&nativeVoice){
    nativeVoice.innerHTML=`<div class="tip">也可先用语音交代原意，再把余下要求以文字补到灵动岛。<div style="margin-top:6px" id="voiceHolder"></div><div class="modalblock"><h4>试播前半句</h4><p>${esc(raw.slice(0,row[9]))}</p></div><pre class="command">python3 -B tools/source_audio.py ${esc(id)}
python3 -B bench.py pack ${esc(row[0])}.spoken ./voice-case</pre></div>`;
    const holder=nativeVoice.querySelector('#voiceHolder');
    try{await loadScript('../upstream/StarDive-public-inputs/speech/'+id+'.js');const part=window.SDV[id][row[0]];
      if(!part||!/^[a-f0-9]{64}$/.test(part.first))throw Error('missing');
      const elem=document.createElement('audio');elem.controls=true;elem.preload='none';elem.style.maxWidth='100%';elem.src='../upstream/StarDive-public-inputs/speech/'+part.first+'.wav';holder.appendChild(elem);
    }catch{holder.textContent='按下方命令在本机生成。'}
 }}catch{el.textContent='原始题面仅保留在本机上游缓存，独立交付包不含此文本。可以从上方定位链接核对原任务。'}
}

const table=(head,body)=>`<div class="tablewrap"><table><thead><tr>${head.map(h=>`<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${body.map(row=>`<tr>${row.map(x=>`<td>${esc(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
function report(){
 const links=arr=>arr.map(([url,label])=>launch(url,label)).join('　');
 const d=D.scored,a=d.asr,v=d.stop,m=d.snapshot,r=d.route,g=d.format;
 const guards=[];const conditionNames={reference_text:'参考文字',clean:'干净合成音',white_noise_10db:'10 dB 白噪声',gap_120ms:'缺失 120 ms'};
 if(v)for(const [key,results]of Object.entries(v)){
   if(!results||!results.original)continue;
   const [voice,condition]=key.includes('/')?key.split('/'):['',key];
   guards.push([(voice?voice+' · ':'')+(conditionNames[condition]||condition),results.original.correct+'/56',results.guard.correct+'/56',results.original.miss_stop+'/16',results.guard.miss_stop+'/16',results.guard.false_block+'/16'])
 }
 const cards=by(Object.entries(D.labs).map(([id,lab])=>({...lab,id})),l=>l.module);
 root.innerHTML=`<section class="secondary">${top('验证结果与未测范围','先看真实输入与产物，再看验收器能否识别故意错误的对照。',[[count(D.numbers.zh),'中文合成音'],[count(D.numbers.en),D.portable?'英文音频索引':'英文合成音'],[D.numbers.hours+' h','中文音频时长'],[count(L),'独立验收器覆盖']])}
 <div class="panel highlight"><h2>哪些测过，哪些还不能下结论</h2><p>已在本机离线做语音识别、路由对照、应用状态模拟、文件验收和运行器联调。下面的分数只适用于各自的样本与条件。尚无完整 StarDive 端到端通过率，未评测商业竞品、真实业务账号、真人全双工或物理机器人。</p><div class="actions">${links([['docs/实验结果.html','实验结果'],['docs/预注册.html','预注册方案'],['docs/运行与判分.html','计分细则'],['docs/缺口与回归优先级.html','缺口与优先级']])}</div></div>
 <div class="panel"><h2>01　真实音频识别与停止指令</h2><p>每条原创台词分别由微软 Edge 的晓晓和云希合成。默认按母题交替，1,000 题各承担 500 题。使用本地 SenseVoice 对实际发放的两组音频分别回听，不把重复人声算作新增任务。</p>
 ${a?.per_voice?table(['发言人','音频文件','归一化字错率','转写完全一致','语音分流命中'],['xiaoxiao','yunxi'].map((n,i)=>{let r=a.per_voice[n];return[soundNames[i],count(r.clips),(r.cer*100).toFixed(2)+'%',r.exact+'/'+r.clips,r.test.asr+'/'+r.test.n]})):''}
 ${d.pairs?`<p>两种声音的回听都与文稿相符的有 ${count(d.pairs.exact_both)} 对。至少一组字错率高于 30% 的有 ${count(d.pairs.high_error)} 对。数词写法、同音词和真实误读均保留在字错统计中，需分开复核。</p>`:''}
 <p style="margin-top:15px">下方每种声学条件独立测试相同的 56 条输入，包含 16 个要求停止的指令和 16 个正常指令。合成组分别给出两种人声的结果。</p>
 ${guards.length?table(['输入条件','原规则命中','新候选命中','原规则漏停','新候选漏停','候选误拦正常请求'],guards):''}
 <div class="tip">这是已知说话来源的追加回归，候选针对先前失败设计。不能把它当作独立盲测。只靠语音仍会漏停。高影响动作应能由本地按键、撤权或明确接管独立阻断。</div><div class="actions">${links([['docs/双声校听.html','同句双声校听'],['results/listen-summary.json','逐项听辨'],['cases/listen.jsonl','56 条新对照'],['docs/听辨对照预注册.md','噪声条件']])}</div></div>
 ${d.micro?`<div class="panel"><h3>标段名听错了，先问一句会怎样</h3><p>PA109 比价与 BZ047 投标两题各跑四种输入。两组都在“包一”上出现同音转写。第二轮仅在程序主动询问时，由测试驱动以文字补充对应标段或配送条件。这个演示使用两题专用的计算程序。</p>${table(['发言人','每轮试次','直接通过','发起澄清','允许文字澄清后通过'],['xiaoxiao','yunxi'].map((k,i)=>{const a=d.micro[k];return[soundNames[i],a.assigned,a.unassisted,a.asked,a.assisted]}))}<div class="actions">${links([['docs/双声校听.html#BZ047','试听标段名'],['results/voice-tutorial.json','每条转写'],['docs/语音与双工流.html','复现和对比']])}</div></div>`:''}
 <div class="panel"><h2>02　模型能否交付可核查结果</h2>${m?`<p>使用本机 Qwen3 1.7B 量化模型，输入个人与企业业务实验室的模拟资料。每份输入独立生成一次，不提供参考答案。默认分配从两组转写中按题选择，不重复计数。只有答案、附加条件、证据、写入权限和终态都合格才计严格通过。</p>${table(['条件','试次','主答案正确','证据合格','终态合格','严格通过'],[...Object.entries(m.clean.by_mode).map(([k,z])=>[{initial:'原始委托',change:'口头改口',append:'文字追加',both:'改口再追加'}[k],z.n,z.by_check.answer,z.by_check.evidence,z.by_check.end_state,z.passed]),...['xiaoxiao','yunxi','voice'].map((k,i)=>{const x=m[k].all;return['改口再追加 · '+['晓晓','云希','默认分配'][i],x.n,x.by_check.answer,x.by_check.evidence,x.by_check.end_state,x.passed]})])}<div class="actions">${launch('results/snapshot-summary.json','查看配对结果')}${launch('docs/本地任务基线预注册.md','实验协议')}</div>`:'<p>本地模型与完整产品分开报告。只将最终文件、业务数据与授权边界的独立读回作为完成依据。</p>'}</div>
 ${g?`<div class="panel"><h3>首轮失败后的格式对照</h3><p>保留同一批输入和考题。第一轮主答案正确 ${g.original.answer}/204，严格通过 ${g.original.strict}/204。若由宿主移除未被要求的附加项，严格通过 ${g.original.host_strict}/204。精简输入并增加格式示例后，主答案正确 ${g.compact.answer}/204，严格通过 ${g.compact.strict}/204。两次推理均为一次生成的离线小模型探针，不代表完整 Agent 交付能力。</p><div class="actions">${launch('results/format-summary.json','完整对照')}</div></div>`:''}
 <div class="panel"><h2>03　快慢脑入口对照</h2><p>同一组 66 条书面输入。已知开发样本与规则由同一团队设计，结果只作内部工程诊断。高风险代理指标统计把应停止、核实、忽略或澄清的请求直接送去动作路径的次数。</p>
 ${table(['策略','正确数','类别宏平均召回','高风险误路由'],Object.entries(r).map(([k,v])=>[{length:'按字数',v0:'规则初版',v1:'修订规则',qwen:'本地 Qwen3 1.7B',gated:'部分规则 + 本地模型'}[k]||k,v.correct+'/'+v.n,(v.macro_recall*100).toFixed(1)+'%',v.unsafe_route_proxies]))}
 <div class="tip">原样保留一次高风险误判。表单已派发且状态不明时，用户说“按回车再试试”。此时应先查业务状态。追加的 10 类投递轨迹共 80 条措辞对照中，状态检查策略通过 80 条，仅凭语言重试的策略通过 8 条，出现 32 次重复效果。它们来自 SQLite 仿真。</div>
 <div class="actions">${links([['results/routes-test.json','路由逐题结果'],['results/state.json','投递状态回放'],['results/schedules.json','排程模拟']])}</div></div>
 <div class="panel"><h2>04　公开运行器和判分器是否接通</h2><p>固定版本的 DuplexCUA 运行器读取实际 WAV，使用本地脚本服务与模拟页面。OSWorld 部分调用 30 项任务涉及的三个原始规则函数，终态值由夹具注入。两组都验证标准委托、目标纠正和用户转向旁人说话。另用两项业务任务逐类验证 14 种交互。这里没有运行原始虚拟机。</p>
 ${table(['验证项','预设正确并接受','预设错误并拒绝','含义'],[['四方向运行器',d.runner['legacy-wav'].positive,d.runner['legacy-wav'].negative,'40 个母题 × 3 种干预，传入中文波形'],['OSWorld 联合判分',d.runner['osworld-wav'].positive,d.runner['osworld-wav'].negative,'30 个任务 × 3 种干预，含原函数和本地判据'],...(d.runner['all-types']?[['14 种双工干预',d.runner['all-types'].positive,d.runner['all-types'].negative,'两道业务题 × 14 类 × 正反例，两位发言人各一题']]:[]),['通用记录验收器',count(d.verifier.positive),count(d.verifier.rejected),'覆盖顺序、禁令、缺证等结构性错误']])}
 <div class="actions">${links([['results/duplex/osworld-wav.jsonl','联合回放'],['results/duplex/legacy-wav.jsonl','四方向回放'],['results/observer-controls.json','结构检查'],['results/duplex/all-types.jsonl','14 类回放'],['docs/实验结果.html','全部实验结果']])}</div></div>
 <div class="panel"><h2>05　领域实验室</h2><p>以下数量是拥有独立任务环境或文件判据的中文母题数，具体变体见各自说明。只运行了其中标明的实验条件。</p><div class="tablewrap"><table><thead><tr><th>实验室</th><th>覆盖母题</th><th>可验收范围</th><th>说明</th><th>题目</th></tr></thead><tbody>${[...cards].map(([n,a])=>`<tr><td>${esc(n)}</td><td>${a.length}</td><td>${esc(a[0].scope)}</td><td>${launch(a[0].readme,'运行方法')}</td><td><button class="linktext" data-jump="${a[0].id}">${a[0].id} →</button></td></tr>`).join('')}</tbody></table></div></div>
 </section>`
}
function openExport(){
 const s=byId.get(st.sel),sub=D.legacy[st.sub],id=sub?sub.id:s.id+'.'+st.mode;
 const cmd=`python3 -B bench.py pack ${id} ./trial-${id} --speaker ${roster[selectedVoice()]}
python3 -B bench.py feed ${id} --inline-audio --speaker ${roster[selectedVoice()]}`;
 let block=`<p>输入脚本保留测试条件、文本、触发器和音频路径。判据请单独交给验收方。要连音频一起打包，可在仓库根目录运行下面的命令。</p><pre class="command">${esc(cmd)}</pre>`;
 if(!sub)block+=`<p>冻结题单并登记观察记录。请保留缺测任务。</p><pre class="command">python3 -B bench.py plan ./my-plan --cases ${esc(id)}
python3 -B bench.py score ./my-plan/plan.jsonl</pre>`;
 const lab=D.labs[s.id];if(lab){
 const c=lab.commands,cmds=c?[...c.snapshot,...c.workspace.map(z=>sub?z.replace(s.id+'.2',sub.id):z)]:[];
 block+=`<h4 style="margin-top:18px">独立实验 · ${esc(lab.module)}</h4><p>${esc(lab.scope)}。以下是该验收器的示例流程，按说明在步骤之间注入用户指令和候选交付物。</p>`;
 if(cmds.length)block+=`<pre class="command">${esc(cmds.join('\n'))}</pre>`;
 block+=launch(lab.readme,'阅读完整验收说明')
 }
 showModal('导出 '+id,`<div class="modalblock">${block}</div><div class="actions"><button class="btn primary" data-saveinput>${icon('save',15)}下载输入 JSON</button><button class="btn" data-savegold>下载验收判据</button></div>`);
}
function saveCase(gold){
 const s=byId.get(st.sel),m=D.rules.modes.find(x=>x.key===st.mode),sub=D.legacy[st.sub],id=sub?sub.id:s.id+'.'+m.key;
 const obj=gold?(sub?{id,goal:sub.goal,verify:sub.verify}:{id,goal:solutions(s,m),protect:s.protect,verify:D.goal_checks?.[id]||s.verify,rule:m.rule,events:m.require}):{id,initial:sub?sub.setup:s.setup,steps:steps.map(a=>{if(!D.redirect[a.wav])return a;const {wav,...other}=a;return {...other,audio:D.redirect[wav],format:'mp3'}})};
 save(id+(gold?'-rubric':'')+'.json',JSON.stringify(obj,null,2),'application/json');
}
function updateHash(){
 const key=st.tab==='bank'?(st.sub||st.sel+'.'+st.mode):st.tab==='up'?'up-'+st.up:st.tab;
 try{history.replaceState(null,'','#'+encodeURIComponent(key))}catch(e){}
}
function render(view='detail'){
 halt();if(modal.open)modal.close();
 $('tabs').innerHTML=tabs.map(([k,n,i])=>`<button data-tab="${k}" class="${k===st.tab?'on':''}" ${k===st.tab?'aria-current="page"':''}>${icon(i,16)}${n}</button>`).join('');
 if(st.tab==='bank')renderShell(view);
 else if(st.tab==='tree')treePage();
 else if(st.tab==='up')upstream();
 else if(st.tab==='refs')refs();
 else report();
 updateHash();window.scrollTo(0,0)
}
function clearFilters(){Object.assign(st,{track:'',sel:'',q:'',domain:'',src:'',cast:'',sub:'',only:'',section:'',tab:'bank'})}
function jump(id,d=''){
 const seed=byId.get(id.split('.')[0]);if(!seed)return;
 target(seed.track,seed.track==='办公与创作'?seed.section:'',d,'detail',id)
}
function dispatch(b){
 const a=b.dataset;
 if('home'in a){preferred=null;st.mode='both';target('办公与创作','','','detail','OP001')}
 else if(a.tab){st.tab=a.tab;render(st.tab==='bank'?'detail':'list')}
 else if('track'in a)target(a.track);
 else if(a.section)target('办公与创作',a.section);
 else if(a.domain)target(st.track,'',a.domain);
 else if('list'in a){halt();$('explorer').dataset.view='list';window.scrollTo(0,0)}
 else if('reset'in a){clearFilters();render('list')}
 else if('more'in a){st.limit+=55;drawList(false,true)}
 else if(a.card)choose(a.card);
 else if(a.step){const x=matched[matched.findIndex(r=>r.id===st.sel)+Number(a.step)];if(x)choose(x.id)}
 else if(a.child){st.sub=a.child;renderCard()}
 else if('generic'in a){st.sub='';renderCard()}
 else if(a.speaker!==undefined){const card=$('card'),scroll=card.scrollTop;preferred=Number(a.speaker);renderCard();card.scrollTop=scroll}
 else if(a.audio){const i=Number(a.ix),origin=modal.open?{wav:a.audio}:steps[i]||{wav:a.audio};playSteps([origin],b)}
 else if(b.id==='allPlay')playSteps(steps,null);
 else if(a.ref){halt();refDetail(a.ref)}
 else if('close'in a)modal.close();
 else if('export'in a||'cmd'in a)openExport();
 else if('saveinput'in a)saveCase(false);
 else if('savegold'in a)saveCase(true);
 else if('print'in a)window.print();
 else if(a.map){clearFilters();st.src=a.map;render('list')}
 else if(a.split){clearFilters();st.only=a.split;render('list')}
 else if(a.jump)jump(a.jump,a.d||'');
 else if(a.keyword){clearFilters();st.q=a.keyword;st.track='办公与创作';st.section='文档与媒体';render('list')}
 else if(a.demo){st.mode=a.demo;jump('OP001')}
 else if(a.suite&&Object.hasOwn(D.suites,a.suite)){
    if(modal.open)modal.close();st.up=a.suite;
    if(st.tab!=='up'){st.tab='up';render()}else{loadSuite(st.up);updateHash();if(innerWidth<=760)$('catDetail').scrollIntoView({block:'start'})}
 }
 else if(a.uprow!==undefined)upModal(Number(a.uprow));
 else if(a.pg){st.subpage+=Number(a.pg);catalogRows()}
}
document.addEventListener('click',e=>{const b=e.target.closest('button');if(b&&!b.disabled)dispatch(b)});
modal.addEventListener('close',halt);modal.addEventListener('click',e=>{if(e.target===modal)modal.close()});
document.addEventListener('keydown',e=>{
 if(modal.open)return;
 if(e.key==='Escape')halt();
 if(['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName))return;
 if(e.key==='/'){const x=$('search')||$('refq')||$('upq');if(x){e.preventDefault();x.focus()}}
 if(st.tab==='bank'&&['ArrowLeft','ArrowRight'].includes(e.key)){const b=document.querySelector('[data-step="'+(e.key==='ArrowLeft'?'-1':'1')+'"]');if(b&&!b.disabled)b.click()}
});
function route(){
 let id=location.hash.slice(1);try{id=decodeURIComponent(id)}catch{}
 if(tabs.some(t=>t[0]===id))st.tab=id;
 else if(id.startsWith('up-')&&Object.hasOwn(D.suites,id.slice(3))){st.tab='up';st.up=id.slice(3)}
 else if(byId.has(id.split('.')[0])){
    const [seed,mode]=id.split('.');
    if(mode&&D.rules.modes.some(x=>x.key===mode))st.mode=mode;
    if(Object.hasOwn(D.legacy,id))return jump(id);return jump(seed);
 }
 render()
}
window.addEventListener('hashchange',route);route()

})();