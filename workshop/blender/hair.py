"""Mimi's sculpted hair, silk ribbons, filigree and celestial ornaments."""
import bpy
from mathutils import Vector as V
from math import sin,cos,pi,exp,sqrt,atan2
from functools import lru_cache

@lru_cache(None)
def col(s):
    return V(tuple(((int(s[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)))
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
TAU=pi*2
def clamp(k):return min(1,max(0,k))
def mix(a,b,t):return a+(b-a)*clamp(t)
def spline(data,t):
    u=clamp(t)*(len(data)-1)
    i=min(len(data)-2,int(u))
    t=u-i
    a,b,c,d=data[max(0,i-1)],data[i],data[i+1],data[min(i+2,len(data)-1)]
    return tuple(.5*(2*q+(-p+r)*t+(2*p-5*q+4*r-s)*t*t+(-p+3*q-3*r+s)*t*t*t) for p,q,r,s in zip(a,b,c,d))

class Group:
    def __init__(self,name,origin=(0,0,0)):
        self.origin=V(origin)
        self.name=name
        self.uv=[];self.v=[];self.c=[];self.f=[];self.m=[]
    def grid(self,n,m,fn,mat='Locks',closed=True):
        start=len(self.v)
        for j in range(n+1):
            for i in range(m):
                p,c=fn(j/n,i/m if closed else i/(m-1))
                self.v.append(tuple(p-self.origin))
                self.uv.append((.5+.5*cos(TAU*i/m),j/n))
                self.c.append((*c,1))
                if j==0 or (not closed and i==m-1):continue
                a=start+(j-1)*m+i;b=start+(j-1)*m+(i+1)%m
                self.f.append((a,b,b+m,a+m))
                self.m.append(mat)
    def finish(self):
        me=bpy.data.meshes.new(self.name)
        me.from_pydata(self.v,[],self.f);me.update()
        ob=bpy.data.objects.new(self.name,me)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent=bpy.data.objects['Head'];ob.location=self.origin
        colors=me.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='POINT')
        colors.data.foreach_set('color',[k for c in self.c for k in c])
        if 'Locks' in self.m:
            uv=me.uv_layers.new(name='Strand')
            uv.data.foreach_set('uv',[v for l in me.loops for v in self.uv[l.vertex_index]])
        names=sorted(set(self.m))
        for name in names:
            m=bpy.data.materials.get(name)
            if not m:
                m=bpy.data.materials.new(name)
                m.diffuse_color=(1,1,1,1);m.use_nodes=True
                tree=m.node_tree
                v=tree.nodes.new('ShaderNodeVertexColor');v.layer_name='Color';v.location=(-480,340)
                tree.links.new(v.outputs['Color'],tree.nodes.get('Principled BSDF').inputs['Base Color'])
                m.use_backface_culling=False
            me.materials.append(m)
        me.polygons.foreach_set('material_index',[names.index(m) for m in self.m])
        me.polygons.foreach_set('use_smooth',[True]*len(self.f))
        return ob
    def bead(self,p,r,c,mat='Gold',n=12):
        if type(r) in (float,int):r=(r,r,r)
        def surface(t,u):
            a=u*TAU;b=(t-.5)*pi
            return V(p)+V((r[0]*cos(a)*cos(b),r[1]*sin(a)*cos(b),r[2]*sin(b))),col(c)
        self.grid(n//2,n,surface,mat)
    def tube(self,fn,r,c,mat='Gold',n=24,sides=7):
        def pt(t,u):
            a=u*TAU
            d=(fn(min(1,t+.001))-fn(max(0,t-.001))).normalized()
            x=d.cross(Y if abs(d.y)<.98 else Z).normalized()
            return fn(t)+(x*cos(a)+d.cross(x)*sin(a))*(r(t) if callable(r) else r),col(c)
        self.grid(n,sides,pt,mat)
    def lock(self,data,normal,seed=0,brightness=1,kind='bang',steps=32,segs=16):
        # Cross-sections rotate along each guide, keeping the broad side toward the scalp normal.
        tangents={}
        def frame(t):
            if t not in tangents:
                a=spline(data,t)
                p=V(a[:3])
                d=(V(spline(data,t+.001)[:3])-V(spline(data,t-.001)[:3])).normalized()
                out=normal(t) if callable(normal) else normal
                x=out.cross(d).normalized()
                y=d.cross(x).normalized()
                tangents[t]=p,x*max(.006,a[3]),y*max(.006,a[4])
            return tangents[t]
        def pt(t,u):
            p,x,y=frame(t)
            a=u*TAU
            h=cos(a);b=sin(a)
            pos=p+x*h+y*b
            if kind=='bang':
                # Keep the fringe close to the forehead and out of the eyes.
                pos.y+=1.04*clamp((-pos.y-10.28)/2.18)*clamp((8.06-pos.z)/4.6)
            gl=exp(-((pos.z-7.1+.65*h*h+.32*sin(h*7+seed*9))/.74)**2)
            middle=abs(b)
            streak=.088*sin(12*h+seed)+.19*sin(4*h+seed+t)+.055*cos(34*h+t)
            gl+=.35*exp(-((t-.16-.013*h)/.035)**2)
            if kind=='tail':
                wave=sin(t*22+seed*.76+.35*h)
                color=mix(col('521434'),col('c2365d'),.25+.59*wave+.33*t)
                if seed in (4,5,6,9,11,12,13,15,16,17):color=mix(color,col('f95175'),.16+.4*wave)
                if seed in (3,4,5):
                    color=mix(color,col('f16987'),.24+.22*sin(11*t))
                if seed==3 and pos.x>0:color=mix(color,col('ff9286'),.24+.28*sin(11*t))
                color=mix(color,col('f67998'),.62*clamp((t-.54)*2.5))
                # Backlit fine filaments and the outer edge of the turning wave.
                if seed>11:color=mix(color,col('ff88a0'),.28)
                if seed==4:color=mix(color,col('ffaaa1'),.47*max(0,-h)**3)
                gl=1.06*exp(-((wave-.76+.08*h)/.19)**2)
            else:
                color=mix(col('5f1738'),col('df4368'),.14+.44*middle+.19*sin(seed))
                color=mix(color,col('f4818b'),clamp((t-.75)*3)*middle*.58)
                gl+=.69*exp(-((t-.67-.035*h)/.035)**2)
            color=color*(brightness*(.29+.71*middle+streak)*(.5+.5*clamp(t*6)))
            color=mix(color,col('531535'),.7*clamp((abs(h)-.89)*9))
            color=mix(color,col('ffbdaf'),(.18+.16*sin(seed*8+h*13))*gl*middle)
            if kind=='tail':
                color=mix(color,col('ffaca3'),.21*clamp((abs(h)-.87)*7)*(1 if seed in (4,5,7,9) else .25))
            if kind=='tail':
                upper=clamp((pos.z+24)/31)
                color=mix(color,col('ff8497'),(.104+.107*cos(11*t+seed*.21))*clamp((.78-upper)*2))
                if pos.x<0:
                    color=mix(color,col('ffc5a7'),(.84 if seed in (4,7,9) else .19)*clamp((.11-h)*1.57)*(.64+.45*cos(t*21)))
                if seed>=22:color=mix(color,col('ff99a3'),.36)
            if abs(h)>.994:color=mix(color,col('59142e'),.67)
            if kind=='bang' and pos.y< -9.84 and pos.x<5:
                color=mix(color,col('f8758d'),.12*middle)
                if pos.z<4.5:color=mix(color,col('ff9d98'),.32*middle*clamp((4.5-pos.z)*.31))
                sheen=exp(-((pos.z-7.43+.34*sin(1.97*pos.x)+.17*sin(6*h+seed))/.61)**2)
                color=mix(color,col('ff989a'),sheen*middle*(.69+.31*sin(8*h+seed)))
                color=mix(color,col('d34267'),.08*middle)
                if pos.z>8.18:
                    color*=1-.39*clamp((pos.z-8.18)/1.72)
                if pos.z<4.73:
                    color=mix(color,col('ff958d'),.43*middle*clamp((4.73-pos.z)/4.41))
            return pos,color
        self.grid(steps,segs,pt)
        # Fine tapered surface streaks, some forming the broken specular band.
        if segs>=14:
            for index in range(3):
                offs=.19+.14*index+.037*sin(seed*11+index)
                t0=[.065,.25,.3][index];t1=[.71,.95,.52][index]
                def streak(v,u):
                    t=t0+(t1-t0)*v
                    a=offs+.023*sin(t*6+index)+(u-.5)*sin(v*pi)*(.008 if index!=1 else .004)
                    pos,color=pt(t,a)
                    return pos+frame(t)[2].normalized()*.014,mix(color,col('ffcc9d' if index!=1 else '591642'),.35 if index!=1 else .5)
                self.grid(max(18,steps//2),2,streak,'Luster',False)

def crown(g):
    # The pulled-back cap has an open hairline and a tapered nape.
    def base(t,u):
        a=u*TAU
        b=(1-t)*(1.12+1.49*clamp((.85-cos(a))*.96)-.19*exp(-((a-pi)/.31)**2))
        r=1+.01*cos(17*a+3*b)
        b+=.14*(1-t)*exp(-((a-.43)/.4)**2)*(.84*sin(8*a)+.27*cos(31*a))
        b-=.63*(1-t)*exp(-((cos(a)-.02)/.26)**2)
        p=V(((9.5-.6*clamp(b-1.33))*r*sin(b)*sin(a),-10.85*r*sin(b)*cos(a),3.3+11.78*cos(b)))
        c=mix(col('641933'),col('b43157'),.48+.42*cos(b)+.085*cos(a*18))
        return p,c
    g.grid(38,104,base,'Roots')
    # Combed panels flow from the centre part to the elastic. A single
    # continuous scalp surface lets the hair change direction at the roots.
    for s in (-1,1):
        def comb(t,u):
            a=1.31*t
            reach=clamp((1.31-a)/.28)
            # Vary latitude smoothly. The lower edge sweeps up over the ear.
            lower=2.632-.752*t**1.54-.177*exp(-(t/.159)**2)-.033*cos(21*t+s)*exp(-(t/.41)**2)
            b=.39+(lower-.39)*u
            # A stable shell supports the hair. Let the grooves converge
            # towards each tie without changing the skull's curvature.
            lane=(b-.93+(.11-.032*s)*t+.414*t*t)/(1.08-.49*t)
            sweep=lane+.021*sin(lane*10+2*t+s)+.031*sin(lane*6-1.91*t+s)+.008*cos(lane*22+3*t+s)
            phase=TAU*(4.82*sweep+.068*s*sin(5*t))
            edge=1-exp(-(t/.052)**2)
            lip=.011*cos(phase-.31)+.003*cos(2*phase+.27)
            relief=(.415+lip)*reach*edge
            rad=1+relief/10
            pos=V((s*(9.79-.52*clamp(b-1.32))*rad*sin(b)*sin(a),11.21*rad*sin(b)*cos(a),3.3+12.1*rad*cos(b)))
            # Separate the fine dark seams from the broad rose reflection.
            # Narrow highlight strokes follow each gathered section.
            warm=.5+.5*cos(phase+.5)
            valley=(.5-.5*cos(phase))**7
            light=exp(-((b-1.25+.11*t)/.46)**2)
            top=clamp(1.13-.63*abs(b-1.16))
            c=mix(col('76143b'),col('bc2953'),.07+.48*top+.23*warm-.2*valley)
            c=mix(c,col('ef4f76'),light*(.29+.32*warm))
            c=mix(c,col('51102b'),valley*(.17+.34*abs(sin(4*t+s+3*lane))))
            glint=exp(-((t-.32+.03*sin(3*phase)+.083*cos(phase-1))/.108)**2)
            c=mix(c,col('ff9ca2'),.48*glint*light*(.29+.71*warm))
            # Fine comb lines cross the boundaries of the large sections.
            fine=lane*TAU*8.1+.52*cos(5*t+17*lane+s)
            c*=.82+.091*cos(fine+3*t)+.065*sin(fine*1.42-2*t)
            c=mix(c,col('ffb1af'),.25*light*warm*max(0,cos(fine-.9*t))**2)
            c=mix(c,col('fd849f'),.12*light*warm*max(0,sin(fine*.86-1.9*t))**2)
            part=exp(-(t/.119)**2)
            pos.x+=(.055*sin(b*7)+.023*cos(b*17))*part
            c=mix(c,col('451128'),part*(.43+.25*valley))
            c=mix(col('cc7a7c'),c,clamp(t*(84+37*sin(b*31))))
            return pos,c
        g.grid(78,152,comb,'Roots',False)
        # Loose strokes over the gathered hair converge toward the tie.
        for i in range(15):
            def stroke(t,u):
                q=.016+.91*t
                a=q*1.31
                low=2.632-.752*q**1.54-.177*exp(-(q/.159)**2)-.033*cos(21*q+s)*exp(-(q/.41)**2)
                b=.93-(.11-.032*s)*q-.414*q*q+(.098*i+.037*cos(3*i+s)+.041)*(1.08-.49*q)
                b+=.029*sin(t*6+i*1.61+s)+.009*(u-.5)*sin(t*pi)
                p,c=comb(q,clamp((b-.39)/(low-.39)))
                d=V((p.x,p.y,p.z-3.3)).normalized()
                return p+.017*d,mix(c,col('fa9a9d' if i%4==1 else '651435'),.55*sin(pi*t))
            g.grid(48,2,stroke,'Luster',False)
    guides=[
    [(2,-6,13,.4),(1,-9,11,2),(-3,-10.3,7,2.45),(-7.5,-7,3,1.55),(-10,-5,1,.5),(-12,-4,1.7,0)],
    [(2,-6,13,.6),(0,-8,11.8,2),(-4,-9.45,9.1,2.6),(-8,-6.6,6.5,2.2),(-9,-4,3,1.1),(-11,-4,2,.01)],
    [(2,-6.8,12,.8),(3,-8.7,10,2.2),(5.8,-8.3,7,1.8),(7.5,-6,3.4,1.7),(9,-3,1,0)],
    [(2,-6.4,12.8,1),(5,-7,10.5,2.1),(8.2,-5,8,1.92),(9.2,-3,5,1.48),(9.3,-2,2.2,.02)],
    [(-4,-8.1,10,.45),(-7.5,-7.8,6.5,1.5),(-8.4,-6,3,1.48),(-8.49,-5.3,-.9,.91),(-7.1,-6,-3.75,.37),(-5.8,-7,-3.9,0)],
    [(3,-8,11.6,.22),(5.1,-9.4,8.85,1.13),(6.55,-8.1,5.8,1.22),(7.99,-6.8,1.8,.86),(7.49,-5.9,-1.8,.7),(6.4,-6.4,-3.4,.01)],
    [(3,-8,11.5,.2),(4.2,-9.75,8.4,.62),(5.15,-9,5,.49),(5.06,-8.6,2.8,.22),(4.62,-9.3,2,.01)],
    [(2,-6,13,.4),(.7,-9.3,11.2,2),(-2.6,-10.55,7.55,1.85),(-5.8,-9.2,5,1.38),(-8.35,-7.9,3.4,1.15),(-10.8,-6,3,.6),(-12.02,-5.8,4.2,0)],
    [(2,-7.4,12,.16),(-.3,-10,10.2,1.66),(-2.05,-11.2,6.6,1.9),(-4.9,-10,3.7,1),(-7.9,-8.6,2.95,.49),(-9.6,-7.9,3.4,0)],
    [(2,-7.45,11.25,.16),(-.23,-10.8,9.55,1.43),(-1.36,-11.8,6.05,1.58),(-.59,-11.49,2.79,1.23),(.7,-11.2,.46,.54),(2.15,-10.9,-.88,0)],
    [(1.74,-7.7,10.92,.18),(.61,-10,8.87,.49),(.25,-11.37,6,.48),(.65,-11.55,3.47,.36),(.29,-11.7,.68,.22),(-.44,-11.28,-.57,0)],
    [(2.75,-7.5,11.35,.12),(2.35,-10,9.2,.35),(2.07,-10.8,6.95,.24),(2.6,-10.52,4.4,.14),(2.39,-10.6,3.7,.01)],
    [(-5.5,-9.6,7.25,.14),(-7.13,-9.3,4.7,.35),(-10.5,-7,2.35,.24),(-14,-4.4,-.7,.01)]]
    fringe=Group('SwingFringe',(1.58,-8.82,10.32))
    sweep=Group('SwingSweep',(-.64,-8.87,10.16))
    for i,guide in enumerate(guides):
        if i in (2,5,6,9,10,11,12):continue
        lock_group=fringe if i in (9,10,11) else sweep if i in (7,8,12) else g
        lock_group.lock([(x,y,z,w*(.79 if i>3 else 1),min(w*.46,.68)) for x,y,z,w in guide],lambda t:V((guide[-1][0]*.064*t,-1,.6-t*.69)),i,1.04+.11*sin(i),steps=36,segs=18)
    for j,guide in enumerate([
        [(-.2,-9.9,11,.05),(-3.6,-11.7,7,.34),(-6.7,-10.7,3.9,.3),(-10.6,-8,3.34,.11),(-13,-7,5,0)],
        [(1.6,-9.8,10,.03),(-.34,-11.72,8.5,.39),(-1.41,-12.56,5,.36),(-1.02,-12.2,2.3,.19),(-.24,-12.3,.61,0)],
        [(-1,-10.2,10.3,.01),(-3,-11.7,7,.24),(-4.8,-11,4.5,.33),(-7.3,-9,3.6,.12),(-8,-9,3.94,0)],
        [(2,-8,11,.04),(4.3,-10.3,8.5,.28),(6.16,-9.05,4.5,.26),(5.7,-9.1,2,.03)],
        [(-5,-8,8,.01),(-8,-8.37,5,.16),(-10,-7,3.24,.23),(-13,-6,1.33,.02)]
    ]):
        if j in (1,3,4):continue
        (fringe if j==1 else sweep if j in (0,2,4) else g).lock([(x,y,z,w,.44*w) for x,y,z,w in guide],-Y,j+5,1.24,steps=26,segs=9)
    def accent(layer,points):
        layer.lock([(x,y,z,w,min(.55,.39*w)) for x,y,z,w in points],-Y,
                   len(points)+points[0][0],1.13,'bang',54,20)
    # Layered centre part, temple hair, and tapered flyaways.
    accent(g,[(4.45, -8, 11.54, 0.22), (0.9, -8.9, 13.18, 1.36), (-4.49, -7.6, 10.75, 2.2), (-8.9, -6.4, 7.45, 1.99), (-11.77, -4.6, 2.94, 1.43), (-13.35, -4, 0.43, 0.75), (-12.85, -4, -2.6, 0.01)])
    accent(g,[(1.27, -7, 13.58, 0.21), (-5.86, -6.6, 12.2, 1.96), (-9.53, -6.4, 10.46, 2.18), (-12.33, -4.3, 8.14, 1.86), (-13.87, -2.7, 4.76, 1.29), (-14.23, -2.2, 1.93, 0.1)])
    accent(g,[(-0.14, -7, 12.73, 0.42), (-5.79, -7.7, 10.93, 1.81), (-10.73, -5, 8.22, 1.72), (-13.05, -4, 5.87, 0.85), (-14.3, -3, 2.99, 0)])
    accent(g,[(-4.04, -6.8, 12.18, 0.12), (-7.98, -6.7, 8.79, 1.47), (-10.22, -5, 3.14, 1.64), (-11.27, -3, -0.92, 1.38), (-10.58, -3, -5.44, 0.74), (-7.94, -6, -8.25, 0.4), (-8.5, -7, -9.88, 0)])
    accent(g,[(4.86, -5.2, 13.68, 0.2), (7.37, -7.2, 11.35, 1.23), (8.74, -7.1, 9.1, 1.34), (9.73, -6.1, 6.17, 1.24), (9.52, -5, 3.81, 0.51), (9.47, -4.8, 3.14, 0)])
    accent(sweep,[(3.12, -8.6, 12.62, 0.11), (-2.72, -10, 11.55, 1.13), (-6.54, -9.5, 8.85, 1.58), (-9.28, -8.1, 4.81, 1.33), (-12.15, -7.6, 3.1, 0.85), (-15.02, -7.1, 1.58, 0.36), (-16.21, -7, -0.84, 0)])
    accent(sweep,[(1.51, -9, 12.36, 0.11), (-3.73, -10, 10.57, 0.73), (-6.61, -9, 6.54, 0.89), (-9.42, -8.8, 2.27, 0.79), (-11.97, -8.6, -0.08, 0.32), (-15.05, -8.4, -0.83, 0.26), (-16.44, -8.1, -0.02, 0)])
    accent(sweep,[(1.22, -8.6, 12.0, 0.03), (-1.56, -10.9, 10.79, 0.37), (-4.82, -10.8, 8.92, 0.39), (-9.0, -9, 7.25, 0.26), (-11.52, -8.3, 7.04, 0.14), (-12.06, -8.2, 7.71, 0)])
    accent(g,[(1.5, -10.5, 11.26, 0.08), (-2.28, -11.5, 9.37, 1.21), (-4.45, -11.53, 6.41, 1.39), (-7.78, -10.7, 3.4, 1.05), (-10.32, -10.2, 2.52, 0.38), (-11.35, -9.9, 3.27, 0.01)])
    accent(g,[(-3.02, -10, 7.42, 0.01), (-6.22, -10.2, 3.55, 0.65), (-8.41, -8.71, 0.65, 0.56), (-7.79, -8.69, -1.61, 0.52), (-5.82, -8.97, -3.37, 0.22), (-4.25, -8.94, -3.51, 0)])
    accent(g,[(5.75, -8, 11.11, 0.11), (7.71, -9.1, 6.68, 1.01), (8.05, -8.8, 2.45, .88), (7.89, -7.75, -0.79, 0.55), (5.55, -7.29, -3.24, 0.4), (4.31, -7.9, -4.35, 0)])
    accent(sweep,[(-1.52,-11.49,10.81,.04),(-2.68,-12.31,7.36,.46),(-6.69,-12.72,3.88,.44),
        (-9.81,-11.99,2.12,.31),(-12.44,-10.7,1.78,.13),(-13.26,-9.8,2.21,0)])
    accent(sweep,[(.49,-8.16,11.71,.15),(-3.78,-11.66,6.94,1.07),(-7.19,-11.8,3.56,.68),
        (-9.87,-11.16,2.31,.28),(-10.95,-11.09,3.21,0)])
    accent(g,[(-5.16,-10,5.17,.23),(-8.12,-9.72,2.74,.89),(-8.46,-9.08,-1.11,.589),
        (-6.78,-9.66,-3.17,.375),(-5.37,-9.72,-3.89,.145),(-4.47,-9.81,-3.53,0)])
    # Loosely parted forelocks, in the local frame of the head.
    accent(g,[(4.21, -10.2, 8.81, 0.0), (5.33, -10.95, 9.66, 0.65), (6.49, -11.16, 8.36, 0.946), (7.21, -10.52, 5.62, 1.005), (7.92, -9.73, 2.93, 0.73), (7.91, -8.31, 0.24, 0.43), (6.64, -8.48, -1.9, 0.436), (5.8, -8.3, -3.52, 0.236), (4.62, -8.3, -4.26, 0.077), (4.05, -8.0, -4.15, 0.0)])
    accent(g,[(4.51, -10.19, 9.33, 0.007), (5.99, -10.8, 10.99, 0.65), (7.59, -10.2, 9.21, 1.123), (8.94, -10.57, 5.13, 1.064), (8.85, -9.8, 2.46, 0.65), (8.46, -8.46, 0.02, 0.381), (7.17, -8.86, -2.38, 0.355), (5.01, -8.21, -4.76, 0.0)])
    accent(g,[(4.18, -10.72, 8.34, 0.0), (5.41, -11.48, 9.34, 0.296), (6.34, -11.46, 8.18, 0.414), (6.61, -11.63, 6.05, 0.355), (6.35, -11.8, 3.47, 0.177), (5.61, -11.95, 1.91, 0.102), (5.0, -11.96, 1.55, 0.0)])
    accent(g,[(4.46, -10.23, 9.16, 0.0), (6.48, -10.79, 11.33, 0.709), (7.79, -10.84, 9.98, 0.827), (8.73, -10.32, 7.86, 0.591), (10.14, -9.5, 5.39, 0.0)])
    accent(g,[(4.33, -10.52, 8.66, 0.0), (5.68, -11.14, 10.457, 0.532), (6.96, -10.863, 11.204, 0.709), (8.8, -10.611, 10.43, 1.005), (10.41, -9.96, 8.55, 0.709), (11.28, -8.7, 6.85, 0.0)])
    accent(g,[(4.6, -10.601, 9.799, 0.009), (5.76, -10.456, 11.586, 0.709), (7.85, -9.787, 11.853, 0.946), (9.71, -9.819, 11.044, 0.709), (11.47, -9.7, 9.01, 0.355), (12.14, -8.0, 6.86, 0.0)])
    accent(fringe,[(4.57, -10.7, 9.33, 0.0), (4.57, -10.323, 11.106, 0.532), (3.4, -10.07, 12.67, 0.946), (0.82, -10.51, 12.08, 1.182), (-2.41, -11.676, 9.995, 1.241), (-4.67, -11.92, 6.63, 1.005), (-7.66, -11.64, 3.91, 0.532), (-10.92, -11.0, 2.19, 0.0)])
    accent(fringe,[(4.95, -10.323, 10.28, 0.0), (4.63, -9.61, 11.82, 0.709), (2.91, -9.65, 13.06, 1.241), (0.06, -9.47, 12.04, 0.709), (-2.42, -10.15, 10.689, 0.0)])
    accent(fringe,[(4.28, -10.46, 8.73, 0.0), (4.39, -10.689, 10.599, 0.296), (3.71, -11.042, 11.257, 0.768), (2.24, -11.466, 11.08, 0.709), (0.43, -13.45, 9.28, 0.355), (-0.53, -13.53, 6.67, 0.0)])
    accent(sweep,[(-2.41, -11.0, 10.46, 0.118), (-5.09, -11.9, 6.89, 0.827), (-7.09, -12.88, 3.66, 0.65), (-8.83, -12.72, 2.4, 0.355), (-10.48, -12.96, 2.26, 0.177), (-10.93, -12.57, 3.13, 0.0)])
    accent(sweep,[(-4.15, -10.0, 9.12, 0.118), (-7.93, -10.33, 6.99, 0.236), (-9.94, -10.68, 6.65, 0.118), (-11.27, -10.9, 6.9, 0.059), (-11.87, -10.66, 7.46, 0.0)])
    accent(sweep,[(-4.43, -10.0, 10.2, 0.059), (-6.96, -11.2, 8.33, 0.473), (-9.74, -11.33, 5.31, 0.355), (-12.52, -10.62, 4.12, 0.296), (-14.58, -10.53, 2.23, 0.118), (-15.2, -10.0, 0.92, 0.0)])
    def forelock(points,seed,shine=1.0):
        """Tilt the silk reflection across the part, in head-local coordinates."""
        start=len(fringe.v)
        n,m=68,24
        fringe.lock([(x,y,z,r,min(.49,.365*r)) for x,y,z,r in points],
                    -Y,seed,1.08,'bang',n,m)
        # A broken ribbon of apricot glints wraps the convex surface of
        # each lock. Vary both edges so the reflected band follows fibres.
        for j in range(n+1):
            f=j/n
            for i in range(m):
                k=start+j*m+i
                p=V(fringe.v[k])+fringe.origin
                h=cos(TAU*i/m)
                edge=abs(sin(TAU*i/m))
                grain=.5+.5*sin(h*8.96+seed*1.38+.49*sin(j*.44))
                z=8.43-.544*p.x+.171*max(p.x,0.)**2+.24*sin(h*4.12+seed)+.09*cos(h*13.5+seed*.33)
                width=.47+.44*grain
                glint=exp(-((p.z-z)/width)**4)*shine*edge**.75
                rose=mix(col('941236'),col('eb4168'),edge*(.55+.23*grain))
                rose=mix(rose,col('ff948b'),.45*clamp((4.4-p.z)*.311))
                c=mix(V(fringe.c[k][:3]),rose,.26+.19*clamp((p.z-4.1)/2.96))
                c=mix(c,col('600e2b'),.35*clamp((.254-f)/.206))
                c=mix(c,col('ff9aa0'),glint*(.78+.39*grain))
                c=mix(c,col('ffeddf'),min(glint,1.)**3*.88*grain**2)
                fringe.c[k]=(*c,1.)
    # The broad forelock splits into three tapers over the bridge, with
    # a thin return curl on either side of the centre strand.
    forelock([(4.39,-10.59,9.4,.05),(3.71,-10.33,11.39,.71),(.56,-11.12,10.77,1.42),
             (-1.69,-11.97,8.16,1.42),(-2.25,-12.12,5.2,.89),(-2.05,-12.16,3.01,.54),
             (-1.58,-12.45,1.31,.214),(-1.18,-12.33,.12,.01)],13,.56)
    forelock([(4.32,-10.55,8.71,.011),(3.68,-11.16,10.54,.76),(2.51,-11.69,10.58,1.03),
             (.71,-12.35,9.36,1.55),(-.27,-12.68,5.84,1.457),(-.58,-12.74,3.24,1.113),
             (-.49,-12.62,1.19,.591),(-.17,-12.35,.04,.34),(.62,-12.18,-.66,.13),(1.49,-12.18,-.85,.003)],14)
    forelock([(4.21,-10.78,9.55,.039),(1.11,-11.72,11.16,.83),(-1.76,-12.51,7.99,1.35),
             (-1.84,-12.79,4.89,.925),(-1.45,-12.68,2.04,.69),(-.62,-12.51,.06,.443),
             (.36,-12.48,-1.01,.19),(1.17,-12.13,-1.75,.004)],15,.47)
    forelock([(4.17,-10.81,9.27,.065),(3.79,-11.91,10.99,.55),(2.47,-12.57,10.97,.849),
             (.6,-13.08,8.56,1.17),(-.051,-13.21,5.31,1.07),(-.32,-13.24,2.71,.802),
             (-.16,-13.28,1.11,.44),(.66,-13.07,-.22,.27),(1.71,-12.91,-.87,.137),(2.379,-12.66,-.65,.001)],16)
    forelock([(4.09,-10.79,8.84,.05),(3.81,-11.87,10.06,.417),(3.02,-12.58,10.37,.51),
             (1.82,-12.99,9.26,.631),(.97,-13.21,6.73,.64),(.98,-13.37,4.31,.18),
             (1.54,-13.26,2.65,.116),(1.34,-13.09,1.16,.063),(.05,-12.69,.69,.004)],17)
    forelock([(4.19,-10.81,8.83,.024),(4.04,-11.63,9.8,.36),(3.27,-12.46,9.72,.47),
             (2.13,-12.94,7.85,.37),(1.96,-13.24,5.43,.214),(1.87,-13.23,3.34,.136),
             (1.53,-13.07,1.87,.09),(.86,-12.77,1.14,.078),(.11,-12.67,.84,.002)],18,.53)
    # Long top lock. Lift the arch away from the scalp for the dark valley
    # at the part, then sweep it back across the central highlight.
    forelock([(4.44,-10.84,9.21,.012),(4.13,-11.34,11.44,.56),(2.96,-12.48,12.391,.81),
             (1.09,-13.48,11.46,.85),(-.56,-13.82,8.74,.83),(-.58,-13.86,6.59,.663),
             (.24,-13.84,4.77,.34),(1.04,-13.65,3.89,.118),(1.91,-13.53,3.48,.04),(2.52,-13.38,3.49,.001)],19,1.22)
    forelock([(3.92,-9.17,10.83,.28),(2.12,-10.54,12.07,.75),(-.12,-12.67,10.65,.76),
             (-1.65,-13.77,7.58,.542),(-1.49,-13.78,4.77,.48),(-.62,-13.65,2.0,.198),
             (.23,-13.45,.88,.01)],20,.66)
    forelock([(1.04,-11.38,10.27,.25),(-1.55,-13.12,7.38,.42),(-1.39,-13.45,3.82,.39),
             (-.42,-13.88,1.04,.292),(-.61,-13.84,-.07,.216),(-1.32,-13.59,-1.025,.139),
             (-2.54,-12.86,-1.384,.064),(-3.29,-12.13,-1.27,.004)],21,.47)
    # Two fine flyaways frame the left eyebrow without blocking the pupil.
    forelock([(-1.29,-11.43,9.4,.193),(-2.87,-12.69,6.08,.419),(-3.29,-12.87,3.91,.252),
             (-3.17,-12.86,2.59,.149),(-2.91,-12.69,1.65,.088),(-2.49,-12.6,.89,.003)],22,.24)
    forelock([(-2.68,-10.78,8.21,.168),(-4.23,-11.82,5.46,.193),(-4.56,-11.91,3.28,.123),
             (-4.72,-11.94,1.87,.067),(-4.51,-11.93,1.39,.047),(-4.23,-11.92,1.21,.002)],23,.03)
    forelock([(-.59,-12.42,8.9,.094),(-1.88,-13.62,5.55,.29),(-1.71,-13.87,2.99,.31),
             (-.83,-13.84,1.01,.27),(-.08,-13.71,-.26,.19),(1.43,-13.25,-1.35,.105),
             (2.42,-13.09,-1.64,.009)],24,.51)
    accent(sweep,[(-1.35, -10.0, 9.65, 0.118), (-5.14, -10.49, 6.47, 0.473), (-7.67, -10.7, 3.25, 0.591), (-8.76, -10.19, 0.66, 0.355), (-8.32, -9.75, -1.67, 0.177), (-6.06, -9.6, -3.52, 0.118), (-4.54, -9.5, -3.82, 0.046), (-4.1, -9.14, -3.29, 0.0)])
    accent(sweep,[(-5.56, -10.2, 6.84, 0.118), (-7.43, -10.8, 3.37, 0.355), (-9.13, -10.74, 1.61, 0.414), (-10.43, -10.49, 0.4, 0.195), (-10.99, -10.61, -0.97, 0.059), (-10.45, -10.44, -1.95, 0.0)])
    accent(sweep,[(-7.91, -8.0, 6.95, 0.177), (-10.03, -8.76, 1.88, 0.296), (-12.46, -8.51, -0.7, 0.355), (-14.28, -8.2, -1.94, 0.177), (-14.8, -7.5, -3.29, 0.065), (-14.51, -7.0, -3.77, 0.0)])
    import plait
    comb_start=len(g.v)
    plait.build(g,fringe)
    # Round the combed fans into a soft peak. The taper leaves the outer
    # braid untouched where its first crossing wraps behind the crown.
    for i in range(comb_start,len(g.v)):
        x,y,z=g.v[i]
        fan=clamp((6.48-x)/.97)*clamp((-y-9.47)/.99)*clamp((10.57-z)/1.26)
        g.v[i]=(x+.134*fan,y+.124*fan,z+.526*fan)
        tint=mix(V(g.c[i][:3]),col('94283f'),.36*fan)
        g.c[i]=(*tint,1.)
    # Cooler underpainting beneath the crossed left sweep, increasing the
    # separation between the tied-back locks and the sunlit front strands.
    for i,(x,y,z) in enumerate(sweep.v):
        q=clamp((-x-1.7)/3.77)*clamp((-z-1.48)/2.6)
        c=V(sweep.c[i][:3])*(1-.282*q)
        sweep.c[i]=(*c,1.)
        sweep.v[i]=(x-.18*q,y,z-.371*q)
    fringe.finish();sweep.finish()
    # A shallow fan of fine, dark hairs rooted behind the ear. The tips
    # tuck under the jaw and dissolve toward the opening of the collar.
    for s in (-1,1):
        for i in range(3):
            data=[(9.47,1.72,1.07,.39),(9.53,.18,-1.21,.86),(8.66,.63,-3.68,.98),
                  (6.35,.16,-5.77,.83),(5.46,-.44,-7.51,.61),(5.74,.06,-8.82,.21),
                  (6.4,.37,-9.51,.006)]
            g.lock([(s*(x+.13*i*sin(k*.77)-.62*clamp((k-2)/2)),y+i*.45,z+.33*i-.011*i*k,w*(1-.24*i),.38*w)
                   for k,(x,y,z,w) in enumerate(data)],V((s*.52,-1,0)),3+i,.49,'curl',46,16)

    for s in (-1,1):
        # Sideburns turn behind the ear into the gathered nape.
        for i in range(4):
            lift=i*1.18
            g.lock([(s*8.9,-2.51,4.4,.4,.16),(s*(9.8+.2*i),.42+i,2.7,1.3,.54),
               (s*(9.86+.23*i),3.19+i,-.6+lift*.31,1.26,.52),(s*9.17,3.29+i*.64,-3.3+lift*.46,1.08,.43),
               (s*7.2,3.73+i*.49,-5.02+lift*.61,.64,.25),(s*5.1,4.92+i*.54,-5.87+lift*.95,.01,.01)],V((s*.7,-.8,.21)),i,.84,steps=39,segs=15)
        c=Group('SwingCurl'+str(s),(7*s,-5,2))
        # Each cheek curl has its own pivot and an open, tapering hook.
        guide=([(7.75,-7,2.71,.56),(7.88,-7,-.33,.34),(6.43,-7,-2.95,.24),(5.19,-8,-4.93,.16),
                (3.73,-8,-6.77,.115),(4.16,-8,-7.77,.07),(4.93,-8,-7.7,0)] if s==1 else
               [(-10.71,-6,4.58,.29),(-10.17,-5.4,.17,.41),(-8.62,-7.6,-2.27,.245),(-5.24,-8,-4.86,.16),
                (-4.65,-8,-6.91,.16),(-6.28,-9,-8.9,.1),(-6.22,-9,-11.46,0)])
        for i in range(2):
            c.lock([(x+.63*i*sin(j),y-.17*i,z*(1+i*.10),w*(1-.72*i),.34*w) for j,(x,y,z,w) in enumerate(guide)],-Y,i,1.21,'curl',50,14)
        if s==-1:
            # Loose lock between the left temple and the collar, in front of the shoulder.
            sweep=[(-8.2,-4,4.5,.23),(-10.9,-4.4,1.9,1.22),(-11.6,-5.9,-2.8,1.07),
                   (-10.7,-6.8,-5.5,1.12),(-8.48,-7.2,-7.4,.91),(-8.46,-8.84,-10.2,.72),
                   (-10.25,-11.31,-12.08,.74),(-11.55,-12.2,-12.49,.62),(-11.42,-12.4,-13.95,.48),
                   (-10.37,-12.5,-14.55,.34),(-9.31,-12.36,-14.44,.23),(-8.29,-12.54,-13.61,.13),(-8.26,-12.5,-12.79,0)]
            for j in range(2):
                c.lock([(x+j*.66*sin(i*1.7),y-.55*j,z-j*.46,w*(1-.78*j),.48*w*(1-.7*j)) for i,(x,y,z,w) in enumerate(sweep)],-Y,7+j,1.15,'tail',82,16)
            accent(c,[(-11.27,-6,4.57,.13),(-12.49,-7,.78,.74),(-12.85,-6,-3.92,.59),
                (-10.5,-8,-6.87,.56),(-9.65,-9,-9.27,.27),(-11.85,-13,-11.62,.35),
                (-12.08,-13.6,-13.72,.24),(-10.14,-13.69,-15.51,.16),(-8.95,-13.7,-15.8,.1),(-8.28,-13.65,-15.17,0)])
            # The recessed hooks behind the earring use the same pivot as
            # the cheek curl. Leave a channel for the chain in front.
            for j in range(3):
                radius=[.69,.32,.14][j]
                sweep=[(-8.6,.62,3.9,.64),(-9.61,.74,.73,1.),(-10.49,-.12,-1.34,1.14),
                       (-10.38,-.14,-3.8,.91),(-9.02,.02,-5.69,.76),(-6.97,.26,-6.98,.55),
                       (-6.91,.26,-9.3,.25),(-8.53,.07,-10.14,.008)]
                accent(c,[(x+(j-1)*sin(i*1.6)*.98,y-.24*j,z+(j-1)*.47,r*radius)
                          for i,(x,y,z,r) in enumerate(sweep)])
        c.finish()

from ringlets import build as cascade

def build():
    g=Group('RoseCrown')
    crown(g)
    beret(g)
    for s in (-1,1):
        cascade(s)
    g.finish()

def compass(g,p,r,U=X,W=Z):
    # Eight-pointed enamel star with alternating gold facets.
    N=U.cross(W).normalized()
    def surface(t,u):
        j=round(u*16)
        a=u*TAU
        rr=r*(1 if j%4==0 else .61 if j%2==0 else .24)
        pos=p+(U*sin(a)+W*cos(a))*rr*(1-.998*t)+N*(t*r*.29)
        return pos,col('fff2a0' if j%3==0 else 'd4802d' if j%2 else 'ffcc54')
    g.grid(1,16,surface,'Gold')
    g.bead(p+N*.28*r,.119*r,'fff4cb','Gem',8)

def gemstone(g,pt,r,U=X,W=Z):
    normal=U.cross(W).normalized()
    def facets(t,u):
        ring=round(t*4)
        a=TAU*u+.291*(ring%2)
        rad=[.018,.69,1,.87,.42][ring]*r
        depth=[-.1,.02,.18,.54,.77][ring]*r
        p=pt+rad*(U*sin(a)+W*cos(a))+normal*depth
        return p,col(['ffceee','c3aeff','fef8f3','a7eaff','efdfff','ebb4ff','ae99f8'][int((round(10*u)+4*ring+ring*round(10*u))%7)])
    # Each facet has independent normals and a cool or warm reflection.
    for k in range(4):
        for i in range(10):
            def facet(t,u):
                point,_=facets((k+t)/4,(i+u)/10)
                tint=['fbcdea','b693f2','f8f6ff','89d1f9','fddaff','f7aaff','9e9aff'][(i+3*k+i*k)%7]
                return point,mix(col(tint),col('ffecd9'),.32*(1-u)*t)
            g.grid(1,2,facet,'Gem',False)
    def table(t,u):
        pos,color=facets(1,u)
        return mix(pos,pt+r*.77*normal,t),mix(color,col('fad6ff'),.63*t)
    g.grid(1,10,table,'Gem')
    for i in range(3):
        ang=i*2.76+1.4
        spark=pt+r*.752*normal+r*.54*(U*sin(ang)+W*cos(ang))
        compass(g,spark,r*(.19 if i==2 else .095),U,W)

def hat_drop(g,anchor,L):
    def cable(a,b,thick=.032):
        g.tube(lambda t:a.lerp(b,t),thick,'df8e42',n=3,sides=6)
    end=anchor-Z*L
    cable(anchor,end)
    for i in range(int(L*1.4)):
        pt=anchor-Z*(i+.35)*.71
        g.tube(lambda t:pt+.17*(X if i%2 else Y+.38*X)*cos(TAU*t)+Z*.32*sin(TAU*t),.045,'fdbe54',n=10,sides=5)
    compass(g,end,1.08)

def ribbon(g,p,U=X,W=Z,size=1):
    """Folded double-faced satin. The two wings and tails share one knot pivot."""
    N=U.cross(W).normalized()
    def loop(side):
        # The right loop is tucked underneath the tilted astrolabe.
        points=([(0.,0.,.19),(-1.1,.41,.59),(-2.85,.646,1.16),(-3.88,.046,1.33)]
                if side<0 else [(0.,0.,.21),(.37,-.5,.46),(1.16,-1.05,.76),(1.4,-1.33,.82)])
        def edge(t,v):
            x,z,r=spline(points,t)
            f=2*v-1
            pinch=.078*sin(pi*v)*t**2
            depth=.31*sin(1.23*pi*t)+.22*sin(TAU*v+.97*t)+.18*f*f
            d=U*(x-side*pinch-.25*f*t)+W*(z+r*f)+N*depth
            light=.14+.79*max(0,cos(2*pi*(v-.35+.10*t)))**3
            color=mix(col('410c25'),col('b6294f'),light)
            color=mix(color,col('fa6b81'),.42*t**3*exp(-((v-.73)/.21)**2))
            return p+size*d,color
        g.grid(20,30,edge,'Satin',False)
        def lining(t,v):
            a,b=edge(t,0)[0],edge(t,1)[0]
            return mix(a,b,v)-N*(.38+.18*sin(pi*t))*sin(pi*v),col('520c23')
        g.grid(18,12,lining,'Satin',False)
        g.grid(8,23,lambda t,v:(mix(edge(1,v)[0],lining(1,v)[0],t),col('4f0c25')),'Satin',False)
        for j in (0,1):
            g.tube(lambda t:edge(t,j)[0],.038,'b62d4d','Satin',20,5)
        g.tube(lambda t:edge(1,t)[0],.052,'ef6683','Satin',20,5)
        # A folded lip reveals the dark interior of the bow.
        def fold(t,v):
            a=edge(t,0)[0];b=edge(t,.54+.105*sin(pi*t))[0]
            return mix(a,b,v)+N*(.14+.28*sin(pi*v)),mix(col('4d0c29'),col('a62345'),v*.66+t*.21)
        g.grid(19,10,fold,'Satin',False)
        g.tube(lambda t:fold(t,1)[0],.037,'d14b63','Satin',20,5)
    loop(-1);loop(1)
    for i,curve in enumerate([
        [(0,0,.16),(-.89,-1.22,.65),(-2.35,-2.69,1.14),(-3.65,-4.08,1.24)],
        [(0,0,.16),(-.07,-1.51,.34),(-.82,-3.99,.54),(-2.12,-6.94,.46)],
        [(0,0,.15),(.27,-1.01,.49),(.82,-2.05,.62),(1.2,-2.43,.66)]]):
        def tail(t,v):
            x,z,r=spline(curve,t)
            f=2*v-1
            d=.38*sin(t*pi)+.16*cos(TAU*v+.67*t)+.44*i
            vec=U*(x+r*f)+W*(z-.69*r*f+.17*t*sin(pi*v))+N*d
            fold=.43+.4*cos(6.1*v-.28*t)
            color=mix(col('390620'),col('a71b3d'),fold*(1-.29*i))
            color=mix(color,col('fa5972'),.77*exp(-((v-.245)/.123)**2-((t-.59)/.19)**2))
            color=mix(color,col('fdafa9'),.79*exp(-((v-.237-.079*sin(t*16))/.042)**2-((t-.62)/.094)**2))
            return p+vec*size,color
        g.grid(24,23,tail,'Satin',False)
        for j in (0,1):
            g.tube(lambda t:tail(t,j)[0],.036,'df6377' if j==0 else '5e1535','Satin',23,5)
        g.tube(lambda t:tail(1,t)[0],.035,'a43352','Satin',13,4)
    def knot(t,v):
        h=t*2-1
        radius=.439+.11*h*h
        return p+N*.54+size*(U*cos(TAU*v)*radius+N*sin(TAU*v)*radius+W*h*.517),mix(col('4c0a23'),col('c03555'),.28+.41*sin(TAU*v))
    g.grid(8,20,knot,'Satin')
    g.bead(p+N*.54,(.434,.437,.563),'761431','Satin')

def ease(x):
    # C1 transition to both plateaus, linear through the middle of the roll.
    k=clamp(x)
    a=.18
    if k<a:return k*k/(2*a*(1-a))
    if k>1-a:return 1-(1-k)**2/(2*a*(1-a))
    return (k-a/2)/(1-a)

def beret(g):

    # Bias cut with a deep left fall and tucked seam.
    def at(t,u):
        a=TAU*u
        r,z=spline([(.02,1.5),(9.62,0),(9.56,.4),(9.63,1.02),(11.1,1.18),(12.21,2.18),(12.74,3.86),(12.36,5.35),(11.03,6.68),(8.5,7.65),(5.65,8.05),(2.6,8.36),(.01,8.45)],t)
        q=ease((t-.24)*6)*sin(t*pi)
        r+=q*1.63*exp(-(2*sin((a-5.89)*.5)/.46)**2)
        x=r*sin(a)-3.57*ease((t-.215)*3.73)
        y=-r*cos(a)*1.127+.08
        zz=z+.42*q -1.37*exp(-(2*sin((a-5.23)*.5)/.46)**2)*q
        # Arch the welt around the roots of the front sweep. The broad
        # outer crown and its inner band follow the same elliptical rim.
        fh=exp(-(2*sin((a-.45)/2)/.82)**2)*ease((.53-t)/.25)
        y-=fh*(2.88+.54*sin(a*4))
        zz+=fh*(.78+.39*sin(4*a-.1))-.9*exp(-(2*sin((a-1.4)/2)/.45)**2)*ease((.54-t)*3.45)
        rear=ease(-cos(a)*1.74)*ease((.63-t)/.31)
        y+=rear*(.94+1.36*(.5*((sin(a)**2+.012)**.5-sin(a))))
        zz-=rear*(2.1-1.8*sin(a))
        # Loft the crown behind the upper horn. Bring the low side forward
        # to carry the pin, then gather the brim into the parted forelock.
        lift=ease((t-.544)*3.79)
        fall=exp(-(2*sin((a-4.95)/2)/.47)**2-((t-.49)/.165)**2)
        tuck=ease((.47-t)/.241)*exp(-(2*sin((a+.03)/2)/1.14)**2)
        p=V((x*.998-.29*zz-1.41-.23*lift-.89*tuck+.25*fall,
             y-2.71*fall-.36*tuck,
             .26*x+.94*zz+10.96+.78*(.5*((cos(a)**2+.012)**.5-cos(a)))*q+1.61*lift-1.21*fall+1.79*tuck))
        p.z-=.5*(p.z-20.28+((p.z-20.28)**2+.59)**.5)
        # Very broad changes in nap follow the panel cuts.
        base=mix(col('0c0923'),col('261e50'),.09+.25*q+.055*cos(2*a+.3))
        nap=exp(-((t-.72)/.19)**2)*(.54-.39*sin(a))
        pigment=mix(base,col('564582'),.23*nap)
        return p,pigment
    g.grid(72,144,at,'BeretVelvet')
    for i in range(8):
        u=(i+.65)/8
        g.tube(lambda t:at(.36+.625*t,u+.009*sin(pi*t))[0]+V((sin(TAU*u),-cos(TAU*u),1.1*t))*.017,.035,'34235a','Velvet',30,5)
    # Raise the satin welt over the point where the crown falls across
    # the fringe. The fine piping is sewn onto this same moving contour.
    def welt(t,level):
        a=TAU*t
        fold=exp(-(2*sin((a+.452)*.5)/.671)**2)
        return at(level,t)[0]+V((-.25,-1.17,.15))*fold
    for level,r,c in [(.09,.46,'19122e'),(.126,.357,'7c1839'),(.147,.212,'b42b52'),(.166,.068,'ec7987'),(.184,.128,'311428')]:
        g.tube(lambda t:welt(t,level),r,c,'Satin',112,8)
    g.tube(lambda t:welt(t,.133)+V((sin(TAU*t),-cos(TAU*t),.39))*.294,.039,'f57389','Satin',112,5)

    # Gilded astrolabe. The frame, back plate, star pointers and crescent
    # have separate cross-sections so the openwork reads in three-quarter views.
    U=V((.986,-.168,0)).normalized();W=Z
    N=U.cross(W).normalized()
    p=V((-7.945,-16.03,13.76))
    g.bead(p+N*(-2.25),(3.16,2.62,3.18),"16102d","Velvet")
    knot=p-3.59*U-2.58*W-.38*N
    tie=Group('SwingHatBow',knot)
    ribbon(tie,knot,U,W,1.)
    tie.finish()
    def orbit(a):return U*sin(a)+W*cos(a)
    for i,rad in enumerate([2.37,3.13]):
        g.tube(lambda t:p+rad*orbit(TAU*t)+N*.49,.061 if i else .041,'dc9951','Gold',64,6)
    for j in range(12):
        a=TAU*j/12+.072
        v=orbit(a)
        major=j%3==0 or j==2
        r=3.66 if major else 3.24
        g.tube(lambda t:p+v*(1.21+(r-1.21)*t)+N*.55,.055 if major else .026,'c38440',n=3)
        if major:
            g.grid(2,4,lambda t,u:(p+v*(2.62+1.22*t)+N*(.655+.09*sin(TAU*u))+
              orbit(a+pi*.5)*cos(TAU*u)*(.149*(1-abs(t*2-1))+.01),col('fff1b1' if u<.5 else '9d5628')),'Gold')
            if j==2:compass(g,p+v*3.54+N*.67,.47,U,W)
        else:g.bead(p+v*3.13+N*.56,.104,'ffdfa2','Gold',8)
    # Two offset splines give the crescent a long upper horn and a delicate
    # lower tip. Wind a convex gold face around its variable-width waist.
    outer=[(1.67,4.57),(-.97,4.43),(-3.09,3.49),(-4.36,1.74),
           (-4.48,-.43),(-3.63,-1.91),(-2.13,-2.81),(.4,-3.14),(2.46,-2.23)]
    inner=[(1.67,4.57),(-.46,3.92),(-2.02,2.76),(-2.99,1.29),
           (-2.68,-.76),(-2.01,-1.64),(-1.09,-2.19),(.88,-2.67),(2.46,-2.23)]
    def inlay(t,f,d):
        u,w=[mix(a,b,f) for a,b in zip(spline(outer,t),spline(inner,t))]
        return p+u*U+w*W+N*d
    def crescent(t,v):
        f=.5+.5*cos(TAU*v)
        height=.77+.372*sin(pi*t)**.57*sin(TAU*v)
        color=mix(col('6a2d18'),col('ffcc71'),.43+.41*cos(TAU*v))
        color=mix(color,col('fff4c2'),.79*exp(-((t-.226)/.117)**2)+.63*exp(-((t-.643)/.117)**2))
        return inlay(t,f,height),color
    g.grid(64,20,crescent,'Satin')
    for f in (.086,.901):
        g.tube(lambda t:inlay(t,f,.795+.224*sin(pi*t)**.57),lambda t:.059*sin(t*pi)**.45,'ffd781',n=60,sides=5)
    # Burnished champlevé cells and fine lattice across the moon's face.
    for i in range(9):
        t=.219+.053*i
        def cell(q,v):
            a=v*TAU
            return inlay(t+.026*q*cos(a),.49+.279*q*sin(a),.823+.356*sin(pi*t)**.57),col('471622' if i%3 else '713225')
        g.grid(1,14,cell,'Satin')
        g.tube(lambda v:cell(1.,v)[0]+N*.011,.039,'edb659',n=15,sides=5)
        for s in ([-1,1] if i%3 else [1]):
            g.tube(lambda f:inlay(t+s*.034*(2*f-1),.11+.764*f,.86+.357*sin(pi*t)**.57),.027,'ffc563',n=6,sides=4)
    for i in range(8):
        g.bead(inlay(.284+.053*i,.852,1.061),.069,'f5bf66','Gold',8)
    g.tube(lambda t:p+1.53*orbit(TAU*t)+N*.894,.123,'feb751',n=48)
    base=len(g.c)
    gemstone(g,p+N*.729,1.49,U,W)
    for j in range(base,len(g.c)):
        red,green,blue,_=g.c[j]
        g.c[j]=red*.86,green*.93,blue*.87,1.
    for i in range(2):
        root=inlay(.748+.069*i,.386,1.249)
        g.bead(root-N*.08,.152,'ffd370','Gold',9)
        chain=Group('SwingDropHat'+str(i),root)
        hat_drop(chain,root,4.94-i*2.067)
        chain.finish()
    # Gather the hair above the braid under the lifted edge of the beret.
    for i in range(6):
        g.lock([(2.4,-7.9,12.3,.14,.11),(6.6,-6.42,10.4+i*.43,1.56,.46),
              (8.95-i*.24,-2.8,7.02+i*.99,1.27,.53),(9.2-i*.14,2.22,6.6+i*.82,.89,.38),
              (8.86,5.75,8.96,.09,.09)],lambda t:V((.26+t,-1+1.1*t,.72)),i,.82,steps=26,segs=11)
    # Star-pinned plait and topaz earrings.
    for i in range(2):
        a=V((8.62-.83*i,-11.73,2.59+1.42*i))
        b=V((11.73-.95*i,-11.54,2.97+2.06*i))
        g.tube(lambda t:a.lerp(b,t)+(.16*Z-Y*.42)*sin(t*pi),.108,'ffcb69',n=4)
        g.bead(a,.232,'fff8c4')
        compass(g,a-Y*.23,.48)
        compass(g,b,.89,V((.93,.37,0)))
    for s in (-1,1):
        root=V((7.25*s,-1.36,-4.72))
        g.bead(root,(.213,.25,.314),'e88d32')
        u=V((.97,.243*s,0))
        g.tube(lambda t:root-Y*.27+.391*u*sin(TAU*t)+.587*Z*cos(TAU*t),.079,'ffd370','Gold',4,6)
        g.bead(root-Y*.32,(.127,.157,.185),'2badd5','Gem')
        chain=Group('SwingDropEar'+str(s),root)
        from earrings import aurora
        aurora(chain,root,8.29)
        pendant=chain.finish()
        for face in pendant.data.polygons:face.use_smooth=False
        # Gather the roots, binding each ponytail just behind the ear.
        for j in range(8):
            a=TAU*j/8
            g.lock([(s*6,3,7,.32,.29),(s*7.55,4+1.16*cos(a),8+sin(a),1.83,1.58),
                (s*9,5.6+1.35*cos(a),9+1.41*sin(a),1.72,1.41),(s*11.7,7,9.6,.31,.13)],-Y,j,.89,'curl',18,10)
        g.tube(lambda t:V((s*9,5.6+2.19*cos(TAU*t),9+2.2*sin(TAU*t))),.36,'841537','Satin',36)

    # Tiny irregular opalescent inclusions on the crown facets.
    for i in range(33):
        a=i*2.39996
        r=.31+1.03*((i*.618)%1)**.53
        centre=p+orbit(a)*r+N*(1.891-.557*max(0,r-.57))
        g.bead(centre,.026+.052*(i%4)/3,['fffcef','fff2b4','fff1ff','e5faff'][i%4],'Gem',5)
