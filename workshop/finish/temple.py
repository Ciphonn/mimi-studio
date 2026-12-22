# Closed tapered locks carried by the crown, between hairline and loose side curls.
p=next(p for m,mt,p in parts() if m=='RoseCrown' and mt=='Locks')
att=p['attributes']
rows={key:[] for key in att};faces=[]
def unit(x):return x/np.maximum(1e-8,np.linalg.norm(x,axis=-1,keepdims=True))
def lock(points,width,thick,light=1.):
 size=28;turn=14
 t=np.linspace(0,1,size)[:,None]
 u=np.linspace(0,1,turn+1)[None,:]
 P=np.array(points)
 curve=(1-t)**3*P[0]+3*(1-t)**2*t*P[1]+3*(1-t)*t**2*P[2]+t**3*P[3]
 path=unit(np.gradient(curve,axis=0))
 out=unit(curve-[0,3.4,0])
 lat=unit(np.cross(out,path))
 out=unit(np.cross(path,lat))
 r=(.04+.96*np.sin(t*np.pi)**.59)
 def dims(val):return val[...,None]
 theta=u*np.pi*2
 Q=curve[:,None,:]+dims(width*r*np.cos(theta))*lat[:,None,:]+dims(thick*r*np.sin(theta))*out[:,None,:]
 N=unit(dims(thick*np.cos(theta))*lat[:,None,:]+dims(width*np.sin(theta))*out[:,None,:])
 C=np.array([.285,.027,.061])*dims(light*(.72+.28*r)*(.88-.12*np.cos(2*theta)+.13*np.sin(3*theta+.6*t)+.1*np.sin(6*theta)))
 uv=np.stack(np.broadcast_arrays(u,1-t),2)
 uv2=np.ones_like(uv)*[.68,.57]
 first=len(array(att['POSITION']))+len(rows['POSITION'])
 for key,V in zip(['POSITION','NORMAL','COLOR_0','TEXCOORD_0','TEXCOORD_1'],[Q,N,C,uv,uv2]):rows[key].extend(V.reshape(-1,V.shape[-1]))
 for h in range(size-1):
  for j0 in range(turn):
   base=first+h*(turn+1)+j0;l=base+turn+1
   faces.extend([[base,base+1,l],[l,base+1,l+1]])
for s in [-1,1]:
 def swoop(points,w,d,shade):lock(np.array(points)*[s,1,1],w,d,shade)
 if s<0:
  swoop([(6.35,5.76,5.74),(8.76,2.1,5.2),(10.95,-1.45,1.27),(9.95,6.18,-3.66)],1.32,.64,.90)
  swoop([(6.67,5.6,6.01),(10.19,1.86,4.33),(10.8,-.24,.32),(9.88,5.78,-3.08)],.74,.55,1.08)
 # flow from above the brow around the temple to the hair tie
 for k in range(3 if s<0 else 0):
  y=1.32*k
  swoop([(5.3,5.2+y,6.7),(9.0,1.92+y,6.3),(10.86,.83+y*1.37,.4),(9,7.9,-5.85)],1.21,.56,.94+.07*k)
 swoop([(7.38,3.73,3.51),(8.55,1,4.55),(7.55,-1.9,3.37),(6.92,-3.15,4.08)],.52,.34,.93)
 swoop([(7.62,2.1,3.89),(8.46,.8,4.45),(7.26,-1.6,4.03),(7.52,-2.92,5.09)],.28,.22,1.02)
 for k in range(3):
  swoop([(6.7,-4.35,-1.66-k*.55),(9.8,-2.09,-1.64-k*1.6),(10.45,3.29,-3.17-k*1.65),(8.4,8.45,-5.2)],1.05,.66,.85+.09*k)
for key,idx in att.items():
 orig=array(idx);replace(idx,np.concatenate([orig,np.array(rows[key],dtype=orig.dtype)]))
old=array(p['indices']);replace(p['indices'],np.concatenate([old,np.array(faces,dtype=old.dtype).reshape(-1,1)]))
