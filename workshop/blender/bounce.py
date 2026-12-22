"""Short-range diffuse visibility across the continuous shoulder and rib mesh."""
import bpy,numpy as np,os
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from pathlib import Path
def visibility():
    ob=bpy.data.objects['CelestialIdol'];m=ob.data
    p=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',p.ravel())
    n=np.empty_like(p);m.vertices.foreach_get('normal',n.ravel())
    f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
    mat=np.empty(len(f),'i');m.loop_triangles.foreach_get('material_index',mat)
    skin=mat==m.materials.find('BODY_SKIN')
    f=f[skin]
    def ramp(t):
        t=np.clip(t,0.,1.);return t*t*(3.-2.*t)
    u,d,h=abs(p[:,0]),-p[:,1],-p[:,2]
    fade=ramp((u-7.2)/3.1)*ramp((17.-u)/3.35)*ramp((h-17.36)/4.1)*ramp((30.4-h)/3.73)
    fade*=ramp((d+4.6)/2.1)*ramp((8.-d)/2.7)
    ids=np.intersect1d(np.unique(f),np.flatnonzero(fade))
    ii,index=np.unique(f,return_inverse=True)
    tree=BVHTree.FromPolygons(p[ii].tolist(),index.reshape(-1,3).tolist(),all_triangles=True)
    k=np.arange(192)+.5
    theta=2.3999632*k
    r=np.sqrt(k/len(k))
    samples=np.stack((r*np.cos(theta),r*np.sin(theta),np.sqrt(1.-r*r)),axis=1)
    occlusion=np.zeros(len(p))
    for i in ids:
        N=n[i]
        a=np.eye(3)[np.argmin(abs(N))]
        b=np.cross(N,a);b/=max(.00001,np.linalg.norm(b))
        a=np.cross(b,N)
        origin=Vector(p[i]+N*.015)
        v=samples@np.stack([a,b,N])
        total=0.
        for ray in v:
            _,_,j,dist=tree.ray_cast(origin,Vector(ray),5.5)
            if j is not None:total+=(1-dist/5.5)**1.38
        occlusion[i]=total/len(k)
    print('Occlusion',len(ids),np.percentile(occlusion[ids],[5,25,50,75,95,99,100]))
    a,b=f.ravel(),np.roll(f,1,axis=1).ravel()
    a,b=np.r_[a,b],np.r_[b,a]
    count=np.bincount(a)[ids]
    for _ in range(2):
        avg=np.bincount(a,weights=occlusion[b])[ids]/count
        occlusion[ids]=.46*occlusion[ids]+.54*avg
    np.savez(Path(__file__).with_name('light.npz'),i=ids,p=p[ids],amount=(fade*occlusion)[ids])
def apply():
    mat=bpy.data.objects['CelestialIdol'].data
    p=np.empty((len(mat.vertices),3),'f');mat.vertices.foreach_get('co',p.ravel())
    c=np.empty((len(p),4),'f');mat.color_attributes['Col'].data.foreach_get('color_srgb',c.ravel())
    with np.load(Path(__file__).with_name('light.npz')) as fit:
        i=fit['i'];a=fit['amount']
        assert np.max(abs(p[i]-fit['p']))<.002
    c[i,:3]*=np.exp(-a[:,None]*float(os.getenv('BOUNCE','.81'))*[.48,1.16,1.22])
    mat.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel());mat.update()
if __name__=='__main__':
    if os.getenv('BAKE'):visibility()
    apply()
