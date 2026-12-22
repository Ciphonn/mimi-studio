import {chromium} from 'playwright'
import {preview} from 'vite'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
mkdirSync('review',{recursive:true})
const site=await preview({preview:{host:'127.0.0.1',port:0},build:{outDir:process.argv[2]||'dist'}})
let browser
try{
 const args=['--enable-unsafe-swiftshader','--use-fake-device-for-media-stream']
 if(process.platform==='linux'&&process.env.DISPLAY)args.push('--use-angle=gl')
 browser=await chromium.launch({channel:'chrome',args}).catch(()=>chromium.launch({args}))
 const p=await browser.newPage({viewport:{width:1240,height:860},locale:'ja-JP'})
 const errors=[]
 p.on('pageerror',e=>{console.error(e);errors.push(e.message)})
 p.on('console',m=>{if(m.type()==='error')console.error(m.text().slice(0,250))})
 await p.goto(site.resolvedUrls.local[0])
 await p.waitForSelector('#start:enabled',{timeout:60000})
 const lang=async key=>{await p.click('[data-lang='+key+']');assert.equal(await p.getAttribute('html','lang'),key)}
 const snap=name=>p.screenshot({path:'review/lang-'+name+'.png'})
 assert.equal(await p.innerText('#whole'),'全身')
 await snap('home')
 for(const [target,title] of Object.entries({expressions:'表情',tracking:'トラッキング',background:'背景',settings:'設定',orbit:'カメラの回転'})){
   await p.click((target==='tracking'?'nav ':'')+'[data-panel='+target+']')
   assert.equal(await p.innerText('h2'),title)
   await snap(target)
   if(target==='expressions'){
    await p.click('[value=Joy]')
    await lang('en')
    assert.equal(await p.innerText('[value=Joy]'),'Joy')
    assert.equal(await p.getAttribute('[value=Joy]','aria-pressed'),'true')
    await lang('ja')
    assert.equal(await p.innerText('[value=Joy]'),'大喜び')
   }
 }
 await p.click('[data-angle="90"]')
 await lang('en');assert.equal(await p.inputValue('#angle'),'90')
 await lang('ja')
 const untranslated=await p.evaluate(()=>{
   const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT),bad=[]
   while(w.nextNode()){
     const n=w.currentNode,text=n.textContent.trim()
     if(!n.parentElement.closest('script,style,.brand,.languages,#sounds,#device')&&/[a-z]{3}/i.test(text.replace(/WebP|PNG|GPU|CPU|JPEG|Mimi/g,'')))bad.push(text)
   }
   return bad
 })
 assert.deepEqual(untranslated,[])
 await p.click('#close')
 await p.click('#whole');assert.equal(await p.innerText('#whole'),'上半身')
 await p.click('#whole')
 for(const width of [320,390,768]){
   await p.setViewportSize({width,height:800})
   await snap(String(width))
   assert(await p.evaluate(()=>document.querySelector('.languages').getBoundingClientRect().right<=document.querySelector('.utilities').getBoundingClientRect().left))
 }
 await p.setViewportSize({width:390,height:830})
 await p.click('nav [data-panel=tracking]')
 await snap('mobile')
 await p.click('[data-sound="aa"]')
 await p.waitForFunction(()=>document.querySelector('#voice-status').textContent.includes('プレビュー'))
 await p.click('#close')
 await p.context().clearPermissions()
 await p.evaluate(()=>{navigator.mediaDevices.getUserMedia=async()=>{throw new DOMException('Denied','NotAllowedError')}})
 await p.click('#start')
 await p.waitForSelector('#toast:visible')
 assert.match(await p.innerText('#toast'),/許可/)
 await lang('en')
 assert.match(await p.innerText('#toast'),/Allow camera/)
 await p.reload()
 await p.waitForSelector('#start:enabled',{timeout:60000})
 assert.equal(await p.innerText('#whole'),'Full model')
 assert.deepEqual(errors,[])
 console.log('English and Japanese labels, controls, retained values, errors, persistence and mobile checks passed')
}finally{await browser?.close();await site.close()}
