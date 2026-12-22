import {readFileSync} from 'node:fs'
import {preview} from 'vite'

// Only override the model for this preview. Never replace the baseline on disk.
export async function studio(glb){
 const data=readFileSync(glb)
 const doc=JSON.parse(data.subarray(20,20+data.readUInt32LE(12)))
 const nodes=new Set(doc.nodes.map(n=>n.name?.replaceAll('.','')))
 const morphs=new Set(doc.meshes.flatMap(m=>m.extras?.targetNames??[]))
 const need=['Head','Torso','PoseRig','LegRig','Chest','Pelvis','Dress']
 for(const side of ['L','R']){
   for(const bone of ['UpperArm','Forearm','Hand','Clavicle','Shin','Thigh','Boot'])need.push(bone+side)
   for(const digit of ['Thumb','Index','Middle','Ring','Pinky'])for(const j of [1,2,3])need.push(digit+j+side)
 }
 const missing=need.filter(k=>!nodes.has(k))
 for(const key of ['jawOpen','mouthClose','eyeBlinkLeft','eyeBlinkRight'])if(!morphs.has(key))missing.push(key)
 if(missing.length)throw Error('Use view for this model. Missing Studio controls: '+missing.join(', '))
 const server=await preview({preview:{host:'127.0.0.1',port:0},plugins:[{
   name:'project-model',
   configurePreviewServer(s){
    s.middlewares.use((req,res,next)=>{
      if(req.url!=='/Mimi.glb')return next()
      res.writeHead(200,{'Content-Type':'model/gltf-binary','Cache-Control':'no-store','Content-Length':data.length}).end(data)
    })
   }
 }]})
 server.printUrls()
 return server
}
