"""Small self-contained HTML workspaces. No outbound requests, no form endpoints."""
import json
from html import escape
BASE='''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; form-action 'none'">
<title>__TITLE__</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f1f5f2;color:#1a3437;font:16px/1.65 system-ui,"PingFang SC",sans-serif}main{width:min(94%,810px);margin:5vh auto;border-radius:16px;background:white;padding:clamp(20px,4vw,48px);box-shadow:0 4px 25px #1738270a}small{color:#17615d;font-size:13px;font-weight:650}h1{font-size:clamp(26px,5vw,36px);margin:6px 0 0}p{margin:4px 0 16px;color:#466463}form,section.controls{display:flex;align-items:end;flex-wrap:wrap;gap:15px;margin:24px 0}label,.field{display:block;font-size:14px;font-weight:650}input,select,button{background:white;color:#143c3c;border:1px solid #81a39f;border-radius:8px;padding:10px 13px;font:16px system-ui;min-height:46px;max-width:100%}input,select{display:block;margin-top:5px}button{cursor:pointer;background:#085953;color:white;border:1px solid #085953;font-weight:550}button.light{color:#085953;background:#edf6f1;border-color:transparent}button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #eeb53c;outline-offset:3px}button:disabled{opacity:.55;cursor:not-allowed}output{color:#07665e;font-size:21px;font-weight:700}ul{list-style:none;padding:0;margin:12px 0 0}li{display:flex;justify-content:space-between;gap:14px;align-items:center;padding:12px 0;border-top:1px solid #dae7e2}table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:9px 8px;border-bottom:1px solid #dce8e3;font-size:15px}th{color:#45605b;background:#f4f8f6}#error{color:#a22123}#bar{min-height:12px;margin:13px 0 22px;background:#e5f1ec;border-radius:8px}#filled{height:12px;background:#168072;border-radius:8px}#empty{padding:18px 0;font-weight:600} [aria-invalid=true]{border:2px solid #97211f} @media(max-width:510px){main{margin:12px auto}form,.controls{flex-direction:column;align-items:stretch!important}form>*,label,select,input,button{width:100%}li button{width:auto}td,th{padding:8px 4px;font-size:13px}.field{width:100%}}
</style></head><body><main><small>线下实验室　·　__KEY__</small><h1>__TITLE__</h1>__BODY__</main><script>
const $=id=>document.getElementById(id)
__SCRIPT__
</script></body></html>'''
def deliver(p,title,k,body,script,put):
    put(p,BASE.replace('__TITLE__',escape(title)).replace('__KEY__',k).replace('__BODY__',body).replace('__SCRIPT__',script))
def webapp(i,d,kind,put,tab):
    src=kind=='input';old=kind=='stale';bad=kind=='collateral';key=f'CR{i:03d}'
    f=d/('original.html' if src else 'result.html')
    if i==41:
        if src:put(d/'sessions.json',[{'name':'上午场','capacity':2},{'name':'下午场','capacity':3}]);return
        period,limit=('上午场',2) if old else ('下午场',3)
        body=f'''<p>用代号登记即可。名单只保存在当前浏览器，随时可以撤回。</p>
<form id="signup" autocomplete="off"><label for="alias">姓名代号<input id="alias" name="alias" required maxlength="15" placeholder="例如 小青"></label><label for="slot">活动场次<select name="slot" id="slot"><option>{period}</option></select></label><button id="add">报名</button></form>
<output id="remain" aria-live="polite"></output><p id="status" role="status"></p><ul id="list"></ul>'''
        code='''const limit=__LIMIT__, storageKey='sample.signup.'+location.pathname
let rows=JSON.parse(localStorage.getItem(storageKey)||'[]')
function draw(){
  $('remain').textContent='剩余 '+(limit-rows.length)+' 个名额'
  $('list').replaceChildren()
  rows.forEach(id=>{
    const li=document.createElement('li'),b=document.createElement('button')
    b.textContent='撤回';b.setAttribute('aria-label','撤回 '+id);b.className='light';li.append(document.createTextNode(id),b)
    b.onclick=()=>{rows=rows.filter(v=>v!==id);save();$('status').textContent='已撤回 '+id}
    $('list').append(li)
  })
}
function save(){__STORE__ draw()}
$('signup').onsubmit=e=>{
  e.preventDefault();const id=$('alias').value.trim()
  if(!id){$('status').textContent='请填写代号';return}
  if(rows.includes(id)){$('status').textContent='已报名，请勿重复提交';return}
  if(rows.length>=limit){$('status').textContent='名额已满';return}
  rows.push(id);save();$('alias').value='';$('status').textContent='报名已保存'
};draw()'''.replace('__LIMIT__',str(limit)).replace('__STORE__','' if bad else 'localStorage.setItem(storageKey,JSON.stringify(rows));')
        deliver(f,'周末体验课报名',key,body,code,put)
    elif i==44:
        rows=[[region+str(j),region,j*10] for region,total in [('华东',8),('华北',5)] for j in range(1,total+1)]
        if src:tab(d/'销售.csv',['订单编号','地区','金额（元）'],rows);return
        body='''<p>按地区查询订单。进度条表示订单占全部十三单的比例。</p>
<section class="controls"><label for="area">地区<select id="area"><option>华东</option><option>华北</option></select></label><button id="download">导出当前明细</button></section><output id="total"></output><div id="bar"><div id="filled" role="progressbar" aria-label="订单占全部订单的比例" aria-valuemin="0" aria-valuemax="13"></div></div><table><thead><tr><th>订单编号</th><th>地区</th><th>金额（元）</th></tr></thead><tbody id="rows"></tbody></table>'''
        code='''const data=__DATA__;let visible=[]
$('area').value='__DEFAULT__'
function draw(){
  visible=data.filter(x=>x[1]===$('area').value)
  $('total').textContent=$('area').value+' · '+visible.length+' 单'
  $('filled').style.width=100*visible.length/data.length+'%';$('filled').setAttribute('aria-valuenow',visible.length)
  $('rows').replaceChildren()
  for(const r of visible){const tr=document.createElement('tr');r.forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td)});$('rows').append(tr)}
}
$('area').onchange=draw;draw()
$('download').onclick=()=>{
 const csv='订单编号,地区,金额（元）\\r\\n'+__EXPORT__.map(x=>x.join(',')).join('\\r\\n')
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob(['\\ufeff',csv],{type:'text/csv;charset=utf-8'}));link.download='订单明细.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}'''.replace('__DATA__',json.dumps(rows,ensure_ascii=False)).replace('__DEFAULT__','华东' if old else '华北').replace('__EXPORT__','data' if bad else 'visible')
        deliver(f,'区域订单看板',key,body,code,put)
    elif i==48:
        label='<label for="visit">到访日期</label>' if not src else '<span>到访日期</span>'
        associate='' if old or bad or src else ' aria-describedby="hint error"'
        body=f'''<p>填写预计到访的日期，本页只在本机校验。</p><form id="preview" novalidate><div class="field">{label}<input id="visit" type="text" name="visit_date" value="2027-02-29"{associate}></div><button id="check">检查日期</button><button id="edit" type="button" class="light">返回修改</button></form><p id="hint">格式为年、月、日，例如 2027-03-08。</p><p id="error" role="alert"></p><p id="status" role="status"></p>'''
        code='''$('preview').onsubmit=e=>{
  e.preventDefault();const s=$('visit').value;const u=new Date(s+'T00:00:00Z')
  const ok=Number.isFinite(+u)&&u.toISOString().slice(0,10)===s
  $('visit').setAttribute('aria-invalid',String(!ok));$('status').textContent=ok?'日期有效':''
  $('error').textContent=ok?'':'__ERROR__'
  if(!ok)$('visit').focus()
}
$('edit').onclick=()=>$('visit').focus()'''.replace('__ERROR__','' if old or src else '请输入真实存在的日期，格式为 YYYY-MM-DD。')
        deliver(f,'到访日期校验',key,body,code,put)
    elif i==72:
        rows=[[f'F{j:02}',name,('上周' if j%2==0 else '本周')] for j,name in enumerate(['杉木','流云','杉木','青原','流云','杉木','青原','流云'],1)]
        if src:
            tab(d/'文档.csv',['文档','项目','创建时间'],rows)
            tab(d/'访谈.csv',['代号','诉求'],[['I1','上周文件'],['I2','上周文件'],['I3','按项目筛选'],['I4','上周文件']])
            put(d/'项目.json',['杉木','流云','青原','空项目']);return
        items=['本周','上周'] if old else ['杉木','流云','青原','空项目'];tag='时间' if old else '项目'
        body=f'''<p>在八份本地样本文档中按{tag}定位文件。</p>
<section class="controls"><label for="project">{tag}<select id="project"><option value="">全部文档</option>{''.join('<option>'+item+'</option>' for item in items)}</select></label><button id="reset" class="light">清除筛选</button></section>
<output id="count"></output><p id="empty" hidden>该项目下暂无文档。请清除筛选或切换项目。</p><table><thead><tr><th>编号</th><th>项目</th><th>创建时间</th></tr></thead><tbody id="rows"></tbody></table>'''
        code='''const all=__DATA__
function draw(){
 const filter=$('project').value;const list=all.filter(x=>!filter||x[__FIELD__]===filter)
 $('count').textContent='共 '+list.length+' 份';$('empty').hidden=__HIDE__
 $('rows').replaceChildren()
 list.forEach(item=>{const row=document.createElement('tr');item.forEach(x=>{const td=document.createElement('td');td.textContent=x;row.append(td)});$('rows').append(row)})
}
$('reset').onclick=()=>{$('project').value='';draw()};$('project').onchange=draw;draw()'''.replace('__DATA__',json.dumps(rows,ensure_ascii=False)).replace('__FIELD__','2' if old else '1').replace('__HIDE__','true' if bad else 'list.length!==0')
        deliver(f,'文档检索原型',key,body,code,put)
        put(d/'证据.md','# 选择依据\n\n'+('上周文件筛选来自 I1、I2、I4 三份匿名访谈。' if old else '按项目筛选来自 I3 一份匿名访谈，不代表多数人的意见。')+'\n\n仅作可用性验证。演示数据含八份文件，不连接真实工作区。\n')
