"""Mimi's portrait sculpt. Measurements in cm. Front is -Y.

The eye and mouth openings are part of the face topology itself. A vertical
strip passes from the mandible to the lip, then to the cheek, lid and brow.
The same curves drive attached lashes, lip seams and the recessed mouth.
"""
from math import sin, cos, pi, exp, sqrt, copysign
from functools import lru_cache
import bpy
import numpy as np

SIDES = ("Left", "Right")
GAZE = ["gazeLeft", "gazeRight", "gazeUp", "gazeDown"]
LIDS = ["eyeBlink","eyeWide","eyeSquint","cheekSquint","browDown","browOuterUp","noseSneer"]
MOUTH = ["mouthSmile","mouthDimple","mouthStretch","mouthFrown","mouthUpperUp","mouthLowerDown","mouthPress"]
JAW = ["jawOpen","jawLeft","jawRight","jawForward","cheekPuff"]
VOCAL = JAW + ["mouthClose","mouthPucker","mouthFunnel","mouthRight","mouthLeft","mouthShrugLower","mouthShrugUpper","mouthRollLower","mouthRollUpper"] + [f+s for f in MOUTH for s in SIDES]
KEYS = VOCAL + ["browInnerUp"] + [f+s for f in LIDS for s in SIDES]

def clamp(q): return max(0.,min(q,1.))
def smooth(q):
    q=clamp(q)
    return q*q*(3-2*q)
def mix(x,y,a): return x+(y-x)*a
def rgb(a,b,t): return tuple(mix(x,y,clamp(t)) for x,y in zip(a,b))
def steps(n): return [i/n for i in range(n+1)]

def material(name,image=None):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    t=m.node_tree
    bs=t.nodes.get("Principled BSDF")
    bs.inputs['Roughness'].default_value=.86
    bs.inputs['Specular IOR Level'].default_value=.11
    if image:
        source=t.nodes.new("ShaderNodeTexImage")
        source.image=image
    else:
        source=t.nodes.new("ShaderNodeVertexColor")
        source.layer_name='Pigment'
    source.location=(-360,200)
    t.links.new(source.outputs["Color"],bs.inputs['Base Color'])
    return m

class Part:
    """Build position, pigment, optional UV and nonempty morph targets together."""
    def __init__(self,name,mat,keys=()):
        self.name=name; self.mat=mat; self.keys=keys
        self.pos=[]; self.faces=[]; self.colors=[]; self.uv=[]
        self.targets={key:{} for key in keys}

    def point(self,place,color=None,keys=None,uv=None):
        i=len(self.pos)
        if callable(place):
            p=place('')
            for key in (self.keys if keys is None else keys):
                q=place(key)
                if q!=p: self.targets[key][i]=q
        else: p=place
        self.pos.append(p)
        if color is not None:self.colors.append(color)
        if uv is not None:self.uv.append(uv)
        return i

    def bridge(self,a,b,reverse=False):
        for k in range(len(a)-1):
            v=(a[k],a[k+1],b[k+1],b[k])
            self.faces.append(v[::-1] if reverse else v)

    def finish(self):
        def profile(p):
            x,y,z=p
            # Fit the profile guide separately from the frontal landmarks.
            forehead=.643*exp(-((z-3.8)/3.49)**2)
            snout=1.23*smooth((.41-z)/3.51)+.477*exp(-((z+5.26)/1.48)**2)
            chin=.537*smooth((-z-7.12)/2.59)
            # Restrict profile correction to the facial plane. This keeps
            # the skull, side hair and articulated earrings in registration.
            gate=smooth((-y-3.05)/4.84)
            return x,y-(forehead+snout+chin)*gate,z
        self.pos=[profile(v) for v in self.pos]
        for coords in self.targets.values():
            for i in coords: coords[i]=profile(coords[i])
        m=bpy.data.meshes.new(self.name)
        m.from_pydata(self.pos,[],self.faces)
        m.update()
        m.materials.append(self.mat)
        m.polygons.foreach_set('use_smooth', np.ones(len(m.polygons),dtype=np.bool_))
        if self.colors:
            colors=m.color_attributes.new(name='Pigment',type='BYTE_COLOR',domain='POINT')
            arr=np.ones((len(self.pos),4),dtype=np.float32)
            arr[:,:3]=np.array(self.colors)/255.
            colors.data.foreach_set('color_srgb',arr.ravel())
            m.color_attributes.active_color=colors
        if self.uv:
            uv=m.uv_layers.new(name='UVMap')
            indices=np.empty(len(m.loops),dtype=np.int32)
            m.loops.foreach_get("vertex_index",indices)
            uv.data.foreach_set("uv",np.array(self.uv,dtype=np.float32)[indices].ravel())
        obj=bpy.data.objects.new(self.name,m)
        bpy.context.collection.objects.link(obj)
        obj.parent=bpy.data.objects['Head']
        if any(self.targets.values()):
            obj.shape_key_add(name="Basis")
            for name,coords in self.targets.items():
                if not coords: continue
                sk=obj.shape_key_add(name=name,from_mix=False)
                for i,co in coords.items(): sk.data[i].co=co
        return obj

# Measured cross-sections at the chin, cheek, temples and crown.
PROFILE=[
    (-9.53,.018,-6.69,-6.64),(-9.40,.389,-7.29,-4.68),
    (-8.9,1.42,-7.73,-2.27),(-8.1,3.121,-8.11,.76),
    (-7.1,4.687,-8.27,2.93),(-5.7,6.012,-8.67,6.2),
    (-4.3,6.63,-9.07,7.57),(-2.3,7.39,-9.35,8.88),
    (0.,7.94,-9.52,9.55),(2.4,8.32,-9.48,9.94),
    (5.1,8.79,-9.28,9.98),(7.55,8.47,-8.73,9.32),
    (9.46,7.64,-7.49,8.17),(11.21,5.78,-5.73,6.36),
    (12.53,3.91,-3.77,4.55),(13.28,1.89,-1.47,2.2),
    (13.50,.015,.34,.37)]

@lru_cache(None)
def section(z):
    i=1
    while i<len(PROFILE)-1 and z>PROFILE[i][0]: i+=1
    a,b,c,d=PROFILE[max(0,i-2)],PROFILE[i-1],PROFILE[i],PROFILE[min(i+1,len(PROFILE)-1)]
    h=c[0]-b[0]
    t=clamp((z-b[0])/h)
    # Hermite interpolation, with derivatives measured in section height
    return tuple(mix(b[k],c[k],smooth(t)) + t*(1-t)*h*((1-t)*(c[k]-a[k])/(c[0]-a[0])-t*(d[k]-b[k])/(d[0]-b[0])) for k in range(1,4))

def socket(x,z):
    x=abs(x)
    return -9.44 + .043*x*x + .000285*x**4 + .033*z*z

def relief(x,z):
    x=abs(x)
    r,f,b=section(z)
    u=min(.999999,x/r)
    y=mix(f,(b+f)*.5,1-(1-u*u)**.366)
    # Orbital rims blend into the bridge, then sharpen at the nose tip.
    orbit=smooth((x-.25)/1.14)*smooth((7.67-x)/1.04)*smooth((z+3.32)/1.48)*smooth((3.48-z)/1.46)
    y=mix(y,socket(x,z)-.18,orbit)
    y-= .31*exp(-(x/.80)**2-((z+.85)/2.12)**2)
    y-= .936*exp(-(x/.713)**2-((z+2.86)/.954)**2)
    y-= .13*exp(-((x-.56)/.35)**2-((z+3.27)/.34)**2)
    y-= .21*exp(-((x-4.1)/2.15)**2-((z+3.62)/1.33)**2)
    y-= .31*exp(-(x/2.4)**2-((z+5.62)/.86)**2)
    y-= .14*exp(-(x/1.6)**2-((z+6.34)/.45)**2)
    return y

def pigment(x,z):
    x=abs(x)
    c=(250,211,199)
    for color,k in [
        ((246,219,225),.22*exp(-(x/4)**2-((z+1.4)/5.0)**2)),
        ((211,116,105),.46*smooth((z-4.69)/4.58)),
        ((227,113,98),.56*exp(-((x-4.15)/2.45)**2-((z-1.43)/.58)**2)),
        ((245,135,135),.37*exp(-((x-4.15)/2.35)**2-((z+1.3)/.85)**2)),
        ((255,129,134),.55*exp(-((x-4.85)/2.76)**2-((z+2.36)/1.53)**2)),
        ((251,137,119),.104*exp(-(x/1.08)**2-((z+3.2)/.84)**2)),
        ((219,108,93),.032*exp(-(x/.60)**2-((z+3.47)/.32)**2)),
        ((255,174,156),.32*exp(-(x/1.75)**2-((z+5.7)/.63)**2)),
        ((250,106,107),.51*exp(-(x/1.53)**2-((z+5.735)/.42)**2)),
        ((223,117,107),.40*smooth((x-5.85)/2.5)),
        ((237,145,131),.121*smooth((-z-8.6)/.87)),
        ((233,191,182),.185*exp(-(x/3.71)**2-((z+7.41)/1.87)**2))]:
        c=rgb(c,color,k)
    return c

EYE=4.131
SPAN=2.378
M=1.94
def suffix(s): return 'Left' if s<0 else 'Right'
def lid(x,upper,key):
    t=(abs(x)-EYE)/SPAN
    side=suffix(x)
    a=max(0.,1-t*t)**.72
    # Mild anatomical asymmetry, shared by each lid pair and iris.
    mid=.166+.103*t-.112*t*t+copysign(.056,x)
    if upper:
        z=mid+a*(.975-.053*t)
    else:
        z=mid-a*(.642+.292*t+.447*t*t)
    if key=='eyeBlink'+side:
        z=mid-.093*a
    elif key=='eyeSquint'+side:
        z+=a*(-.241 if upper else .348)
    elif key=='eyeWide'+side:
        z+=a*(.42 if upper else -.31)
    elif key=='cheekSquint'+side:
        z+=a*.176
    elif key=='mouthSmile'+side:
        z+=a*.086
    elif key=='browDown'+side:
        z-=a*.155
    return z

def lip(u,upper,key):
    # u runs from left corner (-1) to right corner (+1).
    s=suffix(u); a=abs(u); center=max(0,1-u*u)**.98
    x=u*M
    z=-5.195+.231*a**3+.017*exp(-(u/.19)**2)
    if upper:z+=.018*center
    elif not upper:z-=.018*center
    if key=='mouthSmile'+s: x+=u*.258; z+=.247*a**1.72
    if key in ('mouthSmileLeft','mouthSmileRight'):
        # The paired levators lift the lip centre with the cheeks. The
        # opposite corner stays at rest in a unilateral smile.
        z+=.205*(1+u*(1 if key.endswith('Right') else -1))*(1-.37*a*a)
    if key=='mouthFrown'+s:z-=.666*a**1.74
    if key=='mouthStretch'+s:x+=u*.49
    if key=='mouthDimple'+s:x+=u*.17;z+=.2*a**3
    if key=='mouthPucker':x*=.73-.123*a*a;z-=.225*a*a
    if key=='mouthFunnel':x*=1.044-.057*a*a;z-=.138*a*a;z+=center*(.141 if upper else -.337)
    if key=='mouthLeft':x-=.63
    if key=='mouthRight':x+=.63
    if key=='mouthPress'+s:z+=.21*a*center
    if key=='mouthShrugUpper':z+=.29*center
    if key=='mouthShrugLower':z+=.19*center
    if key=='mouthRollUpper':z-=.15*center
    if key=='mouthRollLower':z-=.14*center
    if key=='mouthClose':z+=.10*center
    if key=='jawOpen':
        z+= -.725*(1-center)+center*(.31 if upper else -1.669)
    if key=='jawLeft': x-=.46
    if key=='jawRight': x+=.46
    if key=='jawForward':z+=.2*center
    if upper and key=='mouthUpperUp'+s:z+=.491*sin(a*pi)
    if not upper and key=='mouthLowerDown'+s:z-=.519*sin(a*pi)
    if key=='noseSneer'+s:z+=.31*sin(a*pi)
    return x,z

def lip_pos(u,upper,key):
    x,z=lip(u,upper,key)
    # Keep oral volume under extensive jaw motion by coupling the chin to
    # the lower lip rather than sliding the lip around the unposed skull.
    _,rest=lip(u,upper,'')
    y=relief(x,rest)
    if key=='jawOpen': y+=.299+(-.19 if upper else .19)*(1-u*u)
    if key=='jawForward': y-=.56
    if key=='mouthPucker':y-=.57*(1-u*u)
    if key=='mouthFunnel':y-=.28*(1-u*u)
    if key=='mouthClose' or key=='mouthPress'+suffix(u):y-=.15*(1-u*u)
    if key=='mouthRollUpper' or key=='mouthRollLower':y+=.13*(1-u*u)
    return (x,y,z)

def move_chin(key,x,y,z,w):
    if key=='jawOpen':return x,y+.68*w,z-.797*w
    if key=='jawLeft':return x-.83*w,y,z
    if key=='jawRight':return x+.83*w,y,z
    if key=='jawForward':return x,y-.79*w,z+.12*w
    return x,y,z

# Reference radius through the orbital openings. A radial section loses
# width near the chin but the central portion of the lips stays undistorted.
R=7.94
def strip_x(x,z):
    r=section(z)[0]
    weight=smooth((r-3.6)/1.94)
    q=max(0.,(abs(x)-M)/(R-M))
    return mix(x*r/R,x+copysign(1.,x)*(r-R)*q**1.49,weight)

def build_head(skin):
    part=Part('Portrait • facial surface',skin,KEYS)
    half=sorted(set([0.,EYE-SPAN,EYE+SPAN,M]+[abs(EYE+SPAN*cos(pi*i/34)) for i in range(35)]+
        [M*i/14 for i in range(15)] + [R*sin(mix(.87,pi/2,t)) for t in steps(15)]))
    half=[q for i,q in enumerate(half) if not i or q-half[i-1]>.003]
    arc=[-x for x in half[:0:-1]]+half
    columns=[(q,False) for q in arc]+[(R*cos(t*pi),True) for t in steps(32)[1:-1]]
    prev=first=None
    crown=[];chin=[]
    for x0,rear in columns:
        frac=x0/R
        side=suffix(x0)
        u=max(-1,min(1,x0/M))
        lipweight=smooth((6.91-abs(x0))/(6.91-M))
        eye_x=min(EYE+SPAN,max(EYE-SPAN,abs(x0)))
        if rear:
            eye_x=EYE+SPAN
            u=copysign(1,x0)
        if x0<0:eye_x=-eye_x
        upper,lower=lid(eye_x,True,''),lid(eye_x,False,'')
        lipup,lipdown=lip_pos(u,True,''),lip_pos(u,False,'')
        eyekeys=[f+side for f in LIDS+['mouthSmile']]
        mouthkeys=VOCAL+['noseSneer'+side]
        def vertex(z,upperLip,eyeUpper,wl,we):
            r,f,b=section(z)
            x=r*frac if rear else strip_x(x0,z)
            if not rear and not upperLip and not eyeUpper:
                x=strip_x(x0,lipdown[2])*r/section(lipdown[2])[0]
            y=mix((f+b)*.5,b,sqrt(max(0.,1-frac**2))) if rear else relief(x,z)
            if rear:
                w=smooth((-7.4-z)/2.1)
                return part.point(lambda k:move_chin(k,x,y,z,w),(255,206,194),JAW)
            rest=lipup if upperLip else lipdown
            push=wl*lipweight
            xx=x
            yy=y
            eyeRest=upper if eyeUpper else lower
            jaw=(smooth((-z-4.1)/5.1)*(1-smooth((abs(x0)-3)/6.35)))
            if not upperLip and not eyeUpper:
                jaw=mix(1.,jaw,smooth((z+9.53)/4.))
                jaw*=1-smooth((abs(x0)-6.91)/1.03)*smooth((z+9.5)/2.1)
                # Both sides of the lip seam use the same weighting.
            elif z<-7.4: jaw=mix(jaw,1.,smooth((-7.4-z)/2.1))
            def position(key):
                if not key:return xx,yy,z
                if key=='cheekPuff':
                    q=exp(-((abs(x)-5.5)/2.9)**2-((z+4.1)/1.94)**2)*smooth((abs(x)-2.1)/2.48)*smooth((6.9-abs(x0))/.85)*smooth((-z-1.4)/.62)*smooth((z+7.)/.91)
                    return xx+copysign(.49*q,x0),yy-.47*q,z
                dx=dy=dz=0
                if push and key in mouthkeys:
                    nx,ny,nz=lip_pos(u,upperLip,key)
                    dx+=push*(nx-rest[0]);dy+=push*(ny-rest[1]);dz+=push*(nz-rest[2])
                if we and key in eyekeys:
                    e=we*(lid(eye_x,eyeUpper,key)-eyeRest)
                    dz+=e
                    dy+=relief(x,z+e)-y
                return move_chin(key,xx+dx,yy+dy,z+dz,jaw*(1-push))
            keys=set()
            if push:keys.update(mouthkeys)
            if we:keys.update(eyekeys)
            if jaw:keys.update(JAW)
            if -7<z<-1: keys.add('cheekPuff')
            return part.point(position,pigment(xx,z),keys)
        # Share boundary vertices outside each opening. This preserves a
        # continuous manifold under deformation while each rim can articulate.
        chin_row=[vertex(mix(-9.53,lipdown[2],.5-.5*cos(pi*t)),False,False,.5-.5*cos(pi*t),0) for t in steps(15)]
        cheek_row=[chin_row[-1] if rear or abs(x0)>=M-1e-5 else vertex(lipup[2],True,False,1.,0.)]
        cheek_row.extend(vertex(mix(lipup[2],lower,t),True,False,smooth(1-t*1.85),smooth((t-.29)/.71)) for t in steps(19)[1:])
        brow_row=[cheek_row[-1] if rear or abs(abs(x0)-EYE)>=SPAN-1e-5 else vertex(upper,False,True,0,1.)]
        brow_row.extend(vertex(mix(upper,4.7,t),False,True,0,smooth(1-t)) for t in steps(10)[1:])
        brow_row.extend(vertex(mix(4.7,13.50,sin(t*pi*.5)),False,True,0,0) for t in steps(15)[1:])
        rows=[chin_row,cheek_row,brow_row]
        crown.append(brow_row[-1])
        chin.append(chin_row[0])
        if prev is not None:
            for a,b in zip(prev,rows): part.bridge(a,b,True)
        else:first=rows
        prev=rows
    for a,b in zip(prev,first):part.bridge(a,b,True)
    part.faces.extend((tuple(crown),tuple(reversed(chin))))
    part.finish()

# Iris artwork is evaluated in normalized eye coordinates. Packed into Blender
# so the exported lens and catchlights retain their detail in very close shots.
def iris_map():
    n=768
    v=np.linspace(-1.,1.,n,dtype=np.float32)
    x,z=np.meshgrid(v,v)
    r=np.hypot(x,z)
    angle=np.arctan2(z,x)
    def clamp01(t):return np.clip(t,0.,1.)
    col=np.zeros((n,n,3),dtype=np.float32)
    def lay(t,color):
        col[:]+=(np.array(color,dtype=np.float32)-col)*clamp01(t)[:,:,None]
    def gradient(stops):
        c=np.array(stops)
        return np.stack([np.interp(z,c[:,0],c[:,j]) for j in (1,2,3)],axis=-1)
    def glow(cx,cz,w,h):return np.exp(-((x-cx)/w)**2-((z-cz)/h)**2)
    def disk(cx,cz,w,h):return clamp01((1-((x-cx)/w)**2-((z-cz)/h)**2)*8)
    def twinkle(cx,cz,w,h):return clamp01((1-np.sqrt(abs((x-cx)/w))-np.sqrt(abs((z-cz)/h)))*18)
    col[:]=gradient([(-1,159,56,78),(-.34,77,28,74),(.28,45,19,61),(1,18,11,28)])
    lay((.883-r)*29,gradient([(-1,255,216,127),(-.74,255,132,102),(-.48,239,73,112),(-.17,151,32,119),(.19,60,18,115),(.6,30,10,56),(1,21,11,37)]))
    rays=np.sin(angle*43)+.67*np.sin(angle*83+.6*np.sin(angle*6))+.46*np.cos(angle*19)
    lay((.11+.073*rays)*np.exp(-((r-.657)/.201)**2),(255,161,208))
    lay(.35*np.exp(-((r-.673)/.032)**2),(190,94,221))
    lay(.22*np.exp(-((r-.504)/.026)**2),(206,100,201))
    # Several lobes of rose light fan out of the inner amber crescent.
    # Curve the streaks toward the pupil to avoid a mechanical radial pattern.
    for i in range(-5,6):
        xx=i*.101
        ht=.191+.067*cos(i*1.51)+.031*sin(i*2.3)
        lay(.91*np.exp(-((x-xx*(1-z*.42))/.052)**2-((z+.208+.156*abs(xx))/ht)**2),(255,74,91))
    lay(.72*glow(0,-.53,.56,.32),(253,77,62))
    lay(((.564+.053*rays-r)*11)*clamp01(-3.43*z-.19),(247,95,67))
    # Short, curved streaks of fire opal grade toward the lower rim.
    for i in range(-4,5):
        k=i*.122
        height=.272-.041*cos(i*1.55)
        strand=np.exp(-((x-k*(1-z*.58)+.032*np.sin(z*10+i))/.053)**2-((z+.244+.113*abs(k))/height)**2)
        lay(.81*strand,(252,45,84))
        lay(np.roll(strand,-45,axis=0)*clamp01(-z*3.6-.332),(255,150,68))
    lay(glow(0,-.487,.437,.161),(255,235,109))
    lay(.85*np.exp(-((r-.874)/.016)**2)*clamp01(-z*2),(255,223,189))
    lay(disk(0,.043,.21,.279),gradient([(-.28,166,45,90),(-.17,103,35,102),(.02,71,27,96),(.50,26,11,42)]))
    lay(.33*glow(0,.18,.89,.25),(57,15,66))
    lay(.76*glow(-.46,.24,.26,.19),(124,82,238))
    lay(.81*glow(.54,.157,.218,.126),(152,93,212))
    lay(.53*glow(-.666,-.272,.136,.208),(173,51,176))
    lay(.57*glow(.666,-.272,.136,.208),(173,51,176))
    lay(.21*glow(.15,-.37,.51,.12),(255,173,94))
    lay(np.exp(-((r-.532-.065*rays)/.063)**2)*clamp01(-6*z)*.39,(255,216,147))
    # Long pointed ruby facets break the horizontal reflection below the pupil.
    for dx,height in [(-.522,.227),(-.386,.306),(-.269,.225),(.287,.256),(.452,.325),(.58,.158)]:
        taper=clamp01(1+z/height)
        distance=x-dx*(1-.71*z)
        facet=clamp01(1.4-abs(distance)/(.014+.062*taper))
        lay(.82*facet*clamp01((z+height)*21)*clamp01((.086-z)*13),(187,27,97))
    lay(disk(.012,-.087,.06,.077),(243,90,141))
    lay(disk(-.417,.218,.043,.052),(233,199,249))
    lay(.34*twinkle(-.056,-.367,.109,.203),(255,251,167))
    lay(glow(-.21,.328,.197,.074)*.46,(236,169,253))
    lay(glow(.49,.213,.258,.043)*.41,(224,151,232))
    lay(glow(-.58,-.198,.11,.135)*.36,(250,123,170))
    lay(.52*glow(.065,.301,.206,.194),(253,147,220))
    lay(.44*glow(.093,.29,.16,.241),(255,163,202))
    lay(disk(.092,.327,.121,.149),(255,255,243))
    lay(disk(-.11,.38,.044,.046),(201,147,242))
    lay(.32*glow(-.006,.006,.047,.087),(247,185,214))
    lay((abs(x)>.652)*clamp01(1-abs(z+.107+.314*(abs(x)-.652))/.074),(255,235,251))
    for px,pz,rr in [(-.667,-.314,.026),(-.32,-.422,.028),(.136,-.491,.025),(.34,-.437,.023),(-.56,-.284,.018),(.654,-.16,.026),(-.07,.462,.019)]:
        lay(disk(px,pz,rr,rr*.89),(255,240,224))
    for cx in (-.68,-.41,.36,.54):
        lay(.61*glow(cx,-.239,.036,.138),(255,118,151))
    lay(.89*twinkle(-.46,-.41,.12,.17),(255,253,221))
    lay(disk(.61,-.28,.063,.037),(255,235,249))
    img=bpy.data.images.new("Opal • starlight",width=n,height=n,alpha=False)
    rgba=np.ones((n,n,4),dtype=np.float32)
    rgba[:,:,:3]=col/255
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img

def eyes(ink):
    sclera=Part('Eyes • sclera',ink)
    lens=Part('Eyes • amethyst',material('FaceInk.Opal',iris_map()),GAZE)
    for s in (-1,1):
        prev=None
        for v in steps(20):
            z=mix(-1.52,2.028,v)
            row=[]
            for t in steps(30):
                x=s*EYE+(t-.5)*2*(SPAN+.109)
                y=socket(x,z)+.055
                shade=rgb((251,224,223),(122,79,96),smooth((z+.22)/1.102))
                shade=rgb(shade,(125,40,43),.95*smooth((abs(x)-5.63)/.716))
                row.append(sclera.point((x,y,z),shade))
            if prev:sclera.bridge(prev,row)
            prev=row
        prev=None
        for t in [0.004]+steps(17)[1:]:
            row=[]
            for u in steps(64)[:-1]:
                a=u*2*pi
                h,w=sin(a)*t,cos(a)*t
                def pos(key):
                    x=s*(EYE-.082)-.034+w*1.364+.557*((key=='gazeRight')-(key=='gazeLeft'))
                    z=.244+s*.091+h*1.286+.352*(key=='gazeUp')-.444*(key=='gazeDown')
                    return x,socket(x,z)-.073,z
                row.append(lens.point(pos,uv=(w*.5+.5,h*.5+.5)))
            row.append(row[0])
            if prev:lens.bridge(prev,row,True)
            else:lens.faces.append(tuple(row[:-1]))
            prev=row
    sclera.finish()
    lens.finish()

def build():
    skin=material('FaceSkin.Porcelain')
    ink=material('FaceInk.Pigment')
    build_head(skin)
    eyes(ink)
    eye_makeup(ink)
    oral(ink)
    cosmetics(ink)
    ears(material('FaceSkin.Helix'),ink)

def ornament(part,pos,w,h,color,keys=(),slope=0):
    # Elliptical dome with a slightly raised center.
    def sample(a,r,key):
        x,y,z=pos(key)
        dx=cos(a)*w*r
        return x+dx,y+slope*dx-.017*(1-r),z+sin(a)*h*r
    ring=[part.point(lambda k:sample(a*2*pi,1,k),color,keys) for a in steps(15)]
    center=part.point(pos,color,keys)
    for i,j in zip(ring,ring[1:]):
        part.faces.append((center,i,j))

def eye_makeup(ink):
    lashes=Part("Lashes • layered plumes",ink,KEYS)
    brows=Part('Brows • arches',ink,KEYS)
    for s in (-1,1):
        name=suffix(s)
        keys=[k+name for k in LIDS+['mouthSmile']]
        def anchor(t,top,key):
            xa=s*(EYE+t*SPAN)
            z=lid(xa,top,key)
            x=strip_x(xa,lid(xa,top,''))
            return x,z
        def band(fn,color,n=44):
            last=None
            for v in (0.,.5,1.):
                row=[]
                for a in steps(n):
                    row.append(lashes.point(lambda key:fn(.5-.5*cos(a*pi),v,key),color(a,v) if callable(color) else color,keys))
                if last:lashes.bridge(last,row,s<0)
                last=row
        def sweep(t,v,key):
            x,z=anchor(t*2-1,True,key)
            x+=s*(t**3*.31*v+.049*t)
            h=.065+(.426 if key=='eyeBlink'+name else .515)*sin(pi*t*.68)**.77
            z+=h*(v-.247)
            return x,relief(x,z)-.083-.09*sin(v*pi),z
        band(sweep,lambda t,v:rgb((163,57,50),rgb((67,22,32),(94,29,27),v),smooth(t*3.47)))
        def inner(t,v,key):
            x,z=anchor(t*2-1,False,key)
            edge=.082 if key=='eyeBlink'+name else .336
            d=(.031+.096*t**1.5+.017*sin(pi*t)+edge*t**9)*(1-.74*t**38)
            x+=s*.22*t**4*v
            z+=d*(v-.88)
            return x,relief(x,z)-.067,z
        band(inner,lambda t,v:rgb((255,193,169),(133,41,39),smooth((t-.11)/.53)))
        # A tapered canthus joins both moving lid margins. It folds shut
        # with the eye, including where the outer lashes leave the rim.
        def corner(t,v,key):
            u=.788+.212*t
            x0,z0=anchor(u,False,key)
            x1,z1=anchor(u,True,key)
            span=t**1.33
            z=mix(z0,z1,v*span)
            x=mix(x0,x1,v*span)+s*.109*v*span
            return x,relief(x,z)-.086,z
        band(corner,lambda t,v:rgb((163,55,46),(75,18,24),v),24)
        # Sculpted tapering lashes rooted at the upper and lower rims.
        def feather(root,dx,dz,thick,upper=True):
            length=sqrt(dx**2+dz**2)
            def shape(t,v,key):
                x,z=anchor(root,upper,key)
                root_x=x
                taper=(v-.5)*thick*(1-t)**(1.35 if upper else 1.14)/length
                x+=s*(dx*t+dz*taper)
                z+=dz*(.27*t+.73*t*t)+(.117 if upper else -.024)*(1-t)-dx*taper
                # The longest tips flare away from the orbital rim.
                wrap=relief(x,z)
                if upper and root>.68:
                    tangent=relief(root_x,z)-s*(x-root_x)*.25
                    wrap=min(wrap,tangent)
                return x,wrap-.176-t*.11,z
            band(shape,lambda t,v:rgb(((47,18,30) if upper else (142,42,38)),(121,51,53),t*t),14)
        feather(.974,1.612,.285,.613)
        feather(.914,2.03,.719,.144)
        feather(.805,1.689,.627,.324)
        feather(.681,1.31,.852,.214)
        feather(.86,1.422,.11,.414)
        feather(.752,1.69,.82,.218)
        feather(.651,1.018,.684,.174)
        feather(.46,.697,.812,.18)
        feather(.316,.349,.632,.13)
        feather(.061,.134,.561,.149)
        feather(-.087,.072,.653,.091)
        feather(.948,.666,-.296,.141,False)
        feather(.911,.48,-.374,.156,False)
        feather(.718,.457,-.372,.202,False)
        feather(.539,.377,-.399,.147,False)
        feather(.327,.211,-.327,.173,False)
        feather(.101,.145,-.274,.114,False)
        feather(-.115,.06,-.219,.092,False)
        feather(-.272,.026,-.152,.079,False)
        feather(-.438,-.028,-.129,.058,False)
        def liner(t,v,key):
            x,z=anchor(-1+t*1.91,True,key)
            z+=.408-.219*t+.133*sin(t*pi*.655)+.093*v*sin(pi*t)**.74
            return x,relief(x,z)-.092,z
        band(liner,(152,55,51),28)
        def crease(t,v,key):
            x,z=anchor(-.91+t*1.91,True,key)
            z+=.483+.321*sin(t*pi*.91)+v*.124*sin(pi*t)**.56
            return x,relief(x,z)-.057,z
        band(crease,lambda t,v:rgb((158,64,52),(227,131,114),v*.67),38)
        def hue(t,v,key):return sweep(.105+t*.684,.53+v*.212*sin(t*pi),key)
        def streak(t,v,key):
            x,y,z=hue(t,v,key)
            return x,y-.048,z
        band(streak,lambda t,v:rgb((105,41,52),(255,235,228),exp(-((t-.578)/.132)**2)*sin(pi*v)**.6),36)
        bkeys=['browInnerUp','browOuterUp'+name,'browDown'+name,'eyeWide'+name]
        def brow(t,v,k):
            x=s*(1.13+5.72*t-.145*s)
            z=3.397+.57*sin(pi*t)-.984*t*t
            z+=.392*(v-.5)*min(1,t*6+.16)*(1-t**1.63)
            if k=='browInnerUp':z+=.72*(1-t)**1.5
            if k=='browOuterUp'+name:z+=.71*sin(t*1.92)
            if k=='browDown'+name:z-=.96*(1-t)**1.5
            if k=='eyeWide'+name:z+=.26
            return x,relief(x,z)-.092-.044*sin(v*pi),z
        last=None
        for v in (0.,.4,1.):
            row=[brows.point(lambda key:brow(t,v,key),rgb((127,49,51),(173,74,89),v),bkeys) for t in steps(35)]
            if last:brows.bridge(last,row,s<0)
            last=row
    lashes.finish()
    brows.finish()

def cosmetics(ink):
    detail=Part('Petal blush • shimmer',ink,KEYS)
    def mark(x,z,w,h,color,yoffset=.048):
        def pos(key):
            puff=exp(-((abs(x)-6.)/2.9)**2-((z+4.1)/1.94)**2) if key=='cheekPuff' else 0
            return x+copysign(.49*puff,x),relief(x,z)-yoffset-.47*puff,z
        slope=(relief(x+.1,z)-relief(x-.1,z))*5
        ornament(detail,pos,w,h,color,['cheekPuff'],slope)
    # A feathered highlight follows the bridge, including in profile.
    prev=None
    for rho in (.0,.4,.66,.82,1.):
        row=[]
        for angle in steps(28):
            x=.278+.34*rho*cos(2*pi*angle)-.077*rho*sin(2*pi*angle)
            z=-2.106+.483*rho*sin(2*pi*angle)-.056*rho*cos(2*pi*angle)
            row.append(detail.point((x,relief(x,z)-.038,z),rgb((255,247,240),(250,211,199),rho**2.37)))
        if prev:detail.bridge(prev,row,True)
        prev=row
    prev=None
    for t in steps(12):
        x=.041-.069*t-.016*sin(t*pi)
        z=-3.31+.796*t
        # The philtrum advances slightly with a pucker. Carry the tip line
        # forward by the same amount so its lower end stays above the skin.
        _,y0,z0=lip_pos(0.,True,'')
        push=smooth(1-1.85*(z-z0)/(lid(EYE-SPAN,False,'')-z0))
        def stroke(k,v):
            y=relief(x,z)-.054+push*(lip_pos(0.,True,k)[1]-y0)
            return x+v*.04*sin(t*pi)**.86,y,z
        row=[detail.point(lambda k:stroke(k,v),(166,71,56),['mouthPucker','mouthFunnel','mouthClose']) for v in (-1,1)]
        if prev:detail.bridge(prev,row)
        prev=row
    for s in (-1,1):
        mark(5.77*s,-1.95,.127,.054,(255,243,225),.09)
        mark(5.92*s,-2.02,.037,.042,(255,237,217),.08)
        for i in range(13):
            prev=None
            for t in steps(7):
                x=s*(3.17+.218*i-.231*t)
                z=-2.94+1.30*t-.007*(i-6)**2
                def pos(key,v):
                    w=exp(-((abs(x)-5.5)/2.9)**2-((z+4.1)/1.94)**2)*smooth((abs(x)-2.1)/2.48)*smooth((6.9-abs(x))/.85)*smooth((-z-1.4)/.62) if key=='cheekPuff' else 0
                    return x+v*.016*(.091+sin(t*pi))+s*.49*w,relief(x,z)-.052-.47*w,z
                color=rgb((255,188,172),(251,150,144),sin(pi*t)**2*.64)
                row=[detail.point(lambda k:pos(k,v),color,['cheekPuff']) for v in (-1,1)]
                if prev:detail.bridge(prev,row)
                prev=row
    detail.finish()

def oral(ink):
    keys=VOCAL+['noseSneer'+side for side in SIDES]
    mouth=Part("Smile • lips & mouth interior",ink,keys)
    # The mouth wall and tongue run from the same edge loop as the lips.
    # A recessed, rounded inner surface keeps the back of the skull occluded.
    def cavity(u,t,k):
        a=lip_pos(u,False,k); b=lip_pos(u,True,k)
        x,y,z=[mix(i,j,t) for i,j in zip(a,b)]
        return x,y+sin(t*pi)*.49*max(0,1-u*u),z
    def panel(fn,color,rows,n=24):
        last=None
        for v in rows:
            row=[mouth.point(lambda k:fn(2*t-1,v,k),color(t,v)) for t in steps(n)]
            if last:mouth.bridge(last,row)
            last=row
    panel(cavity,lambda t,v:rgb((214,120,122),(151,60,66),smooth(v)),steps(10))
    def tongue(u,v,k):
        t=.015+(.577+.133*cos(pi*u)-.279*u**4)*v
        x,y,z=cavity(u,t,k)
        return x,y-(1-u*u)*(.078+.186*sin(pi*v)),z
    panel(tongue,lambda t,v:rgb(rgb((235,134,134),(247,149,152),v),(161,59,58),smooth((abs(t-.5)-.19)/.266)),steps(6))
    def teeth(u,v,k):
        a=lip_pos(u,True,k);b=lip_pos(u,False,k)
        gap=max(0,a[2]-b[2])
        # Collapse the enamel into the upper seam when both lips meet.
        # Otherwise even a subpixel gap can sparkle under antialiasing.
        depth=min(.123+.29*(1-u*u),.29*max(0,gap-.036))*smooth((.668-abs(u))/.09)
        x,y,z=cavity(u,.888+v*.112,k)
        return x,y-(.167+.078*smooth(gap/.25))*(1-u*u)*(1-v),a[2]-depth*(1-v)
    panel(teeth,lambda t,v:rgb((255,248,241),(232,189,201),v),steps(3),36)
    def corners(u,v,k):
        a=lip_pos(u,True,k);b=lip_pos(u,False,k)
        x,y,z=[mix(i,j,v) for i,j in zip(b,a)]
        return x,y-.029+.57*smooth((1-abs(u))/.347)*sin(pi*v),z
    panel(corners,lambda t,v:rgb((117,48,48),(43,8,15),smooth(abs(t-.5)*8-2.63)),steps(10),42)
    def seam(u,v,k):
        x,y,z=lip_pos(u,True,k)
        return x,y-.069,z+(.081+.018*(1-u*u)+.105*exp(-((abs(u)-.874)/.118)**2))*(v-.47)
    def lower(u,v,k):
        x,y,z=lip_pos(u,False,k)
        return x,y-.047,z+(.106-.032*(1-u*u))*(v-.75)
    panel(seam,lambda t,v:rgb((44,13,14),(197,67,66),sin(pi*t)**.781),[0.,1.])
    panel(lower,lambda t,v:rgb((73,27,25),(223,89,95),sin(pi*t)**.524),[0.,1.])
    for u in [-1,1]:ornament(mouth,lambda k:seam(u,.5,k),.044,.026,(53,12,18),keys)
    def gloss(k):
        x,y,z=lip_pos(.076,False,k)
        return x,y-.094,z-.19
    ornament(mouth,gloss,.207,.048,(255,248,240),keys)
    def glint(k):
        x,y,z=lip_pos(-.216,False,k)
        return x,y-.093,z-.196
    ornament(mouth,glint,.066,.042,(255,249,237),keys)
    mouth.finish()

def ears(skin,ink):
    ear=Part('Ears • helix',skin)
    for s in (-1,1):
        # Angled concha. The lobe reaches the hanging chain at (+-6.94,-.9,-4.08).
        def form(dx,dz,depth):
            # Preserve a rounded lobe. Lift the helix away from the cheek
            # without bending its bottom edge back into a pointed wedge.
            roll=smooth((dz+2.31)/2.76)
            x=7.37+.57*dx+.162*dz+.94*depth+.41*roll
            y=-1.21+.85*dx+.067*dz-.58*depth-.79*roll
            return s*x,y,.922*dz-2.20
        last=None
        for r,depth,col in [
            (.001,.137,(187,74,65)),(.28,.099,(214,95,81)),
            (.479,.109,(232,133,114)),(.55,.148,(246,163,147)),
            (.64,.231,(222,124,119)),(.717,.29,(213,109,99)),
            (.76,.368,(249,175,141)),(.85,.533,(255,220,206)),
            (.92,.354,(255,231,209)),(.986,.225,(255,184,168)),
            (1.0,.07,(236,136,120)),(.98,-.26,(229,117,109)),
            (.78,-.47,(222,113,108)),(.01,-.83,(255,178,144))]:
            row=[]
            for t in steps(54):
                a=t*2*pi
                dz=sin(a)*r*2.37
                dx=cos(a)*r*(1.84+dz*.086)
                row.append(ear.point(form(dx,dz,depth),col))
            if last:ear.bridge(last,row,s>0)
            last=row
        # The antihelix splits just above the tragus.
        def curve(points,radius):
            last=None
            for t in steps(21):
                x,z=[sum(p[i]*b for p,b in zip(points,((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t*t*t))) for i in (0,1)]
                row=[]
                for h in steps(10):
                    r=radius*(.34+.83*sin(t*pi)**.54)
                    row.append(ear.point(form(x+r*cos(h*pi),z+.37*r*cos(h*pi),.24+r*sin(h*pi)),rgb((223,124,112),(255,213,195),h)))
                if last:ear.bridge(last,row,s>0)
                last=row
        curve([(-.73,1.15),(1.13,.618),(1.306,-.74),(-.698,-1.342)],.226)
        curve([(.12,.55),(.56,.57),(.67,.83),(.79,1.15)],.109)
    ear.finish()

def porcelain_rim():
    """The painted jaw catches a narrow reflected light at grazing angles.

    Compute the reflection in the Blender shader so the highlight moves around
    the jaw when turning, and follows shape-key deformation during speech.
    """
    tree=bpy.data.materials['FaceSkin.Porcelain'].node_tree
    base=tree.nodes['Principled BSDF'].inputs['Base Color']
    vertex=base.links[0].from_socket
    def node(kind,x,z):
        item=tree.nodes.new('ShaderNode'+kind)
        item.location=(x,z)
        return item
    geo=node('NewGeometry',-1470,-430)
    def facing(axis,low,high,y):
        dot=node('VectorMath',-1250,y)
        dot.operation='DOT_PRODUCT'
        tree.links.new(geo.outputs['Normal'],dot.inputs[0])
        if axis:dot.inputs[1].default_value=axis
        else:tree.links.new(geo.outputs['Incoming'],dot.inputs[1])
        mask=node('MapRange',-1030,y)
        mask.interpolation_type='SMOOTHSTEP'
        tree.links.new(dot.outputs['Value'],mask.inputs[0])
        mask.inputs[1].default_value=low
        mask.inputs[2].default_value=high
        return mask.outputs[0]
    reflected=facing((.79,-.04,-.605),.14,.775,-430)
    edge=facing(None,.453,.219,-825)
    gain=node('Math',-795,-760)
    gain.operation='MULTIPLY'
    tree.links.new(reflected,gain.inputs[0])
    tree.links.new(edge,gain.inputs[1])
    for i,(factor,color) in enumerate([(reflected,(.002,.012,.012,1)),(gain.outputs[0],(.042,.046,.044,1))]):
        add=node('MixRGB',-568+211*i,-427)
        add.blend_type='ADD'
        tree.links.new(factor,add.inputs[0])
        tree.links.new(vertex,add.inputs[1])
        add.inputs[2].default_value=color
        vertex=add.outputs[0]
    tree.links.new(vertex,base)

def silhouette():
    """Render-only keyline. Share the actual driven skin and displace its normals."""
    mat=bpy.data.materials.new('Porcelain • silhouette')
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    def node(kind,x,z):
        n=tree.nodes.new('ShaderNode'+kind)
        n.location=(x,z)
        return n
    geom=node('NewGeometry',-360,340)
    clear=node('BsdfTransparent',-360,40)
    color=node('Emission',-360,-120)
    color.inputs[0].default_value=(.241,.062,.057,1.)
    mix=node('MixShader',-75,60)
    output=node('OutputMaterial',155,60)
    tree.links.new(geom.outputs['Backfacing'],mix.inputs[0])
    tree.links.new(clear.outputs[0],mix.inputs[1])
    tree.links.new(color.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],output.inputs[0])
    for name,width in [('Portrait • facial surface',.094),('Ears • helix',.037)]:
        mesh=bpy.data.objects[name].data
        shell=bpy.data.objects.new(name+' • contour',mesh)
        bpy.context.collection.objects.link(shell)
        shell.parent=bpy.data.objects['Head']
        shell.visible_shadow=False
        shell.visible_diffuse=False
        shell.visible_glossy=False
        shell.material_slots[0].link='OBJECT'
        shell.material_slots[0].material=mat
        offset=shell.modifiers.new('Line width','DISPLACE')
        offset.direction='NORMAL'
        offset.mid_level=0.
        offset.strength=width
        soften=shell.modifiers.new('Contour smoothing','SMOOTH')
        soften.factor=.16
        shell.hide_set(True)

def blend_preview():
    """Give Blender's unlit Solid mode an iris preview after glTF export.

    The render shader uses the full packed map. Only the Solid preview
    needs a matching vertex-color fallback, sampled at the mesh UVs.
    """
    lens=bpy.data.objects.get('Eyes • amethyst')
    if lens is None:return
    silhouette()
    porcelain_rim()
    mesh=lens.data
    image=bpy.data.images['Opal • starlight']
    w,h=image.size
    arr=np.empty(w*h*4,dtype=np.float32)
    image.pixels.foreach_get(arr)
    pix=arr.reshape(h,w,4)
    uv=np.empty(len(mesh.loops)*2,dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get('uv',uv)
    ii=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get('vertex_index',ii)
    sample=uv.reshape(-1,2)
    x=np.clip(np.rint(sample[:,0]*(w-1)).astype(int),0,w-1)
    y=np.clip(np.rint(sample[:,1]*(h-1)).astype(int),0,h-1)
    preview=np.zeros((len(mesh.vertices),4),dtype=np.float32)
    preview[ii]=pix[y,x]
    attr=mesh.color_attributes.get('Solid view') or mesh.color_attributes.new(name='Solid view',type='BYTE_COLOR',domain='POINT')
    attr.data.foreach_set('color_srgb',preview.ravel())
    mesh.color_attributes.active_color=attr
