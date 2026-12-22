import {serve} from '../tools/view.mjs'
import {chromium} from 'playwright'
import {mkdirSync} from 'node:fs'
import assert from 'node:assert/strict'
mkdirSync('review',{recursive:true})
const {server,url}=await serve()
let browser
try{
  const args=['--enable-unsafe-swiftshader']
  browser=await chromium.launch({channel:'chrome',args}).catch(()=>chromium.launch({args}))
  const page=await browser.newPage({viewport:{width:1100,height:860}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
  await page.goto(url)
  await page.waitForSelector('#msg[hidden]',{state:'attached',timeout:30000})
  const shots=[]
  for(const s of ['front','left','back','right']){
    const button=page.locator('[data-side='+s+']')
    await button.click()
    assert.equal(await button.getAttribute('aria-pressed'),'true')
    const image=await page.screenshot({path:'review/'+s+'.png'})
    assert(image.length>48000)
    shots.push(image)
  }
  assert(!shots[0].equals(shots[2]))
  await page.click('#reset')
  await page.click('#clay')
  await page.click('#zoom')
  await page.locator('#opacity').focus()
  await page.keyboard.press('End')
  await page.waitForSelector('#guide:visible')
  await page.keyboard.press('Home')
  await page.screenshot({path:'review/clay.png'})
  await page.mouse.move(540,440)
  await page.mouse.down()
  await page.mouse.move(735,460,{steps:4})
  await page.mouse.up()
  assert.equal(await page.locator('[data-side][aria-pressed=true]').count(),0)
  await page.click('#reset')
  await page.setViewportSize({width:390,height:780})
  await page.screenshot({path:'review/phone.png'})
  assert.deepEqual(errors,[])
  console.log('Four angles, orbit drag, overlay, clay, reset and zoom passed.')
}finally{await browser?.close();server.closeAllConnections();server.close()}
