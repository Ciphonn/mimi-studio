"""Join each upper arm to its own elastic opening. Distances in cm."""
import numpy as np
def shape(p,c):
    for side,base in [(-1,39830),(1,62408)]:
        skin=p[base:base+1360].reshape(17,80,3)
        tint=c[base:base+1360,:3].reshape(17,80,3)
        hem=p[base+1360:base+1552]
        # The intact opening has 192 vertices, the upper arm has 80.
        # Walk both in the same anatomical direction.
        t=(side*np.arange(80)*192/80)%192
        a=t.astype(int)
        edge=hem[a]+(hem[(a+1)%192]-hem[a])*(t-a)[:,None]
        axis=np.array([side*7.12,-.4,-23.7]);axis/=np.linalg.norm(axis)
        center=hem.mean(0)
        v=edge-center
        radial=v-(v@axis)[:,None]*axis
        radial/=np.linalg.norm(radial,axis=1)[:,None]
        # A soft ridge above the band and an inset termination below it.
        skin[15]=edge+radial*.12-axis*.32
        skin[16]=edge-radial*.31+axis*.45
        skin[14]=.61*skin[14]+.39*(skin[13]*.56+skin[15]*.44)
        tint[14]=tint[13]*.49+tint[14]*.51
        tint[15]=tint[14]*.8+tint[15]*.2
        tint[16]=tint[15]*.78+tint[16]*.22
def apply():
    import bpy
    ob=bpy.data.objects['CelestialIdol']
    m=ob.data
    p=np.empty((len(m.vertices),3),'f')
    c=np.empty((len(p),4),'f')
    attr=m.color_attributes['Col'].data
    m.vertices.foreach_get('co',p.ravel())
    attr.foreach_get('color_srgb',c.ravel())
    shape(p,c)
    m.vertices.foreach_set('co',p.ravel())
    attr.foreach_set('color_srgb',c.ravel())
    m.update()
if __name__=='__main__':apply()
