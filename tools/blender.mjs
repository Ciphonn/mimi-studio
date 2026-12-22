import {mkdirSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
mkdirSync('review',{recursive:true})
export function blender(args){
  const run=spawnSync(process.env.BLENDER || 'blender',['-b','--factory-startup','--disable-autoexec','-t','4','--python-exit-code','1',...args],{stdio:'inherit'})
  if (run.status!==0)throw run.error??new Error('Blender failed')
}
if (import.meta.main){
  if(process.argv[2]==='mimi')blender(['-P','blender/edit.py'])
  else if (process.argv[2]==='check')blender([process.argv[3]??'blender/Mimi.blend','-P','blender/check-blend.py'])
  else throw Error('Expected mimi or check')
}
