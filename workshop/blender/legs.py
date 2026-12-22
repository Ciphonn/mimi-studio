"""Stockings, sculpted calves, evening boots, satin ties and goldwork."""
from hair import Group,col,mix,compass,ribbon,spline,TAU,X,Y,Z,V,cos,sin,pi
import bpy

def build():
    g=Group('Stockings and boots')
    ranges={}
    for s in (-1,1):
        start=len(g.v)
        # z, lateral offset, depth of centre, width and depth radii
        def section(data,t,a):
            z,x,y,w,d=spline(data,t)
            return V((x*s+w*sin(a),y-d*cos(a),z))
        # Radius and center at corresponding frontal and sagittal landmarks.
        bare=[(-80,8.95,-1.69,5.58,5.56),(-79,8.95,-1.71,6.,5.87),(-77,8.99,-1.63,6.52,6.32),(-70,8.9,-.48,7.12,7.51),(-62,7.88,0,7.73,8.3),(-57,7.2,0,6.87,7.5),(-56,7.1,0,0,0)]
        def skin(t,u):
            v=section(bare,t,TAU*u)
            # Taper the concealed joint cap into the hip under the skirt.
            # Keep the section at the hem and the stocking seam unchanged.
            z,x,y,w,d=spline(bare,t)
            f=max(0.,min(1.,(-z-56.5)/13.))
            taper=.71*(1-f*f*(3-2*f))
            v.x-=taper*(v.x-s*x+1.81*s)
            v.y-=taper*(v.y-y-.38)
            return v,mix(col('ffe5dd'),col('c56875'),.09+.77*t+.1*cos(u*TAU+s*.87))
        g.grid(16,32,skin,'LegSkin')
        hose=[(-137,10.24,1.46,2.4,2.7),(-131.4,10.29,.84,2.73,2.99),
              (-127.9,10.41,.55,2.97,2.82),(-124.4,10.47,.73,3.31,3.11),
              (-120.9,10.49,.84,3.75,3.46),(-117.4,10.44,.99,4.27,3.90),
              (-114,10.35,1.05,4.71,4.36),(-110.5,10.2,1.05,4.97,4.71),
              (-107,10.06,.93,4.83,4.77),(-103.5,9.74,.58,4.39,4.48),
              (-100,9.1,-.12,4.1,4.19),(-96.5,8.58,-1.02,4.27,4.27),
              (-93,8.52,-1.28,4.39,4.24),(-89.5,8.6,-1.37,4.71,4.62),
              (-86,8.75,-1.45,5.2,5.12),(-82.6,8.84,-1.54,5.7,5.61),(-79,8.98,-1.74,6.19,6.12)]
        def stocking(t,u):
            v=section(hose,t,TAU*u)
            a=u*TAU
            c=mix(col('271939'),col('69416a'),.26+.14*sin(t*18)+.55*cos(2*a-.27*s)**8)
            return v,c
        g.grid(52,34,stocking,'Hosiery')
        def edge(a,h):
            return V((s*8.97+(6.29-.103*h)*sin(a),-1.71-(6.24-.12*h)*cos(a),-78.7-h))
        g.grid(4,44,lambda t,u:(edge(u*TAU,(1-t)*1.5),col('241530')),'Velvet')
        for h in (.19,1.4):
            g.tube(lambda t:edge(TAU*t,h),.084,'f4b452' if h<1 else '65437a','Gold' if h<1 else 'Velvet',42)
        for sign in (1,-1):
            p=edge(0 if sign>0 else pi,.39)
            compass(g,p-Y*.21*sign,1.93,X*sign,Z)
            g.bead(p-Y*.54*sign,.26,'51cbd4','Gem')
        leather=len(g.v)
        x=10.25*s
        foot=[(-155.65,x*s,-6.59,3.86,4.63),(-155.38,x*s,-6.55,4.13,4.94),(-154.56,x*s,-6.5,4.24,4.97),(-153.26,x*s,-6.25,4.09,5.33),
              (-152.12,x*s,-5.65,3.84,5.46),(-150.6,x*s,-3.95,3.67,5.31),(-148,x*s,-1.33,2.93,5.56),(-146.7,x*s,-.08,3.06,5.83),(-144.35,x*s,1,3.29,5.38),(-141.92,x*s,1.22,3.04,4.27),(-138,x*s,1.02,3.06,3.37),(-134.46,x*s,.92,3.14,3.44),(-133.7,x*s,.85,3.22,3.55)]
        def upper(t,u):
            a=u*TAU
            v=section(foot,t,a)
            c=mix(col('1d1528'),col('51315d'),.51+.26*sin(t*12)+.17*sin(5*a+.81))
            return v,c
        g.grid(60,36,upper,'KidLeather')
        # Continuous curved outsole connects toe platform, instep and heel.
        def sole(u,t):
            a=u*TAU
            v=cos(a)
            rise=(.5-.5*v)
            return V((x+(4.98-rise*2.1)*sin(a),-2.94-8.93*v,-155.76+8.86*rise**2.11+t))
        g.grid(5,50,lambda t,u:(sole(u,t*1.52),col('1c1128')),'Leather')
        g.tube(lambda t:sole(t,1.51),.142,'eb9f40',n=52)
        g.grid(9,38,lambda t,u:(V((x,-4,-155.72)).lerp(sole(u,0),t),col('721a3c')),'Leather')
        heel=[(-155.72,10.25,3.78,.01,.01),(-155.69,10.25,3.78,1.08,1.08),(-155.06,10.25,3.78,1.06,1.07),
             (-152,10.25,3.76,1.13,1.21),(-149.76,10.25,3.43,1.44,1.71),(-147.62,10.25,3,2.12,2.46),(-146.35,10.25,2.57,2.91,3.05),(-145,10.25,2.21,3,3.56)]
        g.grid(23,24,lambda t,u:(section(heel,t,TAU*u),col('392345')),'Leather')
        g.tube(lambda t:section(heel,.81,t*TAU),.15,'df995b',n=32)
        def cuff(a,t):
            r=3.26+.37*t
            return V((x+r*sin(a),1.02-(r+.39)*cos(a),-138.09+5.5*t-.95*t*max(cos(a),0)**8))
        g.grid(7,40,lambda t,u:(cuff(TAU*u,t),col('2e2047')),'Velvet')
        for j in (0,.2,1):
            g.tube(lambda t:cuff(TAU*t,j),.099 if j else .26,'f5bd60' if j else '9f1a42','Gold' if j else 'Satin',40)
        for d in (-1,1):
            g.tube(lambda t:cuff(d*(t*1.16+.16),.55+.21*sin(t*7.4))-.11*Y,.056,'d3963e',n=18)
            g.tube(lambda t:section(foot,.31+t*.64,d*(.51+.14*cos(TAU*t)))-Y*.18,.088,'fcbb6f',n=28)
            for j in range(2):
                g.tube(lambda t:cuff(d*(.56+.91*j+.37*sin(TAU*t)),.597+.225*cos(TAU*t))+V((d*.095,-.067,0)),.058,'edaf53',n=17,sides=5)
        for i in range(4):
            t=.46+.074*i
            for sign in (-1,1):g.bead(section(foot,t,.44*sign)-Y*.17,.192,'e39235')
            g.tube(lambda u:section(foot,t,.45*(2*u-1))-Y*.15,.079,'e3a74e',n=9)
        p=V((x,-2.63,-137.37))
        ribbon(g,p,X,Z,1.61)
        compass(g,p-Y*2.89,1.91)
        g.bead(p-Y*3.48,.45,'43c3e2','Gem')
        compass(g,V((x,-11.45,-152.08)),1.69,X,V((0,.733,.68)))
        ranges[s]=(start,leather,len(g.v))
    obj=g.finish()
    bind_legs(obj,ranges)


def bind_legs(obj,ranges):
    """Author connected thigh, shin and foot chains, preserving the rest sculpt."""
    data=bpy.data.armatures.new('Planted stance')
    rig=bpy.data.objects.new('LegRig',data)
    bpy.context.collection.objects.link(rig)
    rig.parent=bpy.data.objects['Torso']
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')

    def bone(name,a,b,parent=None):
        joint=data.edit_bones.new(name)
        joint.head=a
        joint.tail=b
        if parent:
            joint.parent=parent
            joint.use_connect=True
        return joint

    bone('PelvisAnchor',(0,0,-57),(0,0,-53))
    chains={}
    for side in ranges:
        suffix='.L' if side>0 else '.R'
        hip=(7.2*side,0,-58.5)
        knee=(8.64*side,-1.24,-95.3)
        ankle=(10.25*side,1.0,-140.5)
        toe=(10.25*side,-9.6,-154.4)
        thigh=bone('Thigh'+suffix,hip,knee)
        shin=bone('Shin'+suffix,knee,ankle,thigh)
        boot=bone('Boot'+suffix,ankle,toe,shin)
        chains[side]=(thigh.name,shin.name,boot.name)
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.parent=rig
    weights={}
    def add(i,name,amount):
        if amount>0:
            weights.setdefault((name,round(amount,6)),[]).append(i)
    def blend(i,a,b,t):
        t=max(0,min(1,t))
        w=t*t*(3-2*t)
        add(i,a,1-w)
        add(i,b,w)

    for side,(first,leather,end) in ranges.items():
        thigh,shin,boot=chains[side]
        for i in range(first,end):
            h=-obj.data.vertices[i].co.z
            if h<65:
                blend(i,'PelvisAnchor',thigh,(h-56.7)/8.3)
            elif i<leather:
                # Bend the stocking gradually on either side of the kneecap.
                blend(i,thigh,shin,(h-89.5)/11.6)
            else:
                # The ankle flexes above the instep. Soles, heels and toe
                # ornaments all share the foot transform without deformation.
                blend(i,shin,boot,(h-136.75)/7.7)
    groups={b.name:obj.vertex_groups.new(name=b.name) for b in data.bones}
    for (name,amount),indices in weights.items():
        groups[name].add(indices,amount,'REPLACE')
    modifier=obj.modifiers.new('Leg articulation','ARMATURE')
    modifier.object=rig
    rig.select_set(False)
