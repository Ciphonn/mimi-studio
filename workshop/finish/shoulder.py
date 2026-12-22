# Fit both deltoid patches to the revised clavicle and humeral pivot.
from scipy.sparse import coo_matrix,diags
def adjacency(t,n):
 ii=t.flatten();jj=np.roll(t,1,axis=1).flatten()
 M=coo_matrix((np.ones(len(ii)),(ii,jj)),shape=(n,n)).tocsr()
 M=M+M.T
 return diags(1/np.maximum(1,np.asarray(M.sum(1)).ravel()))@M
def relax(X,A,influence,steps):
 for _ in range(steps):
  X+=influence[:,None]*(A@X-X)
A=adjacency(tr,len(data['POSITION']))
v=data['POSITION']
joints=data['JOINTS_0'];weights=data['WEIGHTS_0']
full=np.zeros((len(v),len(names)))
for jj in range(4):np.add.at(full,(np.arange(len(v)),joints[:,jj]),weights[:,jj])
X,Y,Z=v.T
factor=smooth((np.abs(X)-8.25)/3.8)*smooth((-Y-12.8)/3.7)*smooth((31.5+Y)/4.4)*smooth((6.-np.abs(Z))/2.9)
active=factor>0
# Even falloff through each shoulder, with less compression of the axillary web.
relax(v,A,factor*.59,6)
for side,s in [('.L',1),('.R',-1)]:
 end=6430 if s==1 else 4926
 U,C=names.index('UpperArm'+side),names.index('Clavicle'+side)
 for k in range(5,17):
  ix=np.arange(end-80*k,end-80*(k-1))
  t=(17-k)/12
  top=np.sin(np.arange(80)*np.pi/40)
  ratio=smooth((t-.24+.047*top)/.80)
  # Expand transition over the deltoid apex and protect the upper edge.
  diff=(ratio-full[ix,U])*.70
  full[ix,U]+=diff
  full[ix,C]-=diff
  full[ix,C]=np.maximum(full[ix,C],0.)
relax(full,A,factor*.76,7)
ids=np.where(active)[0]
joints[ids]=np.argsort(-full[ids],axis=1)[:,:4]
ww=np.take_along_axis(full[ids],joints[ids],axis=1)
weights[ids]=ww/ww.sum(1)[:,None]
for t in p['targets']:
 for key in ['NORMAL','POSITION']:
  ar=array(t[key])
  ar[active[:len(ar)]]*=.52
  am=np.pad(ar,((0,len(v)-len(ar)),(0,0)))
  relax(am,A,factor*.64,6)
  ar[:]=am[:len(ar)]
  if 'min' in a['accessors'][t[key]]:a['accessors'][t[key]].update(min=ar.min(0).tolist(),max=ar.max(0).tolist())
# A half-swing shoulder cap maintains the acromion volume above horizontal.
for side,s in [('.L',1),('.R',-1)]:
 U,C=names.index('UpperArm'+side),names.index('Clavicle'+side)
 share=full[:,U]
 activecap=(share>.001)&(share<.999)&active&(s*X>0)
 ix=np.where(activecap)[0]
 portion=share[ix]
 bias=1.55*portion*(1-portion)
 orig=full[ix].copy()
 orig[:,U]-=bias*.5
 rival=1-portion
 orig[:,np.arange(orig.shape[1])!=U]*=(1-.5*bias/rival)[:,None]
 ind=np.argsort(-orig,axis=1)[:,:3]
 joints[ix,:3]=ind;joints[ix,3]=deltoid[side]
 weights[ix,:3]=np.take_along_axis(orig,ind,axis=1)
 weights[ix,3]=bias
 weights[ix]/=weights[ix].sum(1)[:,None]
# Round the breast-to-upper-arm transition at the anterior axillary fold.
x,y,z=v.T.copy()
fold=smooth((np.abs(x)-8.)/2.6)*smooth((15.8-np.abs(x))/3.1)*smooth((y+29.)/4)*smooth((-y-18.)/4.)*smooth((z+.24)/2.36)*smooth((7.2-z)/2.65)
relax(v,A,.57*fold,12)
active|=fold>.005
