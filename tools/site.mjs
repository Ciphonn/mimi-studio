import {build} from 'vite'
import {readFileSync,writeFileSync,rmSync,readdirSync} from 'node:fs'
import {gzipSync,gunzipSync} from 'node:zlib'
import assert from 'node:assert/strict'
process.env.VITE_MIMI_STATIC='1'
const outDir='review/site'
await build({build:{outDir,emptyOutDir:true}})
const raw=readFileSync('public/Mimi.glb')
const data=gzipSync(raw,{level:4})
const pieces=[]
for(let i=0;i<4;i++){
 const dest=outDir+'/assets/model-'+i+'.bin'
 writeFileSync(dest,data.subarray(Math.floor(i*data.length/4),Math.floor((i+1)*data.length/4)))
 pieces.push(readFileSync(dest))
}
assert(gunzipSync(Buffer.concat(pieces)).equals(raw))
for(const path of readdirSync(outDir,{recursive:true}))if(path.endsWith('.glb'))rmSync(outDir+'/'+path)
