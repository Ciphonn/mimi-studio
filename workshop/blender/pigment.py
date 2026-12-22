"""Separate the broad pigments of the fringe from the fine silk reflection."""
import bpy,numpy as np
def dye(name):
    mesh=bpy.data.objects[name].data
    att=mesh.color_attributes.active_color
    col=np.empty((len(mesh.vertices),4),'f')
    att.data.foreach_get("color_srgb",col.ravel())
    return mesh,col,lambda:att.data.foreach_set("color_srgb",col.clip(0,1).ravel())
def apply():
    mesh,col,save=dye('SwingFringe')
    for start,center in [(3804,.431),(5670,.439),(7536,.387),(9402,.42),(11268,.44),(13134,.475),(15000,.561),(16866,.49)]:
        view=col[start:start+69*24,:3].reshape(69,24,3)
        t=np.arange(69)[:,None]/68
        u=.5+.5*np.cos(2*np.pi*np.arange(24)/24)
        # Tinted underside and long fluted grooves at the edges.
        profile=(abs(u-.5)*2)**5
        deep=np.exp(-((t-center)/.079)**2)
        view[:]-=(deep*(.52+.48*view[:,:,0]))[:,:,None]*[.078,.133,.117]
        view[:]-=profile[None,:,None]*[.098,.065,.051]
        view[:]-=np.exp(-((t-.77)/.21)**2)[:,:,None]*[.024,.037,.022]
    save()
    # Restore a warm inner ear and a milky turn on the forward ridge.
    mesh,col,save=dye('Ears • helix')
    for side in col.reshape(2,-1,4):
        side[:54*6,:3]=.7*side[:54*6,:3]+.3*np.array([.98,.588,.498])
        side[54*14:,:3]+=[.038,.031,.018]
    save()
    mesh,col,save=dye('Petal blush • shimmer')
    # A narrower falloff breaks up the white oval at the tip of the nose.
    xy=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',xy.ravel())
    x,y,z=xy[:145].T
    gate=np.clip(.55+(x-.28)*.88-(z+2.1)*.47,.07,1)
    col[:145,:3]=np.array([.996,.813,.762])+gate[:,None]*(col[:145,:3]-[.996,.813,.762])
    col[200:,:3]-=[0,.029,.026]
    save()
if __name__=='__main__':apply()

def temple():
    import os
    mesh=bpy.data.objects['SwingCurl1'].data
    v=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',v.ravel())
    # Offset both hooks and their inset highlights in the head's own frame.
    # Blend from the fixed root and recover the hanging tip.
    for a in (0,870):
        for n,w,lo,hi in [(51,14,0.,1.),(26,2,.065,.71),(26,2,.25,.95),(26,2,.3,.52)]:
            t=np.repeat(np.linspace(lo,hi,n),w)
            wt=(1.-np.exp(-(t/.107)**2))*np.exp(-((t-.249)/.185)**2)
            delta=np.array([float(x) for x in os.getenv('DELTA','-.57,-.085,.15').split(',')])
            v[a:a+n*w]+=wt[:,None]*delta
            a+=n*w
    mesh.vertices.foreach_set('co',v.ravel())
    mesh.update()
if __name__=='__main__':temple()
