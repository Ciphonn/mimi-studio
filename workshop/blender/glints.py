"""Silk and cut velvet. Add to an authored Mimi Blender material after the lighting pass."""
import bpy, numpy as np
def strokes():
    # t runs root to tip, u runs across the lock. Paired pointed cuts form
    # the broken reflection of the key. All channels follow the moving mesh.
    t,u=np.mgrid[0:1024,0:768]/np.array([1023,767])[:,None,None]
    def fade(a,b,x):
        v=np.clip((x-a)/(b-a),0.,1.)
        return v*v*(3-2*v)
    k=u+.018*np.sin(t*7.+u*2.6)
    crest=.438+.061*(k-.46)+.011*np.sin(k*15)
    def dart(center,half,y,h,slope):
        return fade(1.09,.92,abs(k-center)/half+abs(t-y-slope*(k-center))/h)
    glint=np.maximum.reduce([dart(.29,.077,crest,.045,.29),dart(.39,.031,crest-.008,.052,.22),
        dart(.53,.104,crest+.001,.028,.09),dart(.664,.041,crest+.016,.039,.17),
        dart(.735,.014,crest+.011,.042,.23),dart(.218,.018,crest-.013,.028,.32)])
    glint+=.55*dart(.43,.25,.155+.012*np.sin(k*15),.016,-.043)
    glint+=.49*dart(.28,.049,.68,.035,-.1)+.53*dart(.756,.09,.777,.018,.18)
    # Tapered reflected rims on the two long edges, plus one slim dark cut.
    rim=fade(.12,.014,np.minimum(u,1-u))
    band=fade(.81,.98,np.cos(6.283*(k-.05))) * fade(.08,.26,t)*fade(.976,.72,t)
    vein=dart(.157,.014,.48,.383,-.01)+.78*dart(.8,.009,.4,.272,.006)
    glow=.84*dart(.085,.022,.51,.34,0)+.87*dart(.951,.021,.39,.221,.01)
    img=bpy.data.images.new('Reflections • cut silk',width=768,height=1024,alpha=False)
    img.colorspace_settings.name='Non-Color'
    img.pixels.foreach_set(np.stack([glint,.48*band+.29*rim+glow,vein,np.ones_like(u)],-1).clip(0,1).astype('f').ravel())
    img.pack()
    return img

def finish(name):
    mat=bpy.data.materials[name]
    tree=mat.node_tree
    bs=tree.nodes['Principled BSDF']
    emit=next(n for n in tree.nodes if n.type=='EMISSION')
    base=bs.inputs['Base Color'].links[0].from_socket
    index=0
    def plug(slot,x):
        if isinstance(x,bpy.types.NodeSocket):tree.links.new(x,slot)
        else:slot.default_value=x
    def node(kind,*args):
        nonlocal index
        n=tree.nodes.new('ShaderNode'+kind)
        for i,x in enumerate(args):plug(n.inputs[i],x)
        n.location=(-2600+222*(index//5),-1580-365*(index%5))
        index+=1
        return n
    def math(op,a,b):
        n=node('Math',a,b);n.operation=op
        return n.outputs[0]
    def mul(a,b):return math('MULTIPLY',a,b)
    def add(a,b):return math('ADD',a,b)
    def mix(op,a,b,v=1.):
        n=node('MixRGB',v,a,b);n.blend_type=op
        return n.outputs[0]
    def ramp(v,a,b):
        n=node('MapRange',v,a,b,0.,1.)
        n.interpolation_type='SMOOTHSTEP';n.clamp=True
        return n.outputs[0]
    geo=node('NewGeometry')
    def dot(d):
        n=node('VectorMath',geo.outputs['Normal'],d)
        n.operation='DOT_PRODUCT'
        return n.outputs['Value']
    front=dot(geo.outputs['Incoming'])
    key=dot((-.47,-.69,.71))
    edge=dot((-.89,.01,.46))
    if name=='Locks':
        tex=node('TexImage');tex.image=strokes();tex.extension='EXTEND'
        hit,rim,vein=node('SeparateColor',tex.outputs[0]).outputs[:3]
        uv=node('UVMap');uv.uv_map='SilkResponse'
        weight=node('SeparateXYZ',uv.outputs[0]).outputs[0]
        lit=mul(ramp(key,-.24,.56),ramp(front,.09,.38))
        # Roll from plum to rose in a short transition on the key plane.
        color=mix('MULTIPLY',base,(.883,.79,.85,1),ramp(key,.52,-.17))
        color=mix('MULTIPLY',color,(.63,.43,.55,1),vein)
        color=mix('ADD',color,(.91,.34,.235,1),mul(mul(hit,lit),weight))
        warm=mul(mul(rim,ramp(key,-.07,.63)),weight)
        color=mix('ADD',color,(.132,.025,.023,1),warm)
        light=mul(mul(ramp(edge,.36,.87),ramp(front,.86,.39)),weight)
        color=mix('ADD',color,(.252,.155,.102,1),light)
        # Keep the fine wine-coloured boundary at glancing angles.
        color=mix('MIX',color,(.182,.008,.032,1),mul(.73,ramp(front,.172,.026)))
    elif name=='BeretVelvet':
        p=node('TexCoord').outputs['Object']
        def noise(scale):
            n=node('TexNoise',p)
            n.inputs['Scale'].default_value=scale
            n.inputs['Detail'].default_value=2.
            return n.outputs[0]
        grain=ramp(noise(6.8),.27,.72)
        cloud=ramp(noise(1.32),.24,.77)
        nap=add(.46,add(mul(grain,.76),mul(cloud,.43)))
        color=mix('MULTIPLY',base,(.31,.38,.59,1))
        color=mix('MULTIPLY',color,nap)
        grazing=mul(ramp(front,.81,.19),ramp(key,-.25,.51))
        color=mix('ADD',color,(.038,.026,.12,1),mul(grazing,nap))
        color=mix('ADD',color,(.044,.027,.116,1),mul(ramp(edge,.67,.93),ramp(front,.63,.18)))
        bs.inputs['Specular IOR Level'].default_value=.022
    tree.links.new(color,bs.inputs['Base Color'])
    tree.links.new(color,emit.inputs[0])
def spread():
    # The cut reflection is sharp on the fringe. Other locks already carry
    # their own distinct sky reflection in the underlying silk material.
    tree=bpy.data.materials['Locks'].node_tree
    add=next(n for n in tree.nodes if n.type=='MIX_RGB' and n.blend_type=='ADD' and abs(n.inputs[2].default_value[0]-.91)<.001)
    if add.label:return
    uv=next(n for n in tree.nodes if n.type=='UVMAP' and n.uv_map=='SilkResponse')
    split=tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(uv.outputs[0],split.inputs[0])
    mask=tree.nodes.new('ShaderNodeMapRange')
    mask.interpolation_type='SMOOTHSTEP'
    for i,k in enumerate((.18,.35,1.,.18),1):mask.inputs[i].default_value=k
    tree.links.new(split.outputs[1],mask.inputs[0])
    k=tree.nodes.new('ShaderNodeMath');k.operation='MULTIPLY'
    tree.links.new(add.inputs[0].links[0].from_socket,k.inputs[0])
    tree.links.new(mask.outputs[0],k.inputs[1])
    tree.links.new(k.outputs[0],add.inputs[0])
    for i,n in enumerate((split,mask,k)):n.location=(-2700+225*i,-3590)
    add.label='Broken reflection • fringe'
def apply():
    for name in ('Locks','BeretVelvet'):finish(name)
    spread()
if __name__=='__main__':apply()
