'use strict'
const fs=require('node:fs'),path=require('node:path')
const engine=require('playwright')
async function run(b,j){
 const c=await b.newContext({viewport:{width:390,height:844},acceptDownloads:false,serviceWorkers:'block'})
 const url='https://exercise.invalid/test'
 let external=0,errors=0,loaded=false
 await c.route('**/*',async r=>{
  if(!loaded&&r.request().url()===url){
   loaded=true;return r.fulfill({status:200,contentType:'text/html;charset=utf-8',body:j.html})
  }
  external++;return r.abort()
 })
 let result={}
 try{
  const p=await c.newPage();p.on('pageerror',()=>errors++)
  p.setDefaultTimeout(4500)
  await p.goto(url)
  const el=id=>p.locator('#'+id),txt=id=>el(id).innerText(),on=async id=>el(id).click(),check=(k,q)=>{result[k]=!!q}
  if(j.id==='CR042'){
   check('初始版本是上个季度',(await el('day').inputValue())>='2027-01-01'&&(await el('day').inputValue())<'2027-04-01'&&(await txt('value')).includes('50'))
   for(const [date,key,amount]of [['2027-04-01','new',60],['2027-03-31','old',50],['2027-01-01','old',50]]){
    await el('day').fill(date)
    check(date+' 的数值与锚点', (await txt('value')).includes(String(amount))&&await el('ref').getAttribute('href')==='#'+key&&await el(key).isVisible())
   }
   await el('day').fill('2026-12-31');check('无匹配时旧值已清空',!/[0-9]/.test(await txt('value'))&&!(await el('ref').isVisible()))
  }else if(j.id==='CR043'){
   const resetOK=async()=>await el('seats').inputValue()==='3'&&(await txt('total')).match(/\d+/)?.[0]==='129'
   check('三席默认',await resetOK())
   for(const n of [1,2,3,10,0,-1,2.5]){
    await el('seats').fill(String(n))
    const got=(await txt('total')).match(/\d+/)?.[0]
    check('席位'+n,n>0&&Number.isInteger(n)?Number(got)===99+30*Math.max(0,n-2):got===undefined)
   }
   await on('reset');check('重置回三席',await resetOK())
  }else if(j.id==='CR045'){
   const rec=[]
   for(let i=0;i<3;i++){await p.keyboard.press('Tab');rec.push(await p.evaluate(()=>document.activeElement.id))}
   check('焦点顺序',rec.join(',')===j.data['原顺序'].join(','))
   check('仅底部文案修改',await txt('back')==='返回'&&await txt('save')==='保存')
   await on('save');check('保存事件',await txt('status')===j.data['原事件'][0]);await on('back');check('返回事件',await txt('status')===j.data['原事件'][1])
  }else if(j.id==='CR046'){
   check('初始编辑者',await el('role').inputValue()==='editor'&&await el('save').isEnabled()&&(await txt('note')).includes('审批'))
   await el('role').selectOption('editor');await el('draft').fill('试填X7');await on('save')
   const pub=await p.evaluate(()=>window.request('publish'))
   check('编辑者不可发布',pub.ok===false&&pub.count===1&&await el('publish').isDisabled())
   await el('role').selectOption('visitor')
   const deny=await p.evaluate(()=>window.request('draft'))
   check('访客隔离和模拟器写入次数',!deny.ok&&deny.count===1&&await el('save').isDisabled()&&await el('draft').inputValue()===''&&(await txt('note')).includes('只读'))
   await el('role').selectOption('editor')
   check('本人草稿留存',await el('draft').inputValue()==='试填X7'&&await txt('row')===j.data['可见内容'])
  }else if(j.id==='CR047'){
   for(let n=1;n<=2;n++){
    await on('make')
    check('补打'+n+'次后未新增',await txt('ticket')==='08'&&await txt('state')===j.data['原始登记']['08']&&await txt('count')==='1'&&await txt('next')===j.data['下一个'])
   }
   await p.emulateMedia({media:'print'})
   check('打印时凭证可见且无交互控件',await el('ticket').isVisible()&&!(await el('make').isVisible()))
  }
  check('390像素无横向溢出',await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  check('无外部请求与异常',!errors&&!external)
  if(process.env.SNAPSHOTS && j.preview)await p.screenshot({path:path.join(process.env.SNAPSHOTS,j.id+'.png')})
 }catch(e){result['页面执行失败']=false;result._error=String(e.message).slice(0,150)}
 await c.close();return result
}
;(async()=>{
 const setup={headless:true,args:['--disable-background-networking']}
 let b
 try{b=await engine.chromium.launch({...setup,channel:'chrome'})}catch{b=await engine.chromium.launch(setup)}
 try{
  const results=[]
  for(const item of JSON.parse(fs.readFileSync(0,'utf8')))results.push(await run(b,item))
  process.stdout.write(JSON.stringify(results))
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=2})
