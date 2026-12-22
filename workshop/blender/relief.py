"""Redistribute the inner upper-arm rings through the axillary turn, in cm."""
import numpy as np
def ramp(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)
def shape(p,clothes=True,params=(.4,.4,.81,.18)):
    out,depth,hem,ribbon=params
    for start in (39830,62408):
        view=p[start:start+1360].reshape(17,80,3)
        k,j=np.mgrid[:17,:80]
        # The weight vanishes where the two panels join the torso.
        falloff=np.exp(-(np.sin(np.pi*(j-71)/80)/.34)**2)
        pull=falloff*ramp((k-4.)/6.)*ramp((17-k)/4.)
        view[:,:,0]+=np.sign(view[:,:,0])*pull*out
        view[:,:,1]+=falloff*ramp((k-5.)/5.)*ramp((17-k)/4.)*depth
    if not clothes:return
    for base in (0,22578):
        for lo,hi in [(41190,47910),(48698,59514)]:
            v=p[lo+base:hi+base]
            x,y,z=v.T
            w=ramp((17.2-abs(x))/3.4)*ramp((-z-23.)/3.1)*ramp((36.+z)/5.)*ramp((y+7.6)/3.7)
            v[:,0]+=np.sign(x)*w*hem
        for offset,n in [(0,5),(85,4)]:
            v=p[base+59514+offset:base+59514+offset+n*17]
            v[:,0]+=np.sign(v[:,0])*ribbon*np.repeat(ramp((np.arange(17)-8.)/8.),n)

def apply():
    import bpy
    m=bpy.data.objects['CelestialIdol'].data
    p=np.empty((len(m.vertices),3),np.float32)
    m.vertices.foreach_get('co',p.ravel())
    shape(p)
    m.vertices.foreach_set('co',p.ravel())
    m.update()

if __name__=='__main__':apply()
