from geometry import *
from collections import Counter
face,p,ft=surface('Portrait')
v=array(p['attributes']['POSITION'])
rim,e=boundary(p)
m,q,mt=surface('Smile')
w=array(q['attributes']['POSITION'])
t=array(p['indices']).reshape(-1,3)
x,y,z=v[t].mean(1).T
t=t[(abs(x)<3)&(z>7)&(abs(y+5.3)<1.7)]
d=Path('review')
frames={**json.load(open(d/'controls.json')),**json.load(open(d/'motion.json'))}
frames.update({'wide':{'jawOpen':1},'tight':{'mouthPucker':1},'base':{}})
def batch(keys,V,ids):
 mat=np.stack([V[ids],*[read(key['POSITION'])[ids] for key in keys.values()]])
 weights=np.array([[1,*[r.get(k,0) for k in keys]] for r in frames.values()],dtype='f')
 return (weights@mat.reshape(len(mat),-1)).reshape(len(weights),-1,3)
ids,ti=np.unique(t.ravel(),return_inverse=True)
ti=ti.reshape(-1,3)
P=batch(ft,v,ids)
Q=batch(mt,w,np.arange(len(w))).reshape(len(frames),-1,39,3)
edge_error=np.abs(P[:,np.searchsorted(ids,rim)]-Q[:,[0,18]]).max()
print(len(frames),'seam error',edge_error)
print('gap',(Q[:,16,1:-1,1]-Q[:,2,1:-1,1]).min())
print('min width',np.min(np.ptp(Q[:,2,:,0],axis=1)))
print('tooth tongue clearance',(Q[:,10,6:-6,1]-Q[:,9,6:-6,1]).min())
bad=[];examples=[]
for key,S in zip(frames,P):
 s=S[ti]
 cross=np.cross(s[:,1]-s[:,0],s[:,2]-s[:,0])
 ids0=np.where(cross[:,2]<0)[0]
 if len(ids0):
  bad.extend(ids0)
  examples.append((len(ids0),key,cross[:,2].min().round(5)))
print('folds',len(examples),sorted(examples,reverse=True)[:7])
for i,count in Counter(bad).most_common(5): print(count,t[i],v[t[i]].round(3))
for i in range(18):
 delta=Q[:,i+1,:,1]-Q[:,i,:,1]
 if delta.min()<-2e-5: print('crossing',i,delta.min(),list(frames)[np.unravel_index(np.argmin(delta),delta.shape)[0]],(delta<-0.001).sum())
 assert delta.min()>-2e-5, 'overlapping mouth bands'
assert not bad and edge_error<1e-5
assert np.min(np.ptp(Q[:,2,:,0],axis=1))>.75
assert np.max(np.abs(Q[list(frames).index('Voice PP'),16,:,1]-Q[list(frames).index('Voice PP'),2,:,1]))<1e-5
