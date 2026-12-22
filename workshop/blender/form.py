"""Continuous upper rib and bodice deformation in rest space, in centimetres."""
from pathlib import Path
import os,numpy as np
def smooth(u):
    u=np.clip(u,0.,1.)
    return u*u*(3-2*u)
def g(x):return np.exp(-x*x)
def fit(p,c,clothes):
    ids=np.arange(len(p))
    skin=(ids<3566)|((ids>=39830)&(ids<41190))|((ids>=62408)&(ids<63768))
    parts=skin|((ids<39830)|(ids>=98661)) if clothes else skin
    i=np.where(parts&(p[:,2]<-16.4)&(p[:,2]>-38.2)&(p[:,1]<-2.6))[0]
    x,y,z=p[i].T
    a=abs(x);s=np.tanh(x/2.1);h=-z
    front=smooth((-y-2.6)/5.5)*smooth((13.6-a)/2.8)*smooth((h-16.4)/3.8)*smooth((38.2-h)/3.5)
    # Remove most of the unilateral bias that had been sculpted into the
    # upper ribs. Let the rig supply foreshortening on a turn.
    top=g((h-23.9)/3.52)
    dz=-.61*s*top
    dx=-.30*smooth((a-2.6)/6.3)*g((h-26.2)/5.4)
    # Carry the high point up into the upper third and soften the lower arc.
    volume=g((a-5.9)/4.75)
    roll=g((h-30.5)/3.05)
    dz+=.46*volume*roll
    dy=volume*(1.21*g((h-31.95)/2.49)-.12*g((h-28.66)/2.54)+.40*g((h-24.51)/2.95))
    # Push the wide flat strip above the first clasp towards the sternum.
    dy+=.62*g(x/2.1)*g((h-26.)/3.65)
    # Ease the transition from the front of the armpit to the lateral panel.
    dx+=s*(.39*g((a-9.65)/2.62)*g((h-25.55)/3.09)+.18*g((a-9.)/3.)*g((h-28.6)/2.23))
    dy-=.51*g((a-9.48)/2.37)*g((h-25.65)/3.46)
    # Carry all embroidery on the same surface, including the side stays.
    # Ease the painted occlusion under the arms away from the visible neckline.
    tint=skin[i]*smooth((h-18.8)/3.)*smooth((30.-h)/3)*smooth((a-5.4)/4.1)*smooth((-y+.7)/4.)
    c[i,:3]+=.43*tint[:,None]*np.maximum(0.,[.973,.801,.76]-c[i,:3])
    # Highlight the turned velvet panel above the lower stay.
    if clothes:
        cloth=(i>=3566)&(i<3566+69*108)
        turn=g((h-27.33)/3.65)*(.36+.64*g((a-7.3)/3.75))*front*cloth
        c[i,:3]+=turn[:,None]*[.037,.027,.042]
    c.clip(0,1,out=c)
    p[i]+=np.stack([dx,dy,dz],1)*front[:,None]
def apply():
    from figure import get
    ob,p,c=get()
    fit(p,c,True)
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    ob.data.update()
if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    apply()
