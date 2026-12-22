"""Neck ribbon and brooch. Units are centimetres in the bind pose."""
from pathlib import Path
import numpy as np
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
def cardinal(t,knots):
    a=np.array(knots);i=np.clip(np.floor(t).astype(int),0,len(a)-2)
    d=(t-i)[:,None]
    l,u,v,r=[a[(i+j).clip(0,len(a)-1)] for j in (-1,0,1,2)]
    return u+.5*d*(v-l+d*(2*l-5*u+4*v-r+d*(3*u-3*v+r-l)))
def cut(p):
    q=p.astype(float).copy()
    # Keep the tested choker and its three bindings in the neck's
    # original local frame. The pleats change below the fastening.
    # The front, inside and sewn edges of each bow loop share one pattern.
    for side,first in [(-1,1996),(1,2576)]:
        def shift(u,v):
            fold=np.sin(np.pi*u)
            radius=.5*(1+v)
            pinch=np.exp(-((v+.18+.14*u)/.26)**2)
            a=.31 if side<0 else .63
            x=side*u*(.049-.207*v**4+.048*np.cos(v*3.1))
            y=u*(-.111+.053*v)-fold*(.084-.221*pinch)
            z=-u*(a*(v+.09)+.025)+.121*fold+.068*u*np.sin(5*v)
            if side>0:
                x+=.225*u+.142*u*radius
                z+=.50*u+.252*fold
                y-=.136*u
            else:
                x-=.226*u*(1-radius)+.18*u*np.sin(np.pi*radius)
                z-=.10*u*radius
            return np.stack([x,y,z],axis=-1)
        u,v=np.meshgrid(np.sin(np.pi/2*np.arange(12)/11),np.arange(17)/8-1,indexing='ij')
        for j in [first,first+204]:q[j:j+204]+=shift(u.ravel(),v.ravel())
        for j,v in [(first+408,-1.),(first+460,1.)]:
            q[j:j+52]+=shift(np.linspace(0,1,13).repeat(4),np.full(52,v))
        q[first+512:first+580]+=shift(np.ones(68),np.linspace(-1,1,17).repeat(4))
    # Ease each turn of the rolled hem into the adjacent crease.
    knots=[(.24,0,-.07),(.19,0,-.05),(.23,0,-.04),(.25,0,0),(.25,0,.09),
           (.29,0,.04),(-.069,0,.01),(-.204,0,.06),(-.026,0,.08),(.15,0,.07),
           (.26,0,.12),(.36,0,.069),(.36,0,.069),(.36,0,.069),(.36,0,.069),
           (.36,0,.069),(.36,0,.069),(.39,0,.12),(.20,0,.16),(.04,0,.07),
           (.01,0,.01),(.12,0,.16),(.009,0,.20),(-.19,0,.32)]
    def roll(u,v):
        return smooth(u/.68)[:,None]*cardinal(v*23,knots)
    u,v=np.meshgrid(np.arange(31)/30,np.arange(185)/184,indexing='ij')
    q[3252:8987]+=roll(u.ravel(),v.ravel())
    for a,w,m in [(8987,6,1),(10097,4,.983)]:
        q[a:a+185*w]+=roll(np.full(185*w,m),np.linspace(0,1,185).repeat(w))
    for a,v in [(10837,0.),(10922,1.)]:
        q[a:a+85]+=roll(np.linspace(0,1,17).repeat(5),np.full(85,v))
    for a,w in [(11007,5),(11062,4)]:
        u=np.linspace(0,1,11).repeat(w)
        q[a:a+11*w]+=roll(np.ones_like(u),np.full_like(u,13/23))
        fraction=np.tile(np.linspace(0,1,5) if w==5 else np.ones(4),11)
        q[a:a+11*w,0]+=.85*smooth((u-.26)/.74)+.18*(fraction-.45)*u
        q[a:a+11*w,1]+=.17*smooth((.49-u)/.44)
        q[a:a+11*w,2]+=.097*u
    # Flare the outer folds between the knot and the wired edge. Use
    # the same continuous field for the entire front and its lining.
    x,y,z=q[3252:11106].T
    x-=.53*smooth((-x-4.5)/2.7)*np.exp(-((z+19.33)/1.45)**2)
    x+=.23*smooth((x-2.84)/1.7)*smooth((-z-19.8)/1.28)*smooth((z+22.62)/1.51)
    x-=.205*smooth((x-1.4)/2.52)*np.exp(-((z+19.47)/.93)**2)
    x-=.109*np.exp(-((z+22.68)/.72)**2-((x+5.)/1.89)**2)
    # Give the short return a fuller triangular cut and a turned-in upper edge.
    for a,w in [(11007,5),(11062,4)]:
        u=np.linspace(0,1,11).repeat(w)
        f=np.tile(np.linspace(0,1,5) if w==5 else np.ones(4),11)
        q[a:a+11*w,0]+=.34*(1-u)+.48*(f-.61)*np.sin(np.pi*u)
    # Seat the gem in its bezel. The shank still terminates at the seam.
    centre=np.array([-2.3,-9.44,-15.19])
    offset=np.array([.09270349,.01429142,-.07571871])
    q[11106:11136]+=offset*np.repeat([1.,.7,0.],10)[:,None]
    mat=np.array([[.9988499,-.0475984,.0057747],[.0479087,.9956175,-.0803154],[-.0019265,.0804997,.9967528]])
    q[11136:]=centre+offset+(q[11136:]-centre)@mat
    # Stand the cabochon a little more upright in its setting.
    q[12584:]+=np.array([-.106,.012,-.062])
    return q
def apply():
    import bpy,os
    m=bpy.data.objects['CelestialIdol'].data
    a=m['neckband']
    assert a==84986
    ids=slice(a,a+13675)
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    p[ids]=cut(p[ids])
    m.vertices.foreach_set('co',p.ravel())
    m.update()
if __name__=='__main__':apply()

def dye(col,fields,boost=1.23):
    for first,data in fields.items():
        a=int(first)
        c=col[a:a+len(data),:3]
        diff=boost*data
        if a==0:limit=np.array([32,24,32])
        else:limit=np.array([75,39,55])
        c[:]+=limit*np.tanh(diff/limit)
        if a>0:
            c[:]=np.maximum(c,[38,6,18])
            c[:,0]=np.maximum(c[:,0],c[:,1]+25)
            c[:,2]=np.maximum(c[:,2],c[:,1]+7)
    # Add a polished two-tone pavilion with a cyan band around the lower facets.
    a=np.arange(24)[None,:]*np.pi/12
    height=np.arange(5)[:,None]
    bottom=(.5-.5*np.cos(a-.62))**1.15
    facet=(.5+.5*np.cos(a*6+.63*height))**2
    l=(bottom*.84+.14*facet+.08*height).clip(0,1)[:,:,None]
    col[13248:13368,:3]=(np.array([6,48,106])+(np.array([45,232,249])-[6,48,106])*l).reshape(-1,3)
    col[13368:13423,:3]=[164,242,253]
    col[13423:,:3]=[255,254,255]
    # A warm roll on the hem, with shadows at the interior of each pleat.
    hem=col[8987:10097,:3].reshape(185,6,3)
    t=np.arange(185)/8
    shade=sum(np.exp(-((t-center)/spread)**2) for center,spread in [(6.7,.81),(13.25,.9),(18.13,.85),(22.6,.65)])
    hem*=1-.31*shade[:,None,None]
    for start,n in [(1996,204),(2576,204),(3252,5735)]:
        col[start:start+n,:3]*=[1.165,1.206,1.181]
    # Sharper division between the bevels on the eight radial points.
    for j in range(8):
        start=12280+38*j
        for d in (0,14):
            col[start+d:start+d+4,:3]=[[242,175,103],[255,220,162],[105,49,21] if d==0 else [224,141,78],[138,79,40]]
        col[start+28:start+38,:3]=[255,250,207]
    return col

def finish():
    import bpy,os
    m=bpy.data.objects['CelestialIdol'].data
    a=m['neckband']
    channel=m.color_attributes.active_color
    colors=np.empty((len(m.vertices),4),'f')
    channel.data.foreach_get('color_srgb',colors.ravel())
    out=colors[a:a+13675]
    path=os.environ.get('DAMASK') or Path(__file__).with_name('damask.npz')
    out[:]=dye(out*255,dict(np.load(path))).clip(0,255)/255
    # Make the pavilion catch light in separate facets, retaining a smooth bezel.
    for f in m.polygons:
        if a+13248<=f.vertices[0]<a+13368:f.use_smooth=False
    channel.data.foreach_set('color_srgb',colors.ravel())
    m.update()
if __name__=='__main__':finish()
