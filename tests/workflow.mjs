import fs from 'node:fs'
import {randomUUID} from 'node:crypto'
import {execFileSync,spawnSync} from 'node:child_process'
import assert from 'node:assert/strict'
import {blender} from '../tools/blender.mjs'

// Isolated synthetic acceptance test using only the shipped Mimi references.
const name='selftest-'+randomUUID()
const dir='projects/'+name
const run=(cmd,...args)=>execFileSync(process.execPath,['tools/avatar.mjs',cmd,name,...args],{encoding:'utf8'})
const reject=(cmd,why,...args)=>{
 const r=spawnSync(process.execPath,['tools/avatar.mjs',cmd,name,...args],{encoding:'utf8'})
 assert.notEqual(r.status,0)
 assert.match(r.stderr,why)
}
try{
 run('init','art/Mimi-concept-01.png')
 reject('board',/Missing/)
 for(const v of ['front','back','left','right'])fs.copyFileSync('art/'+v+'.png',dir+'/art/'+v+'.png')
 fs.copyFileSync('art/front.png',dir+'/art/back.png')
 reject('board',/Duplicate/)
 fs.copyFileSync('art/back.png',dir+'/art/back.png')
 run('board')
 const {id}=JSON.parse(fs.readFileSync(dir+'/board.json'))
 reject('scene',/Approval required/)
 reject('approve',/board ID/,'wrong','fixture only')
 run('approve',id,'TEST FIXTURE ONLY')
 fs.copyFileSync('art/back.png',dir+'/art/front.png')
 reject('scene',/current board/)
 fs.copyFileSync('art/front.png',dir+'/art/front.png')
 if(process.argv.includes('--blender')){
  const rig=process.argv.includes('--rig')
  console.log(run('scene',...rig?['--rig']:[]))
  reject('scene',/protected/)
  reject('export',/Unedited starter/)
  const file=dir+'/avatar.blend'
  const edit=rig?'bpy.data.objects["Head"]["fixture"]=1':'bpy.ops.mesh.primitive_monkey_add()'
  blender([file,'--python-expr','import bpy; assert len(bpy.data.cameras)>=4;assert all(i.packed_file for i in bpy.data.images if "reference" in i.name);'+edit+';bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)'])
  console.log(run('export').slice(-350))
  assert.match(run('status'),/exportCurrent: true/)
  if(rig){
   const {studio}=await import('../tools/studio.mjs')
   const server=await studio(dir+'/avatar.glb')
   try{
    const r=await fetch(server.resolvedUrls.local[0]+'Mimi.glb')
    assert.deepEqual(Buffer.from(await r.arrayBuffer()),fs.readFileSync(dir+'/avatar.glb'))
   }finally{await server.close()}
  }
  fs.appendFileSync(file,'changed')
  reject('view',/stale export/)
 }
 console.log('Approval, image drift and workflow checks passed')
}finally{fs.rmSync(dir,{recursive:true,force:true})}
