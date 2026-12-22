"""Round the cup meridians in bind space. All dimensions are centimetres."""
import numpy as np

def ease(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)

def spline(h,values):
    # Uniform cubic interpolation of half-centimetre stations, from h=20.
    x=np.clip((h-20.)*2,0.,len(values)-1.001)
    i=x.astype(int)
    a,b,c,d=np.pad(np.asarray(values,float),1,mode='edge')[i[:,None]+np.arange(4)].T
    t=x-i
    return b+.5*t*((c-a)+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)))

def shape(p,c=None,clothes=True):
    ids=np.arange(len(p))
    skin=(ids<3566)|((ids>=39830)&(ids<41190))|((ids>=62408)&(ids<63768))
    if clothes:skin|=(ids<39830)|(ids>=98661)
    i=np.where(skin & (p[:,1]<-6.) & (p[:,2]<-20.) & (p[:,2]>-36.) & (abs(p[:,0])<13.))[0]
    x,y,z=p[i].T
    u=abs(x); h=-z
    # Depth corrections at the high line. Carry the fullness through the
    # lower turn before easing into the underbust seam and straight stay.
    arc=spline(h,[0,0,.04,.13,.25,.40,.56,.70,.78,.79,
                  .72,.55,.34,.10,-.05,-.075,.045,.245,.50,.78,
                  1.06,1.27,1.36,1.32,1.11,.76,.42,.20,.08,.02,0,0,0])
    # Maintain positive curvature through the tangent at the front.
    arc+=.32*np.exp(-((h-28.1)/1.59)**2)-.16*np.exp(-((h-30.95)/1.32)**2)-.10*np.exp(-((h-25.65)/1.36)**2)
    gate=ease((-y-6.)/5.)*ease((13.-u)/3.1)
    span=ease(u/5.6)
    low=np.exp(-((h-30.95)/2.23)**2)
    # Soften the outer slope at three quarters. Leave the sternum,
    # centre closure and the axillary fold in their original positions.
    p[i,1]-=gate*((.18+.82*span)*arc+.24*low*ease((u-6.)/3.))
    p[i,0]+=np.sign(x)*gate*span*(.56*low+.19*np.exp(-((h-25.5)/2.45)**2))

def apply():
    from figure import get
    ob,p,c=get()
    shape(p)
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.update()

if __name__=='__main__':
    from pathlib import Path
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bodice'))
    apply()
