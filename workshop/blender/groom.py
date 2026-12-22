"""Fair each stroke along a 3D guide, preserving the section and its child strokes."""
import bpy,numpy as np
from parting import curve
from sculpt import smooth,positions,write
from tresses import axes
from sakura import pigment,store
from pearl import locks
def shift(dx,dy,depth):
    return np.stack((dx/16.92,depth,-dy/16.92),axis=-1)@axes

def apply():
    for name in ('SwingFringe','SwingSweep','RoseCrown','SwingCurl-1','SwingCurl1'):
        ob=bpy.data.objects[name]
        mesh=ob.data
        p=positions(mesh.vertices)
        col=pigment(mesh)
        strips={a:(n,w,m) for a,n,w,b,m in locks(ob)}
        def tuck(a,offsets,colour=(0,0,0)):
            n,w,m=strips[a]
            centers=p[a:a+n*w].reshape(n,w,3).mean(1)
            for rows,width,begin,end in [(n,w,0,1),(m,2,.065,.71),(m,2,.25,.95),(m,2,.3,.52)]:
                path=np.repeat(np.linspace(begin,end,rows),width)
                dx,dy,d,r=curve(np.array(offsets,float),path).T
                sl=slice(a,a+len(path))
                c=curve(centers,path)
                p[sl]+=shift(dx,dy,d)+(r-1)[:,None]*(p[sl]-c)
                col[sl,:3]+=np.array(colour)*smooth(path/.26)[:,None]
                a=sl.stop
        o=(0,0,0,1)
        if name=='SwingFringe':
            tuck(0,[o,o,(-4,-2,-.11,1.14),(-2,0,-.2,1.08),(4,0,-.17,1.06),(5,-1,0,1.03),o],(9,4,3))
            tuck(3804,[o,o,(2,1,-.12,1.02),(1,1,-.05,.98),(5,0,-.04,.96),(5,-2,0,.92),(-4,-2,0,.94)],(6,3,2))
            tuck(5670,[o,(1,3,.16,.91),(5,4,.12,.92),(5,3,.17,.94),(7,-2,.23,1.1),(4,0,.13,1.08),(-3,4,0,.9)],(-4,-6,-4))
            tuck(7536,[o,o,(1,-2,0,.9),(4,-1,-.14,1.01),(5,-1,-.19,.98),(3,-2,0,1.04),(0,-1,0,1.04)],(11,5,3))
            tuck(9402,[o,o,(4,0,.18,1.08),(7,2,.05,1.22),(9,0,-.05,1.21),(4,-2,-.02,.94),(1,2,0,1.03)],(-5,-6,-7))
            for a in [11268,13134]:
                tuck(a,[o,(1,3,0,1),(4,4,0,1.13),(6,4,0,1.3),(4,1,-.15,1.27),(3,0,-.25,1.18),(-2,3,-.12,1.1)],(13,8,7))
            tuck(15000,[o,(0,0,-.05,.94),(-3,-6,-.1,.82),(-10,4,-.19,.62),(-6,6,-.1,.81),(1,4,0,.92),(3,3,0,.86)],(14,6,6))
            tuck(16866,[o,o,(-5,4,-.04,1.18),(-4,8,-.05,1.07),(6,1,-.23,1),(9,0,-.07,.93),(2,-3,0,1)],(11,5,3))
            tuck(18732,[o,(0,0,-.1,1.1),(3,-2,-.12,.94),(1,-1,0,.94),(-1,-4,0,.92),(-4,-8,0,.75),(-3,-11,0,.78)])
            tuck(20598,[o,o,(-1,0,0,1),(-3,0,-.25,.8),(-1,2,-.4,1.14),(-1,1,-.25,1),(-2,1,-.14,1)])
            tuck(22464,[o,(0,0,0,1.13),(-3,0,0,1.44),(-3,0,-.2,1.56),(-3,0,-.4,1.8),(-5,4,-.3,1.22),(-6,5,-.17,1)])
        elif name=='SwingSweep':
            for a in (5850,7118,8386):
                tuck(a,[o,(-2,0,-.12,1.03),(-2,0,-.17,1.05),(-1,1,-.18,1.08),(-2,3,-.23,1.02),(-1,3,-.12,1),o],(15,7,6))
            tuck(12190,[o,o,(0,-1,-.13,.89),(2.5,1,-.25,.94),(4,0,-.42,1.03),(1,1,-.26,.9),(-1,1,-.18,1)],(19,8,8))
        elif name=='RoseCrown':
            tuck(31012,[o,o,(-3,0,-.09,.95),(-9,-4,-.23,.79),(-10,-7,-.32,.77),(-6,-4,-.15,.83),o],(9,4,4))
            tuck(45544,[o,(0,2,-.04,1),(-1,2,0,1),(-5,1,-.15,.94),(-4,0,-.16,.86),(0,-4,-.22,.81),(4,-5,-.12,.85)],(33,11,7))
            tuck(48080,[o,o,(0,0,0,1),(-2,0,-.08,.9),(-4,-1,-.16,.96),(-4,2,-.19,.98),(-5,1,0,1)],(17,6,3))
            for a in (46812,):
                tuck(a,[o,o,(-7,1,-.1,1.05),(-10,4,-.21,1.09),(-8,2,-.68,1.03),(-3,2,-.52,.98),o],(30,10,7))
            # The braid and pins share the same translation near both mounts.
            for a in [56684,61406,66128]:
                q=p[a:a+4722]
                h=q[:,2]
                wt=smooth((9.77-h)/3.32)*smooth((h+.92)/3.18)
                q+=wt[:,None]*shift(2.,7.,.39)
                c=col[a:a+4722,:3]
                c+=(wt*.4+.55)[:,None]*[13,5,3]
                c[:3762]=c[:3762]*.72+.14*(np.roll(c[:3762],1,0)+np.roll(c[:3762],-1,0))
            p[106668:107194]+=shift(2.,7.,.39)
            col[106668:107194,:3]+=[20,16,9]
        elif name=='SwingCurl-1':
            for a in [0,870]:
                tuck(a,[o,(1,1,-.16,1.08),(11,2,-.3,1.49),(6,1,-.31,1.28),(3,0,-.2,1.12),(1,-1,0,1),o],(5,1,2))
        elif name=='SwingCurl1':
            for a in [0,870]:
                tuck(a,[o,(0,1,.17,1),(2,3,.14,1.03),(3,5,-.08,1.18),(2,4,-.06,1.04),o,o],(15,6,4))
        write(mesh.vertices,p)
        store(mesh,col)
        mesh.update()
