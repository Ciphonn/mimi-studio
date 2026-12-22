// The static host has a per-file limit. Keep npm run dev and normal builds on the original GLB.
export async function studioModel() {
  if(import.meta.env.VITE_MIMI_STATIC!=='1')return '/Mimi.glb'
  const parts=await Promise.all([0,1,2,3].map(async i=>{
    const r=await fetch('/assets/model-'+i+'.bin')
    if(!r.ok)throw Error('Missing model part '+i)
    return r.blob()
  }))
  const bytes=new Blob(parts).stream().pipeThrough(new DecompressionStream('gzip'))
  return URL.createObjectURL(await new Response(bytes).blob())
}
