# Refit phalanx cross sections, preserving the bases at each interdigital web.
for side,s in [('.L',1),('.R',-1)]:
 bone=lambda name:names.index(name+side)
 h=bone('Hand')
 frameY=rest[bone('Middle1'),:3,3]-rest[h,:3,3];frameY/=np.linalg.norm(frameY)
 frameX=rest[bone('Index1'),:3,3]-rest[bone('Pinky1'),:3,3];frameX-=frameY*(frameX@frameY);frameX/=np.linalg.norm(frameX)
 frameZ=s*np.cross(frameX,frameY)
 for digit,k0 in enumerate(['Thumb','Index','Middle','Ring','Pinky']):
  k=bone(k0+'1')
  ids=np.where(np.isin(j[:,0],[k,k+1,k+2]))[0]
  M=np.linalg.inv(ib[k])
  axis=M[:3,1];v=pos[ids]-M[:3,3];u=v@axis
  length=u.max()
  t=u/length
  rad=v-np.outer(u,axis)
  aperture=np.maximum(1e-5,np.linalg.norm(rad,axis=1))
  breadth=[.79,.705,.73,.681,.596][digit]
  r0=np.interp(t,[0,.10,.24,.36,.48,.58,.74,.81,.87,.92,.96,.985,1],
    [1.08,1.022,.976,.914,.94,.866,.803,.81,.774,.727,.68,.55,.24])*breadth
  # Preserve a small soft pad and flatten the nail plane. Curve fingertips inward.
  top=np.clip((rad@frameZ)/aperture,-1.,1.)
  factor=smooth((u-(2. if digit==0 else .27))/1.6)
  gain=np.clip(r0/aperture,.76,1.00)-1
  gain*=.86*factor
  pos[ids]+=rad*gain[:,None]
  if digit>0:
   pos[ids]+=np.outer(-.018*factor*(top**2)*smooth((t-.54)/.38),frameZ)
   pos[ids]+=np.outer(.016*smooth((t-.81)/.19),axis)
  col[ids]*=(1+.15*factor+.17*factor*smooth((t-.64)/.31))[:,None]
 # Keep the silk sheen continuous across the forearm.
 base=7585 if s==1 else 3498
 uv=array(att['TEXCOORD_0'])
 idx=np.arange(base,base+29*23)
 uv[idx,1]=np.interp(uv[idx,1],[0,.19,.35,.6,.73,.88,.93,.96],[0,.19,.33,.53,.61,.687,.708,.757])
 # Slightly flattened pad on the outside of the palm, crests over the MCP joints.
 local=(pos-rest[h,:3,3])@np.stack([frameX,frameY,frameZ],1)
 x,y,z=local.T;on=(np.hypot(x,z)<4.55)
 muscle=on*smooth((y-.7)/1.8)*smooth((6.45-y)/1.8)
 pos+=np.outer(muscle*(.01*np.exp(-((x-1.02)/.92)**2)+.03*np.exp(-((x+2.16)/.9)**2))*np.minimum(z,0),frameZ)
 col[on&(y>0)&(y<8)]*=[1.07,1.01,1.08]
