"""Shape both front panels, skin and lace together in bind coordinates (cm)."""
import numpy as np,os
def ease(t):
    u=np.clip(t,0.,1.)
    return u*u*(3-2*u)
def bell(u):return np.exp(-u*u)
def fit(p,c,clothes=True):
    lip,crest,stay,silk=map(float,os.getenv('CUT','1,1,1,1').split(','))
    ids=np.arange(len(p))
    keep=(ids<3566)|((ids>=39830)&(ids<41190))|((ids>=62408)&(ids<63768))
    if clothes:keep|=(ids<39830)|(ids>=98661)
    i=np.where(keep & (p[:,1]<-6.6)&(p[:,2]<-18.5)&(p[:,2]>-39.5)&(np.abs(p[:,0])<12.4))[0]
    x,y,z=p[i].T
    u=np.abs(x);h=-z
    gate=ease((-y-6.6)/3.9)*ease((12.4-u)/2.7)*ease((h-18.5)/4.7)*ease((39.5-h)/4.3)
    center=bell(x/3.72)
    edge=bell((u-9.55)/2.6)
    # Continue the neckline down to the opening of the centre stay. Keep
    # the centre clasp with the stay by fading the vertical fall below it.
    drop=lip*(.83*center*bell((h-28.15)/3.25)+.44*edge*bell((h-24.)/2.36))
    # More room over the high line of each cup, taper to the lower binding.
    arc=bell((u-7.12)/4.8)*bell((h-26.58)/2.98)
    reach=lip*.89*center*bell((h-28.3)/3.65)+crest*.81*arc
    flare=bell((u-6.42)/2.93)*bell((h-32.14)/2.15)
    # The contour under the volume turns into a straighter supporting stay.
    width=stay*(.43*flare+.25*bell((u-8.5)/2.45)*bell((h-28)/3.14))
    p[i,0]+=gate*width*np.tanh(x/2.5)
    p[i,1]+=gate*(.28*stay*flare-reach)
    p[i,2]-=gate*(drop+.44*stay*bell((u-8.55)/2.77)*bell((h-31.7)/2.2))
    if not clothes:return
    # Pleat the free silk between the two bindings. The opposed bias ridges
    # converge at the rolled lip. The binding, lining and armpit stay fixed.
    for base,side in [(41190,-1),(63768,1)]:
        mesh=p[base:base+35*192].reshape(35,192,3)
        k,j=np.mgrid[:35,:192];ang=j*(np.pi/96)
        span=ease((k-2)/12);under=ease((k-15)/10)
        pressure=ease((k-2.)/5.)*ease((26.-k)/5.)*ease((abs(mesh[:,:,0])-15.6)/3.3)
        s=ang*6+.38*side
        def ridge(t,w):return bell(np.sin(.5*t)/w)
        wave=1.9*span-1.36*under
        inner=ridge(s-wave,.23)+ridge(s+wave,.19)
        outer=ridge(s-wave-.59,.25)+ridge(s+wave+.5,.26)
        light=ridge(s-wave-.46,.19)+ridge(s+wave+.41,.17)
        displacement=(.105*outer-.139*inner+.23*bell((k-14.)/5.))*pressure*silk
        arm=np.array([side*7.12,-.4,-23.7]);arm/=np.linalg.norm(arm)
        normal=np.cross(arm,[0,1,0]);normal/=np.linalg.norm(normal)
        radial=np.sin(ang)[:,:,None]*normal-np.cos(ang)[:,:,None]*np.cross(normal,arm)
        mesh+=radial*displacement[:,:,None]
        dye=c[base:base+35*192,:3].reshape(35,192,3)
        tone=(.115*light-.115*inner-.042*ridge(s+2.75,.48))*pressure*silk
        dye+=tone[:,:,None]*[.75,1.,.92]
    c.clip(0,1,out=c)
def apply():
    from figure import get
    ob,p,c=get()
    fit(p,c)
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    ob.data.update()
if __name__=='__main__':
    from pathlib import Path
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bodice'))
    apply()
