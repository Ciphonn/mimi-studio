"""Tune each lock in local coordinates before the browser export.
The same two response channels drive the shader in Cycles and WebGL.
"""
import bpy,numpy as np
def runs(ob):
 me=ob.data
 n=len(me.polygons)
 mat=np.empty(n,dtype=np.int32)
 me.polygons.foreach_get('material_index',mat)
 info=[]
 for i,j in zip(np.r_[0,1+np.where(np.diff(mat))[0]],np.r_[1+np.where(np.diff(mat))[0],len(mat)]):
    p=me.polygons[i]
    u=p.vertices[0];w=p.vertices[3]-u
    info.append([me.materials[mat[i]].name,int(u),int(w),int(j-i)])
 return info
def locks(ob):
 r=runs(ob)
 for i,l in enumerate(r[:-1]):
    if l[0]!='Locks':continue
    a,w=l[1:3]; b=r[i+1][1]
    c=r[i+2][1] if i+2<len(r) else len(ob.data.vertices)
    if w<14 or (b-a)%w or (c-b)%6 or (b-a)//w != 1+l[-1]//w:continue
    yield a,(b-a)//w,w,b,(c-b)//6
from sculpt import smooth
def feather(mesh,pts,colors):
    # Derive the stroke's local colour from the underlying cross-section.
    # Smooth lengthwise only, without transferring dye across the outline.
    for a,n,w,b,m in locks(mesh):
        xyz=pts[a:b].reshape(n,w,3)
        dye=colors[a:b,:3].reshape(n,w,3)
        for k,(t0,t1) in enumerate(((.065,.71),(.25,.95),(.3,.52))):
            i=b+k*2*m
            mark=pts[i:i+2*m].reshape(m,2,3).mean(1)
            u=np.linspace(t0,t1,m)*(n-1)
            lo=np.floor(u).astype(int)
            alpha=(u-lo)[:,None,None]
            plane=(1-alpha)*xyz[lo]+alpha*xyz[lo+1]
            diff=mark[:,None,:]-plane
            v=np.roll(plane,-1,axis=1)-plane
            s=np.clip(np.sum(v*diff,-1)/np.maximum(1e-10,np.sum(v*v,-1)),0,1)
            idx=np.arange(m),np.argmin(((diff-v*s[:,:,None])**2).sum(2),1)
            row=(1-alpha)*dye[lo]+alpha*dye[lo+1]
            f=s[idx][:,None]
            col=(1-f)*row[idx]+f*np.roll(row,-1,axis=1)[idx]
            stroke=colors[i:i+2*m,:3].reshape(m,2,3)
            stroke[:]=col[:,None,:]*(.72 if k==1 else 1.075)
            if k!=1:stroke+=np.array([.043,.018,.015])
def apply():
    for ob in bpy.data.objects:
        if ob.type!='MESH' or ob.data.materials.find('Locks')<0:continue
        mesh=ob.data
        attr=mesh.color_attributes.active_color
        xyz=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',xyz.ravel())
        color=np.empty((len(mesh.vertices),4),'f')
        attr.data.foreach_get('color',color.ravel())
        if mesh.get("lockSections"):curls(ob,color)
        else:
            crown(ob,color)
            feather(ob,xyz,color)
        if ob.name=="SwingTail1Core":bend(ob,xyz)
        reflection(ob,color)
        attr.data.foreach_set('color',color.ravel())
        mesh.update()
import json
# Colour art direction in lock space, specified as diffuse stops along
# each guide. Tips can pick up light independently of the recessed root.
left={
0:(.25,.18,.36,.57,.63,.42),1:(.12,.29,.38,.49,.35,.37),2:(-.32,-.1,.03,.19,.13,.15),
4:(-.45,-.13,.16,.17,.23,.32),5:(-.34,-.1,-.15,-.44,-.08,.15),6:(-.33,-.04,-.23,-.24,.02,.25),
7:(.12,.18,.07,-.29,.05,.08),8:(.15,.04,-.29,-.08,.09,.38),9:(-.25,.0,-.16,.37,.21,.17),
10:(-.61,-.45,-.64,-.6,-.4,-.05),11:(-.1,.07,-.33,.0,-.09,.1),12:(-.26,-.36,-.35,-.26,-.2,-.13),
13:(.26,.4,.06,-.18,-.18,.0),16:(-.56,-.75,-.52,.06,.13,.16),
23:(.2,.21,.38,.25,.53,.37),24:(.13,.12,-.04,.14,.16,.15),27:(.11,.1,.26,.33,.21,.29),
28:(-.58,-.62,-.49,-1.49,-.8,-.11),29:(-.19,-.5,.55,-.36,-.16,.23),
32:(-.62,-.98,-.29,-.42,-1.21,-.48),33:(-.5,-.48,-.15,-.15,.03,.1),35:(-.6,-.12,.46,.38,.39,.46)}
right={
1:(.17,.39,.58,.81,.42,.36),2:(.49,.7,.36,.12,.1,.1),4:(.31,-.21,-.04,.31,.11,.35),5:(.16,.21,.28,.44,.47,.45),
6:(-.18,-.17,-.06,-.12,.16,.3),7:(-.19,.02,-.18,-.18,.14,.18),8:(-.29,-.28,-.01,.1,.17,.1),
9:(-.04,.42,-.18,.14,.17,.17),10:(-.18,-.41,.07,.18,.37,.21),11:(.02,.04,.15,-.11,.21,.36),
13:(.41,.31,.12,.01,.26,.23),14:(.38,.42,.26,-.06,.1,.12),17:(.31,.21,.1,.05,.1,.15),
19:(.32,.29,.28,.13,.05,.12),23:(.11,.1,.11,.22,.42,.18),24:(.46,.29,-.38,.32,.69,.52),
26:(.14,.19,.91,-.13,.2,.44),27:(.23,.5,.2,-.11,.38,.21),28:(-.44,-.48,-.64,-.5,-.23,.1),
29:(-.25,-.18,.37,-.49,.0,.16),32:(.18,.12,.21,.15,-.2,.02)}
def stops(t,values):
    u=t*(len(values)-1)
    k=np.minimum(u.astype(int),len(values)-2)
    ramp=np.asarray(values)
    return ramp[k]+(ramp[k+1]-ramp[k])*smooth(u-k)
def curls(ob,colors):
    is_left='-1' in ob.name
    for a,n,w,i in json.loads(ob.data['lockSections']):
        dye=colors[a:a+n*w,:3].reshape(n,w,3)
        t=np.linspace(0,1,n)[:,None,None]
        h=np.cos(2*np.pi*np.arange(w)/w)[None,:,None]
        e=stops(t,(left if is_left else right).get(i,(0.,.03)))
        # Restrain narrow high values in the recessed locks.
        if is_left and i in (28,32,16):
            dye*=np.array([.76,.42,.64])
        if i in (4,5,6,7,8,11,10):
            dye*=np.array([1.01,.77,.88])
        dye*=np.exp2(e)
        dye+=np.maximum(0,e)*np.array([.062,.032,.023])
        if is_left and i in (5,6,7,11):
            crest={5:.537,6:.278,7:.46,11:.238}[i]
            glow=np.exp(-((t-crest+.02*h+.008*np.sin(h*9+i))/.079)**2)
            shine=smooth((.81-h*.85+.19*np.sin(10*h+2*i)))
            dye+=glow*shine*np.array([.56,.19,.097])
        if not is_left and i in (6,7,8,11):
            crest={6:.455,7:.41,8:.301,11:.396}[i]
            dye+=np.exp(-((t-crest+.036*h)/.063)**2)*np.array([.12,.017,.026])
        # Surface strokes inherit the same parent tint.
        if w in (24,14):
            m=(n-1)//2+1
            b=a+n*w
            for j in range(3 if w==24 else 1):
                layer=colors[b:b+m*2,:3].reshape(m,2,3)
                s=.113+.057*j+np.linspace(0,.79-.074*j,m)
                u=.071+j*.152+.035*np.sin(i)+.012*np.cos(13*s)
                ref=dye[np.rint(s*(n-1)).astype(int),np.rint(u*w).astype(int)%w]
                layer[:]=.26*layer+.74*ref[:,None,:]
                b+=m*2
def crown(ob,colors):
    for a,n,w,b,m in locks(ob):
        p=colors[a:b,:3].reshape(n,w,3)
        t=np.linspace(0,1,n)[:,None,None]
        if ob.name=='SwingFringe':
            if a in (9402,15000,11268):
                p*=np.array([1.04,.78,.89])
                p+=np.array([.24,.061,.061])*np.exp(-((t-.185)/.113)**2)
            if a==16866:p*=1.41;p+=np.array([.079,.034,.022])
            if a in (13134,20598):p*=.68
            if a in (0,18732,24330):p*=1.24
        if ob.name=='SwingSweep':
            if a in (5850,8386,7118):
                p*=1.29-.42*smooth((t-.33)/.31)
                p+=np.array([.046,.017,.035])*(1-smooth((t-.17)/.35))
            if a in (10922,13458):p*=.64
            if a==3314:p*=np.array([1,.71,.8])
        if ob.name=='RoseCrown':
            if a in (48080,49348,50616,51884,66128,61406):
                p*=1.23
                p+=np.array([.103,.031,.018])*np.exp(-((t-.42)/.296)**2)
            if a in (34132,36668,79106,37936):p*=.66
            if a==40472:p*=1.07-.57*smooth((t-.24)/.57)
            if a==46812:p*=.87
def reflection(ob,colors):
    mesh=ob.data
    if ob.name.startswith('SwingTail'):
        west='-1' in ob.name
        for a,n,w,i in json.loads(mesh['lockSections']):
            p=colors[a:a+n*w,:3].reshape(n,w,3)
            t=np.linspace(0,1,n)[:,None,None]
            phi=2*np.pi*np.arange(w)[None,:,None]/w
            h=np.cos(phi)
            above=smooth((np.sin(phi)+.16)/.86)
            if not west and i==25:
                p*=np.array([.73,.77,.76])
                p+=np.array([.022,.004,.016])
            if west and i in (28,29,32):
                p*=np.array([.63,.52,.41])
                p+=np.array([.02,.004,.01])
            if west and i in (0,2,8,23,24,27):
                p+=np.array([.098,.013,.019])*smooth((t-.27)/.5)
            if west and i in (34,35,33):
                p*=1-(1-smooth((t-.17)/.14))*np.array([.4,.27,.18])
                p+=np.array([.024,.004,.027])
            if west and i in (5,6,7,11):
                crest,r={5:(.524,.115),6:(.252,.115),7:(.488,.11),11:(.21,.082)}[i]
                shift=t-crest-.008*np.sin(11*h+i)-.026*h
                p+=np.exp(-(shift/r)**4)*np.array([.19,.068,.036])*above
                reflect=smooth((r*.5+.023*np.sin(6*h+i)-abs(shift))/.034)
                edge=.11+.66*smooth((-h+.15)/.87)+.3*smooth(np.sin(h*8+16*t))
                p+=np.array([.69,.39,.23])*edge*above*reflect
            if not west and i in (8,10,11,6):
                c={8:.42,10:.411,11:.251,6:.645}[i]
                shift=t-c+.059*h+.013*np.sin(9*h+i)
                p*=1-.2*np.exp(-((t-c+.102)/.067)**2)
                p+=np.array([.084,.021,.016])*np.exp(-(shift/.08)**2)*above
                p+=np.array([.21,.054,.044])*np.exp(-(shift/.039)**4)*smooth((h+.63)*1.3)*above
                p+=.08*np.array([.72,.088,.086])*smooth((t-.53)/.28)
            if not west and i==10:
                p+=np.exp(-((t-.127)/.079)**2)*np.array([.32,.07,.052])*above
    if ob.name=='SwingFringe':
        for a,n,w,b,m in locks(ob):
            p=colors[a:b,:3].reshape(n,w,3)
            t=np.linspace(0,1,n)[:,None,None]
            phase=np.arange(w)[None,:,None]*(2*np.pi/w)
            face=np.maximum(0,np.sin(phase))
            if a in (9402,15000,16866,11268):
                crest={9402:.35,15000:.41,16866:.40,11268:.33}[a]
                h=np.cos(phase)
                point=np.exp(-((t-.176)/.067)**2)*smooth((h+.63)*1.9)
                p+=np.array([.12,.035,.028])*point
                hall=smooth((t-crest+.086)/.067)*smooth((crest+.1-t)/.063)
                p*=1-.15*hall
                p+=np.array([.227,.059,.035])*smooth((.042+.025*np.sin(h*9+a)-abs(t-crest-.02*np.sin(12*h)))/.032)*face
    table=np.full((len(mesh.vertices),2),(.84,.68),dtype=np.float32)
    if mesh.get('lockSections'):
        west='-1' in ob.name
        for a,n,w,i in json.loads(mesh['lockSections']):
            dst=table[a:a+n*w].reshape(n,w,2)
            t=np.linspace(0,1,n)[:,None]
            dye=colors[a:a+n*w,:3].reshape(n,w,3)
            dst[:,:,0]=.91 if west else .7
            if west:
                if i in (34,35,33,32,28,29,16):
                    dst[:,:,0]=.1
                    dst[:,:,1]=.11
                    if i in (34,35,33):
                        dye*=1-(1-smooth((t-.21)/.24))[:,:,None]*np.array([.45,.75,.58])
                if i in (6,11,5,7):
                    crest={5:.527,6:.265,7:.45,11:.235}[i]
                    dst[:,:,0]=.7+.28*np.exp(-((t-crest)/.09)**2)
                    dst[:,:,1]=.51
            elif i in (27,28,29,30,31,32,33,34,35):
                dst[:,:,0]=.41
                dst[:,:,1]=.38
    else:
        for a,n,w,b,m in locks(ob):
            t=np.linspace(0,1,n)[:,None]
            dst=table[a:b].reshape(n,w,2)
            if ob.name=='SwingFringe':
                dst[:,:,0]=.77
                dst[:,:,1]=.18
            if ob.name=='SwingSweep':
                dst[:,:,0]=.71
                dst[:,:,1]=.34
            if ob.name=='RoseCrown':
                dst[:,:,1]=.43
                if a==40472:dst[:,:,0]=.38
    ids=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',ids)
    uv=mesh.uv_layers.get('SilkResponse') or mesh.uv_layers.new(name='SilkResponse')
    uv.data.foreach_set('uv',table[ids].ravel())
    mesh.uv_layers.active_index=0
    mesh.uv_layers[0].active_render=True

def bend(ob,points):
    # Carry a parent and its attached curl in the same direction at the fork.
    for a,n,w,i in json.loads(ob.data['lockSections']):
        if i not in (25,8,10):continue
        def move(x,t):
            if i==25:
                k=smooth((t-.19)/.155)*smooth((.45-t)/.08)
                x-=.72*k[:,None,None]*(x-x.mean(1,keepdims=True))
                x+=k[:,None,None]*np.array([-.04,.0,0.])
            elif i==8:
                k=smooth((t-.025)/.188)*smooth((.548-t)/.204)
                x+=k[:,None,None]*np.array([0.,-1.743,0.])
            elif i==10:
                f=smooth(t/.144)*smooth((.282-t)/.149)
                x+=f[:,None,None]*np.array([.49,0.,1.18])
                x[:, :, 1]-=1.743*smooth((.245-t)/.21)[:,None]
        move(points[a:a+n*w].reshape(n,w,3),np.linspace(0,1,n))
        if i in (8,10):
            b=a+n*w
            for j in range(3):
                m=(n-1)//2+1
                move(points[b:b+m*2].reshape(m,2,3),.113+.057*j+np.linspace(0,.79-.074*j,m))
                b+=m*2
            for j in range(2):
                move(points[b:b+n*5].reshape(n,5,3),np.linspace(0,1,n))
                b+=n*5
            assert b in (21204,27608)
    ob.data.vertices.foreach_set('co',points.ravel())
    ob.data.update()
