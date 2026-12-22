"""Pleat markings in garment coordinates. Each repeat follows a sewn panel
from the top elastic over the crest and back under the lower fold."""
import bpy
import numpy as np

def bias(a,side):
    # The silk surface, lining and UVs all share the same dart positions.
    return 6*(a-(-.93 if side<0 else -.023))+.22*np.sin(3*a+.4)

def pattern(mesh,dist):
    # Keep the coordinates continuous across a panel boundary. Only the
    # seam that closes the cylinder needs separate values at the same vertex.
    uv=mesh.uv_layers.new(name='Pleat')
    layer=np.full((len(mesh.loops),2),.005,'f')
    faces=[f for f in mesh.polygons if f.material_index==mesh.materials.find('BODY_SILK')]
    assert len(faces)==2*34*192
    v=np.interp(dist,[9.86,13.72,17.21],[.02,.5,.98])
    a=np.arange(193)*2*np.pi/192
    for side,sign in enumerate((-1,1)):
        u=.5+bias(a,sign)/(2*np.pi)
        for row in range(len(dist)-1):
            for i in range(192):
                face=faces[(side*34+row)*192+i]
                start=face.loop_start
                layer[start:start+4]=[(u[i],v[row]),(u[i],v[row+1]),(u[i+1],v[row+1]),(u[i+1],v[row])]
    uv.data.foreach_set('uv',layer.ravel())
    mesh.update()

def dye():
    n=768
    y,x=np.mgrid[0:n,0:n]/(n-1)
    u=2*x-1
    t=np.clip((y-.02)/.48,0,1)
    v=np.clip((y-.5)/.48,0,1)
    def ease(a):
        a=a.clip(0,1)
        return a*a*(3-2*a)
    def side(a,w=.024):
        return ease(.5+a/w)
    def edge(a,w):
        return np.exp(-(a/w)**2)
    def paint(target,amount):
        nonlocal rgb
        rgb+=np.clip(amount,0,1)[...,None]*(np.array(target)-rgb)
    rgb=np.ones((n,n,3))
    # Light passes through the pleat on the bias. Its two flanks have
    # different widths because one edge folds underneath its neighbour.
    dart=u+.063-.041*t
    face=np.abs(dart)-(.07+.67*t)
    paint([.964,.87,.84],.42+.35*t)
    paint([.91,.77,.74],.43*side(face))
    paint([.54,.24,.29],.62*edge(face-.018,.029))
    paint([1.,.99,.91],edge(face+.055,.047))
    paint([.84,.66,.63],.57*side(dart-.27*t)*side(-face))
    paint([.94,.82,.81],side(-dart-.21*t)*side(-face)*.78)
    paint([1.,1.,1.],.87*edge(dart+.22*t,.026))
    paint([1.,1.,1.],.39*side(.36*t-np.abs(dart-.6*t))*(1-t))
    paint([.57,.35,.39],.4*edge(np.abs(u)-1,.09))
    # The lower edge curls away from the light. Three pointed darts
    # converge at the lower binding, leaving a strip of warm reflected light.
    form=np.abs(u+.025)-(.81-.62*v)
    inner=np.abs(u-.04)-(.24+.19*v)
    underside=side(y-.536,.049)
    paint([.985,.91,.91],underside)
    paint([.75,.51,.52],underside*.73*side(form))
    paint([.855,.705,.72],underside*.81*side(-inner))
    paint([1.,1.,.955],underside*.84*side(inner-.057)*side(-form+.004))
    paint([.59,.3,.34],underside*.56*edge(form-.04,.036))
    paint([1.,.96,.93],underside*.84*edge(form+.082,.074))
    paint([.64,.39,.39],underside*.76*edge(np.abs(u)-1,.12))
    paint([1.,.97,.96],edge(y-.50,.019))
    paint([1.,1.,1.],.18*edge(y-.23,.28))
    paint([.66,.35,.39],.37*side(t-.83)*edge(v-.06,.025)*side(.66-np.abs(u)))
    paint([1.,1.,1.],1-ease((y-.02)/.064)*ease((.98-y)/.026))
    # Catch light along narrow raised ridges and divide the broad planes
    # into tapered satin facets, with reflected peach on the return.
    crease=y-.5
    mask=ease((y-.035)/.065)*ease((.966-y)/.1)
    k=mask*(1-underside)
    plane=side(dart+.58*t,.026)*side(.28*t-dart,.035)
    paint([1.,.96,.91],k*plane*.47)
    paint([.95,.78,.75],k*side(dart-.29*t,.02)*side(-face)*.44)
    paint([.79,.544,.525],k*side(-dart-.57*t,.027)*side(-face)*.33)
    paint([.88,.7,.65],k*edge(u+.006+.025*t,.142)*.36)
    paint([1.,1.,.972],k*edge(dart+.54*t,.026)*.99)
    paint([1.,1.,1.],k*side(.054*(1-t)-np.abs(u-.116+.34*t),.011))
    paint([1.,.984,.98],k*edge(dart-.25*t,.014)*.71)
    paint([.62,.38,.365],k*edge(face+.003,.015)*.68)
    paint([1.,.986,.943],k*edge(face+.053,.038)*.96)
    under=mask*underside
    paint([.68,.454,.45],under*.38*side(.24-np.abs(u-.34*v),.034))
    paint([1.,.938,.894],under*.71*side(.45*(1-v)-np.abs(u+.62*v),.036))
    paint([.667,.431,.48],under*edge(u-.06+.15*v,.028)*.52)
    paint([1.,1.,.994],edge(crease,.016)*.93)
    im=bpy.data.images.new('Pearl silk • pressed pleats',width=n,height=n,alpha=False)
    im.pixels.foreach_set(np.concatenate([rgb,np.ones((n,n,1))],axis=-1).astype('f').ravel())
    im.pack()
    return im

def attach(mat):
    tree=mat.node_tree
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.name='Pleats'
    tex.image=dye()
    tex.interpolation='Linear'
    tex.location=(-960,50)
    tree.links.new(tex.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])

def shade(mat):
    tree=mat.node_tree
    node=tree.nodes.new('ShaderNodeMixRGB')
    node.blend_type='MULTIPLY'
    node.inputs[0].default_value=1.
    node.location=(-390,190)
    col=next(n for n in tree.nodes if n.type=='VERTEX_COLOR')
    tree.links.new(col.outputs[0],node.inputs[1])
    tree.links.new(tree.nodes['Pleats'].outputs[0],node.inputs[2])
    tree.links.new(node.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])

if __name__=='__main__':
    tex=bpy.data.materials['BODY_SILK'].node_tree.nodes['Pleats']
    tex.image=dye()
