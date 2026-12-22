"""Refit outward-facing sleeve gores around the humeral axes. Units are cm."""
import bpy,numpy as np,os
def ramp(x):
 x=np.clip(x,0,1)
 return x*x*(3.-2.*x)
def bell(x):return np.exp(-x*x)
def change(p):
 volume,raise_edge,sharp=map(float,os.getenv("GATHER",".81,1.25,.31").split(','))
 for side,base in [(-1,41190),(1,63768)]:
    patch=p[base:base+35*192].reshape(35,192,3)
    axis=np.array([7.12*side,-.4,-23.7]);axis/=np.linalg.norm(axis)
    u=np.cross(axis,[0.,1.,0.]);u/=np.linalg.norm(u);v=np.cross(u,axis)
    a=np.arange(192)*np.pi/96
    phase=6*(a-(-.93 if side<0 else -.023))+.22*np.sin(3*a+.4)
    angle=(phase[None,:]+np.pi)%(np.pi*2)/np.pi-1
    out=side*np.sin(a)
    front=np.cos(a)
    free=ramp((out+.35)/.65)
    radial=u[None,:]*np.sin(a)[:,None]-v[None,:]*np.cos(a)[:,None]
    row=np.arange(35)[:,None]
    upper=np.interp(row,[2,5,8,11,15],[0.,.16,.42,.74,1.])
    back=np.interp(row,[15,18,21,24,27],[0.,.1,.49,.85,1.])
    lobe=np.sin(np.pi*.5*upper)*(1-ramp(back))
    ridge=bell(angle/.55)
    dart=np.abs(angle)-(.05+.66*upper-.52*back)
    root=bell((dart-.015)/.15)
    valley=bell((np.abs(angle)-1.)/.16)
    pt=np.maximum(0.,out)**2
    bulge=volume*(.35+.49*pt+.27*np.maximum(0.,front))*(1.-.36*back)
    crease=sharp*(.55*bell((dart+.15)/.23)-root*.75-valley*.83)
    dr=(bulge+crease)*free*lobe
    lift=-raise_edge*(.38+1.33*ridge)*free*lobe
    disp=dr[...,None]*radial+lift[...,None]*axis
    assert np.abs(disp[[0,1,2,27]]).max()<1e-6
    patch+=disp
def apply():
    o=bpy.data.objects['CelestialIdol'];m=o.data
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    change(p)
    m.vertices.foreach_set('co',p.ravel())
    if m.shape_keys:
        for k in m.shape_keys.key_blocks:
            k.data.foreach_get('co',p.ravel())
            change(p)
            k.data.foreach_set('co',p.ravel())
    m.update()
if __name__=='__main__':apply()
