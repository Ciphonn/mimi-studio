"""Refine the base of the left sweep and rebalance the satin dye after AO."""
import numpy as np,bpy
from sculpt import positions,write,smooth
from tresses import axes,central,temple,left
from parting import curve
def refine():
 ob=bpy.data.objects['SwingFringe']
 mesh=ob.data
 xyz=positions(mesh.vertices)
 start=0
 centre=xyz[:1100].reshape(55,20,3).mean(1)
 for n,w,lo,hi in [(55,20,0,1),(28,2,.065,.71),(28,2,.25,.95),(28,2,.3,.52)]:
    t=np.linspace(lo,hi,n)
    l=curve(centre,t)[:,None,:]
    vs=xyz[start:start+w*n].reshape(n,w,3)
    tip=smooth((t-.18)/.23)*smooth((.991-t)/.23)
    vs-=.37*(vs-l)*tip[:,None,None]
    vs+=tip[:,None,None]*(-1.36*axes[1]-.13*axes[0])
    start+=n*w
 write(mesh.vertices,xyz)
 mesh.update()
def dye():
 for name,spec in [('SwingFringe',central),('RoseCrown',temple),('SwingSweep',left)]:
    mesh=bpy.data.objects[name].data
    att=mesh.color_attributes.active_color
    pix=np.empty((len(mesh.vertices),4),'f')
    att.data.foreach_get('color',pix.ravel())
    for a in spec:
        n,w=(69,24) if name=='SwingFringe' else (55,20)
        t=np.linspace(0,1,n)[:,None,None]
        p=pix[a:a+n*w,:3].reshape(n,w,3)
        if name=='SwingFringe':
            mix=smooth((t-.31)/.27)*smooth((1.08-t)/.28)*smooth((.58-p[:,:,:1])/.26)
            if a in (11268,13134,9402,5670,15000):
                p*=1+mix*np.array([.5,.81,.56])
                p+=mix*np.array([.074,.035,.028])
            elif a in (20598,22464,7536,24330,18732):
                p*=1+mix*np.array([.46,.33,.28])
            if a in (9402,15000,16866,7536):
                p*=1-.32*np.exp(-((t-.17)/.13)**2)
        elif name=='SwingSweep':
            p*=1+smooth((t-.32)/.26)*np.array([.27,.22,.23])
            p+=smooth((t-.61)/.34)*np.array([.155,.07,.043])
        elif a==40472:
            p*=np.array([.92,.76,.85])
        elif a==46812:
            p+=smooth((t-.44)/.42)*np.array([.109,.039,.022])
    att.data.foreach_set('color',pix.ravel())
    mesh.update()
