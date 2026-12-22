"""Centre the rigid setting, upper loops and suspended pleats as one assembly."""
import bpy, numpy as np
def apply():
    o=bpy.data.objects['CelestialIdol']
    m=o.data
    a=m['neckband']
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    # Preserve the original indices for the fitted bust and arm morphs.
    # Carry the split, piping, lining and skirt inset through the same map.
    ids=np.arange(len(p))
    h=-p[:,2]
    mask=((ids<39830)|(ids>=98661))&(h>31.7)&(h<60.)
    i=np.flatnonzero(mask)
    x,y,z=p[i].T
    h=-z
    def fade(t):
        t=np.clip(t,0,1)
        return t*t*(3-2*t)
    def curve(t,v):
        d=np.gradient(v)
        k=np.clip(np.floor(t).astype(int)-32,0,len(v)-2)
        u=np.clip(t-k-32,0,1)
        return v[k]+(v[k+1]-v[k])*fade(u)+u*(1-u)*((1-u)*d[k]-u*d[k+1])
    seam=np.r_[0.,0.,0.,-.09,-.20,-.247,-.22,-.15,-.04,.096,.26,.548,1.,1.58,2.,2.30,2.52,2.59,2.62,2.65,2.68,2.70,2.71]
    side=np.r_[9.96,9.68,9.52,9.48,9.495,9.475,9.38,9.115,8.775,8.55,8.445,8.555,8.97,9.53,10.205,10.925,11.6]
    ideal=np.r_[9.96,9.68,9.43,9.18,8.93,8.68,8.44,8.24,8.11,8.07,8.16,8.41,8.84,9.45,10.17,10.925,11.6]
    bias=.189*np.exp(-((h-40.6)/5.18)**2)*fade((47.36-h)/2.91)*fade((h-31)/6)
    depth=curve(h,np.r_[12.1,11.31,10.94,10.55,10.19,9.76,9.35,9.03,8.76,8.54,8.36,8.30,8.33,8.45,8.59,8.79,9.17,9.29,9.17,9.14])
    # Polar angle around the shifted front, solved twice for a smooth side return.
    r=curve(h,side)
    shift=curve(h,seam)-bias
    f=np.maximum(0,(-y-1)/(depth-1))
    dx=x-bias
    for _ in range(4):
        weight=(f/np.maximum(.15,np.hypot(f,dx/r)))**3
        dx=x-bias-shift*weight
    target=dx*curve(h,ideal)/r
    p[i,0]+=fade((h-31.7)/1.6)*fade((60-h)/8)*(target-x)
    from inset import tuck, pleats
    assert 12<=tuck(p)<=32
    q=p[a:a+13675]
    gem=q[13248:13368].mean(0)
    # Level the star mounting. Preserve the fixed velvet band and rear stud.
    theta=.205
    c,s=np.cos(theta),np.sin(theta)
    front=q[1926:]
    x,y,z=(front-gem).T.copy()
    front[:,0]=c*x-s*z
    front[:,2]=s*x+c*z+gem[2]-.43
    front[:,1]-=.38*np.clip((-front[:,2]-16.)/5,0,1)
    pleats(p)
    m.vertices.foreach_set('co',p.ravel())
    m.update()
if __name__=='__main__':apply()
