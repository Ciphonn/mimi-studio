"""The facing of the opera gloves is cut on the bias. The two sides are
mirrored in the pattern and measure length along the arm in centimetres."""
import bpy
import numpy as np

def pattern(mesh,gloves,palms):
    layer=mesh.uv_layers.active
    for start,d,s in gloves:
        assert len(d)==23
        for j in range(22):
            v,w=.04+.92*(np.asarray(d[j:j+2])-d[0])/(d[-1]-d[0])
            for i in range(28):
                u=.5+((i+14)%28-14)*s/28
                t=u+s/28
                f=mesh.polygons[start+j*28+i]
                assert f.material_index==mesh.materials.find('BODY_VELVET')
                for k,uv in enumerate([(u,v),(u,w),(t,w),(t,v)]):
                    layer.data[f.loop_start+k].uv=((.04+.6*uv[0]),uv[1])
    for first,last,start,flat in palms:
        for i in range(first,last):
            face=mesh.polygons[i]
            for j,index in zip(face.loop_indices,face.vertices):
                x,y=flat[index-start]
                layer.data[j].uv=(.815+.029*x,.17+.044*y)
    mesh.update()

def dye():
    w,h=1152,1024
    v,u=np.mgrid[0:h,0:w]
    a=2*np.pi*(((u+.5)/w-.04)/.60-.5)
    d=24.65+(46.132-24.65)*((v+.5)/h-.04)/.92
    rgb=np.ones((h,w,3))
    def paint(c,f):
        rgb[:]+=np.clip(f,0,1)[...,None]*(np.asarray(c)-rgb)
    def edge(x,s):
        return np.exp(-(x/s)**2)
    def rise(x,s):
        t=np.clip(.5+x/s,0,1)
        return t*t*(3-2*t)
    paint([.89,.92,.97],1.)
    for y,z,l,k,b in [(24.78,.0,.0,1.,.089),(26.2,-.49,.3,.72,.136),(27.4,.41,.2,.58,.157),(28.01,.64,-.8,.5,.11),(41.1,-.36,.85,.52,.165),(42.14,.42,.5,.75,.113),(42.97,-.21,.2,.77,.11),(43.88,.27,.78,.69,.147)]:
        x=a-l
        q=d-y+z*np.sin(x)*2.1
        f=k*edge(x,1.68) if z else k
        paint([.34,.27,.43],f*edge(q-.06,b*1.9))
        paint([.48,.40,.53],f*rise(q,.084)*edge(q-.36,.44))
        paint([1,1,.99],f*edge(q+.13,b*.74))
    # Short soft strokes follow the nap and a finer twill crosses it.
    rng=np.random.default_rng(11)
    nap=rng.random((h,w))
    # Keep the swatch in the lower left unprinted for the rest of the
    # costume. The right section contains only the finer palm nap.
    paint([1,1,1],.86*edge(d-24.83,.047))
    paint([.28,.24,.39],.85*edge(d-24.69,.036))
    paint([.93,.91,.99],rise((u+.5)/w-.655,.02))
    t=np.mean([np.roll(nap,(round(j*.45),j),axis=(0,1)) for j in range(-4,5)],axis=0)
    rgb+=((t-.5)*.72+.015*np.sin(2*np.pi*(u*.27-v*.12)))[...,None]
    paint([1,1,1],1-rise(d-24.2,.32)*rise(46.55-d,.35))
    paint([1,1,1],1-rise((u+.5)/w-.023,.018))
    im=bpy.data.images.new('Opera gloves • bias welt',width=w,height=h,alpha=False)
    im.pixels.foreach_set(np.concatenate([rgb.clip(0,1),np.ones((h,w,1))],axis=-1).astype('f').ravel())
    im.pack()
    return im

def attach(mat):
    tree=mat.node_tree
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.name='Welt'
    tex.image=dye()
    tex.location=(-920,-140)
    tree.links.new(tex.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])

def shade(mat):
    # GLB combines the textile and vertex colour automatically.
    tree=mat.node_tree
    tex=tree.nodes['Welt']
    node=tree.nodes.new('ShaderNodeMixRGB')
    node.blend_type='MULTIPLY'
    node.inputs[0].default_value=1.
    node.location=(-390,190)
    col=next(n for n in tree.nodes if n.type=='VERTEX_COLOR')
    tree.links.new(col.outputs[0],node.inputs[1])
    tree.links.new(tex.outputs[0],node.inputs[2])
    tree.links.new(node.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])

def selvedge(mat):
    # Rim lighting follows the animated cloth normals. The rest of the
    # costume occupies a reserved white corner of the texture.
    m=mat.node_tree
    shader=m.nodes['Principled BSDF']
    emission=next(n for n in m.nodes if n.type=='EMISSION')
    color=shader.inputs['Base Color'].links[0].from_socket
    def plug(input,value):
        if isinstance(value,bpy.types.NodeSocket):m.links.new(value,input)
        else:input.default_value=value
    col=0
    def node(name):
        nonlocal col
        n=m.nodes.new('ShaderNode'+name)
        n.location=(-2620+int(col//5)*206,-1240-(col%5)*253)
        col+=1
        return n
    def math(fn,a,b):
        n=node('Math');n.operation=fn
        plug(n.inputs[0],a);plug(n.inputs[1],b)
        return n.outputs[0]
    def ramp(x,a,b):
        n=node('MapRange');n.interpolation_type='SMOOTHSTEP';n.clamp=True
        for i,val in enumerate([x,a,b]):plug(n.inputs[i],val)
        return n.outputs[0]
    def dye(c,f,style='ADD'):
        nonlocal color
        n=node('MixRGB');n.blend_type=style
        for i,t in enumerate((f,color,c)):plug(n.inputs[i],t)
        color=n.outputs[0]
    geo=node('NewGeometry')
    def dot(v):
        n=node('VectorMath');n.operation='DOT_PRODUCT'
        plug(n.inputs[0],geo.outputs['Normal']);plug(n.inputs[1],v)
        return n.outputs['Value']
    uv=node('SeparateXYZ')
    plug(uv.inputs[0],node('TexCoord').outputs['UV'])
    on=math('GREATER_THAN',uv.outputs[0],.02)
    cos=dot(geo.outputs['Incoming'])
    mul=lambda a,b:math('MULTIPLY',a,b)
    left=ramp(dot((-.87,.22,.44)),.39,.88)
    right=ramp(dot((.89,.3,.34)),.38,.94)
    taper=mul(on,mul(ramp(cos,.65,.2),ramp(cos,.095,.285)))
    dye((.32,.158,.179,1),mul(taper,left))
    dye((.16,.079,.21,1),mul(taper,right))
    dye((.021,.01,.034,1),mul(on,ramp(cos,.19,.03)),'MIX')
    m.links.new(color,shader.inputs['Base Color'])
    m.links.new(color,emission.inputs[0])
