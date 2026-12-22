"""Shape the side locks and weave in head space, carrying the embedded highlights."""
import bpy
import numpy as np
from sculpt import positions,write,smooth
from parting import curve
from tresses import axes
from sakura import pigment,store

def displace(x,y,d):
    return np.stack((x/16.92,d,-y/16.92),axis=-1)@axes

def locks(name):
    mesh=bpy.data.objects[name].data
    p=positions(mesh.vertices)
    col=pigment(mesh)
    def section(start,points,n=55,w=20,center=None,hue=(0,0,0)):
        path=p[start:start+n*w].reshape(n,w,3).mean(1) if center is None else center
        strips=[(n, w,0,1)]+([(160,2,0,1)]*3 if n==171 else
              [(n//2+1,2,lo,hi) for lo,hi in [(.065,.71),(.25,.95),(.3,.52)]])
        for count,width,lo,hi in strips:
            sl=slice(start,start+count*width)
            t=np.repeat(np.linspace(lo,hi,count),width)
            c=curve(path,t)
            x,y,d,r=curve(np.array(points,float),t).T
            p[sl]=c+(p[sl]-c)*r[:,None]+displace(x,y,d)
            col[sl,:3]+=np.array(hue)*smooth(t/.34)[:,None]
            start=sl.stop
    a=(0,0,0,1)
    if name=='SwingCurl-1':
        section(0,[a,(0,1,-.2,.98),(-2,1,-.61,.77),(-4,7,-1.02,.64),(-1,12,-.54,.72),(-1,12,-.21,.79),(5,16,0,.92),(9,17,0,.94),(9,12,0,.9)],51,14,hue=(24,14,6))
        section(870,[a,(0,0,-.2,.94),(0,5,-.96,.81),(-4,7,-.94,.72),(-2,13,-.6,.6),(1,12,-.12,.63),(6,17,0,.8),(9,18,0,.86),(7,16,0,.85)],51,14,hue=(21,8,3))
        section(6168,[a,(2,-1,0,1.04),(10,-6,.25,1.2),(16,-13,.62,1.32),(18,-17,.71,1.26),(12,-17,.6,1.04),(6,-14,.3,.9),(2,-5,.08,.9),a],hue=(-9,-4,-3))
        section(7436,[a,(3,-1,.1,1.06),(7,-4,.18,1.2),(11,-8,.2,1.4),(13,-12,.25,1.38),(7,-15,.1,1.25),(3,-14,0,1.1),(0,-6,0,1),a])
        section(8704,[a,a,(0,-2,0,1),(0,-7,.2,1),(3,-12,.35,1.3),(5,-17,.22,1.45),(3,-20,0,1.07),(1,-14,0,1),a])
    if name=='SwingCurl1':
        section(0,[a,(1,0,0,1),(3,0,0,.85),(5,4,0,.73),(3,7,0,.64),(0,7,0,.7),(-1,6,0,.8)],51,14,hue=(10,3,0))
        section(870,[a,(1,0,0,1),(2,0,0,.95),(2,3,0,.86),(2,6,0,.77),(3,5,0,.8),(3,3,0,.81)],51,14,hue=(18,8,3))
    if name=='SwingFringe':
        for start in [9402,11268,15000,16866]:
            panels=col[start:start+69*24,:3].reshape(69,24,3)
            t=np.linspace(0,1,69)[:,None,None]
            f=np.linspace(0,2*np.pi,24,endpoint=False)[None,:,None]
            rise=np.exp(-((t-.167)/.103)**2)
            shine=smooth(.8+np.sin(f))*(.16+.84*smooth(.42+np.cos(f+.4)))
            panels+=rise*(np.array([-16,-18,-12])+shine*[51,30,21])
            panels+=smooth((t-.45)/.24)*np.array([6,4,3])
    if name=='SwingSweep':
        section(12190,[a,a,(-2,0,0,.93),(-3,1,.11,.94),(-2,1,0,.92),(-4,1,0,.9),a],hue=(15,6,0))
    if name=='RoseCrown':
        section(37936,[a,a,a,(-1,0,0,.95),(-3,0,0,.89),(-5,0,0,.89),(-7,0,0,.68),(-8,0,0,.46),(-7,0,0,.46)],hue=(23,6,1))
        section(33352,[a,a,a,(0,0,0,.9),(-2,3,-.2,.94),(-2,5,-.3,.87),(-1,7,-.2,.83)],37,18,hue=(28,14,8))
        section(43008,[a,a,(0,0,0,.95),(3,0,0,.9),(1,2,0,1),(3,2,0,1),(2,1,0,.93)],hue=(23,11,8))
        section(73538,[a,(0,0,0,.94),(2,0,0,.9),(6,0,0,.66),(14,-6,0,.45),(20,-18,0,.31),(20,-29,0,.29)],47,16)
        section(70850,[a,(-6,0,0,1.05),(-8,4,.32,1.19),(-7,6,.43,1.17),(-6,3,.31,1.04),(-6,-3,.28,.89),(-5,-4,.18,.78)],47,16,hue=(14,4,3))
        for start in (41740,44276):
            section(start,[a,a,a,(0,0,0,1.03),(0,1,0,1.01),(0,-2,0,.95),(0,0,0,.95)],hue=(16,6,0))
        section(46812,[a,a,(3,0,0,.82),(4,0,0,.81),(6,0,-.07,.89),(5,0,-.1,.89),(1,0,0,.85)],hue=(13,4,2))
        starts=[56684,61406,66128]
        axis=np.mean([p[i:i+171*22].reshape(171,22,3).mean(1) for i in starts],0)
        for start in starts:
            section(start,[a,(1,0,0,.97),(1,-1,0,.94),(1,-1,0,.89),(7,-2,0,.88),(3,4,0,.89),(-3,9,0,.89),(0,7,0,.92),a,a,a],171,22,axis,(-9,-4,-3))
        p[106668:106931]+=displace(6.,0.,0.)
        p[106931:107194]+=displace(6.,-3.,0.)
    write(mesh.vertices,p)
    mesh.update()
    store(mesh,col)

def apply():
    for name in ('SwingCurl-1','SwingCurl1','RoseCrown','SwingSweep','SwingFringe'):locks(name)
    detail()


def detail():
    # Separate the ear pigment from the grazing light on the jaw.
    ear=bpy.data.objects["Ears • helix"].data
    c=pigment(ear)
    c[:,:3]=.71*c[:,:3]+.29*np.array([255,210,199])
    store(ear,c)
    ear.update()
    # Soften the transition at the eyelids. Keep the tear duct warm.
    me=bpy.data.objects["Eyes • sclera"].data
    c=pigment(me)
    x,y,z=positions(me.vertices).T
    c[:,:3]+=np.array([36,44,48])*smooth((z+.31)/1.13)[:,None]
    c[:,:3]-=np.array([3,2,3])*smooth((.83-z)/.8)[:,None]
    store(me,c)
    me=bpy.data.objects["Lashes • layered plumes"].data
    c=pigment(me)
    p=positions(me.vertices)
    d=np.zeros_like(p)
    t=.5-.5*np.cos(np.pi*np.tile(np.linspace(0,1,15),3))
    for offset,sign in [(0,-1),(1560,1)]:
        side=c[offset:offset+1560,:3]
        side[:135]+=[10,4,4]
        side[135:345]+=[16,11,9]
        side[345:840]+=[9,5,4]
        side[840:1245]+=[6,3,3]
        side[1245:1449]+=[13,10,9]
        for k in range(11):
            row=offset+345+45*k
            dx=(-1,0,0,-2,0,-3,-2,-2,-2,-1,0)[k] if sign==1 else (1,0,0,0,0,0,0,0,0,0,0)[k]
            dy=(-1,1,1,1,-1,1,1,0,0,0,0)[k]
            d[row:row+45]=displace(dx*t,dy*t,-((0. if sign==1 else .12) if k<6 else .12)*t**1.5)
    for key in me.shape_keys.key_blocks:
        write(key.data,positions(key.data)+d)
    write(me.vertices,p+d)
    store(me,c)
    me.update()
    # Relax the back light at the two strand roots.
    me=bpy.data.objects["SwingCurl-1"].data
    uv=me.uv_layers["SilkResponse"]
    u=np.empty((len(me.loops),2),'f')
    uv.data.foreach_get("uv",u.ravel())
    ids=np.empty(len(me.loops),'i')
    me.loops.foreach_get('vertex_index',ids)
    u[ids<1740]*=[.09,.17]
    uv.data.foreach_set('uv',u.ravel())
    me.update()

