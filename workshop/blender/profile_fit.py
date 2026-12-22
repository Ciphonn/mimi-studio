"""Reconstruct the depth of the comb, braid, sidelocks and millinery.
Work in head space, both sides of the face share the same 3D landmarks.
All operations happen before exporting. The profile and front use one mesh.
"""
import bpy
import numpy as np
from mathutils import Vector
from sculpt import positions,write,smooth
from parting import curve,frame_hooks

def rake(v,amount,lift=0):
    # A small horizontal rake follows the orientation of the comb.
    v[:,1]+=amount
    v[:,0]-=.117*amount
    v[:,2]+=lift

def plait(v):
    # Keep the three woven strips and their nine highlights together.
    # The first turns rise away from the outside corner of the eye.
    shift=np.array([(0,0),(.06,0),(.21,0),(.09,0),(1.45,.05),(2.99,.29),
                    (2.94,.39),(2.08,.71),(1.02,.65),(.38,.38),(0,0)])
    for i in range(3):
        start=56684+4722*i
        for n,w in [(171,22)]+[(160,2)]*3:
            strip=v[start:start+n*w]
            y,z=curve(shift,np.linspace(0,1,n)).repeat(w,axis=0).T
            rake(strip,y,z)
            start+=n*w
    # Tuck the trailing edge of the combed crown into the back of the braid.
    for k in (43008,45544,46812):
        section=v[k:k+1268]
        x,y,z=section.T
        rake(section,(2.67 if k==46812 else 2.35)*smooth((x-5.27)/1.8)*smooth((6.8-z)/4.4))
    for k in (41740,44276):
        section=v[k:k+1268]
        x,y,z=section.T
        rake(section,1.24*smooth((-x-5.53)/1.68)*smooth((4.6-z)/3.7))
    # The crossed pins rest on the braid.
    rake(v[106668:107194],.75)

def millinery(v):
    # Round the front of the hat up from the forehead.
    dome=v[81986:98823]
    x,y,z=dome.T
    f=smooth((-y+2)/16)
    rake(dome,(4.01+1.67*smooth((-x-4)/5))*f)
    # Curve the fastener around the side of the band. Apply this same
    # transform to the brooch, lattice, bow and both swinging pivots.
    def mount(a):
        x,y,z=a.T
        return 4.27-.18*(x+8)+.035*(z-13.6)
    for part in [v[98823:104886],v[111148:]]:
        rake(part,mount(part))
    for name in ['SwingHatBow','SwingDropHat0','SwingDropHat1']:
        ob=bpy.data.objects[name]
        anchor=np.array(ob.location)
        moved=anchor.reshape(1,3).copy()
        rake(moved,mount(moved))
        if name=='SwingHatBow':
            p=positions(ob.data.vertices)+anchor
            rake(p,mount(p))
            write(ob.data.vertices,p-moved)
            ob.data.update()
        ob.location=Vector(moved[0])

def adjust():
    lip_and_chin()
    for name in ['RoseCrown','SwingCurl-1','SwingCurl1','SwingSweep','SwingFringe']:
        ob=bpy.data.objects[name]
        mesh=ob.data
        pivot=np.array(ob.location)
        v=positions(mesh.vertices)+pivot
        x,y,z=v.T
        if name=='RoseCrown':
            plait(v)
            temple_clearance(v)
            millinery(v)
        elif name=='SwingFringe':
            # The very ends curve back to the bridge rather than hanging
            # vertically away from the skin.
            rake(v,(.09+.44*smooth((5-z)/5.7))*smooth((-y-9.35)/2.2))
        elif name=='SwingSweep':
            rake(v[14726:],3.47*smooth((5.4-z[14726:])/4.9))
            for k in (12190,13458):
                h=v[k:k+1268]
                rake(h,(-1.93 if k==12190 else 3.92)*smooth((5.64-h[:,2])/4.97))
        elif name=='SwingCurl1':
            rake(v,.51*smooth((x-4.41)/2.5)*smooth((3.6-z)/3.1))
        elif name=='SwingCurl-1':
            # Lift the narrow hook back towards the jaw at the tip.
            rake(v[:1740],(2.05+2.76*smooth((-z[:1740]-4.25)/4.4))*smooth((-y[:1740]-6.1)/3.37))
            # Keep the free end of the long hook in front of the shoulder.
            tail=v[1740:6168]
            rake(tail,3.24*smooth((-tail[:,2]-6.72)/5.25))
            frame_hooks(v)
        write(mesh.vertices,v-pivot)
        mesh.update()

def lip_and_chin():
    # Ease the underside of the jaw up towards the hinge. Use common
    # offsets for every expression so the skin follows the mouth opening.
    for name in ['Portrait • facial surface','Smile • lips & mouth interior','Petal blush • shimmer']:
        mesh=bpy.data.objects[name].data
        pts=positions(mesh.vertices)
        x,y,z=pts.T
        chin=smooth((-z-5.94)/3.06)
        throat=smooth((y+9.16)/9.45)
        ridge=np.exp(-((z+5.15)/.61)**2-(x/2.07)**2)
        hollow=np.exp(-((z+6.76)/.66)**2-(x/2.6)**2)
        dy=(-.32*ridge+.145*hollow)*smooth((-y-8.4)/1.6)
        dy+=.22*smooth((-z-7.64)/1.42)*smooth((-y-7.6)/1.7)
        lift=chin*throat*1.72
        delta=np.column_stack((-.117*dy,dy,lift))
        if mesh.shape_keys:
            for key in mesh.shape_keys.key_blocks:
                write(key.data,positions(key.data)+delta)
        write(mesh.vertices,pts+delta)
        mesh.update()
def temple_clearance(v):
    # Bend the two fixed side locks around the temple before their tips
    # curl forward over the cheek. Carry the specular strips on the arc.
    for start,depth,reach,centre in [(46812,1.08,.38,.644),(45544,.59,.28,.635)]:
        cursor=start
        for rows,w,a,b in [(55,20,0,1),(28,2,.065,.71),(28,2,.25,.95),(28,2,.3,.52)]:
            q=np.linspace(a,b,rows)
            ease=np.exp(-((q-centre)/.161)**2)
            v[cursor:cursor+rows*w]+=ease.repeat(w)[:,None]*np.array([reach,depth,0.])
            cursor+=rows*w
def open_profile():
    """Set back the two temple hooks, keeping their reflective inlays with them."""
    for name,start,n,w,mid,distance in [('SwingCurl1',870,50,14,.156,.36),
                                        ('RoseCrown',44276,54,20,.362,.45)]:
        mesh=bpy.data.objects[name].data
        xyz=positions(mesh.vertices)
        for a,b,rows,width in [(0,1,n+1,w),(.065,.71,n//2+1,2),(.25,.95,n//2+1,2),(.30,.52,n//2+1,2)]:
            t=np.linspace(a,b,rows)
            reach=distance*np.exp(-((t-mid)/.235)**2)*smooth((.83-t)/.27)
            end=start+rows*width
            rake(xyz[start:end],reach.repeat(width))
            start=end
        write(mesh.vertices,xyz)
        mesh.update()
