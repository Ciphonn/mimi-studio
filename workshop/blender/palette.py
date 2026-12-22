"""Model curl colour in a periodic transverse basis and smooth longitudinal splines.
Store only the resulting pigment controls and section indices, never screen textures.
"""
import numpy as np
from pathlib import Path
def cubic(t,controls):
    v=t*(len(controls)-3)
    i=np.minimum(v.astype(int),len(controls)-4)
    u=(v-i)[:,None,None]
    return (controls[i]*(1-u)**3+controls[i+1]*(4-6*u*u+3*u**3)+controls[i+2]*(1+3*u+3*u*u-3*u**3)+controls[i+3]*u**3)/6
def cross(angle):
    return np.stack([np.ones_like(angle),np.sin(angle),np.cos(angle),np.sin(2*angle),np.cos(2*angle),np.sin(3*angle),np.cos(3*angle)],axis=-1)
def apply(path=None,amount=1.4):
    import bpy
    layers=np.load(path or Path(__file__).with_name('palette.npz'))
    for name in ('SwingFringe','SwingSweep','SwingCurl-1','SwingCurl1','RoseCrown','SwingTail-1Core','SwingTail-1Outer','SwingTail1Core','SwingTail1Outer'):
        me=bpy.data.objects[name].data
        color=me.color_attributes.active_color
        col=np.empty((len(me.vertices),4),'f')
        color.data.foreach_get('color_srgb',col.ravel())
        for item in layers.files:
            part,a,n,w,end=item.split('_')
            if part!=name:continue
            a,n,w,end=map(int,(a,n,w,end))
            basis=layers[item]
            y=np.linspace(0,1,n)
            angle=2*np.pi*np.arange(w)/w
            src=col[a:a+n*w,:3].reshape(n,w,3)
            rgb=cross(angle)@cubic(y,basis)
            # The softer limit on the shoulder of a glint keeps punch in saturated reds.
            luma=rgb.mean(-1,keepdims=True)
            delta=(luma+.79*(rgb-luma))*amount
            delta=64*np.tanh(delta/64)
            src[:]+=delta/255
            # The fine strokes follow the same knots but retain their separate value.
            if a+n*w==end:continue
            if name.startswith('SwingTail'):
                from coiffure import blocks
                strokes=list(blocks(a,n,w,end))[1:]
            else:
                m=(end-a-n*w)//6
                strokes=[(a+n*w+j*2*m,m,2,np.linspace(u,v,m)) for j,(u,v) in enumerate([(.065,.71),(.25,.95),(.3,.52)])]
            for start,count,width,f in strokes:
                dye=col[start:start+count*width,:3].reshape(count,width,3)
                dye[:]+=.78*64*np.tanh(cubic(f,basis)[:,0,None,:]/64)*amount/255
        color.data.foreach_set('color_srgb',col.clip(0,1).ravel())
        me.update()
if __name__=='__main__':
    import sys,os
    sys.path.insert(0,str(Path(__file__).parent))
    apply(os.environ.get('PALETTE'),float(os.environ.get('AMOUNT',1)))
