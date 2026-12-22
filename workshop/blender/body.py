"""Celestial costume and articulated upper body for the performer.

Centimetre pattern pieces, face toward -Y. All pieces share one deform rig
and nine material slots. Vertex colours carry the dyed cloth and shadow ramps.
"""
import bpy
from math import sin, cos, radians, pi, tau, exp, sqrt, atan2
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from functools import lru_cache
import silk as pleats
import opera
import pile
velvet_pieces=[]
pile_slot=8

X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
navy='241938'; blue='423967'; silk='66528c'; ink='170f2b'; shadow='130d24'
rose='bc224f'; wine='590927'; pink='f2637c'; petal='ffc4d0'
ivory='fff1e8'; lilac='d6a9b2'; skin='ffe8df'; flesh='e0877b'
gold='ffca74'; light='fff5bc'; bronze='a94b26'
fabric,metal,dermis,jewel=range(4)
# Keep one armature and a separate shader for each textile. Only replace
# fabric slots in a pattern piece so its metal and stones remain separate.
lace_slot,silk_slot,satin_slot,velvet_slot=range(4,8)
def textile(first,slot):
    for i in range(first,len(slots)):
        if slots[i]==fabric:slots[i]=slot
base='Dress' 
bones={}
points=[]
faces=[]
weights=[]
colors=[]
slots=[]
sleeve_distances=[]
glove_uv=[]
palm_uv=[]

@lru_cache(None)
def linear(col):
    def channel(i):
        f=int(col[i:i+2],16)/255
        return ((f+.055)/1.055)**2.4 if f>.04045 else f/12.92
    return tuple(channel(i) for i in (0,2,4))

def color(col):return linear(col) if isinstance(col,str) else col
def clamp(f):return max(0,min(1,f))
def mix(a,b,f):
    a,b=color(a),color(b)
    f=clamp(f)
    return tuple(a[i]+(b[i]-a[i])*f for i in range(3))

def bone(name,start,end,parent=None,roll=0):
    bones[name]=(V(start),V(end),parent,roll)
    return name

def blend(a,b,f):
    return a if f<=0 else b if f>=1 else {a:1-f,b:f}

def vert(p,col,w):
    points.append(tuple(p))
    colors.append((*color(col),1))
    weights.append(w)
    return len(points)-1

def panel(rows,slot=fabric,wrap=True,reverse=False):
    for a,b in zip(rows,rows[1:]):
        n=len(a)
        for i in range(n if wrap else n-1):
            j=(i+1)%n
            quad=(a[i],b[i],b[j],a[j])
            faces.append(quad[::-1] if reverse else quad)
            slots.append(slot)

def sample(path,n,loop=False):
    return [path(i/n) for i in range(n if loop else n+1)]

def tube(line,r,col,w,slot=fabric,n=6,loop=False):
    line=list(map(V,line))
    rows=[]
    v=None
    end=len(line)-1
    for i,p in enumerate(line):
        d=(line[(i+1)%len(line) if loop else min(i+1,end)]-line[i-1 if i or loop else 0]).normalized()
        if v is None:v=Y if abs(d.y)<.85 else Z
        u=v.cross(d).normalized()
        v=d.cross(u).normalized()
        wt=w(i/end) if callable(w) else w
        rad=r(i/end) if callable(r) else r
        row=[]
        for j in range(n):
            a=j*tau/n
            normal=u*cos(a)+v*sin(a)
            shade=col(i/end) if callable(col) else col
            if slot==metal: shade=mix(shade,light if normal.z>.16 else bronze,.73*abs(normal.z))
            row.append(vert(p+rad*normal,shade,wt))
        rows.append(row)
    panel(rows+rows[:1] if loop else rows,slot,reverse=True)

def orbit(path,r,col,w,slot=metal,n=40,k=6):
    tube(sample(lambda u:path(tau*u),n,True),r,col,w,slot,k,True)

def gem(p,size,col,w,slot=metal,n=10,m=6,axes=(X,Y,Z),edge=None):
    rows=[]
    p=V(p)
    x,y,z=(a*b for a,b in zip(axes,size))
    for i in range(m+1):
        a=.4999*pi-i*.9998*pi/m
        dye=mix(col,edge,abs(sin(a))**1.7) if edge else col
        rows.append([vert(p+z*sin(a)+(x*sin(tau*j/n)-y*cos(tau*j/n))*cos(a),dye,w) for j in range(n)])
    panel(rows,slot)

def star(p,r,w,angle=0,axis=(X,Z),col=gold):
    p=V(p)
    u,v=axis
    normal=u.cross(v)
    rows=[]
    for factor,depth,tint in [(1,.01,bronze),(.91,.07,col),(.025,.34,light)]:
        row=[]
        for i in range(16):
            a=i*tau/16+angle
            radius=r*factor*(.28 if i%2 else (.69 if i%4 else 1))
            row.append(vert(p+radius*(u*sin(a)+v*cos(a))+r*depth*normal,tint,w))
        rows.append(row)
    panel(rows,metal)

def cubic(a,b,c,d,n=10):
    a,b,c,d=map(V,(a,b,c,d))
    return sample(lambda u:a*(1-u)**3+b*(3*u*(1-u)**2)+c*(3*u*u*(1-u))+d*u**3,n)

def tailor():
    mesh=bpy.data.meshes.new('Atelier')
    mesh.from_pydata(points,[],faces)
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    obj=bpy.data.objects.new('CelestialIdol',mesh)
    bpy.context.collection.objects.link(obj)
    attr=mesh.color_attributes.new(name='Col',type='BYTE_COLOR',domain='POINT')
    attr.data.foreach_set('color',[f for col in colors for f in col])
    mesh.color_attributes.active_color=attr
    for name,met,rough in [('BODY',0,.62),('BODY_METAL',.54,.26),('BODY_SKIN',0,.78),('BODY_GEM',.2,.16),
                          ('BODY_LACE',0,.78),('BODY_SILK',0,.45),('BODY_SATIN',0,.38),('BODY_VELVET',0,.83),(pile.name,0,.9)]:
        mat=bpy.data.materials.new(name)
        mat.use_nodes=True
        tree=mat.node_tree
        bsdf=tree.nodes.get('Principled BSDF')
        bsdf.inputs['Metallic'].default_value=met
        bsdf.inputs['Roughness'].default_value=rough
        node=tree.nodes.new('ShaderNodeVertexColor')
        node.layer_name='Col'
        tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color'])
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',slots)
    pleats.pattern(mesh,sleeve_distances)
    pleats.attach(mesh.materials[silk_slot])
    opera.pattern(mesh,glove_uv,palm_uv)
    opera.attach(mesh.materials[velvet_slot])
    pile.pattern(mesh,velvet_pieces)
    pile.attach(mesh.materials[pile_slot])
    armature=bpy.data.armatures.new('CostumeRig')
    rig=bpy.data.objects.new('PoseRig',armature)
    bpy.context.collection.objects.link(rig)
    rig.parent=bpy.data.objects['Torso']
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,(a,b,parent,roll) in bones.items():
        j=armature.edit_bones.new(name)
        j.head=a; j.tail=b; j.roll=roll
        if parent: j.parent=armature.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.parent=rig
    vg={k:obj.vertex_groups.new(name=k) for k in bones}
    batches={}
    for i,w in enumerate(weights):
        if isinstance(w,str):batches.setdefault((w,1),[]).append(i)
        else:
            for k,v in w.items():
                if v>0:batches.setdefault((k,round(v,5)),[]).append(i)
    for (k,v),idx in batches.items():vg[k].add(idx,v,'REPLACE')
    mod=obj.modifiers.new('Performance','ARMATURE')
    mod.object=rig
    rig.select_set(False)
    print('COSTUME',len(points),'points',len(faces)*2,'tris',len(bones),'bones')
    return obj

def suffix(s):return '.L' if s>0 else '.R'


opal='44c7ed'
glove='34233e'
plum='4a2d4d'
def smooth(t):
    t=clamp(t)
    return t*t*(3-2*t)

# Secondary bones share one basis in the bind pose. The glTF runtime
# postmultiplies their local bind quaternion by a small spring rotation.
def drop(name,pivot,length,parent=base):
    p=V(pivot)
    return bone(name,p,p-length*Z,parent)

def pelvis_weights():
    # Counter-rotation is introduced gradually between the lower ribs and
    # the pelvic rim. All hanging pieces inherit it from their own parents.
    for i,(_,_,z) in enumerate(points):
        current=weights[i]
        if z>=-36:continue
        f=smooth((-z-36)/12)
        if current==base:
            weights[i]=blend(base,'Pelvis',f)
        elif isinstance(current,dict) and base in current:
            w=current.copy()
            share=w.pop(base)
            if f<1:w[base]=share*(1-f)
            w['Pelvis']=share*f
            weights[i]=w

def costume_joints():
    drop('Pelvis',(0,0,-41),7)
    for s in (-1,1):
        drop('Bodice'+suffix(s),(s*5.4,-6,-21),9)
    for i in range(8):
        a=tau*i/8
        drop('Skirt'+str(i),(10.5*sin(a),-7.2*cos(a),-48),17,'Pelvis')

def skirt_amount(z):return smooth((-z-51.45)/15.9)

def skirt_weights(p):
    x,y,z=p
    # Pin the split waist and let the lower layers travel progressively
    # farther. A shared field keeps piping, applique and linings registered.
    f=skirt_amount(z)
    if f<=0:return base
    sector=atan2(x,(.5-y)/.8)*8/tau%8
    k=int(sector)
    t=smooth(sector-k)
    return {base:1-f,'Skirt'+str(k%8):f*(1-t),'Skirt'+str((k+1)%8):f*t}

def drape_weights(first):
    for i in range(first,len(points)):
        if weights[i]==base:
            weights[i]=skirt_weights(points[i])

def bodice_weights():
    # One field for the outer garment, lace, embroidery and skin. Secure
    # the central placket, shoulder line, back lacing and the waist stay.
    for i,(x,y,z) in enumerate(points):
        if weights[i]!=base or y>-5 or not -34.1<z<-21:continue
        lateral=smooth((abs(x)-1.93)/3.07)*smooth((11.56-abs(x))/3.81)
        vertical=smooth((-z-21)/5.6)*smooth((34.1+z)/4.56)
        influence=.83*lateral*vertical*smooth((-y-5)/3.6)
        weights[i]=blend(base,'Bodice'+suffix(x),influence)

def profile(table,h):
    # Cubic interpolation with horizontal tangents at local extrema.
    i=0
    while i<len(table)-2 and table[i+1][0]<h:i+=1
    a,b,c,d=table[max(0,i-1)],table[i],table[i+1],table[min(i+2,len(table)-1)]
    dt=c[0]-b[0]
    u=clamp((h-b[0])/dt)
    def v(j):
        p=(c[j]-a[j])/(c[0]-a[0]) if (c[j]-b[j])*(b[j]-a[j])>0 else 0
        q=(d[j]-b[j])/(d[0]-b[0]) if (d[j]-c[j])*(c[j]-b[j])>0 else 0
        return b[j]+(c[j]-b[j])*smooth(u)+dt*u*(1-u)*(p*(1-u)-q*u)
    return [v(j) for j in range(1,len(a))]

def cut(a):
    # Sweetheart opening and long, split centre front.
    u=abs(atan2(sin(a),cos(a)))
    # Symmetric rest pattern. The torso and clavicles turn the two
    # halves in space, including the thread and lace above the seam.
    start=profile([(0,30.43),(.09,28.51),(.245,26.43),(.43,24.69),(.62,24.08),(.73,24.25),(.93,25.43),(1.18,27.61),(1.45,29.62),(1.83,30.1),(pi,29.2)],u)[0]
    # Curve the upper side of each cup down into the axillary binding.
    # Leave the centre opening, straps, and anchors on the waist alone.
    start+=profile([(0,0),(.51,0),(.64,.31),(.76,1.03),(.88,1.91),(.995,2.54),(1.10,2.62),(1.20,2.13),(1.33,1.04),(1.46,.25),(1.60,0),(pi,0)],u)[0]
    end=profile([(0,46.55),(.174,53.88),(.53,51.14),(1.43,47.62),(2.08,48.04),(pi,51)],u)[0]
    # Straighten the points of the split and bevel their outside corners.
    end-=1.28*exp(-(u/.59)**4)*smooth(u/.18)
    return start,end

def bodypoint(a,h,layer=0):
    # The two cups and the underbust transition are fitted independently of
    # the corset. Small gathered folds compress at the sides of the waist.
    w,d,y,e=profile([
        (5,3.35,3.13,.62,0),(10.8,3.34,3.18,.6,0),(12.57,3.41,3.22,.58,0),
        (13.6,4.1,3.68,.5,0),(14.78,6.52,4.56,.45,0),(15.85,9.84,5.36,.33,0),
        (16.4,11.67,5.77,.27,0),(18.2,12.35,6.03,.29,.21),(20.4,12.14,6.18,.23,.77),
        (23,11.75,6.72,.2,2.04),(25.6,11.98,7.06,.07,3.36),(27.65,12.08,7.38,0,3.73),
        (29.68,12.06,7.46,0,3.78),(31.05,11.68,7.40,.04,3.36),
        (32.50,11.11,7.21,.13,2.23),(33.63,10.65,7.13,.211,1.18),(35.23,10.01,6.91,.32,.56),
        (38,8.84,6.08,.49,.29),(41.5,7.73,5.55,.5,.07),(43.99,8.44,5.86,.62,0),
        (47,10.75,6.64,.63,0),(50,12.59,7.64,.63,0),(54,13.43,8.14,.58,0)],h)
    f=max(0,cos(a))
    fold=.041*exp(-((h-42)/2.76)**2)*sin(4.05*h+5*cos(a))*sin(a)**6
    swell=exp(-((h-29)/4.66)**2)
    x=(w+1.41*swell+layer+fold)*sin(a)
    x+=1.27*exp(-((h-25.67)/5.37)**2)*sin(a)*f**2
    # Ease the top of the bodice out towards its outside seam.
    x+=(1.21+.76*sin(a))*sin(a)*f*exp(-((h-25.5)/4.9)**2)
    cleavage=.27+.93*exp(-((abs(sin(a))-.508)/.405)**2)
    bust=e*1.13*f**.82*cleavage
    y-=cos(a)*(d+layer+fold)+bust
    y-=smooth((h-13)/11)*(1-smooth((h-48)/7))*(1.49+1.18*max(0,cos(a))+.49*swell)
    y-=.88*exp(-((h-33.2)/6.83)**2)*f**5
    # Ease the side seam below the armhole. The trim, flounces, underlayer
    # and lining all use this same section of the bodice.
    fit=smooth((h-19.7)/6.7)*smooth((38.9-h)/8.8)
    x-=2.74*sin(a)**3*fit*exp(-((y+1.2)/8.4)**4)
    # A little ease between the side stay and the fastening. Let the back
    # seam carry it out before the first skirt anchors.
    ease=exp(-((h-40.6)/5.18)**2)*smooth((47.36-h)/2.91)
    x+=(.63*sin(a)+.189)*ease*smooth((h-31)/6)
    if h>34:
        x+=f**3*profile([(34,0),(37,-.36),(40,-.23),(43,.39),(46,1.98),(49,2.59),(54,2.71)],h)[0]
        x+=.55*sin(a)*f**2*exp(-((h-49)/3.5)**2)
    x+=.74*smooth(f/.53)*max(0,sin(a))*exp(-((h-28.1)/4.)**2)
    y-=.38*ease*cos(a)
    x+=.67*smooth(f/.44)*f*sin(a)*exp(-((h-28.7)/4.14)**2)
    return V((x,y,-h))

def upper_weight(x,h,angle):
    ax=abs(x)
    suf=suffix(x)
    # Follow the low point of the armhole. The last moving skin
    # row must stay above the lace when the clavicle rolls forward.
    end=min(25.4,cut(angle)[0]-1.75)
    a=smooth((ax-3)/9)*smooth((end-h)/6.4)
    k=smooth((ax-9.9)/4.3)*smooth((h-15.65)/5.1)
    if a==0:return base
    return {base:1-a,'Clavicle'+suf:a*(1-k),'UpperArm'+suf:a*k}

sockets={}
def fair_shoulders():
    # Relax the control net across the new quad rings and diffuse skin
    # weights along the same edges. Pin the collar and the sewn hems.
    from collections import defaultdict
    adj=defaultdict(set)
    for slot,face in zip(slots,faces):
        if slot!=dermis:continue
        for a,b in zip(face,face[1:]+face[:1]):
            adj[a].add(b)
            adj[b].add(a)
    field={}
    for i in adj:
        x,y,z=points[i]
        alpha=smooth((abs(x)-4.6)/2.8)*smooth((-z-13.4)/2.7)*smooth((26.15+z)/2.48)
        if alpha>0:field[i]=alpha
    for step in range(25):
        next_data={}
        for i,gain in field.items():
            a=.68*gain
            position=V(points[i])*(1-a)
            skinning=defaultdict(float)
            for j in [i,*adj[i]]:
                factor=1-a if j==i else a/len(adj[i])
                if j!=i:position+=V(points[j])*factor
                w=weights[j]
                if isinstance(w,str):w={w:1}
                for key,v in w.items():skinning[key]+=v*factor
            next_data[i]=(position,dict(skinning))
        for i,(p,w) in next_data.items():
            if step<12:points[i]=tuple(p)
            weights[i]=w

def decollete():
    rows=[]
    for h in [5,7,8.5,9,9.6,10,10.5,11,11.5,12,12.5,13,13.6,14.2,14.9,15.7,16.2,16.7,17.18,17.64,18.35,19.07,20,20.51,21,21.54,22.1,22.85,23.4,24.11,24.7,25.3,26.2,27.1,28,29.3,30.7,31.7]:
        row=[]
        for j in range(112):
            if 14<len(rows)<30 and 16<j%56<40:
                row.append(None)
                continue
            a=tau*j/112
            p=bodypoint(a,h,-.06-.39*smooth((h-23)/6))
            x=abs(p.x)
            # Taper into the nape and leave space inside the collar.
            p.y+=.41*smooth((14.5-h)/4.3)
            p.x-=.22*smooth((14.5-h)/4.3)
            # Sculpted clavicle and gently painted skin transitions.
            f=max(0,cos(a))
            ridge=exp(-((h-17.56+x*.118)/.41)**2)*smooth(x/3)*f
            p.y-=.36*ridge
            p.x-=.36*smooth((h-19.2)/3)*smooth((abs(p.x)-7)/4)*smooth((25.5-h)/2.2)*(1 if p.x>0 else -1)
            ao=.62*exp(-((h-8.6)/3.7)**2)+.86*exp(-((h-17.08+x*.112)/.48)**2)*f
            ao+=.83*exp(-((x-11.14)/.75)**2-((h-25.5)/2.36)**2)
            ao+=.51*exp(-(x/1.31)**2-((h-27.8)/3.85)**2)+.46*exp(-((h-cut(a)[0])/1.05)**2)
            # Occlusion painted into the neckline and the hollows below
            # the collarbones. The projected flounce casts a warm soft edge.
            hem=25.21-.52*x+.33*sin(1.9*x)
            cast=smooth((hem-h)*.57)*smooth((1.23+.84*(h-13)+2.51*exp(-((h-15)/1.3)**2)-x)/2.38)*smooth((h-12)*.5)*f
            neck_shadow=exp(-((h-10.21)/2.39)**2)
            lace=smooth((h-cut(a)[0]+2.13)*1.18)
            ao+=.58*cast+.27*neck_shadow+.42*lace+.19*exp(-((h-13.96)/.54)**2)
            col=mix(mix(skin,flesh,ao),'fffdf8',ridge*.48)
            col=mix(col,'b45e69',cast*.73+.44*neck_shadow+.098)
            # Warm half-tone along the far side of the shadow under the jaw.
            light_edge=smooth((sin(a)+.275+.24*(h-10.57))/.18)*smooth((13.56-h)/1.12)
            col=mix(col,'ffe0cd',.91*light_edge)
            row.append(vert(p,col,upper_weight(p.x,h,a)))
        rows.append(row)
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        if 14<=i<30:
            for start in (40,96):
                ids=[j%112 for j in range(start,start+33)]
                panel([[r[j] for j in ids] for r in (a,b)],dermis,False)
        else:panel([a,b],dermis)
    for s in [-1,1]:
        # Follow the open boundary from the anterior deltoid over
        # the clavicle, around the scapula and back under the armpit.
        loop=[(22-j,16) for j in range(8)]
        loop+=[(14,16+j) for j in range(24)]
        loop+=[(14+j,40) for j in range(16)]
        loop+=[(30,40-j) for j in range(24)]
        loop+=[(30-j,16) for j in range(8)]
        sockets[s]=[rows[i][s*j] for i,j in loop]

def guipure(edge,count,weight):
    # A shell of cutwork over a narrower, gathered ribbon. The eyelets
    # penetrate the cloth, and the silk buttonhole stitch is raised.
    n=count*16
    rows=[]
    for v,dye in [(0,'bd897f'),(.09,ivory),(.29,'ffd8ce'),(.54,'ffefe6'),
                  (.68,ivory),(.82,'fff9ef'),(.93,'f6d2c9'),(1,'fff8f5')]:
        row=[]
        for j in range(n):
            a=tau*j/n
            # Narrow the pierced eyelets at each end. Keep the web
            # between neighbouring openings and keep the upper rim intact.
            if count==30:
                x=(j+8)%16
                offset={1:.31,3:-.31,4:.32,6:-.3,10:.3,12:-.32,13:.31,15:-.31}.get(x,0)
                if v==.29:a+=offset*tau/n
                if v==.68:a+=offset*.47*tau/n
                depth={.29:.41,.54:.545,.68:.624}.get(v,v)
                p=edge(a,depth)
            else:p=edge(a,v)
            c=mix(dye,'d08c81',.39*(.5-.5*cos(count*a))**4+.026)
            c=mix(c,'fff1e2',.11*max(0,cos(count*3*a))**3)
            c=mix(c,'b5766c',.24*max(0,cos(a*count*4))**7+.09)
            row.append(vert(p,c,weight))
        rows.append(row)
    for k,(lower,upper) in enumerate(zip(rows,rows[1:])):
        for j in range(n):
            # Long teardrops in the fan and a row of little drilled eyelets.
            i=(j+8)%16
            if (k==2 and i in (1,2,4,5,10,11,13,14)) or (k==3 and i in (2,5,10,13)) or (k==5 and i%2):continue
            q=(j+1)%n
            faces.append((lower[j],lower[q],upper[q],upper[j]))
            slots.append(fabric)
    def raised(a,v,d):return edge(a,v)+V((sin(a),-cos(a),.18))*d
    orbit(lambda a:raised(a,1,.014),.044,'fff9ef',weight,fabric,n,4)
    orbit(lambda a:raised(a,.886+.033*sin(count*5*a),.029),.024,'c8877b',weight,fabric,n,4)
    orbit(lambda a:raised(a,.14,.038),.032,'b96964',weight,fabric,n,4)
    # Embroidered daisies with pearl stamens.
    for j in range(count):
        a=tau*j/count
        if count==30:
            # Raised satin-stitched flower. The petals sit across the
            # joining braid, with separate warm silk and rose silk sides.
            a+=({0:.04,1:.36,2:.46,28:.418,29:.174}.get(j,.46))*tau/count
            rad=.74 if j in (28,2) else .49
            rad*=.14 if j in (0,25,26,27,5) else 1
            # The warp follows the welt. Compensate for the slope at
            # each centre to keep the petals round at the deep V.
            rise=(cut(a+.002)[0]-cut(a-.002)[0])/.004
            length=sqrt(14.4**2+rise**2)
            def thread(x,z,h):
                u=a+x/length
                y=cut(u)[0]+.083-z
                return bodypoint(u,y,.648+h)
            for k in range(6):
                t=tau*k/6+.24+.27*sin(4*a)
                def stitch(x,z,h):
                    return thread(rad*(x*cos(t)+z*sin(t)),rad*(z*cos(t)-x*sin(t)),h)
                center=vert(stitch(0,.61,.087),'dda075',weight)
                rim=[vert(stitch(x,y,.029),'ac5d46',weight) for x,y in [(0,.084),(.205,.61),(0,1),(-.205,.61)]]
                for i in (0,2):faces.append((center,rim[i],rim[i+1],rim[(i+2)%4]))
                slots.extend([fabric,fabric])
            gem(thread(0,0,.088),(.094,)*3,'e9b676',weight,fabric,6,3)
            continue
        for k in range(6):
            t=tau*k/6
            def petal(x,y,h):
                return raised(a+(x*cos(t)+y*sin(t))*tau/count,.44+y*cos(t)-x*sin(t),h)
            center=vert(petal(0,.146,.095),'d08b7c',weight)
            rim=[vert(petal(x,y,.058),'b26a56',weight) for x,y in [(0,.041),(.037,.185),(0,.272),(-.037,.185)]]
            faces.append((center,rim[0],rim[1],rim[2]))
            faces.append((center,rim[2],rim[3],rim[0]))
            slots.extend([fabric,fabric])
        gem(raised(a,.44,.116),(.076,)*3,'f6cda7',weight,fabric,6,3)

# Angular position of the gold welt along each bodice panel.
def princess(u):
    return profile([(0,.72),(.119,.612),(.246,.58),(.345,.542),(.453,.494),
                    (.593,.405),(.727,.366),(.83,.336),(1,.33)],u)[0]

def foundation():
    decollete()
    rows=[]
    angles=[i*pi/54 for i in range(-54,54)]
    for j in range(69):
        row=[]
        for a in angles:
            h0,h1=cut(a)
            h=h0+(h1-h0)*(j/68)
            p=bodypoint(a,h,.1)
            shade=.29+.12*cos(a*8)+.062*cos(h*1.58+sin(a*4))
            c=mix(navy,blue,.13+.81*shade)
            # Crushed velvet glints at the outside of the cup seams.
            t=j/68
            seam=princess(t)
            ridge=abs(abs(a)-seam)
            c=mix(c,silk,.29*exp(-((ridge-.108)/.124)**2-((h-27.45)/3.52)**2))
            c=mix(c,shadow,.83*exp(-(ridge/.057)**2)+.42*exp(-(a/.085)**2))
            crease=32.43+.32*exp(-((abs(a)-.26)/.29)**2)-1.29*exp(-((abs(a)-1.09)/.37)**2)
            c=mix(c,'100c1d',.76*exp(-((h-crease)/.53)**2))
            c=mix(c,'19102a',.48*exp(-((h-crease+.39)/.98)**2))
            c=mix(c,'554f82',.12*exp(-((h-crease-.76)/.39)**2))
            c=mix(c,'441331',.83*smooth((abs(a)-1.04)/.36)*smooth((1.94-abs(a))/.55))
            c=mix(c,'88122e',.41*max(0,sin(3.2*h+2*a))**2*exp(-((abs(a)-1.39)/.16)**2))
            c=mix(c,'08061d',.29*exp(-((h-30.6)/1.42)**2)*sin(a*3)**2)
            c=mix(c,'866797',.056*max(0,sin(42*a+3.81*h))**6*max(0,cos(19*a-.3*h)))
            c=mix(c,'77709e',.13*max(0,sin(h*2.38+.37*cos(6*a)))**7*sin(a)**4)
            c=mix(c,ink,.61*exp(-((h-33.16)/.65)**2)+.26*exp(-((h-41.9)/1.04)**2))
            c=mix(c,wine,smooth((abs(sin(a))-.78)*5)*.57)
            row.append(vert(p,c,base))
        rows.append(row)
    velvet_pieces.append((len(faces),108,68))
    panel(rows,pile_slot)
    for j in (0,1):
        orbit(lambda a:bodypoint(a,cut(a)[j],.18 if j else .21),.133,'efb768',base,metal,156)
    # The lower lace floats above the gold cord, its scallops alternating
    # with the ones resting on the skin.
    def border(a,v):
        arc=(.5+.5*cos(a*30))**.42
        scale=.95+.12*max(0,sin(4*abs(atan2(sin(a),cos(a)))))
        h=cut(a)[0]+.35-v*(1.21+.56*arc)*scale
        return bodypoint(a,h,.37+.038*sin(60*a)*v+.077*sin(v*pi))
    lace_start=len(faces)
    guipure(border,30,base)
    # Real open eyelets in the second flounce. The lace lays over
    # dark velvet with a narrow satin stitch curling round each petal.
    def flounce(a,v):
        scale=1.08-.68*exp(-((abs(sin(a))-.67)/.18)**4)-.78*exp(-(sin(a)/.137)**2)
        h=cut(a)[0]+v*scale*(.295+.88*(.5-.5*cos(30*a))**.53)
        return bodypoint(a,h,.428+.012*sin(60*a)+scale*(.014*sin(pi*v)+.065*v*exp(-((sin(a)+.235)/.173)**2)))
    rows=[]
    n=30*16
    for v,c in [(0,'f3c8bf'),(.36,'fff2ec'),(.69,'ffefe8'),(.773,'f4cfc6'),(.91,'ffebde'),(1,'fff7f0')]:
        row=[]
        for j in range(n):
            a=tau*j/n
            edge=(.34+.26*cos(90*a))*max(0,cos(30*a))
            row.append(vert(flounce(a,v),mix(c,'da9486',edge),base))
        rows.append(row)
    for i,(lo,hi) in enumerate(zip(rows,rows[1:])):
        for j in range(n):
            if i==2 and j%2==1:continue
            k=(j+1)%n
            faces.append((lo[j],hi[j],hi[k],lo[k]))
            slots.append(fabric)
    orbit(lambda a:flounce(a,1),.048,'ffd5c6',base,fabric,n,4)
    orbit(lambda a:flounce(a,.53+.045*sin(180*a))+V((sin(a),-cos(a),0))*.04,.028,'e4a59e',base,fabric,n,4)
    textile(lace_start,lace_slot)
    # Gold piping, princess seams and velvet side insets.
    for s in (-1,1):
        for k in range(3):
            def seam(u):
                if not k:
                    a=s*profile([(0,.56),(.14,.513),(.29,.464),(.41,.454),(.55,.44),(.8,.441),(1,.51)],u)[0]
                elif k==1:
                    a=(1.27-.1*sin(pi*u)-.48*smooth((u-.29)/.60))*s
                    if s<0:a+=.044*exp(-((u-.72)/.21)**2)
                else:a=(1.66-.27*sin(pi*u))*s
                h0,h1=cut(a)
                return bodypoint(a,h0+(h1-h0)*u,.22)
            tube(sample(lambda u:seam(.016+.984*u),65),lambda u:(.218,.137,.153)[k]*smooth(u/.03),'251129',base,fabric,6)
            tube(sample(lambda u:seam(.003+.997*u)+V((.061*s,-.109,0)),65),
                 lambda u:(.155,.092,.101)[k]*(1-.16*cos(pi*u*3)),'eab16c',base,metal,8)
        def cup(t):
            a=.046+t*1.28
            h=32.43+.32*exp(-((a-.26)/.29)**2)-1.29*exp(-((a-1.09)/.37)**2)
            return bodypoint(a*s,h,.126)
        tube(sample(cup,50),lambda t:.008+.081*sin(pi*t)**.74,'110b1f',base,fabric,6)
        tube(sample(lambda t:cup(t)-Z*.19,50),lambda t:.005+.043*sin(pi*t)**.53,'42375f',base,fabric,5)
    tube(sample(lambda u:bodypoint(0,29.55+17.07*u,.36),44),.175,gold,base,metal)
    # Cross clasps are a pair of mirrored, open filigree knots.
    for h in (32.35,37.05,41.92,46.6):
        p=bodypoint(-.008,h,.35 if h>33 else .54)
        gem(p,(.52,.41,.42),bronze,base,metal,8,4)
        for s in (-1,1):
            for k in (-1,1):
                line=cubic((0,0,0),(s*.52,0,k*.1),(s*.95,0,k*1.31),(s*1.29,0,k*.34),8)
                line+=cubic(line[-1],(s*1.08,0,-k*.1),(s*.65,0,-k*.21),(0,0,0),6)[1:]
                def clasp(q):
                    a=q.x/(11.6 if h<34 else 9.1)
                    return bodypoint(a-.008,h-1.21*q.z,.62+.06*abs(q.x))
                tube([clasp(q) for q in line],.083,gold,base,metal,5)
            gem(clasp(V((s*1.44,0,0))),(.37,.19,.16),gold,base,metal,8,4)
        star(p-Y*.42,.83,base)
        gem(p-Y*.65,(.21,.15,.215),opal,base,jewel,8,5)

def fingers(s,wrist,parent):
    start_vert=len(points)
    start_face=len(faces)
    start_bone=len(bones)
    from mathutils import Matrix
    rot=(Matrix.Rotation(-.417*s,3,'Y') @ Matrix.Rotation(1.14*s,3,'Z'))
    def local(p):return wrist+rot@((V(p)-wrist)*.947)

    # The thumb sits on the radial side of the palm. Hand and finger bones
    # point down their local +Y axis. Flexion travels toward the palm (+Y).
    digit_specs=[
        ('Thumb',-1.89,.18,-2.81,-.39,.30,[2.95,2.48,2.2],.96),
        ('Index',-2.5,.13,-7.91,-.042,.09,[3.34,2.19,1.9],.81),
        ('Middle',-.78,-.13,-8.23,-.018,.106,[3.65,2.41,1.9],.85),
        ('Ring',.93,.08,-8.03,.016,.143,[3.39,2.21,1.9],.79),
        ('Pinky',2.52,.36,-7.27,.088,.18,[2.77,1.85,1.9],.71)]
    # Four openings in one uninterrupted glove surface. Every web shares
    # its three edge vertices with both the palm and the adjoining fingers.
    sockets={}
    fingers_by_x=sorted(digit_specs[1:],key=lambda spec:spec[1]*s)
    spans=[spec[1]*s for spec in fingers_by_x]
    split=[-3.34] + [(a+b)*.5 for a,b in zip(spans,spans[1:])]+[3.34]
    seam={}
    def web(j,k,layer):
        tag=(6*j+k,layer)
        if tag in seam:return seam[tag]
        across=k/6
        x=split[j]*(1-across)+split[j+1]*across
        # The webs sit closer to the wrist than the dorsal knuckles.
        edge=max(0,1-abs(across-.5)*2)
        bulk=sqrt(max(0,1-(x/3.46)**2))
        h=6.59+.28*edge-.48*max(0,x*s/3.34)**3-.11*layer
        y=.11+.28*abs(x/3.4)**2+layer*(.36+.64*bulk+.13*edge)
        shade=mix(glove,'77506b',.21*edge if layer<0 else .04)
        seam[tag]=vert(wrist+V((x,y,-h)),shade,parent)
        return seam[tag]
    for j,spec in enumerate(fingers_by_x):
        sockets[spec[0]]=([web(j,k,-1) for k in range(7)]+[web(j,6,0)]+
                          [web(j,k,1) for k in range(6,-1,-1)]+[web(j,0,0)])
    rim=[seam[j,-1] for j in range(25)]+[seam[24,0]]+[seam[j,1] for j in range(24,-1,-1)]+[seam[0,0]]
    rows=[]
    for h,width,depth,lift in [(-1.7,1.69,1.53,0),(-1.13,1.79,1.61,0),(-.86,1.82,1.61,0),
                               (-.55,1.73,1.53,0),(-.32,1.81,1.64,0),(.06,1.82,1.58,0),
                               (.42,1.81,1.54,0),(.68,1.94,1.51,0),(1.27,2.08,1.5,0),
                               (1.61,2.23,1.46,0),(2.35,2.66,1.47,.04),(3.04,2.95,1.54,.06),
                               (3.72,3.25,1.56,.07),(4.68,3.48,1.53,.09),(5.5,3.51,1.39,.11),(6.07,3.44,1.25,.12)]:
        row=[]
        for j,idx in enumerate(rim):
            a=(j-12)*tau/52
            p=V(points[idx])-wrist
            fx=smooth((h-2.7)/4.18)
            x=width*(sin(a)*(1-fx)+p.x/3.34*fx)
            thenar=exp(-((h-3.96)/1.9)**2)*max(0,-sin(a)*s)**2
            x-=s*.33*thenar
            y=lift-depth*cos(a)
            y+=.37*thenar
            y=y*(1-fx)+p.y*fx
            tension=(.46*cos(a*2+h*1.24)+.32*sin(a*3-.49*h))*exp(-((h+.17)/1.49)**2)
            fold=sin(7*h+1.9*cos(a*2))*exp(-((h-.06)/1.17)**2)
            z=h+.18*tension+.52*fx*(-p.z-6.58)
            x+=.073*fold*sin(a)
            y-=.11*fold*cos(a)
            tendons=max(0,cos(3.84*x+.3*s))**6*max(0,cos(a))*smooth((h-1.3)/4.21)
            y-=tendons*.1
            dye=mix('382941','b788ac',.115*tendons+.094*max(0,fold)+.082*max(0,cos(3*a+.2*h)))
            dye=mix(dye,ink,.62*max(0,-fold)+.22*max(0,-cos(a)))
            row.append(vert(wrist+V((x,y,-z)),dye,parent))
        rows.append(row)
    panel(rows+[rim])
    for label,x,y,z,spread,forward,segments,r in digit_specs:
        start=wrist+V((x*s,y,z))
        axis=V((spread*s,forward,-1)).normalized()
        u=axis.cross(Y).normalized()
        v=u.cross(axis)
        joints=[]
        p=start
        for i,l in enumerate(segments):
            b=bone(label+str(i+1)+suffix(s),p,p+axis*l,joints[-1] if joints else parent)
            joints.append(b)
            p=p+axis*l
        total=sum(segments)
        a1=segments[0];a2=sum(segments[:2])
        thumb=label=='Thumb'
        rows=[] if thumb else [sockets[label]]
        shape=([(-1.39,.54),(-.81,.94)] if thumb else [(-.37,1.01)])+[
            (0,1.04),(.31,1.015),(.76,.974),(1.31,.886),
            (a1-.57,.832),(a1-.22,.896),(a1-.094,.87),(a1,.89),(a1+.17,.896),(a1+.39,.84),
            (a2-.46,.758),(a2-.14,.807),(a2,.79),(a2+.22,.755),
            (total-1.18,.72),(total-.76,.594),(total-.43,.423),(total-.2,.265),(total-.058,.124),(total,.035)]
        for h,rad in shape:
            row=[]
            for j in range(16):
                ang=(j-3)*tau/16
                outer=cos(ang)
                # Allow extra compression on the inside of each knuckle.
                # The extensor side stretches over a tighter bend.
                inside=.5-.5*outer
                main=.76+inside*.72
                mid=.79+inside*.89
                end=.64+inside*.63
                f0=clamp(.5+(h-.13)/(2*main))
                f1=clamp(.5+(h-a1)/(2*mid))
                f2=clamp(.5+(h-a2)/(2*end))
                wt={key:a for key,a in zip((parent,*joints),(1-f0,f0-f1,f1-f2,f2)) if a>0}
                ridge=max(0,outer)
                cuticle=smooth((h-a2-.09)/.99)
                knuckle=exp(-((h-a1)/.3)**2)+.66*exp(-((h-a2)/.27)**2)+.77*exp(-(h/.55)**2)
                nail=.32*cuticle**2+.066*ridge*knuckle
                dx=sin(ang)*(.935-.085*cuticle)
                dy=-outer*(1+.036*knuckle)+.036*cuticle
                taper=.12*sin(3.2*ang)*max(0.,cuticle-.35)
                p=start+h*axis+r*(rad*(u*(dx+taper)+v*dy)-v*nail)
                if thumb and h<1.7:p+=v*(.41*smooth((1.7-h)/1.85))
                if not thumb and h<0:
                    p=p.lerp(V(points[sockets[label][j]]),.29)
                gleam=max(0,cos(ang-.71*s))**7
                dye=mix('392941','9a729e',gleam*(.084+.133*knuckle+.082*cuticle))
                dye=mix(dye,ink,.39*max(0,-outer)+.24*max(0.,sin(11*h-.06*ang))*knuckle)
                if h>total-.16:dye=mix(dye,'7b5170',.16)
                row.append(vert(p,dye,wt))
            rows.append(row)
        panel(rows)
        tip=vert(start+axis*(total+.012)-.32*r*v,plum,joints[-1])
        for i in range(16):
            faces.append((rows[-1][i],tip,rows[-1][(i+1)%16]))
            slots.append(fabric)

    # Lay out the two sides of the palm before turning the hand. The
    # webbing and all five digits share this grain without a texture seam.
    palm_uv.append((start_face,len(faces),start_vert,[(s*(p[0]-wrist.x),wrist.z-p[2]) for p in points[start_vert:]]))
    for i in range(start_vert,len(points)):points[i]=tuple(local(points[i]))
    for name in list(bones)[start_bone:]:
        a,b,p,r=bones[name]
        bones[name]=(local(a),local(b),p,r)
def arm(s):
    suf=suffix(s)
    shoulder=V((12.560*s,0,-19.7))
    elbow=V((19.680*s,-.4,-43.4))
    wrist=V((30.130*s,-.64,-61.8))
    clav=bone('Clavicle'+suf,(2*s,.6,-14),shoulder,base)
    upper=bone('UpperArm'+suf,shoulder,elbow,clav)
    lower=bone('Forearm'+suf,elbow,wrist,upper)
    hand=bone('Hand'+suf,wrist,wrist+V((s*2.65,0,-7.12)),lower)
    direction=(elbow-shoulder).normalized()
    down=(wrist-elbow).normalized()
    h=(elbow-shoulder).length
    length=h+(wrist-elbow).length
    def center(d):return shoulder+direction*d if d<h else elbow+down*(d-h)
    pin_angle=.986 if s<0 else .257
    pin_height=18.81 if s<0 else 18.30
    def offset(a,d,r):
        # A slightly oblique cut exposes the lower side of the cuff.
        if s>0 and d<=20.79:
            d-=(.39*sin(a)+.21+.65*max(0,cos(a-pin_angle))**2)*smooth((d-10.9)/5.87)
        d+=(.84 if s<0 else 1.88)*smooth((d-10.41)/6.2)*smooth((23.43-d)/2.06)
        d+=.64*smooth((d-5.4)/3.2)*smooth((13.94-d)/3.13)
        delta=direction.lerp(down,clamp((d-h+4)/8)).normalized()
        u=delta.cross(Y).normalized()
        v=u.cross(delta)
        # A bias-cut gusset flattens the inner edge of the puff.
        inward=max(0.,-s*sin(a))
        taper=smooth((d-6.2)/2.3)*smooth((21.9-d)/5.4)
        eased=(1.37+0.49*smooth((d-10.7)/3.9))*taper*inward**2
        outward=max(0.,s*sin(a))
        eased-=.38*smooth((d-10.31)/3.9)*smooth((19.6-d)/3.8)*outward**2
        # Follow the elbow on the outside, tapering to the ulnar
        # border below the cuff. Skin and fabric use the same centre.
        if s>0:
            eased+=smooth((d-21)/2.5)*(.24*exp(-((d-25.4)/2.4)**2)-.29*exp(-((d-33.6)/4.1)**2))
        point=center(d)+(u*sin(a)-v*cos(a))*r+u*(s*eased)
        # The cuff relaxes slightly on the inside of the arm.
        point.x+=.41*smooth((d-14)/4.9)*smooth((23.72-d)/2.16) if s>0 else 0
        return point
    def weight(d):
        if d<6:return blend(clav,upper,smooth((d+2.75)/7))
        if d>length-3:return blend(lower,hand,(d-length+3)/5)
        return blend(upper,lower,(d-h+5)/10)
    # Continuous quad rings from the chest to the biceps. Shape the
    # deltoid over the humerus and turn back beneath the armpit.
    rim=sockets[s]
    rows=[rim]
    n=len(rim)
    for k in range(1,15):
        t=k/14
        row=[]
        for j,idx in enumerate(rim):
            a=j*tau/n
            up=max(0,sin(a))
            inside=max(0,-sin(a))
            p=V(points[idx])
            b=offset(s*a,6.15,3.72)
            q=p+V((s*(1.85+2.37*up**2),cos(a)*.75,-.48+inside*1.15))
            r=b-direction*(2.1+4.42*up-.96*inside)
            r.z+=1.91*up**3
            pos=p*(1-t)**3+q*(3*t*(1-t)**2)+r*(3*t*t*(1-t))+b*t**3
            shade=mix(skin,flesh,.21*inside+.16*up**4)
            col=mix(colors[idx],shade,smooth(min(1,t*3.4)))
            w=weights[idx]
            if isinstance(w,str):w={w:1}
            f=smooth(t)
            wt={key:value*(1-f) for key,value in w.items()}
            wt[clav]=wt.get(clav,0)+f*(1-smooth((t-.24)/.75))
            wt[upper]=wt.get(upper,0)+f*smooth((t-.24)/.75)
            row.append(vert(pos,col,wt))
        rows.append(row)
    for d,r in [(6.8,3.71),(8,3.68),(10.67,3.57)]:
        row=[]
        for j in range(n):
            a=s*j*tau/n
            p=offset(a,d,r)
            c=mix(skin,flesh,.74*smooth((d-5.6)/3)+.39*max(0,-s*sin(a))+.19*max(0,s*sin(a))**3)
            row.append(vert(p,c,weight(d)))
        rows.append(row)
    panel(rows,dermis,reverse=s<0)
    # The elastic gathers are sewn down at both ends. Only the loose silk
    # between them lags the upper arm when it changes direction.
    puff=drop('Puff'+suf,center(9.7),5.1,upper)
    # Six panels of gathered silk. The upper surface opens out from a
    # dart in the elastic, turns back along a narrow curved ridge, then
    # gathers again in three small pleats sewn into the lower band.
    # distance, radius, vertical arch, flare, underside, shadow
    gore=[(9.28,3.68,0,0,0,lilac),(9.56,3.91,0,0,0,ivory),(9.86,3.98,0,0,0,lilac),
          (10.04,4.1,0,.12,0,'c8998f'),(10.23,4.22,.07,.25,0,'f6d3c4'),
          (10.48,4.43,.09,.38,0,'ffeae3'),(10.81,4.65,.19,.49,0,'f4d5cf'),
          (11.13,4.86,.27,.55,0,'f4d5ce'),(11.42,5.08,.34,.61,0,'fae1da'),
          (11.84,5.33,.48,.71,0,'fce4dd'),(12.27,5.66,.69,.86,0,'ffede2'),
          (12.74,5.94,.94,.96,0,'fff5f1'),(13.22,6.19,1.28,1,0,'fff5ee'),
          (13.55,6.32,1.61,1,.03,'fff6ee'),(13.67,6.38,1.77,1,.07,'fff8ed'),
          (13.72,6.35,1.82,1,.12,'fffcef'),(13.79,6.2,1.79,.93,.26,'e7bcb0'),
          (13.89,5.96,1.75,.85,.46,'d3a69a'),(14.07,5.66,1.69,.74,.68,'dfb1a5'),
          (14.39,5.38,1.54,.71,.87,'f2cabe'),(14.87,5.18,1.29,.66,.98,'f4d6cc'),
          (15.44,4.95,.96,.56,1,'ffe2d6'),(15.86,4.72,.66,.47,1,'f7d8ce'),
          (16.35,4.5,.43,.41,1,'eed3c7'),(16.69,4.22,.21,.31,.91,'dec3b7'),
          (16.94,3.9,.11,.22,.72,'dab5af'),(17.09,3.63,.05,.09,.37,'c48583'),
          (17.21,3.32,0,0,0,navy),(17.35,3.47,0,0,0,blue),
          (17.82,3.57,0,0,0,'281e45'),(18.72,3.64,0,0,0,'372857'),
          (20.16,3.69,0,0,0,'2b1f48'),(20.44,3.71,0,0,0,'24183a'),
          (20.56,3.67,0,0,0,rose),(20.79,3.41,0,0,0,ink)]
    # Use the same rows for the texture and the folded shape. The attached
    # velvet band beyond the final seam gets the neutral part of the texture.
    sleeve_distances[:]=[row[0] for row in gore if row[0]<=17.21]
    rows=[]
    def silk_gore(d,r,arch,flare,tuck,dye,a):
        # Keep the angular coordinates of a sewn panel fixed. A fold varies
        # the radius of the cloth, never the order of its longitudinal seams.
        if d<10 or d>=17.21:
            p=offset(a,d,r)
            c=dye
            wt=weight(d)
        else:
            # A broad bias-cut ridge goes around each of six gathered panels.
            # Ease the lip towards the cuff while keeping both bindings fixed.
            span=clamp((d-9.86)/(13.72-9.86))
            under=clamp((d-13.72)/(17.21-13.72))
            angle=float(pleats.bias(a,s))
            u=(angle+pi)%tau/pi-1
            valley=(1-(cos(.5*angle)**2)**.79)**.70
            reach=(.73 if s<0 else .29)+1.55*valley+.23*cos(3*a-.44)
            axis=d+reach*span*(1-under)
            # Diagonal ridges fan from a short dart under the top binding.
            def crease(v,w):
                return exp(-((u-v)/w)**2)+exp(-((u-v+2)/w)**2)+exp(-((u-v-2)/w)**2)
            dart=.065+.76*span
            trench=crease(dart,.135)+crease(-dart,.13)
            raised=crease(dart-.18,.16)+crease(-dart+.16,.16)
            fan=.59-.47*under
            gather=crease(fan,.16)+crease(-fan,.18)
            hollow=crease(1,.18)
            fold=(.10*raised-.27*trench)*(1-tuck)-.35*hollow
            fold+=tuck*(.12*cos(3*angle+.25)-.39*gather)
            rnd=(.88 if s<0 else .22)*max(0,s*sin(a))**4
            p=offset(a,axis,r+flare*(.25+fold+rnd-.54*tuck*(1-under)))
            tied=smooth((axis-9.86)/2.9)*smooth((17.21-axis)/2.75)
            wt=blend(upper,puff,tied)
            c=mix('fffcf1','fff5ef',.51*flare)
            c=mix(c,'e5b8b5',.23*flare*hollow)
            c=mix(c,'e9c0c0',.25*tuck)
            c=mix(c,'b6756c',.58*exp(-((d-10.15)/.39)**2))
            c=mix(c,'b47870',.49*exp(-((d-17.12)/.39)**2))
        if d>17.21:
            c=mix(dye,'594366',.32*(.5+.5*sin(6*a)))
            c=mix(c,'180d28',.32*max(0,sin(a*3)))
            c=mix(c,'8f6d94',.11*max(0,cos(a*8-.31*d))**4)
            c=mix(c,'080420',.79*exp(-((d-17.47)/.39)**2))
        return p,c,wt
    for d,r,arch,flare,tuck,dye in gore:
        row=[]
        for j in range(192):
            p,c,wt=silk_gore(d,r,arch,flare,tuck,dye,j*tau/192)
            row.append(vert(p,c,wt))
        rows.append(row)
    panel(rows,silk_slot)
    rows=[]
    # Spread the elbow rotation across the exposed skin and the folded
    # glove. A narrow transition crushes the cloth when the wrist rises.
    def elbow_weight(d):
        if s>0 or d>length-3:return weight(d)
        return blend(upper,lower,.5+(d-h)/12.8)
    for d,r,c in [(18.5,3.18,flesh),(20.49,3.03,'dc8c82'),(21.46,2.93,skin),(22.37,2.77,skin),(24.18,2.5,skin),(25.6,2.44,skin)]:
        if s>0:r-=0.19*smooth((d-22)/3)
        rows.append([vert(offset(i*tau/24,d,r),c,elbow_weight(d)) for i in range(24)])
    panel(rows,dermis)
    rows=[]
    distances=[]
    for d,r,c in [(24.65,2.58,ink),(24.79,2.77,plum),(25.11,2.81,glove),(25.42,2.8,glove),
                  (25.64,2.63,ink),(25.81,2.83,plum),(26.05,2.96,glove),(26.44,2.84,glove),
                  (26.68,2.65,ink),(26.86,2.83,glove),(27.05,2.99,glove),
                  (27.41,2.87,glove),(28.14,2.9,glove),(30.15,2.87,glove),(33.04,2.68,glove),
                  (36,2.29,glove),(39,1.93,glove),(41.42,1.67,glove),(42.65,1.62,plum),(43.1,1.69,ink),
                  (43.34,1.67,glove),(44.18,1.71,glove),(length+.23,1.69,glove)]:
        row=[]
        distances.append(d)
        for j in range(28):
            a=j*tau/28
            # Keep the folded hem together through a bent elbow. A shared
            # bias carries the fold across the arm, fading out after the welt.
            reach=smooth((32-d)/5.)
            band=smooth((29-d)/2.)
            shift=(.26*sin(a*s+.53)+.09*cos(2*a+.55*(d-26)))*exp(-((d-26.1)/2.1)**2)
            bias=(-.95 if s<0 else .79)*reach
            apex=(.087 if s<0 else -.158)*band
            depth=-.078*exp(-((d-35)/6)**2) if s<0 else -0.322*exp(-((d-31)/5)**2)
            p=offset(a,d+shift+bias+((-.21 if s<0 else -.19)*sin(a))*reach,r+apex+depth+shift*.096+.06*sin(3*d-2*a)*exp(-((d-43)/1.16)**2))
            dye=mix('443250','975a80',.056*max(0,cos(a-.14*s))**5)
            dye=mix(dye,'ec99a6',.145*max(0,cos(a-s*1.28))**24*(.61+.39*cos(.46*d)))
            dye=mix(dye,'211533',.34*max(0,cos(a+s*.86))**6)
            row.append(vert(p,dye,elbow_weight(d+bias)))
        rows.append(row)
    glove_uv.append((len(faces),distances,s))
    panel(rows)
    for d,r,w in [(9.56,3.94,.075),(17.35,3.56,.105),(20.39,3.74,.115),(44.36,1.848,.068),(45.25,1.83,.085)]:
        orbit(lambda a:offset(a,d,r),w,gold,weight(d),metal,30)
    def edge(a,f):
        arc=(.5+.5*cos(12*a))**.49
        return offset(a,9.78-f*(1.36+1.07*arc),3.96+f*(.88+.28*arc+.15*sin(24*a))*(1.-.61*max(0.,-s*sin(a))**2))
    lace_start=len(faces)
    guipure(edge,12,upper)
    textile(lace_start,lace_slot)
    orbit(lambda a:offset(a,9.62,4.11),.115,ivory,upper,fabric,72)
    for d,r,sz in [(9.42,4.19,.84),(pin_height,3.68,1.65 if s<0 else 1.37),(45.04,1.856,1.49 if s<0 else 1.08)]:
        a=(.907 if d<15 else pin_angle if d<22 else 0.875 if s<0 else 1.43)*s
        z=-direction if d<22 else -down
        x=((-z).cross(Y).normalized()*cos(a)+sin(a)*Y).normalized()
        p=offset(a,d,r+.24)
        if d>40:
            # Tilt the bezel slightly inward on the strap.
            x=(x*.94+x.cross(z)*(s*.34)).normalized()
        star(p,sz,weight(d),0,(x,z))
        gem(p+x.cross(z)*.32,(.27,.24,.29),'fff1aa' if d>40 else opal if d>15 else rose,weight(d),jewel,8,5)
        if d>40:
            orbit(lambda a:p+x.cross(z)*.067+.62*(x*cos(a)+z*sin(a)),.05,'ffe2a4',weight(d),metal,26)
            for j in (-1,1):
                for i in range(6):
                    gem(offset(a+j*(.39+i*.136),d-.53,1.835),(.117,.102,.094),gold,weight(d),metal,6,4)
    # A narrow figured tape covers the top row of gathers.
    orbit(lambda a:offset(a,9.92,4.09),.056,'ca8a7b',upper,fabric,80,5)
    tube(sample(lambda u:offset((.48+.86*u)*s,9.62,4.26),27),.094,'ea9b48',upper,metal,5)
    for side in (-1,1):
        a=(.91+.26*side)*s
        p=offset(a,9.56,4.32)
        gem(p,(.205,.216,.178),'9b322c',upper,jewel,10,5)
    # Scrolled gold cord stitched into the velvet cuff. A tapered
    # acanthus curl turns into the tiny paired leaves at the hub.
    a0=(.985 if s<0 else pin_angle)*s
    def scroll(u,v):return offset(a0+u*s,18.85+v,3.813)
    def curled(t):
        return .872+.338*(1-.73*t)*cos(t*7.75+1.32),.09+.922*(1-.7*t)*sin(t*7.75+1.32)
    for k in (-1,1):
        def vine(t):
            u,v=curled(t)
            return scroll(k*u,v)
        tube(sample(vine,36),lambda t:.054+.016*sin(4*t),gold,upper,metal,5)
        def inner(t):
            return scroll(k*(.386+.43*t),.26+.493*sin(pi*t))
        tube(sample(inner,15),lambda t:.032+.023*sin(pi*t),gold,upper,metal,5)
        star(scroll(k*.421,.106),.319,upper,col='ffed98')
        tube(sample(lambda t:scroll(k*(.32+.56*t),.52+.39*sin(pi*t)),16),.047,gold,upper,metal,5)
        for j in (-1,1):
            def twig(t):
                return scroll(k*(.366+.219*t),.07+j*(.245*t+.23*sin(pi*t)))
            tube(sample(twig,12),lambda t:.036+.072*sin(pi*t),gold,upper,metal,4)
        for m in (1,-1):
            def curl(t):
                return scroll(k*(.92+.29*t+.09*cos(7*t)),m*(.66+.36*sin(7*t)))
            tube(sample(curl,18),.044,gold,upper,metal,4)
            gem(curl(1),(.094,)*3,light,upper,metal,6,3)
        gem(scroll(k*.42,.02),(.148,)*3,gold,upper,metal,8,4)
    for d in (17.63,20.19):
        orbit(lambda a:offset(a,d,3.718 if d>19 else 3.645),.045,'eab566',upper,metal,60,4)
    def aureole(t):return offset(a0+.325*sin(t),(18.8 if s<0 else pin_height)+(.91 if s>0 else 1.02)*cos(t),3.979)
    orbit(aureole,.053,'cb8f48',upper,metal,40,5)
    # A second loop of gimp makes the smaller points, with a pearl
    # sitting at the intersection of the crystal's rays.
    for side in (-1,1):
        def petal(t):
            x=(.074+.21*t)*side
            return offset(a0+x,(18.8 if s<0 else pin_height)+(.83 if s<0 else .81)*sin(pi*t),4.046)
        tube(sample(petal,14),.041,'ffe1a3',upper,metal,5)
        def endleaf(t):
            return scroll((1.52+.26*t)*side,.62*cos(t*5.21))
        tube(sample(endleaf,17),lambda t:.011+.079*sin(pi*t),gold,upper,metal,5)
    for i in range(6):
        a=(1.77+i*.08)
        gem(scroll(-a,.81+.078*sin(7*a)),(.074,)*3,'f8da9c',upper,metal,6,3)
    ribbon_start=len(faces)
    # Real open bow loops. Twist the cut ribbon a quarter-turn as it
    # doubles back toward the knot, leaving the underside in shadow.
    # The far bow wraps around the outside of the cuff. Both hanging
    # joints start on the knot so the tails stay attached as the arm turns.
    p=offset((1.45 if s<0 else 1.969)*s,20.69 if s>0 else 20.23,4.12)+Y*.27
    for j in (-1,1):
        def wing(u,v):
            a=tau*u
            reach=(.5-.5*cos(a))**.7
            roll=.37+.83*reach
            radius=(3.16 if s<0 else 4.04) if j>0 else 1.88
            twist=v*(.44+.28*reach)*(1.23 if j<0 else 1)
            depth=(.36 if j>0 else -2.08)*reach
            return p+V((s*j*(radius*reach-.18*twist*cos(a)-.19*v*v),
                        -.84-.21*reach-.15*cos(a)+twist+depth,
                        -.17-(1.98 if s<0 else 1.20)*reach-(.98 if j>0 else .64)*sin(a)*roll-.56*v*cos(.58*a)-.22*v*v*reach))
        rows=[]
        for i in range(25):
            u=i/24
            c=mix('430821','a52449',.31-.45*sin(tau*u+.12))
            row=[]
            for v in (-1,-.84,-.53,-.13,.34,.76,1):
                tint=mix(c,'f66b88',.25*max(0,-sin(tau*u+.16))**8+.12*abs(v)**4)
                tint=mix(tint,'ed5476',.29*exp(-((v-.71+.12*sin(8*u))/.22)**2))
                tint=mix(tint,'310416',.83*exp(-((u-.11-.076*v)/.064)**2))
                row.append(vert(wing(u,v),tint,upper))
            rows.append(row)
        panel(rows,wrap=False,reverse=s*j<0)
        for v in (-1,1):tube(sample(lambda u:wing(u,v),24),.034,'a32445',upper,fabric,4)
    gem(p-Y*1.21,(.46,.54,.72),'7f1238',upper,fabric,16,8,edge='410627')
    for j in (-1,1):
        def ribbon(u,v):
            breadth=.235+.353*u
            return p+V((s*(((3.78 if s>0 else 3.25)+((0.6 if s>0 else 1.56) if j<0 else -.24))*u+j*(.24+1.83*u)+.17+.41*sin(pi*u)+breadth*v),
                        -.55-.34*sin(5*u)-.17*j+.08*v*v+.23*sin(pi*u)*v-.48*smooth(u/.47),
                        -u*((7.06 if s>0 else 8.04)+.64*j)+.55*v*u))
        ribbon_bone=drop(('CuffInner' if j<0 else 'CuffOuter')+suf,ribbon(0,0),7.78+1.52*j,upper)
        def follow(t):return blend(upper,ribbon_bone,smooth(t/.63))
        panel([[vert(ribbon(i/16,v),mix(rose,wine,.25+.14*v+.26*sin(i*.45)),follow(i/16))
                for v in (-1,-.58,0,.61,1)] for i in range(17)],wrap=False,reverse=s<0)
        tube(sample(lambda u:ribbon(u,1),16),.038,pink,follow,fabric,4)
    textile(ribbon_start,satin_slot)
    fingers(s,wrist,hand)

def rosette(center,size,axis,w,streamers=True,cravat=False):
    origin=V(center)
    x,z=axis
    normal=x.cross(z).normalized()
    def local(i,j,k):return origin+size*(x*i+z*j+normal*k)
    for s in (-1,1):
        def wing(u,v,back=0):
            loop=sin(pi*(.075+.925*u))
            if cravat:
                width=.8+u*(1.09+.07*s)
                fold=.29*sin(5*v+.81*u)-.07*cos(10*v+u)
                dx=.43+u*(4.29-.16*s-.45*v*v-.079*s*v)
                return local(s*dx-(.43 if s>0 else -.36)*u+(-.82 if s<0 else -.28)*v*u,v*width-(.62+.30*s)*u,
                             .33+(1.32 if s>0 else .08)*u+loop*(.98-1.86*back)+fold*(1-.92*u**3)-.12*v*v+.09*sin(4*v+2*u))
            fold=.32*sin(pi*v+.51+.3*u)*(.99-.47*u)
            dx=.28+u*(4.1-.41*v*v+.21*v)
            return local(s*dx,v*(.45+.98*u)+.37*sin(u*pi)-.58*u*u+.58*u*(1-u)*v,
                         .44+loop*(1.01-back*1.51)+fold-.34*v*v-.22*u*u+.34*sin(2*pi*v+.58*u)*sin(pi*u))
        for back in (0,1):
            rows=[]
            for j in range(12):
                u=sin(pi*.5*j/11)
                row=[]
                for i in range(17):
                    v=i/8-1
                    sheen=.36+.45*cos(v*pi*1.64-.15)-.21*cos(5*u)
                    c=mix('450b26','b82b53',sheen)
                    c=mix(c,'f56082',.4*exp(-((v-.65+.11*sin(4.1*u))/.22)**2))
                    c=mix(c,'32091d',.67*exp(-((v+.07+.18*sin(3*u))/.17)**2))
                    c=mix(c,'fc8490',.22*exp(-((v+.49+.11*sin(5*u))/.14)**2))
                    if cravat:
                        crease=exp(-((v-.19+.33*u)/.18)**2)
                        c=mix('4e0c27','c52a54',.42-.39*cos(5*v+u))
                        c=mix(c,'2a0919',.72*crease+.41*(1-u))
                        c=mix(c,'e85689',.38*exp(-((v-.55+.34*u)/.13)**2)*sin(pi*u))
                        c=mix(c,'2a0919',.79*exp(-((v+.24+.6*u)/.17)**2))
                        c=mix(c,'410f25',.55*exp(-((1-u)/.13)**2))
                        c=mix(c,'fa689a',.44*exp(-((v-.16+.25*u)/.11)**2)*sin(pi*u))
                        c=mix(c,'340a20',.88*exp(-((v+.22+.62*u)/.15)**2))
                        c=mix(c,'f87590',.26*exp(-((u-.84+.094*sin(pi*v))/.081)**2))
                    if cravat:
                        c=tuple(x*(.76+.34*max(0,v)) for x in c)
                    row.append(vert(wing(u,v,back),wine if back else c,w))
                rows.append(row)
            panel(rows,wrap=False,reverse=(s<0)!=bool(back))
        for v in (-1,1):
            tube(sample(lambda u:wing(u,v),12),.044*size,'eb5678',w,fabric,4)
        tube(sample(lambda v:wing(1,2*v-1),16),.036*size,pink,w,fabric,4)
        if streamers:
            def tail(u,v):
                return local(s*(.39+2.51*u+.69*sin(4*u)+v*(.51+.63*u)),
                             -u*11.76-.72*v*u,.09+6.04*u+.41*sin(tau*u)+.43*v*v)
            rows=[]
            for j in range(13):
                u=j/12
                rows.append([vert(tail(u,v),mix(rose,wine,.25+.32*v),w) for v in (-1,-.65,0,.65,1)])
            panel(rows,wrap=False,reverse=s<0)
            for v in (-1,1):tube(sample(lambda u:tail(u,v),12),.055*size,pink,w,fabric,4)
    gem(origin+normal*.34*size,(.97*size,.66*size,.99*size),rose,w,fabric,12,7,(x,-normal,z),wine)

def compass():
    # The mounting is tipped forwards at the bottom to clear the jabot.
    # All eight points are mitred from two contrasting plates of gold.
    x=V((1,.08,-.072)).normalized()
    z=V((.05,.586,.836))
    n=x.cross(z).normalized()
    z=n.cross(x)
    hub=V((-2.30,-9.44,-15.19))
    # The clasp runs into the velvet knot, behind the domed bezel.
    tube([hub+n*.21,hub-n*.42,V((-1.56,-7.32,-15.77))],.393,'925020',base,metal,10)
    def circle(a):
        return x*sin(a)+z*cos(a)
    orbit(lambda a:hub+2.14*circle(a),.097,'bd693a',base,metal,88,8)
    orbit(lambda a:hub+.093*n+2.105*circle(a),.042,'ffeca8',base,metal,88,5)
    for j in range(8):
        a=j*tau/8
        r=circle(a)
        tangent=circle(a+pi/2)
        blade=3.34 if not j%2 else 2.66
        wide=.37 if not j%2 else .135
        tip=hub+r*blade+n*.24
        spine=hub+r*.89+n*.41
        edge=hub+r*.71+n*.16
        for side in (-1,1):
            v=edge+tangent*wide*side
            faces.append(tuple(vert(p,c,base) for p,c in [
                (spine,'cf9140'),(tip,'ffd499'),(v.lerp(tip,.089),'762314' if side==-1 else 'b97133'),(edge,'994022')]))
            slots.append(metal)
            tube((v,tip),lambda u:.054-.029*u,'eab065',base,metal,5)
        tube((tip,spine),lambda u:.017+.043*u,'fff6c4',base,metal,5)
    # A gold bezel frames the domed, blue-green cabochon. The glints are
    # separate facets so that they also read under the live toon shader.
    ring=hub+n*.43
    gem(ring,(1.06,.39,1.05),'cc8233',base,metal,24,8,(x,-n,z))
    orbit(lambda a:ring+.21*n+.923*circle(a),.122,'ffdf87',base,metal,64,7)
    rows=[]
    for h,r,c in [(.22,.88,'1678a5'),(.34,.806,'079eba'),(.42,.696,'1ac4de'),(.51,.415,'07bded'),(.55,.008,'54d7ff')]:
        row=[]
        for j in range(24):
            a=tau*j/24
            tint=mix(c,'103987',.71*max(0,cos(a+.65)))
            tint=mix(tint,'6ef5fb',.52*max(0,-cos(a-.74))**4)
            row.append(vert(ring+h*n+r*circle(a),tint,base))
        rows.append(row)
    panel(rows,jewel,reverse=True)
    tube(cubic(ring+x*(-.6)+n*.44+z*.27,ring-x*.32+n*.55+z*.07,ring+x*.26+n*.55-z*.14,ring+x*.58+n*.44-z*.33),
         .029,'a9fcff',base,jewel,5)
    for u,v,h,r in [(.29,.45,.504,.264),(.45,.19,.512,.111),(-.46,-.27,.484,.075)]:
        gem(ring+u*x+v*z+h*n,(r,.065,r),'fcffff',base,jewel,12,6,(x,-n,z))

def cravat():
    def collar(a,v):
        h=12.17+2.111*v+.67*max(0,cos(a))**2+.17*sin(a)
        p=bodypoint(a,h,.593+.082*sin(2*pi*v))
        p.x=sin(a)*(3.91+.11*v+.74*v*v-.103*sin(a))
        p.y-=.119*cos(a)
        return p
    panel([[vert(collar(i*tau/80,v),mix(c,'584373',.34*max(0,sin(11*i*tau/80+v))**7),base)
            for i in range(80)] for v,c in [(0,ink),(.11,navy),(.57,'181327'),(.64,ink),(.66,wine),(.92,'85253c'),(1,wine)]])
    for v in (.648,1):orbit(lambda a:collar(a,v),.065,'e8a561',base,metal,72)
    orbit(lambda a:collar(a,0),.053,'3b2d55',base,fabric,72)
    origin=V((-1.46,-6.29,-16.27))
    gem((0,-4.24,-14.54),(2.55,1.45,1.54),wine,base,fabric)
    gem((-1.52,-6.61,-16.47),(.81,1.54,1.05),'4b0b21',base,fabric)
    rosette(origin,1.145,(X-.239*Z,Z+.239*X),base,False,True)
    # Continuous silk jabot, gathered and pleated into one brooch.
    for s in (-1,1):bone('Bow'+suffix(s),(0,-5.2,-15),(0,-5.2,-20),base)
    # Trace the continuous rolled hem in three dimensions, turning each
    # lobe of satin back into the shadow of the preceding fold.
    hem=[
        (-8.713, -9.85, -21.257), (-8.565, -11.69, -20.688), (-8.235, -13.33, -20.526),
        (-6.931, -14.78, -20.858), (-5.033, -15.5, -20.62), (-3.52, -15.06, -20.91),
        (-3.78, -13.59, -21.59), (-4.28, -12.21, -22.39), (-4.17, -12.61, -23.09),
        (-3.74, -14.57, -23.14), (-2.441, -16.32, -22.262), (-0.86, -15.94, -22.38),
        (0.11, -14.7, -22.91), (-0.23, -13.45, -23.67), (-0.57, -13.21, -24.95),
        (0.22, -14.43, -25.16), (2.41, -14.92, -23.9), (3.31, -14.45, -23.52),
        (2.74, -13.2, -22.78), (3.13, -12.81, -21.88), (4.72, -12.83, -20.66),
        (6.19, -12.21, -20.63), (6.18, -12.06, -22.11), (6.77, -11.78, -22.79),
    ]
    def fold(u,v):
        a=v*(len(hem)-1)
        i=min(int(a),len(hem)-2)
        t=a-i
        p,q,r,s=[V(hem[min(len(hem)-1,max(0,i+j))]) for j in (-1,0,1,2)]
        tip=q+.5*t*(r-p+t*(2*p-5*q+4*r-s+t*(-p+3*q-3*r+s)))
        root=V((.8*v-1.79,-7.52,-15.63))
        return root.lerp(tip,u)-X*(.77*u+.97*sin(pi*u)*(1-v)**3)+V((.11+.06*(2*v-1),-.41+.02*sin(25*v+.6*u),.29))*sin(pi*u)
    def weight(v):return blend('Bow.R','Bow.L',smooth((v-.27)/.46))
    rows=[]
    for j in range(31):
        u=j/30
        row=[]
        for i in range(185):
            v=i/184
            # Long creases start in the pinch at the knot. Flatter,
            # wider satin highlights pick out each rolled edge.
            t=v*23
            bands=[(2.52,2.34),(4.51,.82),(10.58,1.33),(16.09,1.17),(20.16,1.36)]
            crest=sum(exp(-((t-c+.31*(1-u))/d)**2) for c,d in bands)
            valley=sum(exp(-((t-c)/1.26)**2) for c in [6.78,13.61,18.01,22.92])
            lift=clamp(.19+.48*crest-.42*valley-.22*cos(pi*u))
            dye=mix('340a20','be3359',lift)
            dye=mix(dye,'471028',.89*valley)
            for crease in (.65,3.54,8.89,11.02,15.61,16.97,18.3,20.08):
                line=t-crease-(1.31 if crease<10 else -.67)*(1-u)
                pinch=exp(-(line/.39)**2)*exp(-((u-.39)/.29)**2)
                ridge=exp(-((line-.46)/.19)**2)*exp(-((u-.43)/.22)**2)
                dye=mix(dye,'24071a',.87*pinch)
                dye=mix(dye,'f35685',.47*ridge)
            velvet=.12*exp(-((u-.91-.025*sin(2*t))/.09)**2)
            gleam=.37*exp(-((u-.86-.121*sin(1.41*t))/.16)**2)*max(0,sin(1.78*t))**2
            dye=mix(dye,'ec6990',(velvet+gleam)*crest)
            shade=exp(-((t-3.4-.38*u)/.63)**2)*exp(-((u-.54)/.34)**2)
            dye=mix(dye,'4a112b',.81*shade)
            dye=mix(dye,'2f0a1e',.72*sum(exp(-((t-c-.63*u)/.29)**2) for c in (1.02,8.03,14.66,18.01)))
            dye=mix(dye,'ff6891',.38*exp(-((u-.54+.121*cos(3.62*t))/.061)**2)*shade)
            dye=mix(dye,'321025',.74*exp(-((t-3.65+.88*u)/.136)**2)*exp(-((u-.56)/.19)**2))
            dye=mix(dye,'f66991',.28*exp(-((t-15.88+.54*u)/.24)**2))
            dye=mix(dye,'4f1331',.86*sum(exp(-((t-c)/.91)**2) for c in (6.01,12.8,22.29)))

            sharp=exp(-((u-.54)/.32)**2)
            # Narrow returns at the gathering seam
            for crease in [1.4,3.4,5.76,9.65,12.2,15.62,17.6,19.75,21.8]:
                k=t-crease-(1 if crease<9 else -.81)*(.67-u)
                dye=mix(dye,'35061e',.89*exp(-(k/.32)**2)*sharp)
                dye=mix(dye,'fe4b7f',.74*exp(-((k-.43)/.19)**2)*sharp)
            dye=mix(dye,'500920',.56*exp(-((u-.28)/.185)**2))
            dye=mix(dye,'2b0817',.46*exp(-((t-16.81+.81*u)/.33)**2))
            dye=mix(dye,'41081a',.39*exp(-((t-10.65-.7*u)/.54)**2))
            dye=mix(dye,'8b193b',.37*exp(-((t-2.7)/1.26)**2)*sharp)
            dye=mix(dye,'e5436a',.32*exp(-((u-.94)/.115)**2)*crest)
            satin_light=.76-.39*exp(-((u-.46)/.41)**2)-.28*exp(-((t-16.96)/1.34)**2)
            satin_light+=.22*max(0,cos(13.85*v-2.61))**6
            satin_light-=.19*exp(-((t-10.6-.35*u)/.24)**2)*sharp
            lift=1.19+.13*exp(-((t-10.4)/.69)**2)
            dye=tuple(k*satin_light*(lift if i==0 else .83 if i==1 else 1.03) for i,k in enumerate(dye))
            row.append(vert(fold(u,v),dye,weight(v)))
        rows.append(row)
    panel(rows,wrap=False)
    tube(sample(lambda v:fold(1,v),184),lambda v:(.107+.036*sin(24*v))*(1-.79*sum(exp(-((v*23-a)/1.08)**2) for a in (6.49,13.21,18.47,22.72))),'ffcd70',weight,metal)
    tube(sample(lambda v:fold(.983,v)-.036*Y,184),.035,'f06a87',weight,fabric,4)
    for v in (0,1):tube(sample(lambda u:fold(u,v),16),.047,wine,weight(v),fabric,5)
    # Short backing layer visible below the rolled edge.
    centre=fold(1,13/23)+V((.24,.26,-.13))
    rows=[]
    for i in range(11):
        u=i/10
        row=[]
        for v in (-1,-.5,0,.5,1):
            p=centre+V((v*(.92-.76*u)+u*.97+.11*sin(pi*u),.91+.08*cos(v*pi)-1.49*u,.77-3.69*u+.09*v*v+.15*v*u))
            row.append(vert(p,mix('40051c','ba2b4f',.46+.32*v-.21*u),weight(13/23)))
        rows.append(row)
    panel(rows,wrap=False)
    tube([V(points[row[-1]]) for row in rows],.069,'e69c5b',weight(13/23),metal,4)
    compass()

def drape(a,u,k=0):
    # Cut each layer on a different bias. Flare and pleat amplitude increase
    # toward the hem. Its wave lifts the chiffon clear of the next flounce.
    phase=a*14+.64*sin(4*a)+.32*cos(7*a)+.23
    amp=cos(phase+.23*k*sin(a*5)+.26*k)
    h0=cut(a)[1] if abs(sin(a))>.154 else 53.24
    hem=63.97-2.34*amp+1.11*cos(7*a)+.69*sin(4*a)+[0,4.07+.82*amp,8.91+1.79*amp-1.09*cos(7*a)+.78*sin(28*a)][k]
    # Pin the upper satin into asymmetrical lifts. A broad left tuck
    # exposes the lining and breaks the repetitive vertical flounce.
    lift=2.05+.66*cos(a*4+1.32)+.78*sin(a*7)+1.35*cos(a*5+.95)
    hem-=lift*[1,.71,.11][k]
    # The front-left pick-up drapes over a wine-coloured lining.
    # The open side of the bell is wider than its hidden return.
    theta=atan2(sin(a),cos(a))
    flare=exp(-((theta+.619)/.138)**2)
    crest=exp(-((theta+.425)/.119)**2)
    hem+=(-2.51*flare+.97*crest-.91*exp(-((theta+.28)/.134)**2))*[1,.74,.07][k]
    hem-=2.3*exp(-((theta-.95)/.41)**2)*[1,.75,.12][k]
    # Shape the return of the front bells, then tuck the side flares
    # clear of the gloves. The lower bias layer has a longer lip.
    left=exp(-((theta+1.91)/.48)**4)
    right=exp(-((theta-1.11)/.53)**4)
    hem+=(-.8*left-1.3*right+.85*exp(-((theta+.9)/.32)**2)+.87*flare+.51*crest)*[1,.93,.67][k]
    p=bodypoint(a,h0,-.15-.42*k)
    width=23.14+3.55*amp-1.52*k+.72*k*sin(28*a)
    width-=(3.46*left+2.19*right)*[1,.74,.3][k]
    # The petticoat fans out toward the sides and supports the skirt.
    width+=[-1.16,3.18,3.11][k]*sin(a)**4+.81*exp(-((theta-1.55)/.45)**2)
    hem+=[.49,1.25,1.05][k]*sin(a)**4
    width+=.63*exp(-((theta+.52)/.23)**2)
    twist=.014*sin(phase)*u+.026*sin(4*a)*u+.063*sin(phase)*u**2+.022*k*sin(phase*1.5)*u**3
    twist+=u*u*(.071-.062*sin(a*3+.93))*[1,.45,.09][k]
    twist-=u**2*.151*flare*[1,.71,.12][k]
    twist-=u*u*(.095*exp(-((theta-.385)/.44)**2)+.034*exp(-((theta+.8)/.46)**2))*[1,.91,.59][k]
    # Draw up selected folds in the outer bias tapes. The middle
    # flounce is gathered independently so its lip slips into view
    # below the higher bells. Hold the waistband and chain anchors.
    if k<2:
        control=outer_tucks if k==0 else middle_tucks
        flare,raise_by,roll=profile(control,theta)
        sweep=smooth((u-.61)/.39)*(1-smooth((theta-.56)/.37))
        width+=sweep*flare
        hem-=sweep*raise_by
        twist+=sweep*roll
    # The lining takes less twist than the open outer flounces.
    # Ease it out before adjacent rows turn across one another.
    if k==2:twist*=1-.68*smooth((u-.46)/.46)
    q=V((width*sin(a+twist),.65-.752*width*cos(a+twist),-hem))
    bulge=sin(pi*u)*(1.42+.88*amp)
    inset=clamp(1-abs(atan2(sin(a),cos(a)))/.135) if k==0 else 0
    fold=p.lerp(q,u)+V((bulge*sin(a),-bulge*cos(a)-1.22*inset*u,-.58*sin(pi*u)-1.06*u*inset))
    fold.x-=(2.32 if fold.x>0 else -1.32)*smooth((abs(fold.x)-16)/8)*exp(-((fold.z+55)/6.9)**4)
    # Leave a pocket beside each wrist, including the rolled lining.
    inset=1.77*exp(-((theta-1.32)/.35)**4)+.42*exp(-((theta+1.94)/.35)**4)
    # Leave the petticoat full around the knee during a step.
    if k==2:inset*=1-smooth((-fold.z-59)/4)
    fold.x-=inset*(1 if fold.x>0 else -1)*smooth((abs(fold.x)-11)/7)
    if k==2:
        # Gather the lower corners of the lining with the fold, tapering
        # the bias cut to a shallow arc at the centre of the skirt.
        corner=smooth((abs(fold.x)-16)/10)
        rim=smooth((u-.62)/.38)
        reach=-fold.y+5.4*smooth((fold.y+21.35)/9.9) if fold.y<0 else fold.y
        sweep=smooth((reach-12.7)/5.9)*smooth((abs(fold.x)+1.2)/6.6)
        fold.z+=rim*(3.82*corner*(1-.47*smooth((abs(fold.y)-5)/7))-0.35*exp(-(fold.x/7.5)**4)+3.4*sweep)
        fold.x-=rim*1.24*corner*(1 if fold.x>0 else -1)
    return fold

# Pinned fold at angle, extra radius, lift, and bias around the waist.
outer_tucks=[
    (-2.16,0,0,0),(-1.84,-.34,.66,-.04),(-1.54,-.42,1.26,-.04),
    (-1.415,.09,.27,-.02),(-1.273,-1.63,1.29,-.057),
    (-1.153,1.32,.72,.021),(-1.06,1.21,.26,.023),
    (-.998,-.33,-.45,.101),(-.934,-.12,-.91,.022),
    (-.833,.16,-.12,.054),(-.72,.1,.28,.09),
    (-.625,.18,1.15,-.02),(-.422,.23,-.08,-.011),
    (-.303,.44,.68,-.028),(-.231,.26,.39,-.073),
    (-.149,.13,-1.24,-.073),(-.061,.11,-.91,-.026),
    (.067,-.41,1.15,-.042),(.151,.62,1.37,-.002),
    (.26,.22,1.02,-.035),(.42,.16,-.45,-.013),
    (.54,.22,-.12,-.12),(.677,.38,1.39,-.08),
    (.83,.32,1.17,.043),(.981,-.78,1.04,.065),
    (1.14,-.39,0,.07),(1.47,0,0,0)]
middle_tucks=[
    (-2.02,0,0,0),(-1.8,-.35,2.1,.016),(-1.72,.22,2.05,.014),(-1.56,-.37,1.05,.036),(-1.4,-.36,.72,.031),
    (-.74,0,0,0),(-.47,-.81,1.34,.045),(-.37,-.76,.31,.019),
    (-.236,-.42,.13,-.097),(-.127,.13,-.63,-.109),
    (.055,.25,.16,-.106),(.18,.52,3.15,-.04),(.36,.18,.91,.055),
    (.473,.37,1.33,.034),(.624,.18,2.02,-.018),
    (.789,-.47,-.38,.021),(.993,-.16,.15,.01),(1.17,0,0,0)]

def skirt():
    skirt_start=len(points)
    for k,(low,mid,high) in enumerate([('150b2a','30264b','645184'),('3a0928','8f224c','da4068'),('35071e','781135','ce345a')]):
        n=14*24
        rows=[]
        cuts=(0,.12,.24,.39,.53,.67,.8,.87,.91,.951,.97,1)
        for u in cuts:
            row=[]
            for i in range(n):
                a=i*tau/n
                amp=cos(a*14+.64*sin(4*a)+.32*cos(7*a)+.23+.23*k*sin(a*5)+.26*k)
                dye=mix(mix(low,mid,.52+.58*amp),high,.08+.57*amp)
                dye=mix(dye,'8b769c',.24*exp(-((amp-.81)/.18)**2) if k==0 else 0)
                if k==0:
                    dye=mix(dye,'1d1536',.42*(.5+.5*cos(a*5)))
                    dye=mix(dye,'99719b',.14*max(0,sin(a*14+.81))**8)
                    dye=mix(dye,'180b2a',.51*exp(-((amp+.46)/.43)**2))
                    dye=mix(dye,'e6b3c0',.053*max(0,cos(39*a+u))**5*smooth(u))
                dye=mix(dye,ink,.75*exp(-((u-.65)/.18)**2) if k else 0)
                dye=mix(dye,'efd1cd',.067*max(0,sin(2*a+tau*u))**7*max(0,amp))
                # Velvet insets alternate with exposed satin returns.
                theta=atan2(sin(a),cos(a))
                if k==1:
                    panel_ink=mix('140d2a','473663',.53+.45*amp)
                    violet=max(exp(-((theta+.061)/.224)**8),exp(-((theta-.83)/.199)**8))
                    dye=mix(dye,'dd3662',.32*max(0,amp)**3)
                    dye=mix(dye,panel_ink,violet)
                if k==0 and min(i,n-i)<3:
                    dye=mix('e23a60','670b2e',.33+.18*cos(a*55))
                dye=mix(dye,'11081d',.21*exp(-((u-.797)/.071)**2) if k else 0)
                if k:
                    dye=mix(dye,'310d25',.38*exp(-((amp-.72)/.114)**2))
                else:
                    dye=mix(dye,'170c2b',.44*smooth((u-.79)/.15)*(1-smooth((u-.91)/.09)))
                row.append(vert(drape(a,u,k),mix(dye,ink,(1-u)**3*.58),base))
            rows.append(row)
        if k==0:velvet_pieces.append((len(faces),n,len(cuts)-1))
        panel(rows,pile_slot if k==0 else fabric)
        orbit(lambda a:drape(a,1,k),.089,'f6bd77' if k==0 else 'fa8e81',base,metal,n,5)
        if k==1:
            orbit(lambda a:drape(a,.976,k)+.062*Z,.046,'ed7482',base,fabric,n,4)
        if k==0:
            orbit(lambda a:drape(a,.969,k)+V((sin(a),-cos(a),0))*.073,.05,gold,base,metal,n,4)
        if k<2:
            # Space the embroidery evenly along the folded fabric,
            # independent of the variable widths of the pressed pleats.
            from bisect import bisect_right
            path=[drape(i*tau/n,.919,k) for i in range(n+1)]
            arc=[0.]
            for q,r in zip(path,path[1:]):arc.append(arc[-1]+(r-q).length)
            count=round(arc[-1]/6.91)
            def angle(distance):
                d=distance%arc[-1]
                i=min(n-1,bisect_right(arc,d)-1)
                return (i+(d-arc[i])/(arc[i+1]-arc[i]))*tau/n
            for j in range(count):
                start=(j+.18)*arc[-1]/count
                a=angle(start)
                az=atan2(sin(a),cos(a))
                if k==1 and not (-.29<az<.118 or .601<az<1.06):continue
                if k==0 and 0<az<.106:continue
                def thread(t,y):
                    b=angle(start+t*arc[-1]/count)
                    # A fixed centimetre offset from the hem, including
                    # the turned-back sections beside the lifted flutes.
                    # Walk back from the hem using the exported grid.
                    # This follows curved returns where the radial normal
                    # swings through ninety degrees in a single scroll.
                    x=b*n/tau
                    i=int(x)%n
                    f=x-int(x)
                    def stitch(row):
                        left=V(points[row[i]])
                        right=V(points[row[(i+1)%n]])
                        return left.lerp(right,f),right-left
                    tip,tangent=stitch(rows[-1])
                    for row in reversed(rows[:-1]):
                        near,edge=stitch(row)
                        if (near-tip).length>=y:break
                        y-=(near-tip).length
                        tip,tangent=near,edge
                    dist=y/max(.001,(near-tip).length)
                    normal=tangent.lerp(edge,dist).cross(near-tip).normalized()
                    return tip.lerp(near,dist)+normal*.068
                for s in (-1,1):
                    def motif(t):
                        return thread(s*(.507*t),1.63-.85*sin(pi*t*.81))
                    tube(sample(motif,14),.047,'eabd82',base,metal,4)
                    def sprig(t):
                        return thread(s*(.032+.412*t),.79+.36*sin(t*pi))
                    tube(sample(sprig,10),lambda t:.014+.053*sin(pi*t)**2,'eac68a',base,metal,4)
                    def scroll(t):
                        return thread(s*(.31+.135*(1-t*.65)*cos(6.47*t+.21)),1.55+.519*(1-t*.56)*sin(6.47*t+.21))
                    tube(sample(scroll,15),.049,'edb870',base,metal,4)
                    gem(scroll(1),(.083,)*3,'ffdc94',base,metal,6,3)
                    def leaf(t):
                        return thread(s*(.09+.126*t),1.1+.37*sin(pi*t))
                    tube(sample(leaf,9),lambda t:.017+.073*sin(pi*t),'edb468',base,metal,4)
                p=thread(0,1.631)
                tilt=thread(.025,1.631)-thread(-.025,1.631)
                rise=thread(0,1.944)-p
                star(p,.57,base,0,(tilt.normalized(),rise.normalized()))
    # A narrow rolled lining follows the underside of each flounce.
    # It turns back upwards to leave room for the next gathered layer.
    for k in (0,1):
        rows=[]
        for j in range(5):
            v=j/4
            row=[]
            for i in range(n):
                a=i*tau/n
                p=drape(a,1,k)
                inward=V((-sin(a),cos(a),0))
                width=2.48 if k==0 else 1.76
                q=p+inward*width*v+Z*(.55*v*v-.39*sin(pi*v))
                row.append(vert(q,mix('9a2244','38061e',v),base))
            rows.append(row)
        panel(rows,reverse=True)
    for s in (-1,1):
        # The inset runs through the split of the bodice and continues
        # as an integral panel of the outer skirt. Keep a single surface
        # through the billowing region to avoid coplanar triangles.
        def lining(u,v):
            h=46.11+u*(6.49-.63*v)
            return bodypoint(v*.156*s,h,-.15-.24*u)
        panel([[vert(lining(i/16,v),mix(rose,wine,.41+.38*sin(2*pi*v)),base)
                for v in (0,.16,.29,.4,.56,.72,.85,1)] for i in range(17)],wrap=False,reverse=s<0)
        tube(sample(lambda u:drape(s*tau*7/n,u)+V((0,-.08,.063)),20),.059,gold,base,metal,4)
    # A nip under the right waist ornament catches the fold a little
    # closer to the lining. Include both faces of its bias tape.
    for i in range(skirt_start,len(points)):
        x,y,z=points[i]
        if y<-10 and 2<x<16:
            pinch=2.23*exp(-((x-8.61)/3.7)**4-((z+55.94)/3.24)**4)
            points[i]=V((x,y+pinch*smooth((-y-10)/4),z))
    drape_weights(skirt_start)
    # A rounded petticoat underneath the front lining leaves room for
    # the knee during a forward step. The roll and its piping share
    # the same depth profile across all three layers below the clasps.
    for i in range(skirt_start,len(points)):
        x,y,z=points[i]
        support=smooth((-z-60)/8)*smooth((-y-1)/5)*smooth((22.5-abs(x))/5.25)
        points[i]=V((x,y-5.4*support*smooth((y+21.35)/9.9),z))
    # Alternate folded satin straps through both rows of eyelets.
    for side in (-1,1):
        def seam(u):return bodypoint(pi+side*.302,29.31+20.81*u,.2)
        tube(sample(seam,32),.102,gold,base,metal)
        tube(sample(lambda u:bodypoint(pi+side*.278,29.31+20.81*u,.16),32),.149,'261634',base,fabric)
        for j in range(7):
            eye=bodypoint(pi+side*.235,30.59+3.22*j,.48)
            orbit(lambda a:eye+.337*sin(a)*X+.421*cos(a)*Z,.081,gold,base,metal,14,5)
            if j==6:break
            def braid(t):
                return bodypoint(pi+side*(.235-.47*t),30.59+3.22*(j+t),.39+(.26+.108*side)*sin(pi*t))
            rows=[]
            for i in range(13):
                u=i/12
                q=braid(u)
                rows.append([vert(q+Z*v*(.32+.32*sin(pi*u)**.48)+Y*.054*(1-v*v),
                    mix('670e30','db325d',.53+.28*v+.16*sin(pi*u)),base) for v in (-1,-.5,0,.5,1)])
            panel(rows,wrap=False)
    # Envelope of the raised rear pleat, in horizontal slices. Bridge
    # undercuts smoothly so the streamers hang clear below the folded edge.
    skirt_surface=BVHTree.FromPolygons(points,faces)
    heights=[]
    for i in range(33):
        depth=48.92+12.64*i/32
        y=9.5
        for j in range(-10,11):
            hit=skirt_surface.ray_cast(V((j*.43,32,-depth)),-Y,24)[0]
            if hit is not None:y=max(y,hit.y+1.87)
        heights.append(y)
    for i in range(31,-1,-1):heights[i]=max(heights[i],heights[i+1]-.76)
    for i in range(1,33):heights[i]=max(heights[i],heights[i-1]-.013)
    for j in range(8):
        heights=[heights[0]]+[max(y,(heights[i-1]+2*y+heights[i+1])*.25) for i,y in enumerate(heights[1:-1],1)]+[heights[-1]]
    rosette((0,heights[0]+.75,-48.92),1.38,(-X,Z),base,False)
    for s in (-1,1):
        def backtail(u,v):
            i=min(31,int(u*32))
            y=heights[i]+(heights[i+1]-heights[i])*(u*32-i)
            width=.64+.81*u**.71
            return V((-s*(.66+2.18*u+width*v),y+.23*sin(pi*u+.57*v)+.22*(1-v*v),
                       -48.92-12.64*u+.49*abs(v)*u**6))
        tie=drop('BackTie'+suffix(-s),backtail(0,0),15,'Skirt4')
        def fabric_w(u):return blend(base,tie,smooth(u/.77))
        panel([[vert(backtail(i/32,v),mix('700623','dd2d5b',.53+.17*v-.19*cos(i*.17)+.18*cos(v*pi*1.6)),fabric_w(i/32))
                for v in (-1,-.75,-.5,-.25,0,.25,.5,.75,1)] for i in range(33)],wrap=False,reverse=s<0)
        for k in (-1,1):
            tube(sample(lambda u:backtail(u,k),32),.038,'df6081',fabric_w,fabric,4)
        anchor=backtail(.927,0)+Y*.29
        star(anchor,1.17,tie,0,(-X,Z))
        jewel_drop(anchor+Y*.41-Z*.21,.86,tie)


cable_runs=[]
pins=[]

def build():
    bone(base,(0,0,-60),(0,0,-14))
    costume_joints()
    foundation()
    bodice_end=len(faces)
    arm(-1)
    arm(1)
    fair_shoulders()
    textile(0,velvet_slot)
    collar_start=len(faces)
    neckband=len(points)
    cravat()
    textile(collar_start,satin_slot)
    skirt_start=len(faces)
    skirt()
    # Ray tests against the real folded triangles include the protruding
    # pleats, hems, back ribbons and the underlying satin. A radial formula
    # alone misses the bias and undercuts between the pleats.
    cloth=BVHTree.FromPolygons(points,faces[:bodice_end]+faces[skirt_start:])
    applique(cloth)
    hem_sprigs()
    bodice_weights()
    pelvis_weights()
    obj=tailor()
    obj.data["neckband"]=neckband
    import json
    bpy.data.objects['CelestialIdol'].data['swags']=json.dumps(cable_runs)
    obj.data['shanks']=json.dumps(pins)
    return obj

def jewel_drop(p,size,wt=base):
    p=V(p)
    rows=[]
    for depth,r,c in [(0,.02,'fff4c6'),(.81,.51,'ffd6ea'),(1.04,.42,'c498f1'),(2,.016,'fccddf')]:
        row=[]
        for i in range(6):
            a=tau*i/6
            row.append(vert(p+size*V((r*sin(a),-r*cos(a),-depth)),mix(c,('fff8d1','ff8bd8','ab7ade','fff6e3','9970e3','ffd086')[i],.64),wt))
        rows.append(row)
    panel(rows,jewel)
    gem(p,(.19*size,)*3,gold,wt,metal,7,4)
    orbit(lambda a:p+size*V((.54*sin(a),-.54*cos(a),-.81)),.05*size,gold,wt,metal,6,4)

def cable(path,weight,swag_id=None,*,links=None):
    # Space each twisted gold link by arc length along the fitted swag.
    pts=sample(path,96)
    arc=[0]
    for p,q in zip(pts,pts[1:]):arc.append(arc[-1]+(q-p).length)
    count=links if links else max(2,round(arc[-1]/.525))
    if swag_id is not None:
        # Keep the link counts between fasteners while refitting the
        # skirt. Each run sets its own pitch from the fitted arc length.
        count={'upper.R':84,'front.R':39,'rear.R':42,
               'upper.L':91,'front.L':45,'rear.L':49}[swag_id]
        cable_runs.append([swag_id,len(points),count])
    step=arc[-1]/count
    k=0
    for i in range(count):
        d=(i+.5)*step
        while k<95 and arc[k+1]<d:k+=1
        u=(k+(d-arc[k])/max(.001,arc[k+1]-arc[k]))/96
        p=path(u)
        tangent=(pts[min(96,k+2)]-pts[max(0,k-1)]).normalized()
        face=V((p.x,p.y-.45,0)).normalized()
        side=tangent.cross(face).normalized()
        theta=.73 if i%2 else -.49
        wide=cos(theta)*side+sin(theta)*side.cross(tangent)
        orbit(lambda t:p+step*(.65*cos(t)*tangent+.346*sin(t)*wide),
              .052,'ffc75d' if i%3 else 'ffdf94',weight(u),metal,8,3)

def applique(cloth):
    def outside(p,clearance=.49):
        center=V((0,.35,p.z))
        radial=(p-center).normalized()
        hit,_,_,_=cloth.ray_cast(center+radial*38,-radial,38)
        if hit is None:return p
        return p+radial*max(0,(hit-p).dot(radial)+clearance)

    def clearance(p,star=False):
        # Fit the swept volume of a rigid stone or star over the folds.
        # Include the bottom tip and the space either side for lateral swing.
        radius=(V((p.x,p.y-.35,0))).normalized()
        side=radius.cross(Z)
        extra=0.
        for i in range(-5,6):
            for j in range(-4,5):
                delta=i/5
                if star:
                    q=p+side*(delta*1.82)+Z*(j*.338)
                    room=1.58
                else:
                    q=p+side*(delta*.83)+Z*(j*.284-.94)
                    room=.59+.42*(1-abs(j*.25))
                extra=max(extra,(outside(q,room)-q).length)
        return p+radius*extra

    def guided(curve,n,pins=(),gap=.26):
        # Keep the linked chain taut over neighbouring folds, then sample
        # the same curve for links, charms and the underlying strand.
        # Approximate the taut span between stitches by a rope under
        # tension with unilateral cloth contact. Project each relaxation
        # step against the actual mesh. Hold the attachment heights fixed.
        knots=[outside(p,.26+(gap-.26)*smooth(i/(.41*n))) for i,p in enumerate(sample(curve,n))]
        held=set(round(n*t) for t in pins)
        # Maintain the arc's direction around the hip as it smooths.
        # This prevents a deep swag from cutting the corner of a pleat.
        centers=[V((0,.35,p.z)) for p in knots]
        radii=[(p-c).length for p,c in zip(knots,centers)]
        floor=radii.copy()
        for _ in range(n*2):
            for j in range(1,n):
                if j in held:continue
                radii[j]=max(floor[j],(radii[j-1]+radii[j+1])*.5-.003)
        knots=[c+(p-c).normalized()*r for p,c,r in zip(knots,centers,radii)]
        def at(t):
            q=clamp(t)*n
            j=min(int(q),n-1)
            return knots[j].lerp(knots[j+1],q-j)
        return at

    # Use the same outer fold to locate the post, both swags and
    # the hinge of the pendant. The buried end follows the skirt weights.
    def shank(p,top,thickness):
        foot,normal,face,dist=cloth.find_nearest(p)
        assert foot is not None
        direction=(p-foot).normalized()
        bottom=foot-direction*.14
        pins.append([len(points),16])
        tube([bottom,p],thickness,bronze,lambda u:skirt_weights(bottom) if u==0 else base,metal,8)
        if (top-p).length>.001:
            tube([p,top],thickness,gold,base,metal,8)
    def back_mount():
        b=s*(pi-.826)
        p=V((10.85*sin(b),.65-9.37*cos(b),-50.68))
        return outside(p,.64)
    # Constellations on the side corset panels. Narrow couched gold lines
    # follow the textile surface between raised stars.
    front=[(.75,26.74),(.925,27.82),(.988,29.76),(.916,31.34),(.983,32.45),
           (.819,34.69),(.88,36.47),(1.108,37.19),(.899,38.86),(.696,40.31),
           (.649,41.63),(.649,42.97),(.615,44.21),(.864,46.35),(.585,47.94),(.513,50.05)]
    back=[(.48,31.18),(.72,33.07),(.49,34.32),(.61,36.62),(.43,39.31),(.72,41.82),
          (.59,43.06),(.99,44.39),(.81,46.12),(.72,48.37),(.95,49.27)]
    for s in (-1,1):
        for reverse,coords in [(False,front),(True,back)]:
            def T(a):return (pi-a)*s if reverse else a*s
            def chart(a,h):
                # Follow the cup to the front of the turned velvet panel.
                # Keep forks and junctions on the same angular coordinates.
                if reverse:return T(a),h
                t=smooth((37.5-h)/4.2)
                az=a-t*(.141+.041*exp(-((h-31.8)/1.24)**2))
                drop=t*(1.14*exp(-((h-27.15)/3.8)**2)+.23*exp(-((h-30.)/4.)**2))
                return T(az),h+drop
            def surface(a,h):
                v,z=chart(a,h)
                return bodypoint(v,z,.262+(.098 if reverse else .158)*smooth((39.-h)/3.3))
            for i,(a,h) in enumerate(coords):
                p=surface(a,h)
                angle,_=chart(a,h)
                x=V((cos(angle),sin(angle),0))
                large=i%3==1 if reverse else i in (0,2,5,7,10,12,14)
                star(p,.691 if large else .29,base,.152*sin(i*1.5),(x,Z))
                if large:gem(p+x.cross(Z)*.18,(.095,)*3,'fff3dc',base,metal,6,3)
                if i and (reverse or i not in (5,9)):
                    a0,h0=coords[i-1]
                    path=sample(lambda u:surface(a0*(1-u)+u*a,h0*(1-u)+u*h),6)
                    tube(path,.019,'edb477',base,metal,3)
                    for j in (1,3,5):
                        tube([path[j-1],path[j]],.039,'ffe3a1',base,metal,3)
            def dial(u):
                angle=.77+.334*cos(pi*u)
                return surface(angle,min(cut(T(angle))[1]-.14,48.93-5.45*sin(pi*u)))
            tube(sample(dial,30),.044,gold,base,metal,5)
            for i in range(11):
                start=dial(.095+i*.079)
                tube([start,start.lerp(surface(.721,47.11),.18)],.032,gold,base,metal,4)
            if not reverse:
                # Gilt thread from the cup rim into the dial, with two forks.
                for a,b,c,d in [(.754,24.4,.75,26.74),(.75,26.74,.916,31.34),(.988,29.76,1.084,30.84),
                                (.916,31.34,.682,33.04),(.819,34.69,.649,41.63),(.88,36.47,.79,37.62),
                                (.696,40.31,.615,44.21),(.649,41.63,.799,42.8),(.864,46.35,.73,48.06)]:
                    path=sample(lambda u:surface(a+(c-a)*u,b+(d-b)*u),18)
                    for j in range(1,19,2):
                        tube([path[j-1],path[j]],.031,'ffd889',base,metal,3)
            # Double swags between the jeweled skirt anchors.
            for j in range(2):
                def chain(t):
                    a=.736+(pi-1.472)*t
                    b=T(a)
                    q=sin(pi*t)
                    v=min(t,1-t)
                    if v<=.34:
                        x=v/.34
                        # A deeper swag lies further forward. Its turn
                        # rests against the raised pleat under the star.
                        rise=sin(pi*x)
                        h=49.13+6.1*x+(1.21+3.56*j)*rise
                        a=.826+.381*x**.96+(.031-.151*j)*rise
                    else:
                        x=(v-.34)/.16
                        # The long swag wraps over the raised side pleat.
                        h=55.23-4.47*x+1.31*sin(pi*x)+1.47*smooth(x)
                        if s<0:h=55.23-3.61*x-.75*sin(pi*x)
                        a=1.207+(.5*pi-1.207)*x
                    if t>.5:a=pi-a
                    b=T(a)
                    if t<.34:
                        b=T(a-(.063 if s<0 else .084)*(1-smooth(x)))
                    radius=12.27+3.28*q**.87
                    if v<.34:
                        radius+=(.14+(1.72 if s<0 else .41)*j)*rise**2
                        if t<.34:
                            # A shallow upper arc, with a second loop
                            # suspended between the clasp and hip star.
                            h+=(-.69,.11)[j]*rise if s<0 else (-.83,-3.4)[j]*rise+2.2*(1-smooth(x))
                        if j and s<0:b+=.064*rise
                    if s>0:
                        # The high pleat on the left turns out beneath the hip
                        # fastener. Pin the two arcs higher on its upper face.
                        rise=smooth(1-abs(t-.34)/.24)
                        radius+=2.65*rise+.49*smooth(1-abs(t-.66)/.16)
                        h-=2.33*rise
                    if s<0:h-=.67*smooth(1-abs(t-.34)/.27)+1.23*smooth(1-abs(t-.66)/.2)
                    if s<0:radius-=.71*smooth(1-abs(t-.50)/.128)
                    if t<.34:radius+=(.77 if s>0 else .43)*(1-smooth(t/.14))
                    p=V((radius*sin(b),.65-.864*radius*cos(b),-h))
                    if t>=.66:
                        u=(t-.66)/.34
                        # The rear fold rises to the clasp. Lead both
                        # strands across its crest before they descend.
                        h0=54.0 if s<0 else 55.23
                        depth=h0+(50.68-h0)*u+(.08+2.95*j)*sin(pi*u)
                        if s<0:depth-=(.44+1.7*j)*sin(pi*u)**2+1.41*j*sin(pi*min(1,u/.62))**2
                        p.z=-depth
                        end=back_mount()
                        original=V((s*12.27*sin(.826),.65+10.6*cos(.826),-50.68))
                        p+=(end-original)*smooth(u)
                    elif t>.34 and s<0:
                        p.z-=.22*sin(pi*(t-.34)/.32)**2
                        radius_gain=2.15*sin(pi*(t-.34)/.32)**2
                        p-=V((p.x,p.y-.35,0)).normalized()*radius_gain
                    elif t<.34 and s<0:
                        p.z+=(.20 if j else -.33)*sin(pi*t/.34)
                    return p
                if not reverse:
                    curve=guided(chain,100,(.34,.5,.66),gap=.64)
                    def chain(t):
                        p=curve(t)
                        # Both swags terminate on raised clasps above the
                        # moving ruffle. Allow room for the innermost link.
                        lift=(.92 if s>0 else .51)*smooth(1-abs(t-.66)/.14)
                        if s<0:lift+=1.32*smooth(1-abs(t-.34)/.135)
                        lift+=.36*smooth(min(t,1-t)/.065)*(1-smooth((min(t,1-t)-.14)/.17))
                        if s>0 and j:
                            # Clear the rolled fabric beneath the forward clasp and
                            # the crest of the outer pleat during skirt rotation.
                            lift+=.29*exp(-((t-.014)/.032)**2)+.41*exp(-((t-.263)/.058)**2)
                        return p+V((p.x,p.y-.35,0)).normalized()*lift
                    # Repeat once around each hip.
                    # Give each star's joint and chain links a common pivot.
                    # Smooth out the weight change up to the fixed brooch.
                    hip='Skirt2' if s>0 else 'Skirt6'
                    def swag(t):
                        pin=min(abs(t-a) for a in (0,.34,.50,.66,1))
                        return blend(base,hip,.82*skirt_amount(chain(t).z)*smooth(pin/.096))
                    if not j:
                        cable(chain,swag,'upper'+suffix(s))
                    else:
                        # The shorter strand terminates at the side fasteners.
                        for a,b in [(0,.34),(.66,1)]:
                            cable(lambda u:chain(a+u*(b-a)),lambda u:swag(a+u*(b-a)),('front' if a==0 else 'rear')+suffix(s))
                    if j:
                        for t in (.34,.66):
                            p=chain(t)
                            outward=V((p.x,p.y-.35,0)).normalized()
                            # The shank seats the ring against the nearest fold.
                            shank(p,p,.104)
                            gem(p-outward*.12,(.21,.21,.21),gold,base,metal,8,5)
                            end=clearance(p+V((s*4.38,-12.14*cos(t*pi),-3.73)),True)
                            if s<0 and t<.5:end=clearance(p+V((-3.27,-5.14,-4.01)),True)
                            if s>0 and t<.5:end=outside(p+V((.76,-.6,-1.63)),1.07)
                            if s<0 and t>.5:end=p+V((-2.21,1.48,-1.18))
                            charm=drop(('HipFront' if t<.5 else 'HipBack')+suffix(s),p,3.73,'Pelvis')
                            # The link at this mount is pinned to the pelvis.
                            # The freely hanging section pivots about that link.
                            wt=charm
                            # Recut the four pendants from the same 67 links.
                            # Use short drops beside the wrist and on the high
                            # rear fold, with longer falls on the other pleats.
                            short=s>0 and t<.5
                            gap=1.02 if short else 1.27 if s<0 and t>.5 else 1.74
                            links=(20,16) if s<0 else (6,25)
                            cable(guided(lambda u:p.lerp(end,u),12,gap=gap),lambda u:wt,links=links[0 if t<.5 else 1])
                            star(end,.58 if short else 1.17,wt,0,(V((cos(t*pi),sin(t*pi)*s,0)),Z))
                if not j:
                    a=T(.826 if reverse else .763 if s<0 else .742)
                    height=51.33 if s>0 and not reverse else 49.13
                    anchor=outside(V((12.27*sin(a),.65-10.6*cos(a),-height)),.26)
                    if reverse:anchor=back_mount()
                    if not reverse:
                        lift=.69 if s>0 else .31
                        anchor+=V((sin(a),-cos(a),0))*lift
                    x=V((cos(a),sin(a),0))
                    # The raised bezel bridges the two hanging chains.
                    face=x.cross(Z)
                    if not reverse:
                        lean=-.34 if s>0 else -.39
                        x=V((cos(lean),sin(lean),0))
                    center=anchor+face*.12 if reverse else anchor+V((-.26 if s>0 else -.57,-1.40,-.09 if s<0 else .01))
                    shank(anchor,center,.188)
                    star(center,1.48 if reverse else 1.38,base,.21 if reverse else .074,(x,Z))
                    if not reverse:
                        # Raised rim rolled over the gold star. One face
                        # slopes away from the opal on each side of a ray.
                        normal=x.cross(Z)
                        rim=[]
                        for k in range(16):
                            a=tau*k/16+.074
                            r=1.38*(.30 if k%2 else .73 if k%4 else 1.)
                            rim.append(center+normal*.145+r*(sin(a)*x+cos(a)*Z))
                        tube(rim,.052,light,base,metal,5,True)
                        orbit(lambda t:center+.475*normal+.31*(x*cos(t)+Z*sin(t)),.046,'f7b041',base,metal,24,5)
                    orbit(lambda t:center+.29*x.cross(Z)+(.48 if reverse else .405)*(x*cos(t)+Z*sin(t)),.052,gold,base,metal,24,5)
                    gem(center+x.cross(Z)*.48,(.245,.295,.25) if reverse else (.209,.244,.23),opal,base,jewel,10,5,edge="a7faff")
                    def scallop(u):
                        p=anchor.lerp(V((.54*s,9.66,-50.93)) if reverse else V(((1.64 if s<0 else 5.46)*s,-8.12,-50.99 if s<0 else -51.67)),u)
                        return p+V((0,(-1 if not reverse else 1)*.98,-(1.65 if s<0 else 1.59)))*sin(pi*u)
                    if reverse:
                        scallop=lambda u,source=scallop: source(u)+Y*.34*sin(pi*u)
                    else:
                        # End the short span at a stitched eye on the outer
                        # pleat. A long inward turn here pierced the lining.
                        path=guided(scallop,32)
                        eye=path(.91 if s<0 else .78)
                        foot=cloth.find_nearest(eye)[0]
                        cap=foot.lerp(eye,.55)
                        tube([foot.lerp(eye,-.34),cap],.071,bronze,base,metal,6)
                        gem(cap,(.115,)*3,gold,base,metal,8,4)
                        def scallop(u):
                            point=path(u*(.91 if s<0 else .78))
                            return point+(cap-eye)*smooth((u-.84)/.16)
                    def line_weight(t):return skirt_weights(scallop(t))
                    cable(scallop,line_weight)
                    for k in ((-1,1) if reverse else (-1,1,2)):
                        def pendant(t):
                            return anchor+V((s*(1.46+k*2.13)*t,(-1 if not reverse else 1)*3.71*t,-(4.35+1.83*k)*t))
                        tip=clearance(pendant(1))
                        if not reverse:
                            # Turn the long drops towards the centre pleat
                            # and leave a gap beside the short crystal.
                            if s<0 and k==1:tip=anchor+V((-1.89,-7.3,-4.28))
                            if s>0 and k==1:tip=anchor+V((1.16,-7.32,-4.41))
                            if s<0 and k<0:tip=anchor+V((.29,-4.65,-2.04))
                            if s>0 and k<0:tip=anchor+V((-1.28,-4.18,-3.26))
                            if k==2:
                                tip=anchor+V((-5.04,-7.69,-7.69) if s<0 else (3.34,-6.44,-6.8))
                            tip=clearance(tip)
                            if s>0:tip+=V((-.39,-1.65,0))
                        pendant=guided(lambda u:anchor.lerp(tip,u),14)
                        name='Gem'+('Back' if reverse else 'Front')+('Inner' if k<0 else 'Outer' if k==1 else 'Long')+suffix(s)
                        charm=drop(name,anchor,4.35+1.83*k,'Pelvis')
                        cable(pendant,lambda u:charm)
                        jewel_drop(pendant(1),.72 if k<0 else .86,charm)

def hem_sprigs():
    # Gold leaf embroidery on the exposed wine-coloured bias panel.
    # Trace the folded drape surface and lift the thread along its normal.
    first=len(points)
    a0=-1.838
    def at(a,u):
        tangent=drape(a+.001,u,1)-drape(a-.001,u,1)
        axis=drape(a,u-.002,1)-drape(a,u,1)
        return drape(a,u,1)+tangent.cross(axis).normalized()*.091
    for j in range(4):
        a=a0+j*.096
        for sign in (-1,1):
            def stem(t):
                return at(a+sign*.048*t,.894+.051*sin(t*pi*.72))
            tube(sample(stem,15),.039,'ffe59b',base,metal,4)
            def stitch(t):
                return at(a+sign*(.023+.014*cos(t*tau)),.913+.021*sin(t*tau))
            tube(sample(stitch,14),.023,'ffdd8d',base,metal,4)
        p=at(a,.897)
        star(p,.48,base,0,((at(a+.004,.897)-p).normalized(),(at(a,.89)-p).normalized()))
    tube(sample(lambda t:at(a0-.042+.381*t,.966),56),.044,'ffce91',base,metal,5)
    drape_weights(first)
