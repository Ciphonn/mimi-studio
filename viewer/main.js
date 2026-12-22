import * as T from 'three'
import {OrbitControls} from '/examples/jsm/controls/OrbitControls.js'
import {GLTFLoader} from '/examples/jsm/loaders/GLTFLoader.js'
const $=q=>document.querySelector(q)
async function boot(){
  const info=await (await fetch('/info')).json()
  $('#name').textContent=' / '+info.name
  const canvas=$('canvas'), frame=$('main')
  const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  const scene=new T.Scene()
  const {scene:model}=await new GLTFLoader().loadAsync('/model.glb')
  scene.add(model)
  const originals=new Map(),clay=new T.MeshStandardMaterial({color:0x5096cd,roughness:.8,side:T.DoubleSide})
  model.traverse(o=>{
    if(!o.isMesh)return
    if(info.mimi){
      const m=o.material
      o.material=new T.MeshBasicMaterial({map:m.map,color:m.color,side:m.side,vertexColors:m.vertexColors,alphaTest:m.alphaTest,transparent:m.transparent,opacity:m.opacity})
    }
    originals.set(o,o.material)
  })
  model.updateMatrixWorld(true)
  const box=new T.Box3().setFromObject(model,true)
  const center=box.getCenter(new T.Vector3()),size=box.getSize(new T.Vector3())
  const length=size.length()
  if(!Number.isFinite(length)||length<1e-7)throw Error('No visible geometry')
  const key=new T.DirectionalLight(0xfff5ef,2.25)
  key.position.set(3,6,4)
  scene.add(key,new T.HemisphereLight(0xffffff,0x9991a5,1.75))
  const cam=new T.OrthographicCamera(-1,1,1,-1,length*.001,length*30)
  const controls=new OrbitControls(cam,canvas)
  controls.minZoom=.25;controls.maxZoom=12
  const axes={front:[0,0,1],back:[0,0,-1],left:[1,0,0],right:[-1,0,0]}
  const guide=$('#guide'),opacity=$('#opacity')
  let side='front',span=1
  const pressed=(el,on)=>el.setAttribute('aria-pressed',String(on))
  function paint(){
    const w=frame.clientWidth,h=frame.clientHeight
    if(!w||!h)return
    const guideHeight=info.mimi?1536/8.6:180
    const px=h*cam.zoom/span
    guide.style.height=(px*guideHeight)+'px'
    const base=info.mimi?(180-768)/8.6:-68
    const dx=info.mimi?({front:2,left:19,back:0,right:13}[side]??0)/8.6:0
    const projection=new T.Vector3(0,base,0).project(cam)
    guide.style.left=(w*(projection.x+1)*.5-dx*px)+'px'
    guide.style.top=(h*(1-projection.y)*.5)+'px'
    guide.hidden=!info.guides||!side||!Number(opacity.value)
    guide.style.opacity=Number(opacity.value)/100
    pressed($('#zoom'),Math.abs(cam.zoom-2)<.001)
    for(const b of document.querySelectorAll('[data-side]'))pressed(b,b.dataset.side===side)
    renderer.render(scene,cam)
  }
  function resize(){
    const w=frame.clientWidth,h=frame.clientHeight
    if(!w||!h)return
    renderer.setSize(w,h)
    span=1.06*Math.max(size.y,Math.hypot(size.x,size.z)*h/w)
    cam.top=span/2;cam.bottom=-cam.top;cam.right=cam.top*w/h;cam.left=-cam.right
    cam.updateProjectionMatrix();paint()
  }
  function snap(which){
    side=which
    if(info.guides)guide.src='/'+side+'.png'
    cam.position.copy(center).addScaledVector(new T.Vector3(...axes[side]),length*3)
    controls.target.copy(center)
    controls.update();paint()
  }
  controls.addEventListener('change',()=>{
    if(side&&cam.getWorldDirection(new T.Vector3()).dot(new T.Vector3(...axes[side]))>-.999999)side=''
    paint()
  })
  for(const b of document.querySelectorAll('[data-side]'))b.onclick=()=>snap(b.dataset.side)
  opacity.parentElement.hidden=!info.guides
  opacity.oninput=()=>side?paint():snap('front')
  let blue=false
  function surface(on){
    blue=on
    for(const [mesh,material] of originals)mesh.material=on?clay:material
    pressed($('#clay'),on);paint()
  }
  $('#clay').onclick=()=>surface(!blue)
  const zoom=value=>{cam.zoom=value;cam.updateProjectionMatrix();paint()}
  $('#zoom').onclick=()=>zoom(cam.zoom===2?1:2)
  $('#reset').onclick=()=>{opacity.value='0';zoom(1);surface(false);snap('front')}
  resize();snap('front')
  new ResizeObserver(resize).observe(frame)
  $('#msg').hidden=true
}
boot().catch(e=>{$('#msg').textContent='Could not open model. '+e.message;console.error(e)})
