import {clearCollar} from './neck'
import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { Arms } from './arms'
import { Legs } from './legs'
import { attachments, type Attachment } from './dynamics'
import type { Rig } from './rig'

/** Use the authored sRGB palettes and baked vertex gradients, with view-space key and kick lights. */
function paint(m:T.MeshStandardMaterial,shadow:{value:number},emotion:{value:T.Vector3},bend?:T.Vector3[]){
  const name=m.name
  const skin=/skin/i.test(name),hair=/lock|strand|tress|root/i.test(name)
  const luster=/luster/i.test(name)
  const metal=/metal|gold/i.test(name),jewel=/gem/i.test(name)
  const satin=/satin|silk/i.test(name),velvet=/velvet/i.test(name),lace=/lace/i.test(name)
  const opera=name==='BODY_VELVET', beret=name==='BeretVelvet'
  const unlit=/FaceInk/i.test(name)
  const neck=name==='BODY_SKIN', porcelain=name.startsWith('FaceSkin.Porcelain'), ear=name==='FaceSkin.Helix'
  const closedSurface=porcelain||neck||ear||beret||opera||velvet||luster
  const mat=new T.MeshBasicMaterial({
    name,map:m.map,color:m.color,vertexColors:m.vertexColors,side:luster?T.FrontSide:T.DoubleSide,
    transparent:m.transparent,alphaTest:m.alphaTest,opacity:m.opacity,depthWrite:m.depthWrite
  })
  if(unlit)return mat
  mat.customProgramCacheKey=()=>[skin,neck,porcelain,ear,hair,luster,metal,jewel,satin,velvet,lace,opera,beret,!!bend].join('.')
  mat.onBeforeCompile=s=>{
    if(neck){
      s.uniforms.chinOffset=shadow
      s.fragmentShader='uniform float chinOffset;\n'+s.fragmentShader
    }
    if(porcelain){
      s.uniforms.emotion=emotion
      s.vertexShader='varying vec3 faceSurface;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfaceSurface=position;')
      s.fragmentShader='varying vec3 faceSurface;uniform vec3 emotion;\n'+s.fragmentShader
    }
    // The second UV set carries per-lock rim and gloss weights.
    // glTF inverts the vertical coordinate on export.
    const response=hair?'#ifndef USE_UV1\nattribute vec2 uv1;\n#endif\nvarying vec2 silkResponse;\n':''
    s.vertexShader=response+'varying vec2 strand; varying vec3 vN; varying vec3 vKeyV; varying vec3 vBounceV;\n'+s.vertexShader
      .replace('#if defined ( USE_ENVMAP ) || defined ( USE_SKINNING )','#if 1')
      .replace('#include <defaultnormal_vertex>','#include <defaultnormal_vertex>\nvN=transformedNormal;strand=uv;vKeyV=normalize((viewMatrix*vec4(-.47,.71,.69,0.)).xyz);vBounceV=normalize((viewMatrix*vec4(.79,-.605,.04,0.)).xyz);'+(hair?'silkResponse=vec2(uv1.x,1.-uv1.y);':''))
    if(neck){
      // Distance to the clavicle in the rest mesh, before skinning moves the shoulders.
      s.vertexShader='attribute float _fold; varying vec3 vClavicle;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
        // Release the near-contact shadow independently as each arm lifts.
        #if defined(USE_COLOR) && defined(USE_MORPHTARGETS)
          float opening=position.x<0.?morphTargetInfluences[0]:morphTargetInfluences[1];
          vColor.rgb*=mix(vec3(1.),exp(_fold*vec3(.95,2.33,2.47)),.92*opening);
        #endif
        float uBone=abs(position.x);
        float hBone=-position.y;
        float lineBone=18.63-.184*uBone+.16*sin(.69*uBone);
        float weightBone=smoothstep(1.6,4.,uBone)*(1.-smoothstep(8.02,12.3,uBone))*smoothstep(.65,3.,position.z);
        float fold=smoothstep(7.2,9.8,uBone)*(1.-smoothstep(12.33,16.25,uBone))
          *smoothstep(18.55,22.98,hBone)*(1.-smoothstep(27.06,30.6,hBone))*smoothstep(-1.4,2.6,position.z);
        vClavicle=vec3(hBone-lineBone-.32,.85*weightBone,fold);
      `)
      s.fragmentShader='varying vec3 vClavicle;\n'+s.fragmentShader
    }
    if(beret){
      // Keep the nap locked to the cloth through head turns and zoom.
      s.vertexShader='varying vec3 napPoint;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nnapPoint=position;')
      s.fragmentShader=`varying vec3 napPoint;
        float fleck(vec3 p){
          p=fract(p*vec3(.1031,.103,.0973));
          p+=dot(p,p.yzx+33.33);
          return fract((p.x+p.y)*p.z);
        }
        float pile(vec3 p){
          vec3 c=floor(p),t=fract(p);t=t*t*(3.-2.*t);
          vec3 u=vec3(1.,0.,0.),v=u.yxz,w=u.yzx;
          return mix(mix(mix(fleck(c),fleck(c+u),t.x),mix(fleck(c+v),fleck(c+v+u),t.x),t.y),
                     mix(mix(fleck(c+w),fleck(c+w+u),t.x),mix(fleck(c+w+v),fleck(c+w+v+u),t.x),t.y),t.z);
        }
      `+s.fragmentShader
    }
    if(hair)s.fragmentShader=`
      float petal(vec2 p,vec2 center,vec2 size,float slope){
        vec2 d=p-center;d.y-=slope*d.x;
        float a=dot(abs(d),1./size);
        float fw=fwidth(a);
        float w=clamp(fw*.45,.09,.35);
        return (1.-smoothstep(.35,1.1,fw))*(1.-smoothstep(1.-w,1.+w,a));
      }
    `+s.fragmentShader
    if(bend){
      // Monotone cubic Hermite interpolation between the three suspended sections.
      // Normalized normals prevent specular/contour wobble across long curved curls.
      s.uniforms.bend={value:bend}
      s.vertexShader='uniform vec3 bend[3];\n'+s.vertexShader
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          float along=max(-position.y/17.,0.);
          float depthU=min(along,3.);
          vec3 s0=bend[0];
          vec3 s1=bend[1]-bend[0];
          vec3 s2=bend[2]-bend[1];
          vec3 a=depthU<1.?vec3(0.):(depthU<2.?bend[0]:bend[1]);
          vec3 b=depthU<1.?bend[0]:(depthU<2.?bend[1]:bend[2]);
          vec3 raw0=depthU<1.?vec3(0.):(depthU<2.?bend[1]*.5:(bend[2]-bend[0])*.5);
          vec3 raw1=depthU<1.?bend[1]*.5:(depthU<2.?(bend[2]-bend[0])*.5:s2);
          vec3 segLim=1.5*abs(b-a);
          vec3 d0=depthU<1.?vec3(0.):clamp(raw0,-segLim,segLim);
          vec3 d1=clamp(raw1,-segLim,segLim);
          float t=depthU>=3.?1.:fract(depthU);
          vec3 c=3.*(b-a)-2.*d0-d1;
          vec3 d=d0+d1-2.*(b-a);
          transformed+=a+t*(d0+t*(c+d*t))+(along-depthU)*d1;
          vec3 grad=(d0+t*(2.*c+3.*d*t))/17.;
          vN=normalize(normalMatrix*normalize(vec3(normal.x,(normal.y+dot(normal.xz,grad.xz))/max(.55,1.-grad.y),normal.z)));
        `)
    }
    s.fragmentShader=(hair?'varying vec2 silkResponse;\n':'')+'varying vec2 strand; varying vec3 vN; varying vec3 vKeyV; varying vec3 vBounceV;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
      vec3 n=normalize(vN);
      ${closedSurface?'if(!gl_FrontFacing)n=-n;':'if(n.z<0.)n=-n;'}
      vec3 key=normalize(vKeyV);
      float l=dot(n,key);
      float fresnel=1.-abs(n.z);
      float silk=dot(n,normalize(key+vec3(0,0,1)));
      vec3 ramp=mix(vec3(.57,.41,.58),vec3(.87,.8,.9),smoothstep(-.1,.03,l));
      ramp=mix(ramp,vec3(1.09,1.06,1.02),smoothstep(.02,.86,l));
      vec3 rim=mix(vec3(1.,.61,.45),vec3(.62,.49,1.),.5+.5*n.x);
      float edge=pow(fresnel,3.)*smoothstep(-.39,.2,n.y);
      ${beret?`
        float grain=mix(pile(napPoint*6.8),.5,smoothstep(.36,1.24,length(fwidth(napPoint))*6.8));
        float nap=.46+.76*grain+.43*pile(napPoint*1.32);
        outgoingLight*=vec3(.61,.62,.73)*nap;
      `:``}
      ${skin?`
        ${porcelain||ear||neck?`
          // Unified porcelain/ear/neck shadow ramp eliminates abrupt cheek-to-ear and chin-to-neck seams.
          outgoingLight*=mix(vec3(.93,.78,.76),vec3(1.01,1.,1.),smoothstep(-.56,.28,l));
        `:`
          outgoingLight*=mix(vec3(.85,.586,.61),vec3(1.01,1.,1.),smoothstep(-.35,.18,l));
        `}
        ${ear?`
          outgoingLight=mix(outgoingLight,vec3(.88,.51,.46),.16);
        `:``}
        outgoingLight+=${ear?'.010':'.055'}*rim*edge;
        ${neck?`
          outgoingLight=mix(outgoingLight,diffuseColor.rgb,vClavicle.z*.876);
          float clavicle=vClavicle.x;
          float raised=exp(-pow(abs(clavicle+.43)/.33,2.));
          float line=exp(-pow(abs(clavicle-.034)/.15,2.));
          float bed=exp(-pow(abs(clavicle-.28)/.54,2.));
          outgoingLight*=1.+vClavicle.y*(vec3(.07,.12,.11)*raised-vec3(.21,.44,.49)*line-vec3(.08,.21,.23)*bed);
          // Soft modulated chin shadow instead of a constant unlit patch cliff.
          float sun=smoothstep(.42,.58,strand.x-chinOffset)*(1.-strand.y);
          outgoingLight*=mix(vec3(.84,.64,.62),vec3(1.),sun);
        `:porcelain?`
          // Rest coordinates attach highlights to the sculpt through skin movement.
          if(faceSurface.z>6. && (emotion.x>.001||emotion.y>.001)){
            float u=abs(faceSurface.x), v=-faceSurface.y;
            vec2 blush=vec2((u-4.6)*.46,(v-2.38)*.90);
            outgoingLight=mix(outgoingLight,vec3(1.,.135,.24),emotion.x*.44*exp(-dot(blush,blush)));
            float phase=fract(emotion.z+step(0.,faceSurface.x)*.43);
            float lengthT=1.14+3.85*phase*phase;
            float x=u-4.79+.12*(v-.84);
            vec2 q=vec2(x/.206,(v-lengthT)/.325);
            float drop=1.-smoothstep(.76,1.06,length(q));
            float streak=(1.-smoothstep(.025,.115,abs(x)))*smoothstep(.5,.85,v)*(1.-smoothstep(lengthT,lengthT+.2,v));
            float pool=1.-smoothstep(.78,1.1,length(vec2((u-4.54)/.72,(v-.77)/.135)));
            float fadeT=1.-smoothstep(.82,1.,phase);
            float gleam=1.-smoothstep(.12,.48,length(q+vec2(.32,.35)));
            float water=max(.9*pool,max(.48*streak,.82*drop)*fadeT);
            outgoingLight=mix(outgoingLight,mix(vec3(.47,.8,.98),vec3(1.),max(gleam,1.-smoothstep(.02,.078,abs(x+.055)))),emotion.y*water);
          }
          float bounce=smoothstep(.20,.82,dot(n,normalize(vBounceV)));
          outgoingLight+=bounce*(vec3(.002,.007,.007)+vec3(.018,.020,.019)*(1.-smoothstep(.22,.46,n.z)));
        `:``}
      `:metal||jewel?`
        float band=.55+.53*smoothstep(-.08,.12,n.y)+.28*n.x;
        float shine=smoothstep(.93,.985,silk)+.78*smoothstep(.67,.93,dot(n,normalize(vec3(.69,-.63,.47))));
        float shineLine=pow(max(0.,1.-abs(n.y-.04+n.x*.37)),16.);
        outgoingLight=outgoingLight*band+vec3(1.,.87,.62)*(.6*shine+.44*shineLine)+.39*rim*edge;
        outgoingLight+=vec3(.9,.88,.86)*smoothstep(.986,.997,silk);
      `:`
        outgoingLight*=ramp;
        outgoingLight+=rim*edge*${hair?'.18*silkResponse.x':luster?'.14':'.102'};
        outgoingLight+=vec3(.09,.046,.042)*pow(max(0.,silk),${hair?'42.':satin?'30.':velvet?'48.':'18.'})*${velvet?'.22':lace?'.15':satin?'1.19':'1.'};
        ${velvet&&!opera&&!beret?'outgoingLight+=vec3(.035,.018,.042)*edge;':''}
        ${luster?'outgoingLight*=smoothstep(0.,.18,n.z);':''}
      `}
      ${beret?`
        float soft=(1.-smoothstep(.19,.81,n.z))*smoothstep(-.25,.51,l);
        float grazed=smoothstep(.67,.93,dot(n,vec3(-.89,.46,-.01)))*(1.-smoothstep(.18,.63,n.z));
        outgoingLight+=vec3(.038,.026,.12)*soft*nap+vec3(.044,.027,.116)*grazed;
      `:``}
      ${hair?`
        // Transverse sheen and fine parallel highlights in each lock's own UV frame.
        float s=strand.x,t=strand.y;
        float slope=sin(t*6.+s*3.);
        float k=s+.028*slope;
        float fine=1.-smoothstep(.009,.04,fwidth(k));
        float fibers=fine*(.065*sin(78.*k)+.032*cos(183.*k+.04*t))+.027*sin(48.*k+t*3.);
        float blaze=.21+.32*sin(18.*k)+.15*cos(39.*k);
        float falloff=1.-smoothstep(.33,.5,abs(.5-s));
        float window=sin(t*15.7+.72*slope+sin(s*32.)*.125+sin(s*11.)*.17);
        float stripe=smoothstep(.72,.85,window)*smoothstep(-.34,.52,l);
        float ribbon=smoothstep(.4,.95,cos(23.*k+sin(t*18.)))*smoothstep(.17,.75,l);
        float sparkle=(.036+.32*max(0.,blaze))*stripe+.038*ribbon;
        outgoingLight*=1.+silkResponse.y*(fibers*.42+.056*sin(26.*k));
        outgoingLight+=vec3(1.,.58,.47)*sparkle*falloff*silkResponse.y;
        outgoingLight+=vec3(.14,.027,.04)*(1.-falloff)*smoothstep(.15,.7,l)*silkResponse.x;
        outgoingLight+=vec3(.19,.034,.042)*smoothstep(.06,.36,l)*smoothstep(.33,.77,fresnel)*silkResponse.x;
        outgoingLight+=vec3(.87,.34,.22)*edge*smoothstep(-.08,.58,-n.x)*silkResponse.x;
        // Match the broken silk reflections in the Blender lock chart.
        float rootT=1.-t;
        float u=s+.018*sin(rootT*7.+s*2.6);
        vec2 pt=vec2(u,rootT);
        float arc=.438+.061*(u-.46)+.011*sin(u*15.);
        float cut=max(petal(pt,vec2(.29,arc),vec2(.077,.045),.29),
                      petal(pt,vec2(.39,arc-.008),vec2(.031,.052),.22));
        cut=max(cut,petal(pt,vec2(.53,arc+.001),vec2(.104,.028),.09));
        cut=max(cut,petal(pt,vec2(.664,arc+.016),vec2(.041,.039),.17));
        cut=max(cut,petal(pt,vec2(.735,arc+.011),vec2(.014,.042),.23));
        cut=max(cut,petal(pt,vec2(.218,arc-.013),vec2(.018,.028),.32));
        cut+=.55*petal(pt,vec2(.43,.155+.012*sin(u*15.)),vec2(.25,.016),-.043);
        cut+=.49*petal(pt,vec2(.28,.68),vec2(.049,.035),-.1);
        cut+=.53*petal(pt,vec2(.756,.777),vec2(.09,.018),.18);
        float slice=petal(pt,vec2(.157,.48),vec2(.014,.383),-.01)+.78*petal(pt,vec2(.8,.4),vec2(.009,.272),.006);
        float gleam=.84*petal(pt,vec2(.085,.51),vec2(.022,.34),0.)+.87*petal(pt,vec2(.951,.39),vec2(.021,.221),.01);
        float lit=smoothstep(-.24,.56,l)*smoothstep(.09,.38,n.z);
        outgoingLight*=mix(vec3(.82,.69,.84),vec3(1.12,.89,1.05),smoothstep(-.17,.52,l));
        outgoingLight*=mix(vec3(1.),vec3(.63,.43,.55),slice);
        outgoingLight+=(1.-.82*smoothstep(.18,.35,silkResponse.y))*silkResponse.x*lit*min(1.,cut)*vec3(1.05,.39,.31);
        float napRim=1.-smoothstep(.014,.12,min(s,1.-s));
        float band=smoothstep(.81,.98,cos(6.283*(u-.05)))*smoothstep(.08,.26,rootT)*(1.-smoothstep(.72,.976,rootT));
        outgoingLight+=vec3(.147,.024,.032)*(gleam+.48*band+.29*napRim)*silkResponse.x*smoothstep(-.07,.63,l);
        outgoingLight+=vec3(.37,.191,.125)*smoothstep(.36,.87,dot(n,vec3(-.89,.46,-.01)))*(1.-smoothstep(.39,.86,n.z))*silkResponse.x;
      `:``}
      // Warm contours wrap cleanly across moving skin/hair with matched delicate thickness.
      ${jewel?'':`
        float contour=1.-smoothstep(.028,${skin?'.204':hair?'.26':'.306'},abs(n.z));
        ${porcelain||neck||ear?`
          float widthN=clamp(fwidth(n.z),.008,.045);
          contour=${ear?'.12':neck?'.20':'.32'}*(1.-smoothstep(.0,1.12*widthN,abs(n.z)));
        `:``}
        vec3 ink=${skin?'vec3(.33,.09,.085)':hair?'vec3(.084,.004,.016)':'vec3(.131,.034,.044)'};
        outgoingLight=mix(outgoingLight,ink,contour*${ear?'.35':porcelain?'.48':neck?'.55':skin?'.72':hair?'.58':'.46'});
      `}
      ${opera?`
        // A soft silk key reveals the joints and the convex thumb pad on dark gloves.
        float glove=smoothstep(.689,.71,strand.x);
        float pad=pow(max(0.,dot(n,normalize(vec3(-.42,.38,.82)))),6.);
        outgoingLight+=glove*vec3(.028,.014,.037)*(pad+.11);
        if(strand.x>.02){
          float turn=(1.-smoothstep(.20,.65,n.z))*smoothstep(.095,.285,n.z);
          float warm=smoothstep(.39,.88,dot(n,vec3(-.87,.44,-.22)));
          float cool=smoothstep(.38,.94,dot(n,vec3(.89,.34,-.30)));
          outgoingLight+=turn*(vec3(.32,.158,.179)*warm+vec3(.16,.079,.21)*cool);
          outgoingLight=mix(vec3(.021,.01,.034),outgoingLight,smoothstep(.03,.19,n.z));
        }
      `:``}
      #include <opaque_fragment>
    `)
  }
  return mat
}
type Driver={mesh:T.Mesh;channels:[string,number][]}
const up=new T.Vector3(0,1,0)
const upsideDown=new T.Quaternion(1,0,0,0)
export class Avatar {
  renderer:T.WebGLRenderer
  camera=new T.OrthographicCamera(-1,1,1,-1,1,510)
  bindPose=false
  private bindRotations=new Map<T.Object3D,T.Quaternion>()
  setBindPose(on:boolean){
    this.bindPose=on
    if(!on)return
    for(const [bone,rotation] of this.bindRotations)bone.quaternion.copy(rotation)
    for(const s of this.springs)s.reset()
    this.legs?.reset()
  }
  scene=new T.Scene()
  private emotion={value:new T.Vector3()}
  private chinOffset={value:0}
  head!:T.Object3D
  torso!:T.Object3D
  private reachArms:[string,T.Object3D|undefined][] = []
  arms?:Arms
  drivers:Driver[]=[]
  legs?:Legs
  pelvis?:T.Object3D
  legRig?:T.Object3D
  dress?:T.Object3D
  chest?:T.Object3D
  springs:Attachment[]=[]
  yaw=0; elevation=0
  collarLimit=true
  constructor(canvas:HTMLCanvasElement){
    this.renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'high-performance'})
  }
  async load(url='/Mimi.glb'){
    const {scene}=await new GLTFLoader().loadAsync(url)
    this.head=scene.getObjectByName('Head')!
    this.torso=scene.getObjectByName('Torso')!
    this.reachArms=['R','L'].map(side=>[side,this.torso.getObjectByName('UpperArm'+side)])
    const materials=new Map<T.Material,T.Material>()
    const outline:T.Mesh[]=[]
    this.springs=attachments(scene)
    scene.traverse(obj=>{
      if(obj instanceof T.Bone)this.bindRotations.set(obj,obj.quaternion.clone())
      if(!(obj instanceof T.Mesh))return
      const m=obj.material
      const tail=this.springs.find(s=>s.node.name.includes('Tail')&&(s.node===obj||s.node===obj.parent))
      if(tail)obj.material=paint(m,this.chinOffset,this.emotion,tail.points)
      else{
        if(!materials.has(m))materials.set(m,paint(m,this.chinOffset,this.emotion))
        obj.material=materials.get(m)!
      }
      if(!(obj instanceof T.SkinnedMesh)&&/FaceSkin\.Porcelain|^Locks$|^Velvet$/.test(m.name)&&!obj.name.includes('Tail'))outline.push(obj)
      if(obj.morphTargetDictionary){
        this.drivers.push({mesh:obj,channels:Object.entries(obj.morphTargetDictionary)})
      }
      if(obj instanceof T.SkinnedMesh)obj.frustumCulled=false
    })
    for(const obj of outline){
      const matName=(obj.material as T.Material).name
      const skin=matName.startsWith('Face')
      const ear=matName==='FaceSkin.Helix'
      const ink=new T.MeshBasicMaterial({color:ear?0xa56969:skin?0x9c5a5c:0x56213e,side:T.BackSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1})
      ink.customProgramCacheKey=()=>ear?'ear-outline':skin?'face-outline':'strand-outline'
      ink.onBeforeCompile=s=>{s.vertexShader=s.vertexShader.replace('#if defined ( USE_ENVMAP ) || defined ( USE_SKINNING )','#if 1').replace('#include <begin_vertex>','#include <begin_vertex>\ntransformed+=normalize(objectNormal)*'+(ear?'.012':skin?'.024':'.034')+';')}
      const hull=new T.Mesh(obj.geometry,ink)
      hull.morphTargetInfluences=obj.morphTargetInfluences
      obj.add(hull)
    }
    this.scene.add(scene)
    if(scene.getObjectByName('PoseRig'))this.arms=new Arms(scene)
    this.pelvis=scene.getObjectByName('Pelvis')
    this.legRig=scene.getObjectByName('LegRig')
    this.dress=scene.getObjectByName('Dress')
    this.chest=scene.getObjectByName('Chest')
    if(this.legRig)this.legs=new Legs(scene)
  }
  setView(width:number,height:number,span:number,cx:number,cy:number){
    if(this.renderer.domElement.width!==width||this.renderer.domElement.height!==height)this.renderer.setSize(width,height,false)
    const cam=this.camera,distance=210
    cam.top=span*cy;cam.bottom=span*(cy-1)
    cam.left=-cx*span*width/height;cam.right=(1-cx)*span*width/height
    cam.position.set(0,0,distance).applyAxisAngle(new T.Vector3(1,0,0),-this.elevation).applyAxisAngle(up,this.yaw)
    cam.lookAt(0,0,0)
    cam.updateProjectionMatrix()
  }
  updateShadow(opening:number){
    // Project the lever from the neck pivot to the chin into torso space.
    // The equivalent Blender driver in sakura.py uses Z-up coordinates.
    const chin=new T.Vector3(0,-2.81,8.33).applyQuaternion(this.head.quaternion)
    const offset=this.chinOffset??={value:0}
    offset.value=.08*T.MathUtils.clamp(.215*chin.x-.41*(chin.y+2.81)+.245*opening+.59,-1.55,1.55)
  }
  draw(r:Rig,t:number,dt:number,physics:number){
    if(!this.head)return
    const {head,torso}=this
    // The smile and squint keys lower both eyelid margins, while the iris
    // has a separate gaze driver. Centre the visible pupils in that moving
    // aperture using the authored lid travel in cm. Never steer from a wink.
    let lower=0,weight=0
    for(const side of ['Left','Right']){
      const open=1-(r.face['eyeBlink'+side]??0)
      const delta=.376*(r.face['eyeSquint'+side]??0)+.087*(r.face['mouthSmile'+side]??0)
        +.155*(r.face['browDown'+side]??0)-.176*(r.face['cheekSquint'+side]??0)
      lower+=open*open*delta
      weight+=open*open
    }
    // Retain the full up/down range even during a broad smile.
    const gazeY=r.gazeY+(1-Math.abs(r.gazeY))*T.MathUtils.clamp(.69*lower/(.444*Math.max(weight,.5)),-.24,.68)
    const f:Rig['face']={...r.face,gazeLeft:Math.max(-r.gazeX,0),gazeRight:Math.max(r.gazeX,0),
      gazeUp:Math.max(-gazeY,0),gazeDown:Math.max(gazeY,0)}
    for(const side of ['Left','Right']){
      const open=1-(f['eyeBlink'+side]??0)
      for(const k of ['eyeSquint','eyeWide'])f[k+side]=(f[k+side]??0)*open
    }
    // Drive Mimi.glb's real authored mouthClose lip-contact morph AND quadratically suppress jawOpen.
    this.emotion?.value.set(f.flush??0,f.tears??0,f.tearPhase??0)
    const close=T.MathUtils.clamp(f.mouthClose??0,0,1)
    f.jawOpen=(f.jawOpen??0)*(1-close)*(1-close)
    f.mouthClose=close
    for(const {mesh,channels} of this.drivers)for(const [k,i] of channels)mesh.morphTargetInfluences![i]=f[k]??0
    // Full 360° torso rotation + anatomical waist twist cap (±30° / ±0.52 rad) + head-lead distribution.
    const live = !this.bindPose && dt > 0
    const relHeadYaw = r.faceActive ? Math.atan2(Math.sin(r.yaw - r.turn), Math.cos(r.yaw - r.turn)) : r.yaw
    const leadYaw = live ? T.MathUtils.clamp(relHeadYaw * 0.14, -0.18, 0.18) : 0
    const leadPitch = live ? T.MathUtils.clamp(r.pitch * 0.08, -0.09, 0.09) : 0
    const leadRoll = live ? T.MathUtils.clamp(r.roll * 0.08, -0.08, 0.08) : 0
    const torsoTurn = r.turn + leadYaw
    const rawHip = r.hipsYaw !== undefined && Number.isFinite(r.hipsYaw)
      ? r.hipsYaw
      : (Math.abs(r.turn) <= 0.72 ? r.turn * 0.36 : r.turn - Math.sign(r.turn) * 0.46)
    // Enforce max anatomical spine twist between chest and pelvis.
    const hipsYaw = torsoTurn + T.MathUtils.clamp(rawHip - torsoTurn, -0.52, 0.52)
    // Calm additive respiratory breathing (~0.24 Hz), attenuated smoothly during active torso motion.
    const motion = Math.abs(r.lean) * 2.5 + Math.abs(r.x) * 0.015 + Math.abs(r.y) * 0.015
    const breathAmp = live ? Math.exp(-motion) : 0
    const phase = t * 1.52
    const breath = breathAmp * (Math.sin(phase) + 0.16 * Math.sin(phase * 2))
    const chestPitch = (live ? T.MathUtils.clamp((r.bodyPitch ?? 0) * 0.72, -0.38, 0.44) : 0) + leadPitch + breath * 0.014
    const torsoLean = r.lean * 0.85 + leadRoll
    torso.rotation.set(chestPitch, torsoTurn, -torsoLean, 'ZXY')
    const torsoQ = torso.quaternion.clone()
    const invTorsoQ = torsoQ.clone().invert()
    const waistPivot = new T.Vector3(0, -41, 0)
    // Pelvis tilts & hinges subtly with natural weight shift while Skirt follows hips.
    const hipsPitch = live ? T.MathUtils.clamp((r.bodyPitch ?? 0) * 0.16, -0.09, 0.11) : 0
    const hips = new T.Quaternion().setFromEuler(new T.Euler(hipsPitch, hipsYaw, -r.lean * 0.16, 'ZXY'))
    // Cap lateral pelvis shift <= 10cm & crouch drop <= ±4cm so legs never slant 12° or punch thighs through skirt.
    const shift = Math.tanh(r.x * 0.0052 - r.lean * 0.92) * 10
    const vertDrop = T.MathUtils.clamp(r.y * 0.035, -4, 4)
    const anchor = new T.Vector3(shift, -57 - vertDrop + breath * 0.16, 0)
    const pHips = anchor.clone().add(new T.Vector3(0, 16, 0).applyQuaternion(hips))
    if (this.dress && this.chest && this.pelvis && this.legRig) {
      // Real 3-segment spine: Pelvis (hips) -> Dress/Waist (46% slerp) -> Chest/Torso (100%).
      const waistQ = hips.clone().slerp(torsoQ, 0.46)
      const pWaist = pHips.clone().add(new T.Vector3(0, 7, 0).applyQuaternion(waistQ))
      torso.position.copy(pWaist).sub(new T.Vector3(0, -34, 0).applyQuaternion(torsoQ))
      const dressWorldPos = pHips.clone().sub(new T.Vector3(0, 19, 0).applyQuaternion(waistQ))
      this.dress.quaternion.copy(invTorsoQ).multiply(waistQ)
      this.dress.position.copy(dressWorldPos).sub(torso.position).applyQuaternion(invTorsoQ)
      this.chest.quaternion.copy(waistQ).invert().multiply(torsoQ)
      this.chest.position.set(0, 26, 0)
      this.legRig.quaternion.copy(invTorsoQ).multiply(hips)
      this.legRig.position.copy(pHips).sub(torso.position).applyQuaternion(invTorsoQ).sub(waistPivot.clone().applyQuaternion(this.legRig.quaternion))
      this.pelvis.quaternion.copy(waistQ).invert().multiply(hips).multiply(upsideDown)
    } else if (this.pelvis && this.legRig) {
      const leg = this.legRig
      leg.quaternion.copy(invTorsoQ).multiply(hips)
      leg.position.copy(waistPivot).sub(waistPivot.clone().applyQuaternion(leg.quaternion))
      this.pelvis.quaternion.copy(this.pelvis.parent!.getWorldQuaternion(new T.Quaternion()))
        .invert().multiply(hips).multiply(upsideDown)
      torso.position.copy(pHips).sub(waistPivot.clone().applyQuaternion(torsoQ))
    } else {
      hips.copy(torsoQ)
      torso.position.copy(pHips).sub(waistPivot.clone().applyQuaternion(torsoQ))
    }
    torso.updateMatrixWorld(true)
    if (!this.bindPose) this.legs?.update(torso, dt, hipsYaw)
    torso.updateMatrixWorld(true)
    // Avoid double head yaw when face matrix supplies world-space yaw alongside torso turn.
    const headYaw = r.turn + T.MathUtils.clamp(relHeadYaw, -1.25, 1.25)
    const desired = new T.Quaternion().setFromEuler(new T.Euler(r.pitch + (this.bindPose ? 0 : 0.020), headYaw, -r.roll, 'ZXY'))
    head.quaternion.copy(torso.quaternion).invert().multiply(desired)
    if (this.collarLimit) clearCollar(head.quaternion)
    const joint = new T.Vector3(0, -4.47, -0.7)
    head.position.copy(joint).sub(joint.clone().applyQuaternion(head.quaternion))
    Avatar.prototype.updateShadow.call(this,f.jawOpen)
    if(!this.bindPose){
      this.arms?.update(r,dt)
      // Directional elevation gate for underarm ReachR/L (fires from 40° elevation; T-pose ~0.68; twist/back-ext=0).
      for(const [side,arm] of this.reachArms){
        const bind=arm&&this.bindRotations?.get(arm)
        if(!arm||!bind)continue
        const sgn=side==='L'?1:-1
        const uDir=new T.Vector3(0,-1,0).applyQuaternion(arm.quaternion).applyQuaternion(arm.parent!.getWorldQuaternion(new T.Quaternion())).applyQuaternion(invTorsoQ)
        const elev=Math.acos(T.MathUtils.clamp(-uDir.y,-1,1))
        const lift=T.MathUtils.smoothstep(elev,0.70,1.75)*T.MathUtils.smoothstep(sgn*uDir.x+0.55*Math.max(0,uDir.z),-0.15,0.35)
        for(const {mesh} of this.drivers){
          const index=mesh.morphTargetDictionary?.['Reach'+side]
          if(index!==undefined)mesh.morphTargetInfluences![index]=lift
        }
      }
      for(const spring of this.springs)spring.update(torso,dt,physics)
    }
    this.renderer.render(this.scene,this.camera)
  }
}
