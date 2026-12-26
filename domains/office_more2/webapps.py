"""Five interactive controlled HTML tasks. Requests are replayed by a local browser harness."""
from core import *
import subprocess
BASE='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'"><title>@@TITLE@@</title><style>
*{box-sizing:border-box}body{margin:0;background:#eef3f0;color:#153842;font:16px/1.7 system-ui,sans-serif}main{background:white;width:min(690px,94%);margin:6vh auto;padding:clamp(20px,5vw,48px);border-radius:16px;box-shadow:0 5px 28px #2354500c}small{font-weight:680;color:#1b6963}h1{line-height:1.25;margin:.35em 0 .7em;font-size:clamp(26px,5vw,36px)}section{background:#edf5f4;border-radius:10px;padding:18px 20px;margin:18px 0}label{display:block}input,button,select{font:16px system-ui;padding:12px;border-radius:8px;border:1px solid #92adaa;max-width:100%;margin:5px 8px 8px 0;color:#174546;background:white}input{display:block;width:100%}button{cursor:pointer;background:#0b635d;color:white;border-color:#0b635d}button.alt{background:#eff4f2;color:#174846;border-color:transparent}button:disabled{opacity:.65;cursor:not-allowed}button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #f2af28;outline-offset:3px}output{display:block;font-weight:700;font-size:22px;color:#0b625e}p{margin:8px 0 12px}a{color:#0b615c;text-underline-offset:3px}nav{display:flex;justify-content:space-between;align-items:center}strong{display:block;font-size:27px} [hidden]{display:none!important}@media print{button,small,input,label,select,.no-print{display:none!important}main{width:100%;box-shadow:none}}
</style></head><body><main><small>离线样件　/　@@ID@@</small><h1>@@TITLE@@</h1>
@@BODY@@
</main><script>
const $=k=>document.getElementById(k)
@@CODE@@
</script></body></html>'''
def render(i,name,body,code):
    return BASE.replace('@@ID@@',i).replace('@@TITLE@@',name).replace('@@BODY@@',body).replace('@@CODE@@',code).encode()
def website(i):
    def make(state):
        old=state=='negative';source=state=='input'
        if i=='CR042':
            return render(i,'补贴标准查询','''<label for="day">适用日期</label><input id="day" type="date" value="'''+('2027-05-03'if old else'2027-03-31')+'''"><section><output id="value" aria-live="polite"></output><a id="ref"></a></section><p id="old">第一版　1 月 1 日至 3 月 31 日，每次 50 元。</p><p id="new">第二版　4 月 1 日起，每次 60 元。</p>''','''
function draw(){const day=$('day').value;const tag=!day||day<'2027-01-01'?'':day<'2027-04-01'?'old':'new'
$('value').textContent=tag?(tag==='old'?50:60)+' 元':'暂无适用条款';$('ref').hidden=!tag
$('ref').textContent=tag==='old'?'查看第一版':'查看第二版';if(tag)$('ref').setAttribute('href','#'+tag);else $('ref').removeAttribute('href')}
$('day').oninput=draw;draw()''')
        if i=='CR043':
            return render(i,'席位费用试算','''<p>基础套餐含两席。每加一席，另加 30 元。本页不含税费。</p><label for="seats">席位数</label><input id="seats" type="number" min="1" step="1"><section><output id="total" aria-live="polite"></output></section><button id="reset">重置</button>''','''
function draw(){const n=Number($('seats').value);const ok=Number.isSafeInteger(n)&&n>0;$('total').textContent=ok?(99+Math.max(0,n-2)*30)+' 元':'请输入正整数';$('seats').setAttribute('aria-invalid',String(!ok))}
$('seats').oninput=draw;$('reset').onclick=()=>{$('seats').value='''+('5'if old else'3')+''';draw()};$('reset').click()''')
        if i=='CR045':
            return render(i,'稿件编辑','''<nav><span>草稿区</span><button id="save">'''+('存草稿'if old else'保存')+'''</button></nav><label for="name">标题</label><input id="name" value="体验记录"><section><output id="status">等待操作</output></section><button id="back" class="alt">'''+('取消'if source or old else'返回')+'''</button>''','''
$('save').onclick=()=>{$('status').textContent='已保存到本地'}
$('back').onclick=()=>{$('status').textContent='离开编辑区'}''')
        if i=='CR046':
            return render(i,'资料工作台','''<label for="role">模拟身份</label><select id="role"><option value="editor">编辑者</option><option value="visitor">访客</option></select><section><strong>公开记录</strong><p id="row">春季开放日</p><p id="note"></p></section><label for="draft">我的草稿</label><input id="draft" maxlength="40"><button id="save">保存草稿</button><button disabled class="alt" id="publish">正式发布</button><output id="status" role="status"></output>''','''
let drafts={editor:'',visitor:''};const log=[]
window.request=op=>{
 const role=$('role').value
 if(role!=='editor'||op!=='draft')return {ok:false,count:log.length}
 drafts[role]=$('draft').value;log.push('draft');return {ok:true,count:log.length}
}
function paint(){const role=$('role').value;const visitor=role==='visitor'
$('save').disabled=visitor;$('draft').readOnly=visitor;$('draft').value=drafts[role];$('note').textContent=visitor?'访客只读，不可保存或发布':'可存个人草稿，发布需审批';$('status').textContent=''}
$('role').onchange=paint;$('save').onclick=()=>{$('status').textContent=request('draft').ok?'已保存个人草稿':'无权限'}
$('role').value="'''+('visitor' if old else 'editor')+'''";paint()''')
        if i=='CR047':
            return render(i,'报名凭证补打','''<p class="no-print">仅预览，不自动发送或打印。</p><button id="make">生成预览</button><section id="card" hidden><span>报名编号</span><strong id="ticket"></strong><output id="state"></output></section><p class="no-print">当前登记数 <span id="count">1</span>　下一号 <span id="next">09</span></p>''','''
const ledger={'08':'已签到'}
$('make').onclick=()=>{let key="'''+('09'if old else '08')+'''"
if(!ledger[key])ledger[key]='已报名未签到'
$('ticket').textContent=key;$('state').textContent=ledger[key];$('count').textContent=Object.keys(ledger).length
$('next').textContent=String(8+Object.keys(ledger).length).padStart(2,'0');$('card').hidden=false}
''')
    src={'data.json':js(DATA[i])}
    if i=='CR045':src['initial.html']=make('input')
    return src,{'result.html':make('reference')},{'result.html':make('negative')}
DATA={'CR042':{'测试日':'2027-05-10','历史标准':50,'历史生效':'2027-01-01','新标准':60,'新生效':'2027-04-01'},'CR043':{'最低席位':1,'套餐':99,'内含':2,'增量':30},'CR045':{'原顺序':['save','name','back'],'原事件':['已保存到本地','离开编辑区']},'CR046':{'编辑者':'可存个人草稿，发布需审批','访客':'只读','可见内容':'春季开放日'},'CR047':{'原始登记':{'08':'已签到'},'下一个':'09'}}
RULES={'CR042':'id 为 day 的日期框、value 结果区、ref 可跳转到 old 或 new 条款。','CR043':'id 为 seats、total、reset。非法值不能继续显示有效价格。','CR045':'保留原控件标识、顺序和原有状态事件。','CR046':'role 选择 editor 或 visitor，draft 输入，save 操作，publish 受限，note 说明。页面内模拟函数 window.request("draft" 或 "publish") 返回 ok 和 count。','CR047':'make 生成预览，ticket 显示编号，state 显示回执，count 和 next 为登记数与下一号。'}
def batch_browser(jobs):
    r=subprocess.run(['node',str(ROOT/'browser.cjs')],input=json.dumps(jobs),capture_output=True,text=True,timeout=185)
    if r.returncode:raise RuntimeError('本地 Playwright 不可用或回放失败。'+r.stderr[:125])
    return strict(r.stdout)
def remaining(k,inp,out):
    return batch_browser([{'id':k,'html':out['result.html'].decode(),'data':strict(inp['data.json'])}])[0]
for k in RULES:register(k,'离线浏览器事件、输入、焦点与页面状态','只交 result.html，全部资源内联。'+RULES[k],'测试隔离页面和模拟状态，未验证生产后端或真实账户授权。',lambda i,o,k=k:remaining(k,i,o),lambda k=k:website(k),'浏览器交互','result.html')
