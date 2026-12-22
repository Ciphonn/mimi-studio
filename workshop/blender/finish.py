"""Material graph for the native camera. All details follow the mesh UVs
and normals, independent of the shot, without a screen-space paint layer."""
import bpy
import numpy as np

def filaments():
    # Analytic falloffs across a lock, with a broken specular ribbon on its
    # arched centre and fine tapered longitudinal fibres. R multiplies the dye,
    # G masks the sky reflection and B supplies narrow rose secondary glints.
    n=768
    v,u=np.mgrid[0:n,0:n]/(n-1)
    w=u+.021*np.sin(5*v+u*2)+.008*np.sin(11*v+5*u)
    band=np.sin(16*v+.29*np.sin(w*9)+.21*np.cos(w*18)+.077*np.sin(w*47))
    cut=np.clip((band-.81)*8,0,1)
    form=.2+.61*np.sin(26*w)+.49*np.sin(14*w+7*v)+.17*np.cos(w*121)
    profile=np.clip(1-(u*2-1)**6,0,1)
    sky=cut*np.clip(form,0,1)*profile
    strand=.052*np.sin(39*w)+.046*np.sin(73*w)+.042*np.sin(162*w)+.032*np.sin(258*w)
    light=profile*(.34+.36*np.sin(13*v+4*w)+.26*np.sin(27*w+5*v))
    streaks=np.maximum(0,np.cos(w*99))**9+.62*np.maximum(0,np.sin(w*279))**4
    layers=[np.clip((.78+.19*profile+strand)*.76,0,1),sky,np.clip(light*streaks,0,1),np.ones_like(u)]
    im=bpy.data.images.new('Silk • anisotropy',width=n,height=n,alpha=False)
    im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(np.stack(layers,axis=-1).astype('f').ravel())
    im.pack()
    return im

def surfaces(only=None):
    film=filaments()
    for mat in bpy.data.materials:
        name=mat.name
        if only and name!=only:continue
        if name.startswith('FaceInk') or not mat.node_tree:continue
        m=mat.node_tree
        shader=m.nodes.get('Principled BSDF')
        if not shader or not shader.inputs['Base Color'].links:continue
        color=shader.inputs['Base Color'].links[0].from_socket
        emit=next((n for n in m.nodes if n.type=='EMISSION'),None)
        hair=name=='Locks'
        gold='Gold' in name or 'METAL' in name
        gem='gem' in name.lower()
        skin='skin' in name.lower()
        cloth=name in ('BODY_VELVET_PILE','BODY_VELVET','BODY_SATIN','BODY_LACE','BODY_SILK','BODY','Velvet','Satin','Hosiery','BeretVelvet')
        def plug(input,value):
            if isinstance(value,bpy.types.NodeSocket):m.links.new(value,input)
            else:input.default_value=value
        col=0
        def node(name):
            nonlocal col
            n=m.nodes.new('ShaderNode'+name)
            n.location=(-5800+(col//4)*227,790-(col%4)*462)
            col+=1
            return n
        def calc(fn,a,b):
            n=node('Math');n.operation=fn;plug(n.inputs[0],a);plug(n.inputs[1],b)
            return n.outputs[0]
        def mult(x,y):return calc('MULTIPLY',x,y)
        def mix(fn,a,b,f=1):
            n=node('MixRGB');n.blend_type=fn
            for i,val in enumerate([f,a,b]):plug(n.inputs[i],val)
            return n.outputs[0]
        def fade(x,a,b):
            n=node('MapRange');n.interpolation_type='SMOOTHSTEP';n.clamp=True
            for i,val in enumerate([x,a,b]):plug(n.inputs[i],val)
            return n.outputs[0]
        geo=node('NewGeometry')
        def dot(v):
            n=node('VectorMath');n.operation='DOT_PRODUCT'
            plug(n.inputs[0],geo.outputs['Normal']);plug(n.inputs[1],v)
            return n.outputs['Value']
        incidence=dot(geo.outputs['Incoming'])
        key=dot((-.46,-.62,.63))
        rim=dot((-.87,.04,.49))
        # Graphic plane break with a broad reflected fill.
        if hair or cloth:
            color=mix('MULTIPLY',color,(.52,.36,.62,1),mult(fade(key,.21,-.31),.76 if hair else .57))
            color=mix('MULTIPLY',color,(1.21,1.17,1.25,1),fade(key,.16,.93))
        if hair:
            response=node("UVMap");response.uv_map="SilkResponse"
            part=node("SeparateXYZ");plug(part.inputs[0],response.outputs[0])
            rim_gain=part.outputs[0];spark=part.outputs[1]
            sampler=node('TexImage');sampler.image=film;sampler.extension='EXTEND'
            masks=node('SeparateColor');plug(masks.inputs[0],sampler.outputs[0])
            color=mix('MULTIPLY',color,mult(masks.outputs[0],1.42))
            top=mult(fade(key,-.14,.55),masks.outputs[1])
            color=mix('ADD',color,(.36,.068,.093,1),mult(top,spark))
            color=mix('ADD',color,(.07,.014,.019,1),mult(spark,mult(masks.outputs[2],fade(key,-.19,.63))))
            color=mix('MULTIPLY',color,(.88,.79,.82,1),fade(incidence,.54,.07))
            # Reflected light through the fine edges of each turning lock.
            bright=mult(fade(key,.06,.36),fade(incidence,.67,.23))
            color=mix('ADD',color,(.217,.04,.041,1),mult(bright,rim_gain))
            color=mix('MULTIPLY',color,(1.02,1.,1.13,1))
        if cloth:
            tex=node('TexNoise')
            plug(tex.inputs[0],node('TexCoord').outputs['Object'])
            tex.inputs["Scale"].default_value=19. if 'velvet' in name.lower() else 8.6
            tex.inputs['Detail'].default_value=2.
            grain=0 if name=='BODY_VELVET_PILE' else .075 if name=='BODY_SILK' else .91 if 'velvet' in name.lower() else .34
            color=mix('MULTIPLY',color,calc("ADD",1.-grain*.5,mult(tex.outputs["Fac"],grain)))
            if name=='BODY_VELVET_PILE':
                color=mix('MULTIPLY',color,(1.05,1.08,1.02,1),fade(incidence,.67,.29))
            elif name in ('BODY_VELVET','BeretVelvet','Velvet'):
                color=mix('ADD',color,(.021,.008,.029,1),mult(fade(incidence,.61,.04),fade(key,-.2,.63)))
            elif name=='BODY_SILK':
                # The white gathers already receive a broad diffuse highlight.
                # Retain a single narrow silk glint on the ridge.
                color=mix('MULTIPLY',color,(.9,.9,.92,1))
                sheen=mult(fade(key,.65,.89),fade(incidence,.32,.75))
                color=mix('MULTIPLY',color,(1.08,1.06,1.04,1),sheen)
            elif name in ('BODY_SATIN','Satin'):
                sheen=mult(fade(key,.17,.93),fade(incidence,.11,.65))
                color=mix('MULTIPLY',color,(1.18,1.14,1.14,1),sheen)
        if gold or gem:
            glint=calc('POWER',calc('MAXIMUM',0,dot((-.28,-.85,.445))),23)
            color=mix('ADD',color,(1.,.86,.54,1),glint)
        if skin:
            color=mix('MULTIPLY',color,(.91,.49,.49,1),mult(fade(key,.25,-.38),.7))
        if hair or cloth or skin or gold:
            intensity=1.27 if hair else .43 if skin else .028 if name=='BODY_VELVET_PILE' else .123 if cloth else .61
            rimA=mult(fade(rim,.64,.956),fade(incidence,.61,.17))
            if hair:rimA=mult(rimA,rim_gain)
            color=mix('ADD',color,(1.,.58,.31,1),mult(rimA,intensity))
        # A fine warm edge on grazing surfaces separates the planes
        # of a turning lock or silk fold independently of the lights.
        if skin or hair or cloth or gold:
            ink=(.282,.036,.038,1) if skin else (.115,.008,.035,1) if hair else (.131,.034,.044,1)
            slope=.245 if skin else .34 if cloth else .26
            strength=.72 if skin else .82 if hair else .59
            color=mix('MIX',color,ink,mult(fade(incidence,slope,.028),strength))
        m.links.new(color,shader.inputs['Base Color'])
        if emit:m.links.new(color,emit.inputs[0])

def backdrop(scene):
    tree=scene.world.node_tree
    bg=tree.nodes.get('Background')
    bg.inputs[0].default_value=(1.0,.886,.88,1)
    bg.inputs[1].default_value=.74
    out=next(n for n in tree.nodes if n.type=='OUTPUT_WORLD')
    n=tree.nodes.new('ShaderNodeLightPath')
    paper=tree.nodes.new('ShaderNodeBackground')
    paper.inputs[0].default_value=(.824,.737,.738,1)
    mixed=tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(n.outputs['Is Camera Ray'],mixed.inputs[0])
    tree.links.new(bg.outputs[0],mixed.inputs[1])
    tree.links.new(paper.outputs[0],mixed.inputs[2])
    tree.links.new(mixed.outputs[0],out.inputs[0])
    n.location=(-300,-120);paper.location=(0,-300);mixed.location=(320,0);out.location=(600,0)
