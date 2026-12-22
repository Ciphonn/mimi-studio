import {resolve} from 'node:path'
import {preview} from 'vite'
import {chromium} from 'playwright'
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
const path=resolve('review/line.wav')
const wav=spawnSync('ffmpeg',['-v','error','-y','-f','lavfi','-i','flite=text=Hello Mimi. Ahh. Eee. Oh. You. Are. My name is Mimi and I am here to sing a song for you today. Welcome to my show.:voice=slt','-ar','48000',path])
assert.equal(wav.status,0,wav.stderr.toString())
const server=await preview({preview:{host:'127.0.0.1',port:0},build:{outDir:process.env.MIMI_DIST||'dist'}})
import {files} from "./fixtures.mjs"
const video=resolve('review/mic.y4m')
const clip=spawnSync("ffmpeg",["-v","error","-y","-loop","1","-framerate","30","-i","pipe:0","-vf","crop=820:660:0:0,scale=670:540,pad=960:540:145:0","-pix_fmt","yuv420p","-frames:v","12",video],{input:files.get("portrait.jpg")})
assert.equal(clip.status,0)
const args=['--use-file-for-fake-video-capture='+video,'--enable-gpu','--enable-unsafe-swiftshader','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--use-file-for-fake-audio-capture='+path]
const b=await chromium.launch({channel:'chrome',args}).catch(()=>chromium.launch({args}))
try{
 const p=await b.newPage({viewport:{width:1200,height:840}})
 const issues=[]
 p.on('pageerror',e=>{issues.push(e.message);console.log(e.message)})
 p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,120))})
 p.on('response',r=>{if(r.url().includes('voice/'))console.log(r.status(),r.url())})
 await p.goto(server.resolvedUrls.local[0])
 await p.waitForSelector('#start:enabled',{timeout:40000})
 await p.click('#status')
 await p.click('#mic')
 await p.waitForFunction(()=>document.querySelector('#voice-status').textContent.includes('Mic on')||!document.querySelector('#mic').checked)
 console.log('State',await p.innerText('#voice-status'),await p.innerText('#toast'))
 assert(await p.isChecked('#mic'))
 const shapes=await p.evaluate(async()=>{
   const seen=new Set()
   const observer=new MutationObserver(()=>seen.add(document.querySelector('#voice-status').textContent))
   observer.observe(document.querySelector('#voice-status'),{childList:true})
   await new Promise(r=>setTimeout(r,4900))
   observer.disconnect()
   return [...seen]
 })
 console.log('Speech',shapes)
 await p.click('#mic')
 for(const key of ['aa','E','I','O','U','RR']){
  await p.click('[data-sound="'+key+'"]')
  await p.waitForTimeout(360)
  await p.screenshot({path:'review/'+key+'.png',clip:{x:455,y:217,width:290,height:233}})
 }
 await p.click('#close')
 await p.click('#status')
 assert.equal(await p.locator('[data-sound][aria-pressed=true]').count(),0)
 assert(shapes.length>=3)
 await p.click('#start')
 await p.waitForSelector('#status[data-mode=live]',{timeout:40000})
 await p.click('#mic')
 await p.waitForFunction(()=>document.querySelector('#voice-status').textContent.startsWith('Mic on · ')&&!document.querySelector('#voice-status').textContent.endsWith('Quiet')&&document.querySelector('#guidance').textContent.includes('478 pts'))
 console.log(await p.innerText('#guidance'),await p.innerText('#voice-status'))
 await p.click('#start')
 assert(!await p.isChecked('#mic'))
 assert.deepEqual(issues,[])
}finally{await b.close();await server.close()}
