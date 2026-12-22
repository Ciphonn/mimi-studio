import fs from 'node:fs'
import path from 'node:path'
import {createHash} from 'node:crypto'
import {PNG} from 'pngjs'
import {blender} from './blender.mjs'

const [action,name,arg,...rest]=process.argv.slice(2)
const views=['front','back','left','right']
const digest=data=>createHash('sha256').update(data).digest('hex')
const hash=file=>digest(fs.readFileSync(file))
function requireThat(ok,msg){if(!ok)throw new Error(msg)}
function main(){
  if(!action||action==='help'){
    console.log('Do you have a concept image for the VTuber you want to make?\nRead AGENTS.md first.\nCommands: init NAME CONCEPT | board NAME | approve NAME BOARD_ID "USER REPLY" | status NAME | scene NAME [--rig] | export NAME | view NAME | studio NAME')
    return
  }
  requireThat(/^[a-z][a-z0-9-]{0,47}$/.test(name??''),'Use a short lowercase name, letters, numbers and hyphens.')
  const dir=path.resolve('projects',name)
  const file=leaf=>path.join(dir,leaf)
  const write=(key,obj)=>fs.writeFileSync(file(key),JSON.stringify(obj,null,2)+'\n')
  const read=key=>fs.existsSync(file(key))?JSON.parse(fs.readFileSync(file(key),'utf8')):null
  const stateFile='project.json'
  const model=file('avatar.blend'),glb=file('avatar.glb')
  if(action==='init'){
    requireThat(arg,'Supply the concept path (PNG, JPEG or WebP).')
    const src=fs.readFileSync(arg),kind=src.subarray(0,12).toString('latin1')
    const ext=kind.startsWith('\x89PNG\r\n\x1a\n')?'png':kind.startsWith('\xff\xd8\xff')?'jpg':kind.startsWith('RIFF')&&kind.endsWith('WEBP')?'webp':null
    requireThat(ext,'Expected a PNG, JPEG or WebP concept file.')
    fs.mkdirSync('projects',{recursive:true})
    fs.mkdirSync(dir)
    fs.mkdirSync(file('art'))
    const concept='art/concept.'+ext
    fs.writeFileSync(file(concept),src)
    write(stateFile,{name,concept,created:new Date().toISOString()})
    fs.copyFileSync('docs/turnarounds.md',file('PROMPTS.md'))
    console.log(dir,'\nGenerate art/{front,back,left,right}.png with the agent’s image tool. See PROMPTS.md.')
    return
  }
  const project=read(stateFile)
  requireThat(project?.name===name,'Initialize the project first.')
  const approved=read('approval.json')
  const paths=[project.concept,...views.map(v=>'art/'+v+'.png')]
  const missing=paths.filter(p=>!fs.existsSync(file(p)))
  if(action==='status'&&missing.length)return console.log('Missing',missing.join(', '))
  requireThat(!missing.length,'Missing '+missing.join(', '))
  const id=digest(paths.map(p=>hash(file(p))).join(':')).slice(0,20)
  const board=read('board.json')
  if(action==='board'){
    const images=paths.slice(1).map(p=>PNG.sync.read(fs.readFileSync(file(p))))
    const {width,height}=images[0]
    requireThat(width<height&&images.every(i=>i.width===width&&i.height===height),'Four equal-size portrait PNGs required.')
    requireThat(new Set(images.map(i=>digest(i.data))).size===4,'Duplicate views. Generate each direction separately.')
    const html='<!doctype html><meta charset="utf-8"><title>'+name+' — turnaround</title><style>body{font:16px system-ui;color:#272037;text-align:center}main{display:flex;flex-wrap:wrap}figure{margin:0;flex:1 1 220px}img{width:100%;height:72vh;object-fit:contain}</style><h1>'+name+'</h1><a href="'+project.concept+'">Original concept</a><main>'+views.map(v=>'<figure><a href="art/'+v+'.png"><img src="art/'+v+'.png" alt="'+v+'"></a><figcaption>'+v+'</figcaption></figure>').join('')+'</main><p>Review '+id+'</p>'
    fs.writeFileSync(file('board.html'),html)
    write('board.json',{id,width,height})
    console.log(file('board.html'),id,'\nShow all four images. Ask for explicit approval and wait.')
    return
  }
  if(action==='status'){
    return console.log({name,id,boardCurrent:board?.id===id,approved:approved?.id===id,
      sceneCurrent:read('scene.json')?.id===id,exportCurrent:currentExport(),nextNotes:file('HANDOFF.md')})
  }
  requireThat(board?.id===id,'Generate and show the current board first. Input images have changed or were never reviewed.')
  if(action==='approve'){
    requireThat(arg===id&&rest.join(' ').trim(),'Use the reviewed board ID and the user’s explicit approval quote.')
    requireThat(!approved||approved.id!==id,'This set is already approved.')
    write('approval.json',{id,reply:rest.join(' '),at:new Date().toISOString()})
    const goal='Build '+name+' from the approved concept and four views. Deliver the editable Blender character, embedded GLB, reviewed comparisons, checks and a running local 360° viewer. Disclose unresolved issues.'
    const record='# Goal\n\n'+goal+'\n\nBoard '+id+'\n'
    fs.writeFileSync(file('GOAL.md'),record)
    fs.appendFileSync(file('HANDOFF.md'),'\n## '+new Date().toISOString()+'\n\nApproved '+id+'. Start with proportions and silhouette.\n')
    console.log(goal,'\nSet this goal in your agent now. Read docs/build.md.')
    return
  }
  requireThat(approved?.id===id,'Approval required for the current images.')
  function currentExport(){
    const token=read('export.json')
    return token?.id===id&&fs.existsSync(model)&&fs.existsSync(glb)&&token.blend===hash(model)&&token.glb===hash(glb)
  }
  if(action==='scene'){
    requireThat(!fs.existsSync(model),'Existing scene protected. Archive the previous revision before starting another.')
    requireThat(!arg||arg==='--rig','Optional argument: --rig')
    blender([...(arg?['blender/Mimi.blend']:[]),'-P','blender/project.py','--',dir,arg?'rig':'empty'])
    write('scene.json',{id,base:arg?'rig':'empty',initial:hash(model)})
    console.log('Starter only. Model the approved character in',model)
    return
  }
  requireThat(read('scene.json')?.id===id,'Create a scene for the approved references first.')
  if(action==='export'){
    requireThat(hash(model)!==read('scene.json').initial,'Unedited starter. Save your modeled character before export.')
    blender([model,'-P','blender/export.py','--',dir])
    write('export.json',{id,blend:hash(model),glb:hash(glb),at:new Date().toISOString()})
    console.log(glb)
    return
  }
  if(action==='view'||action==='studio'){
    requireThat(currentExport(),'Missing or stale export. Re-export the current Blender scene.')
    if(action==='studio')return import('./studio.mjs').then(({studio})=>studio(glb))
    return import('./view.mjs').then(({serve})=>serve(glb,dir))
  }
  throw Error('Unknown action. Run npm run avatar for help.')
}
try{await main()}catch(e){console.error(e.message);process.exitCode=1}
