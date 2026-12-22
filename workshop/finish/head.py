def hat(P):
 x,y,z=P.T
 return np.stack([.88*x+.32,12.1+.91*(y-12.1)-.53+.034*x,.879*z+.58],1)
def profile(P):
 x,y,z=P.T
 # Match the tip, lip line and symphysis independently of the eye socket.
 lower=smooth((-y-3.25)/4.65)
 front=smooth((z-3)/5.5)
 plane=np.exp(-((y+2.72)/1.29)**2-(x/1.02)**2)
 tip=np.exp(-((y+2.62)/.35)**2-(x/.58)**2)
 lip=np.exp(-((y+5.31)/1.31)**2)
 dz=front*(.12*plane+.205*tip-.46*np.exp(-((y-.6)/2.7)**2)+.21*lip-.19*lower)
 dy=.16*lower*smooth((z-5.1)/3.3)-.52*np.exp(-((z-3.1)/2.94)**2)*smooth((-y-3.)/3.6)
 dy+=front*(.268*lip+.335*plane)
 # Soft taper along the lower cheek into the narrower chin.
 taper=.041*smooth((-y-2.6)/4.)+.076*smooth((-y-6.7)/2.3)
 return np.stack([x*(1-taper*smooth((z+.8)/4.)),y+dy,z+dz],1)
def ear(P):
 x,y,z=P.T; high=smooth((y+4.4)/4.4)
 return np.stack([x+np.sign(x)*(.36+.16*high-.18*(z-1.75)),y+.61*high,z-.85-.46*high+.12*(z-1.75)],1)
for node in a['nodes']:
 nm=node['name']
 if nm.startswith(('SwingHat','SwingDropHat')):node['translation']=hat(np.array([node['translation']]))[0].tolist()
 if nm.startswith('SwingDropEar'):node['translation']=ear(np.array([node['translation']]))[0].tolist()
 if nm.startswith('SwingTail'):node['translation']=[np.sign(node['translation'][0])*8.02,7.93,-4.52]
for m,mat,p in parts():
 if m=='Atelier':continue
 att=p['attributes'];P=array(att['POSITION']);N=array(att['NORMAL']);C=array(att['COLOR_0']) if 'COLOR_0' in att else None
 orig=P.copy();X,Y,Z=orig.T
 if mat.startswith('Face') and mat!='FaceSkin.Helix':
  P[:]=profile(orig)
  baseP=P.copy()
  if mat=='FaceSkin.Porcelain':exec(open('skull.py').read())
  for t in p.get('targets',[]):
   idx=t['POSITION'];info=a['accessors'][idx]
   if 'bufferView' in info:
    delta=array(idx);delta[:]=profile(orig+delta)-baseP
    info.update(min=delta.min(0).tolist(),max=delta.max(0).tolist())
 elif mat=='FaceSkin.Helix':
  # deepen concha and rim colour
  C[:]=np.maximum([.49,.16,.12],C*[1.43,2.3,2.14]-[.40,.718,.568])
  P[:]=ear(orig)
 elif m=='RoseCrown':
  if mat in ['BeretVelvet','Velvet','Satin']:P[:]=hat(orig)
  if mat in ['Gold','Gem']:
   P[Y<0]=ear(orig[Y<0])
   ids=(X<0)&(Y>8)
   P[ids]=hat(orig[ids])
  if mat in ('Roots','Locks','Luster'):
   # Coherent back of head, sweep inwards to the nape.
   close=smooth((-Z-1)/5)
   P[:,2]+=.79*close*smooth((4-Y)/8)
   P[:,1]+=.57*close*smooth((-Y+1)/7)
   if mat in ('Roots','Luster','Locks'):
    P[:,0]*=1-.155*smooth((-X-9)/5.9)*smooth((Z+2.5)/5.6)
   if mat=='Roots':
    lateral=smooth((np.abs(X)-5)/3)*smooth((Y-1)/6)*smooth((12.5-Y)/3.6)
    P[:,0]*=1+.066*lateral
    C*=np.array([.91,.94,1.])
 elif m in ['SwingFringe','SwingSweep','SwingCurl-1','SwingCurl1']:
  origin=np.array(next(n for n in a['nodes'] if n['name']==m)['translation'])
  px,py,pz=(orig+origin).T
  P[:,0]*=1-.16*smooth((-px-8)/6)
  P[:,2]-=.81*smooth((pz-10.25)/2.8)*smooth((py+6)/5)
 exec(open('curl.py').read())
 if not np.any(P!=orig):continue
 if mat in ('FaceSkin.Porcelain','FaceSkin.Helix'):
  nn=normals(P,array(p['indices']).reshape(-1,3))
  ok=(nn*N).sum(1)>.85
  N[ok]=nn[ok]
  if mat=="FaceSkin.Porcelain":
   relax(N,Aface,.42*smooth((-Y-.9)/1.35),7);N[:]/=np.maximum(1e-6,np.linalg.norm(N,axis=1))[:,None]
 a['accessors'][att['POSITION']].update(min=P.min(0).tolist(),max=P.max(0).tolist())
exec(open('temple.py').read())
