"""Pose-fitted axillary loops and a deltoid crest on the shared shoulder surface."""
from pathlib import Path
import os,bpy,numpy as np
def sculpt(p,c):
    d=np.load(os.environ.get('CORRECTION') or Path(__file__).with_name('crease.npz'))['delta'].reshape(17,80,3).copy()
    k,j=np.mgrid[:17,:80]
    cap=np.sin(np.pi*np.minimum(k/14.,1.))**1.85*np.exp(-(np.sin(np.pi*(j-20)/80)/.56)**2)
    d[:,:,2]+=.63*cap
    d[:,:,0]-=.32*cap
    for side,start in ((-1,39830),(1,62408)):
        p[start:start+1360]+=d.reshape(-1,3)*np.array([-side,1,1])
    # Shape the contact tint under the deltoid and on the side of the ribs.
    # Match the shading along the welded first row of the arm.
    ids=np.r_[0:3566,39830:41190,62408:63768]
    x,y,z=p[ids].T
    def fall(u):return np.exp(-u*u)
    def smooth(u):
        u=np.clip(u,0.,1.)
        return u*u*(3-2*u)
    side=smooth((abs(x)-7.9)/2.1)*smooth((13.9-abs(x))/2.3)
    shadow=side*smooth((-z-21.1)/4.25)*smooth((y+8.72)/5.85)*smooth((4.53-y)/3.)
    c[ids,:3]-=shadow[:,None]*[.082,.143,.135]
    for start in (39830,62408):
        a=c[start:start+1360,:3].reshape(17,80,3)
        # Fade the painted sleeve shadow into the arm over a broader arc.
        front=fall(np.sin(np.pi*(j-3)/80)/.61)
        a+=((.47*fall((k-14.83)/1.6)*front)[:,:,None])*([1.,.856,.807]-a)
    c.clip(0.,1.,out=c)
def apply():
    from figure import get
    ob,p,c=get()
    sculpt(p,c)
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    ob.data.update()
if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    apply()
