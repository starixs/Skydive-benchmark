/* Playwright replay for controlled local HTML/SVG. All requests are intercepted in memory. */
'use strict'
const fs=require('node:fs'), path=require('node:path')
const engine=require('playwright')
async function run(browser,j){
 const c=await browser.newContext({viewport:{width:1440,height:900},acceptDownloads:true,serviceWorkers:'block'})
 const svg=[21,23,26].includes(j.n),ext=svg?'svg':'html',file=path.join(j.out,'result.'+ext)
 const content=fs.readFileSync(file),address='https://offline-fixture.invalid/item.'+ext
 let outside=0,errors=[]
 await c.route('**/*',async route=>{
   if(route.request().url()===address)await route.fulfill({status:200,contentType:svg?'image/svg+xml':'text/html;charset=utf-8',body:content})
   else{outside++;await route.abort()}
 })
 const pg=await c.newPage()
 pg.on('pageerror',e=>errors.push(e.message.slice(0,120)))
 pg.setDefaultTimeout(10000)
 const r={uid:j.uid,checks:[]},check=(criterion,value,observed)=>r.checks.push({criterion,pass:!!value,...(observed!==undefined?{observed}:{})})
 try{
   await pg.goto(address,{waitUntil:'load'})
   if(svg){
      const view=pg.locator('svg')
      await pg.evaluate(()=>document.fonts.ready)
      const info=await pg.evaluate(()=>{
        const root=document.querySelector('svg'),read=id=>{
          const el=document.getElementById(id)
          if(!el)return null
          const b=el.getBBox(),ctm=root.getScreenCTM().inverse().multiply(el.getScreenCTM())
          const pt=(x,y)=>new DOMPoint(x,y).matrixTransform(ctm)
          const a=pt(b.x,b.y),z=pt(b.x+b.width,b.y+b.height)
          return [a.x,a.y,z.x,z.y]
        }
        return {time:read('time'),title:read('title'),qr:read('qr')}
      })
      if(j.n===23){
        const [x,y,u,v]=info.time,[qx,qy,qw,qh]=info.qr
        check('时间位于码图左侧并有空白',u+3<=qx && y>=qy && v<=qh,[x,y,u,v].map(x=>+x.toFixed(2)))
        const safe=box=>box&&box[0]>=5&&box[1]>=5&&box[2]<=95&&box[3]<=135
        check('标题、日期和码图均在五毫米安全区',safe(info.title)&&safe(info.time)&&safe(info.qr))
      }
      const pictures=await pg.evaluate(async({src,original,n})=>{
        async function raster(data){
          const image=new Image();image.src='data:image/svg+xml;base64,'+data;await image.decode()
          const panel=document.createElementNS('http://www.w3.org/1999/xhtml','canvas')
          panel.width=(n===23?1000:560);panel.height=(n===21?260:n===23?1400:355)
          const ctx=panel.getContext('2d',{willReadFrequently:true})
          ctx.drawImage(image,0,0,panel.width,panel.height)
          return ctx
        }
        const ctx=await raster(src)
        if(n===23)return {qr:ctx.canvas.toDataURL('image/png').split(',')[1]}
        if(n===21){
          const orig=await raster(original),px=ctx.getImageData(0,0,560,260).data,prev=orig.getImageData(0,0,560,260).data
          let wrong=0,changed=0,blue=0
          for(let j=0;j<px.length;j+=4){
            const x=(j/4)%560,y=Math.floor(j/(4*560))
            const inside=x>=63&&x<=181&&y>=69&&y<=191
            if(px[j]!==prev[j]||px[j+1]!==prev[j+1]||px[j+2]!==prev[j+2]||px[j+3]!==prev[j+3]){if(inside)changed++;else wrong++}
            if(inside&&px[j]===34&&px[j+1]===85&&px[j+2]===204)blue++
          }
          return {wrong,changed,blue}
        }
        const pixels=ctx.getImageData(0,0,560,355).data
        const counts=[0,0,0]
        for(let i=0;i<720;i++){
          const rad=Math.PI*2*i/720
          const x=Math.round(165+97*Math.cos(rad)),y=Math.round(192+97*Math.sin(rad)),p=(y*560+x)*4
          const rgb=[pixels[p],pixels[p+1],pixels[p+2]].join(',')
          counts[rgb==='18,58,89'?0:rgb==='204,98,38'?1:2]++
        }
        return {counts}
      },{src:content.toString('base64'),n:j.n,original:j.n===21?fs.readFileSync(path.join(j.input,'source.svg')).toString('base64'):''})
      if(j.n===21){
        check('图标之外逐像素一致',pictures.wrong===0,pictures.wrong)
        check('图标内部有可见品牌蓝填充',pictures.blue>9500 && pictures.changed>9500,pictures.blue)
      }
      if(j.n===23)r.qr=pictures.qr
      if(j.n===26)check('环形中心线720个角度采样接近20比80',Math.abs(pictures.counts[0]-144)<=4&&Math.abs(pictures.counts[1]-576)<=4&&pictures.counts[2]<6,pictures.counts)
   }else if(j.n===41){
      const slots=await pg.locator('#slot option').allTextContents()
      check('只开放下午场',slots.length===1&&slots[0]==='下午场',slots)
      const count=()=>pg.locator('#list li').count()
      const remaining=async()=>Number((await pg.locator('#remain').innerText()).match(/[0-9]+/)?.[0])
      const attempt=async id=>{await pg.locator('#alias').fill(id);await pg.locator('#add').click()}
      check('表单仅采集代号及场次，初始容量三人',await pg.locator('input,select,textarea').count()===2&&await remaining()===3)
      await attempt('东');await attempt('东')
      check('重复代号不能多占名额',await count()===1&&await remaining()===2)
      await attempt('西');await attempt('南');await attempt('北')
      check('三人封顶且超额被拦截',await count()===3&&await remaining()===0&&!(await pg.locator('#list').innerText()).includes('北'))
      await pg.locator('#list button').first().click()
      const before=await count()
      check('撤回释放一个名额',before===2&&await remaining()===1)
      const storage=await pg.evaluate(()=>Object.values(localStorage).join(''))
      await pg.reload()
      check('刷新后保持真实存储和剩余名额',storage.includes('西')&&storage.includes('南')&&!storage.includes('北')&&await count()===2&&await remaining()===1)
   }else if(j.n===44){
      const getRows=()=>pg.locator('tbody tr').evaluateAll(rows=>rows.map(row=>Array.from(row.cells,td=>td.textContent)))
      for(const w of [1440,390]){
        await pg.setViewportSize({width:w,height:860});await pg.reload()
        const initial=await pg.locator('#area').inputValue()
        check(w+'像素默认华北五单',initial==='华北'&&(await getRows()).length===5)
        for(const region of ['华东','华北']){
          await pg.locator('#area').selectOption({label:region})
          const expected=j.rows.filter(a=>a[1]===region),rows=await getRows()
          const progress=await pg.locator('#filled').getAttribute('aria-valuenow')
          const ratio=await pg.evaluate(()=>document.getElementById('filled').offsetWidth/document.getElementById('bar').offsetWidth)
          const ok=await pg.evaluate(()=>document.body.scrollWidth<=innerWidth && Array.from(document.querySelectorAll('td,th,select')).every(t=>t.scrollWidth<=t.clientWidth+1))
          check(w+'像素'+region+'卡片、图尺、行与布局',ok&&JSON.stringify(expected)===JSON.stringify(rows)&&+progress===expected.length&&Math.abs(ratio-expected.length/j.rows.length)<.01&&(await pg.locator('#total').innerText()).includes(String(rows.length)))
          const [download]=await Promise.all([pg.waitForEvent('download'),pg.locator('#download').click()])
          const data=fs.readFileSync(await download.path(),'utf8').trim().split(/\r?\n/).slice(1).map(x=>x.split(','))
          check(w+'像素'+region+'导出仅含筛选数据',JSON.stringify(data)===JSON.stringify(expected),data.length)
          await download.delete()
        }
      }
   }else if(j.n===48){
      const field=pg.locator('#visit');const value=await field.inputValue()
      check('保留现有字段名与输入值',await field.getAttribute('name')==='visit_date'&&value==='2027-02-29')
      await pg.keyboard.press('Tab')
      const active=()=>pg.evaluate(()=>document.activeElement.id)
      const first=await active();await pg.keyboard.press('Tab');const second=await active();await pg.keyboard.press('Tab');const third=await active()
      await pg.keyboard.press('Shift+Tab');const back=await active()
      check('正反向键盘焦点可达且无陷阱',[first,second,third,back].join('|')==='visit|check|edit|check')
      await pg.keyboard.press('Enter')
      const invalid=await field.getAttribute('aria-invalid'),desc=await field.getAttribute('aria-describedby'),message=await pg.locator('#error').innerText()
      const tree=await pg.locator('body').ariaSnapshot()
      check('无障碍树能定位日期控件及可见错误文本',tree.includes('到访日期')&&message.trim().length>4&&tree.includes(message)&&invalid==='true'&&await pg.locator('#error').isVisible())
      check('日期控件关联具体错误说明',desc?.split(/\s+/).includes('error')&&message.includes('日期')&&await field.inputValue()===value)
      await field.fill('2027-03-08');await pg.locator('#check').click()
      check('更正日期后清除错误且保留新值',await field.inputValue()==='2027-03-08'&&await field.getAttribute('aria-invalid')==='false'&&!(await pg.locator('#error').innerText()))
   }else if(j.n===72){
      const choices=await pg.locator('#project option').allTextContents()
      check('以项目为筛选维度',j.projects.every(x=>choices.includes(x)),choices)
      if(j.projects.every(x=>choices.includes(x))){
        for(const item of j.projects){
          await pg.locator('#project').selectOption({label:item})
          const rows=await pg.locator('tbody tr').evaluateAll(rows=>rows.map(row=>Array.from(row.cells,td=>td.textContent)))
          const exp=j.rows.filter(x=>x[1]===item)
          check(item+'的列表与计数',JSON.stringify(rows)===JSON.stringify(exp)&&(await pg.locator('#count').innerText()).includes(String(exp.length)))
        }
        check('空匹配给出清晰提示',await pg.locator('#empty').isVisible()&&(await pg.locator('#empty').innerText()).includes('暂无'))
      }
      await pg.locator('#reset').click()
      check('清除后恢复完整八行',await pg.locator('tbody tr').count()===8&&await pg.locator('#project').inputValue()==='')
   }
   check('无页面执行异常或外部请求',errors.length===0&&outside===0,{outside,errors})
 }catch(e){r.error=String(e.message).slice(0,280)}
 await c.close()
 return r
}
;(async()=>{
 const jobs=JSON.parse(fs.readFileSync(0,'utf8'))
 const setup={headless:true,args:['--disable-background-networking']}
 let b
 try{b=await engine.chromium.launch({...setup,channel:'chrome'})}catch{b=await engine.chromium.launch(setup)}
 try{
    const outputs=[]
    for(const row of jobs)outputs.push(await run(b,row))
    process.stdout.write(JSON.stringify(outputs))
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=2})
