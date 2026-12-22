// A pair of camera packets can arrive before the next draw. Feed both to
// the tracking layer, then inspect the real GLB at the very next display
// frame. Keep the skin, eyelids and gaze in the same pose for comparisons.
import {chromium} from 'playwright'
import {createServer} from 'vite'
import {writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'

const server=await createServer({server:{host:'127.0.0.1',port:0,hmr:false},cacheDir:'node_modules/.vite-transient'})
let browser
try{
  await server.listen()
  const args=['--enable-gpu','--enable-unsafe-swiftshader']
  browser=await chromium.launch({channel:'chrome',args}).catch(()=>chromium.launch({args}))
  const page=await browser.newPage({viewport:{width:640,height:512}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto(server.resolvedUrls.local[0]+'tests/portrait.html?bind')
  await page.waitForFunction(()=>window.actor?.drivers?.length)
  const {sheet,report}=await page.evaluate(async()=>{
    const {Retarget}=await import('/src/retarget.ts')
    const w=640,h=512
    const settings={mirror:true,smoothing:.4,sensitivity:1,enableHands:false,enableBody:false}
    const cases=[
      ['Neutral',{}],
      ['Wink',{eyeBlinkLeft:.85}],
      ['Brow lift',{browOuterUpRight:.36,eyeWideRight:.16}],
      ['Smile',{mouthSmileLeft:.54,mouthSmileRight:.37,cheekSquintLeft:.19}],
      ['Squint',{eyeSquintRight:.41,browDownRight:.28}],
      ['Nose wrinkle',{noseSneerRight:.45,mouthUpperUpRight:.12}],
      ['Dimple',{mouthDimpleLeft:.47,mouthSmileLeft:.33}],
      ['Frown',{mouthFrownLeft:.38,mouthFrownRight:.34,browInnerUp:.45}],
    ]
    const canvas=document.createElement('canvas')
    const tile=394,margin=28,space=14,top=83
    canvas.width=margin*2+4*tile+3*space
    canvas.height=top+2*(tile*h/w+58)+margin
    const ctx=canvas.getContext('2d',{willReadFrequently:true})
    ctx.fillStyle='#fff9f7';ctx.fillRect(0,0,canvas.width,canvas.height)
    ctx.fillStyle='#281931';ctx.font='bold 28px system-ui'
    ctx.fillText('Mimi   /   Expression timing',margin,49)
    ctx.font='19px system-ui';ctx.textAlign='right'
    ctx.fillText('Synthetic face scores   ·   First frame after a brief gesture',canvas.width-margin,48)
    const gl=actor.renderer.getContext()
    actor.setView(w,h,18,.5,.36)
    const report={}
    for(const [i,[label,values]] of cases.entries()){
      const track=new Retarget()
      function send(time,peak=false){
        const scores=Object.fromEntries(Object.keys(values).map(k=>[k,.04]))
        if(peak)for(const [k,n] of Object.entries(values))scores[k]+=n
        for(const side of ['Left','Right'])for(const dir of ['In','Out','Up','Down'])scores['eyeLook'+dir+side]=0
        track.arrived('face',time)
        track.observe({channel:'face',span:.17,center:{x:.5,y:.3,z:0},matrix:[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],scores},time)
      }
      function draw(time){
        const rig=track.sample(time,settings)
        actor.draw(rig,0,0,0)
        const pixels=new Uint8Array(w*h*4)
        gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels)
        if(gl.getError()!==gl.NO_ERROR)throw Error('Could not read WebGL expression frame')
        return pixels
      }
      for(let i=0;i<8;i++)send(860+i*19)
      if(!track.calibrate(999))throw Error('Neutral calibration failed')
      const base=draw(1000)
      const count=frame=>{
        let changed=0
        for(let j=0;j<frame.length;j+=4){
          if(Math.abs(frame[j]-base[j])+Math.abs(frame[j+1]-base[j+1])+Math.abs(frame[j+2]-base[j+2])>8)changed++
        }
        return changed
      }
      send(1013,true)
      send(1030)
      const excursionPixels=count(draw(1033))
      const x=margin+i%4*(tile+space),y=top+Math.floor(i/4)*(tile*h/w+58)
      ctx.fillStyle='#ece0e3';ctx.fillRect(x,y,tile,tile*h/w)
      ctx.drawImage(actor.renderer.domElement,x,y,tile,tile*h/w)
      ctx.fillStyle='#802548';ctx.font='600 21px system-ui';ctx.textAlign='center'
      ctx.fillText(label,x+tile/2,y+tile*h/w+32)
      for(let t=1066;t<1380;t+=33){send(t);track.sample(t,settings)}
      const residualPixels=count(draw(1400))
      report[label]={scoreChanges:values,excursionPixels,residualPixels}
    }
    return {sheet:canvas.toDataURL(),report}
  })
  assert.deepEqual(errors,[])
  console.table(report)
  for(const [name,row] of Object.entries(report)){
    assert(name==='Neutral'?row.excursionPixels===0:row.excursionPixels>50,name+' peak missing')
    assert(row.residualPixels<=4,name+' did not settle')
  }
  await writeFile('review/expressions.png',Buffer.from(sheet.split(',')[1],'base64'))
  await writeFile('review/transients.json',JSON.stringify({method:'One 17 ms observation between draws at 0 and 33 ms. Number of changed pixels in the actual 640 by 512 face render.',report},null,2)+'\n')
}finally{await browser?.close();await server.close()}
