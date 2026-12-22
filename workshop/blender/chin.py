"""Redistribute the underside of the chin before tapering the silhouette."""
import bpy,numpy as np
def xyz(data):
    v=np.empty((len(data),3),'f')
    data.foreach_get('co',v.ravel())
    return v.astype(float)
def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)
def apply():
    me=bpy.data.objects['Portrait • facial surface'].data
    keys=me.shape_keys.key_blocks
    poses=np.stack([xyz(k.data) for k in keys])
    x,y,z=poses[0].copy().T
    g=smooth((-z-6.35)/1.79)*smooth((-y-3.6)/1.82)*(1-smooth((-y-8.91)/.76))
    edge=np.empty((len(me.edges),2),'i')
    me.edges.foreach_get('vertices',edge.ravel())
    a,b=np.concatenate([edge,edge[:,::-1]]).T
    active=np.where(g>0)[0]
    ix=g[a]>0
    a,b=a[ix],b[ix]
    count=np.bincount(a,minlength=len(g))
    ids=np.searchsorted(active,a)
    dst=np.empty((len(active),count.max()),int)
    dst[:]=active[:,None]
    for j in range(len(active)):
        adj=b[ids==j]
        dst[j,:len(adj)]=adj
    for step in range(7):
        d=poses[:,dst,:].sum(axis=2)-dst.shape[1]*poses[:,active,:]
        poses[:,active]+=.49*(g[active]/count[active])[None,:,None]*d
    x,y,z=poses[0].copy().T
    w=smooth((-z-6.48)/2.42)*smooth((-y-4.43)/2.7)
    poses[:,:,2]-=.248*np.exp(-(x/1.70)**2)*w
    poses[:,:,0]-=.025*x*w
    def retract(x,y,z):
        return .25*np.exp(-(x/2.35)**2)*smooth((-z-5.88)/2.04)*smooth((-y-5.15)/2.95)
    poses[:,:,1]+=retract(x,y,z)
    mouth=bpy.data.objects['Smile • lips & mouth interior'].data
    inset=retract(*xyz(mouth.shape_keys.key_blocks[0].data).T)
    for data in [mouth.vertices]+[k.data for k in mouth.shape_keys.key_blocks]:
        v=xyz(data)
        v[:,1]+=inset
        data.foreach_set('co',v.astype('f').ravel())
    mouth.update()
    for k,val in zip(keys,poses):
        k.data.foreach_set('co',val.astype('f').ravel())
    me.vertices.foreach_set('co',poses[0].astype('f').ravel())
    me.update()
if __name__=='__main__':apply()
