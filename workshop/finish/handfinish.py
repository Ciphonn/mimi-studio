# Blend across the metacarpal fan as a surface. Preserve the phalangeal creases.
from scipy.sparse import coo_matrix,diags
f_i=tri.flatten();f_j=np.roll(tri,1,axis=1).flatten()
adj=coo_matrix((np.ones(len(f_i)),(f_i,f_j)),shape=(len(pos),len(pos))).tocsr()
adj=adj+adj.T
adj=diags(1/np.maximum(1,np.asarray(adj.sum(1)).ravel()))@adj
for side,s in [('.L',1),('.R',-1)]:
 k=names.index('Hand'+side); th=names.index('Thumb1'+side)
 root=rest[k,:3,3];mid=rest[names.index('Middle1'+side),:3,3]
 direction=mid-root;direction/=np.linalg.norm(direction)
 axis=rest[names.index('Index1'+side),:3,3]-rest[names.index('Pinky1'+side),:3,3]
 axis-=direction*(direction@axis);axis/=np.linalg.norm(axis)
 outward=s*np.cross(axis,direction)
 x=(pos-root)@axis;d=(pos-root)@direction;z=(pos-root)@outward
 radius=np.hypot(x,z)
 pad=smooth((x-.1)/1.4)*smooth((4.-x)/1.5)*smooth((d-.75)/1.7)*smooth((6.9-d)/1.8)*smooth((1.1-z)/1.6)*smooth((5.-radius)/.8)
 pos-=np.outer(.31*pad,outward)
 sel=(radius<5)&(d>-.1)&(d<6.55)
 influence=np.maximum(.65*pad,.52*smooth((6.6-d)/1.3))*sel
 dense=np.zeros((len(pos),len(names)+4))
 for j0 in range(4):np.add.at(dense,(np.arange(len(j)),j[:,j0]),w[:,j0])
 influence[np.asarray(adj.sum(1)).ravel()==0]=0
 mask=influence>.001
 for iteration in range(9):
  pos+=influence[:,None]*(adj@pos-pos)
  dense+=influence[:,None]*(adj@dense-dense)
 top=np.argsort(-dense[mask],axis=1)[:,:4]
 vals=np.take_along_axis(dense[mask],top,axis=1)
 j[mask]=top;w[mask]=vals/vals.sum(1)[:,None]
