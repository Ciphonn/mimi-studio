import {createServer} from 'node:http'
import {createReadStream,statSync} from 'node:fs'
import {basename,join} from 'node:path'
import {once} from 'node:events'

export async function serve(glb='public/Mimi.glb',dir){
  if (!glb.toLowerCase().endsWith('.glb') || !statSync(glb).isFile()) throw Error('Expected an embedded GLB file')
  const paths=new Map([['/','viewer/index.html'],['/main.js','viewer/main.js'],['/mimi.svg','public/mimi.svg'],['/model.glb',glb]])
  for(const p of ['build/three.module.js','build/three.core.js','examples/jsm/controls/OrbitControls.js',
    'examples/jsm/loaders/GLTFLoader.js','examples/jsm/utils/BufferGeometryUtils.js','examples/jsm/utils/SkeletonUtils.js']){
    paths.set('/'+p,'node_modules/three/'+p)
  }
  const guides=dir||glb==='public/Mimi.glb'
  if(guides)for(const side of ['front','back','left','right'])paths.set('/'+side+'.png',join(dir??'.','art',side+'.png'))
  const info=JSON.stringify({name:dir?basename(dir):basename(glb,'.glb'),guides:!!guides,mimi:!dir&&glb==='public/Mimi.glb'})
  const server=createServer((req,res)=>{
    res.setHeader('Cache-Control','no-store')
    res.setHeader('Cross-Origin-Resource-Policy','same-origin')
    res.setHeader('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob: data:; frame-ancestors 'none'")
    if(!/^127\.0\.0\.1:\d+$/.test(req.headers.host??''))return res.writeHead(403).end()
    if(req.url==='/info')return res.writeHead(200,{'Content-Type':'application/json'}).end(info)
    const path=paths.get(req.url)
    if(!path)return res.writeHead(404).end()
    const mime={html:'text/html; charset=utf-8',js:'text/javascript',glb:'model/gltf-binary',png:'image/png',svg:'image/svg+xml'}
    res.setHeader('Content-Type',mime[path.split('.').pop()])
    createReadStream(path).on('error',()=>res.destroy()).pipe(res)
  })
  server.listen(Number(process.env.VIEW_PORT||0),'127.0.0.1')
  await once(server,'listening')
  const url='http://127.0.0.1:'+server.address().port+'/'
  console.log('Local 360° review:',url)
  return {server,url}
}
if(import.meta.main)await serve(process.argv[2])
