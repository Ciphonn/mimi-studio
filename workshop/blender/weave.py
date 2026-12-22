"""A packed satin weave following the cut, grain and folded returns of the jabot."""
import bpy,numpy as np
def swatch():
    h,w=512,1024
    y,x=np.mgrid[0:h,0:w].astype('f')
    s=x/(w-1);t=y/(h-1)
    v=(s-.02)/.96
    u=np.clip((t-.02)/.62,0.,1.)
    # The pleats converge towards the pin and fan out at the lower edge.
    phase=v*23.
    crest=np.zeros_like(v)
    line=np.zeros_like(v)
    def bell(x):return np.exp(-x*x)
    for center,skew,spread in [(1.93,.67,.21),(2.66,-.3,.32),(3.55,.97,.37),(4.47,.65,.19),
                                (8.36,-.2,.25),(9.64,.56,.22),(10.91,-.42,.28),(11.72,-.87,.35),
                                (15.22,-.6,.38),(16.01,-.45,.23),(16.81,.34,.45),(18.93,-.2,.24),(20.86,-.36,.41)]:
        z=(phase-center-skew*(1-u)+.064*np.sin(4*u+center))/(spread*(.56+.47*u))
        taper=.18+.82*bell((u-.39-.18*np.sin(center))/.34)
        crest+=bell((z-.7)/.46)*taper
        line+=bell((z+.23)/.81)*taper
    fold=.161*crest-.197*line+.09*bell((u-.946)/.027)-.089*bell((1-u)/.016)
    # Use a second strip for each loop and turn the grain around the knot.
    r=(t-.71)/.26
    loop=.179*bell((r-.685+.21*np.sin(v*2.83))/.043)-.205*bell((r-.606+.21*np.sin(v*2.83))/.052)
    loop+=.157*bell((r-.73+.071*np.sin(v*3.2))/.036)-.09*bell((r-.18-.185*v)/.028)
    fold=np.where(t>.674,loop,fold)
    thread=.019*np.sin(2*np.pi*(.165*x+.051*y))+.014*np.sin(2*np.pi*(.197*y-.073*x))
    thread+=.013*np.sin(2*np.pi*(.166*x+.07*y))+.013*np.cos(x*.891+y*.094)*np.sin(y*.763)
    grain=.016*np.random.default_rng(333).standard_normal((h,w))
    lum=np.clip(.934+1.42*fold+thread+grain,.53,1.)
    rgba=np.stack([lum,.98*lum,.997*lum,np.ones_like(lum)],-1).astype('f')
    im=bpy.data.images.new('Rose satin • warp and weft',width=w,height=h,alpha=False)
    im.pixels.foreach_set(rgba.ravel())
    im.pack()
    return im

def pattern():
    mesh=bpy.data.objects['CelestialIdol'].data
    m=bpy.data.materials.new('BODY_ROSE_SATIN')
    m.use_nodes=True
    tree=m.node_tree
    bs=tree.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value=.70
    bs.inputs['Specular IOR Level'].default_value=.08
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.name='Rose satin'
    tex.image=swatch()
    tex.location=(-950,-100)
    tree.links.new(tex.outputs[0],bs.inputs['Base Color'])
    first=mesh['neckband']
    idx=len(mesh.materials)
    mesh.materials.append(m)
    uv=mesh.uv_layers['Pleat']
    n=len(mesh.loops);coords=np.empty((n,2),'f')
    uv.data.foreach_get('uv',coords.ravel())
    ids=np.empty(n,'i');mesh.loops.foreach_get('vertex_index',ids);ids-=first
    slots=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get('material_index',slots)
    starts=np.empty(len(slots),'i')
    mesh.polygons.foreach_get('loop_start',starts)
    for a,rows,cols in [(1996,12,17),(2576,12,17),(3252,31,185)]:
        sl=(ids>=a)&(ids<a+rows*cols)
        mask=sl[starts]
        assert int(mask.sum())==(rows-1)*(cols-1)
        slots[mask]=idx
        u,v=np.divmod(ids[sl]-a,cols)
        if a==3252:
            coords[sl]=np.stack((.02+.96*v/(cols-1),.02+.62*u/(rows-1)),1)
        else:coords[sl]=np.stack((.02+.96*np.sin(np.pi*.5*u/(rows-1)),.71+.26*v/(cols-1)),1)
    mesh.polygons.foreach_set('material_index',slots)
    uv.data.foreach_set('uv',coords.ravel())
    mesh.update()
    return m
def shader(preview=False):
    m=bpy.data.materials['BODY_ROSE_SATIN']
    tree=m.node_tree
    surface=tree.nodes['Principled BSDF']
    mix=tree.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1.
    mix.location=(-490,270)
    vertex=tree.nodes.new('ShaderNodeVertexColor')
    vertex.layer_name='Col'
    vertex.location=(-950,270)
    tree.links.new(vertex.outputs[0],mix.inputs[1])
    tree.links.new(tree.nodes['Rose satin'].outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],surface.inputs['Base Color'])
    # The isolated preview starts with the other Cycles materials already set up.
    if preview:
        light=tree.nodes.new('ShaderNodeEmission')
        light.inputs[1].default_value=1.
        tree.links.new(mix.outputs[0],light.inputs[0])
        sh=tree.nodes.new('ShaderNodeMixShader')
        sh.inputs[0].default_value=.60
        tree.links.new(surface.outputs[0],sh.inputs[1])
        tree.links.new(light.outputs[0],sh.inputs[2])
        tree.links.new(sh.outputs[0],tree.nodes['Material Output'].inputs[0])
if __name__=='__main__':
    pattern()
    shader(preview=True)
