"""Fair the anterior fold over the welded boundary of the deltoid and ribs."""
from pathlib import Path
import os,numpy as np
def sm(t):
    a=np.clip(t,0.,1.)
    return a*a*(3-2*a)
def g(t):return np.exp(-t*t)
def apply():
    from figure import get
    ob,p,c=get()
    ids=np.arange(len(p))
    skin=(ids<3566)|((ids>=39830)&(ids<41190))|((ids>=62408)&(ids<63768))
    x,y,z=p.T.copy();u=abs(x);d=-y;h=-z
    # Work across the sewn loop, rather than smoothing the two sides independently.
    edges=np.empty((len(ob.data.edges),2),'i')
    ob.data.edges.foreach_get('vertices',edges.ravel())
    ring=skin*sm((u-8.6)/2.)*sm((15.9-u)/2.2)*sm((h-18)/4)*sm((29.-h)/2.8)*sm((d-1.3)/2.1)*sm((9.-d)/1.7)
    alpha,carry,cap,tone=map(float,os.getenv('AXILLA','.74,.52,.47,.8').split(','))
    a,b=edges[(ring[edges]>0).any(axis=1)].T
    i=np.flatnonzero(ring)
    a,b=np.r_[a,b],np.r_[b,a]
    k=np.bincount(a)[i]
    for j in range(6):
        avg=np.stack([np.bincount(a,weights=col[b])[i]/k for col in p.T],1)
        p[i]+=(avg-p[i])*(ring[i]*alpha)[:,None]
    # The anterior fold continues down the side, tapering away before the sleeve.
    sleeve=sm((d-2.3)/2.56)*sm((8.1-d)/2.7)*sm((u-8.)/2.63)*sm((14.5-u)/2.35)
    rib=skin*sm((h-20.6)/3.36)*sm((27.54-h)/2.15)
    arm=np.maximum(0,(ids-np.where(ids>=62408,62408,39830))//80)
    bridge=sm((6.5-arm)/5.9)
    lateral=carry*sleeve*rib*bridge
    p[:,0]+=np.sign(x)*lateral
    p[:,1]-=.17*lateral
    # Deltoid crown.
    crest=skin*sm((u-9.2)/3.8)*sm((19.-h)/2.7)
    p[:,2]+=cap*crest
    # The contact shadow rolls from the inside of the upper arm onto the ribs.
    inside=skin*sm((h-19.6)/4.36)*sm((30-h)/3.4)*sm((u-8.3)/2.3)*sm((14.4-u)/2.2)
    shade=inside*(.145*g((d-4.18)/2.4)+.14*g((d-3.8)/1.1))
    c[:,:3]-=(tone*shade)[:,None]*[.55,1,.92]
    c.clip(0.,1.,out=c)
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    ob.data.update()
if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'bodice'))
    apply()
