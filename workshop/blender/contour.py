"""Paired thoracic surfaces, clavicular ridge, and a supported bust in resting coordinates."""
import os,numpy as np
from pathlib import Path
def ramp(x):
    t=np.clip(x,0.,1.)
    return t*t*(3-2*t)
def g(x):return np.exp(-x*x)
def roundness(p,i):
    curve=np.load(Path(__file__).with_name('radius.npz'))['r']
    x,y,z=p[i].T
    s=np.where(x<0,-1,1)
    u=abs(x);h=-z
    rx,ry,rz,lift,amount=map(float,os.getenv('FORM','6.16,6.07,5.41,1.29,.91').split(','))
    direction=np.stack([u-6.02,-y-9.93,h-27.8],1)
    direction/=np.maximum(np.linalg.norm(direction,axis=1)[:,None],.0001)
    coords=direction[:,[0,2]]/np.maximum(.1,1+direction[:,1:2])
    uv=np.clip((coords+1.4)*50,0,139.999)
    a,b=uv.astype(int).T
    U,V=uv.T-[a,b]
    def f(l,k):return curve[(s>0).astype(int),a+l,b+k]
    outer=(1-U)*((1-V)*f(0,0)+V*f(0,1))+U*((1-V)*f(1,0)+V*f(1,1))
    radius=np.sum((direction/[rx,ry,rz])**2,axis=1)**-.5
    front=ramp((-y-5.55)/3.98)*ramp((14.-u)/2.)*ramp((h-19.3)/4.55)*ramp((35.35-h)/3.7)
    support=front*ramp((u-.4)/3.15)*ramp((direction[:,1]+.41)/.57)
    shift=direction*(np.clip(radius-outer,-1.48,1.6)*amount*support)[:,None]
    # Distribute the lift from the upper pole into the lower stay.
    # The lateral fold and the side seam taper into the fixed sleeve.
    carry=ramp((-y-4.5)/4.95)*ramp((h-16.9)/10.65)*ramp((41.-h)/9.65)
    carry*=.72+.28*ramp(u/3.3)
    p[i]+=shift*[1,-1,-1]*np.stack([s,np.ones_like(s),np.ones_like(s)],1)
    # Raise the apex within the cup, rolling back to the fixed underwire.
    adjustment=lift*carry*(.28+.72*g((h-28.25)/4.37))
    adjustment-=.41*g((u-10.83)/1.9)*g((h-24.5)/1.63)*front
    adjustment-=.41*g((u-4.66)/2.62)*g((h-26.33)/1.86)*front
    adjustment-=.15*g((u-7.1)/1.71)*g((h-24.95)/1.72)*front
    adjustment-=.31*g(u/2.67)*g((h-29.84)/2.42)*front
    p[i,2]+=adjustment
    p[i,0]-=s*front*(.11*g((u-10.4)/3.47)*g((h-25.24)/2.47)+.19*g((u-7.)/2.72)*g((h-25.0)/2.36))
    p[i,1]+=front*(.51*g(u/1.62)*g((h-26.7)/3.14)+.26*g((u-5.5)/3.4)*g((h-24.25)/2.42))
    # Cut back the square upper outside corner into the armhole. Carry the
    # lower side to the widest point before turning into the underwire.
    edge=ramp((-y-6.56)/3.42)*ramp((h-19.)/4.1)*ramp((15.-u)/2.1)
    outer=ramp((u-6.5)/5.7)*edge
    p[i,0]-=s*outer*( .24*g((h-24.03)/2.51)+.16*g((h-25.87)/2.28))
    p[i,0]+=s*outer*.12*g((h-30.33)/2.34)
    p[i,1]+=edge*.11*ramp((u-7.5)/3.4)*g((h-25.7)/2.31)
    p[i,0]-=s*ramp((u-8.8)/3.1)*ramp((-y-4.1)/2.7)*ramp((14.-u)/1.9)*g((h-25.1)/2.48)*.68*(i<39830)
    # A continuous circular skyline, rolling into the axillary seam.
    relief=ramp((-y-6.84)/2.82)*ramp((u-7.4)/3.6)*g((h-24.8)/4.12)
    p[i,2]-=relief*(.25+.092*ramp((13.+y)/4.86))
    p[i,0]-=s*relief*.29
    # Carry the inner edge of the lower volume into the centre stay.
    p[i,2]-=.33*ramp((-y-7)/4.)*g((u-6.)/3.67)*g((h-32.)/1.67)
def shape(p,c,clothes=True):
    ids=np.arange(len(p))
    skin=(ids<3566)|((ids>=39830)&(ids<41190))|((ids>=62408)&(ids<63768))
    allparts=skin|((ids<39830)|(ids>=98661)) if clothes else skin
    i=np.where(allparts&(p[:,2]<-16.8)&(p[:,2]>-41.)&(p[:,1]<-4.5)&(abs(p[:,0])<14.))[0]
    roundness(p,i)
    i=np.where(skin&(p[:,2]<-13.8)&(p[:,2]>-24.2))[0]
    x,y,z=p[i].T;u=abs(x);h=-z
    # Soft downhill slope from the base of the neck to the acromion.
    slope=ramp((u-5.85)/7.3)*ramp((21.8-h)/5.4)*ramp((h-13.8)/1.4)
    p[i,2]-=.76*slope
    # S curve from the jugular notch to the anterior deltoid.
    line=17.91-.142*u+.034*np.sin((u-1.47)*.617)
    d=h-line
    span=ramp((u-.27)/2.24)*ramp((12.7-u)/3.1)
    gate=ramp((-y-.92)/2.57)*ramp((h-14.1)/2.7)*ramp((24.-h)/2.38)
    ridge=g(d/.465)*span
    bed=g((d+.91)/.78)*span
    recess=g((d-.53)/.38)*span
    pit=g(u/.96)*g((h-17.66)/.81)
    shoulder=g((u-10.1-.32*d)/1.55)*g((d-1.37)/1.71)
    p[i,1]+=gate*(.098*bed-.19*ridge+.112*recess+.21*pit+.08*shoulder)
    # Narrow reflected highlight, warmer shadow below the raised bone.
    tone=gate*(.047*ridge-.017*bed-.105*recess-.118*pit-.052*shoulder)
    c[i,:3]+=tone[:,None]*[.44,.99,.92]
    # Follow the clavicle as it foreshortens near the shoulder.
    ink=g((d-.34)/.33)*ramp((u-1.5)/2.15)*ramp((11.15-u)/1.37)*gate
    c[i,:3]-=ink[:,None]*[.038,.085,.077]
    i=np.flatnonzero(skin&(p[:,1]<-7.2)&(p[:,2]<-19.)&(p[:,2]>-32.))
    x,y,z=p[i].T; u=abs(x); h=-z
    w=ramp((-y-7.2)/2.6)*ramp((h-19.)/4.6)*ramp((32.-h)/2.)
    seam=g(u/.63)*g((h-26.)/3.18)
    hollow=g(u/1.94)*g((h-26.2)/3.34)
    plane=g((u-4.89)/2.68)*g((h-22.38)/2.23)
    c[i,:3]+=((-.127*seam-.02*hollow+.057*plane)*w)[:,None]*[.42,1.,.87]
    if clothes:
        i=np.arange(3566,3566+108*32)
        u,y,h=abs(p[i,0]),-p[i,1],-p[i,2]
        key=g((h-25.58)/2.91)*g((u-6.23)/3.69)
        support=g((h-31.1)/1.35)*g((u-5.8)/3.63)
        c[i,:3]+=ramp((y-7.)/5.)[:,None]*(key*.065-support*.046)[:,None]*[.97,.78,1.]
        # The pleated bow hangs over the higher upper chest.
        sl=slice(84986+3252,84986+11106)
        h=-p[sl,2]
        t=ramp((h-16.)/8.4)
        p[sl,1]-=1.42*t
        p[sl,2]+=.31*t
    c.clip(0.,1.,out=c)
def apply():
    from figure import get
    ob,p,c=get()
    shape(p,c)
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    ob.data.update()
if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bodice'))
    apply()
