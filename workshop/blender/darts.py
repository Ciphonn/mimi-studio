from pathlib import Path
import numpy as np
def ramp(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
def apply():
    from figure import get
    ob,p,c=get()
    with np.load(Path(__file__).with_name('cut.npz')) as fit:
        i=fit['i']
        assert np.max(np.abs(p[i]-fit['rest']))<.02, 'Fit requires the same bind mesh'
        x,y,z=p[i].T
        u=abs(x);h=-z;d=-y
        g=lambda a:np.exp(-a*a)
        # Keep the joint socket out of the fitter.
        ease=1-ramp((u-6.9)/3.25)*ramp((12.8-d)/3.6)*ramp((29.5-h)/3.6)
        p[i]+=fit['dp']*ease[:,None]
        # Redistribute the lateral arc from the upper edge toward the lower stay.
        side=ramp((d-5.7)/3.4)*ramp((u-7.1)/3.4)*ramp((14.9-u)/2.3)
        p[i,2]-=side*(.37*g((h-26)/3.15)+.47*g((h-29)/2.91))
        p[i,2]-=.21*ramp((d-6)/4)*g((h-32)/1.84)*g((u-6.38)/3.7)
        v,depth,height=abs(p[i]).T
        arc=ramp((depth-4.6)/3.3)*ramp((v-7.0)/3.3)*ramp((14.95-v)/2.15)
        arc*=ramp((height-20.7)/4.2)*ramp((34-height)/3.2)
        radial=np.stack((v-6.50,depth-9.82,height-28.55),1)
        r=np.linalg.norm(radial/[5.59,6.17,5.14],axis=1)
        shift=(1/np.maximum(r,.5)-1)*arc
        p[i,0]+=np.sign(x)*radial[:,0]*shift*.78
        p[i,1]-=radial[:,1]*shift*.60
        p[i,2]-=radial[:,2]*shift*.57
        # Preserve a finite allowance between fabric and body through the turn.
        skin=(i<3566)
        gap=ramp((v-8)/3.2)*ramp((height-23)/3.7)*ramp((33-height)/2.)*ramp((depth-5.6)/3.7)
        p[i,0]-=np.sign(x)*gap*(.27*skin+.18*g((height-30.2)/1.87))
        p[i,1]+=gap*(.11*skin+.21*g((height-30.9)/2.31))
        p[i,2]+=gap*.29*g((height-31.)/1.92)
        # Keep the apex high, ease the side into the armhole and smooth the lower arc.
        u,d,h=abs(p[i]).T
        centre=ramp((d-10.3)/4.85)*ramp((u-1.4)/3.2)
        p[i,2]+=.44*centre*g((h-26.6)/3.82)
        p[i,1]+=centre*(.15*g((h-27.4)/1.38)-.09*g((h-25.1)/1.77))
        p[i,2]+=arc*.26*g((h-24.9)/2.37)
        # More light on the curved pile above the underwire.
        velvet=(i>=3566)&(i<3566+108*26)
        bloom=.073*g((h-25.44)/2.69)*g((u-7.14)/3.75)
        c[i,:3]+=(velvet*bloom)[:,None]*[1.,.82,1.15]
    ids=np.arange(len(p))
    skin=(ids<3566)|((ids>=39830)&(ids<41190))|((ids>=62408)&(ids<63768))
    i=np.where(skin&(p[:,2]<-13.5)&(p[:,2]>-21)&(p[:,1]<0))[0]
    x,y,z=p[i].T
    u=abs(x);h=-z
    g=lambda d:np.exp(-d*d)
    span=ramp((u-1.6)/2.4)*ramp((13-u)/3.75)*ramp((-y-.65)/2.35)
    d=h-(17.77-.141*u+.002*(u-6)**2+.36*ramp((u-6)/6))
    ridge=g(d/.48)
    shade=g((d-.51)/.36)
    p[i,1]-=span*(.038*ridge-.021*shade)
    p[i,2]+=span*.26*g(d/2.45)
    # A scalar distance is interpolated across the triangles before shading.
    # This keeps a thin continuous contour even where vertices are farther apart.
    track=np.zeros((len(p),4),'f')
    track[p[:,2]<-18,:3]=1
    track[i,:3]=np.clip(.5+(d[:,None]-.29)/3.7,0,1)
    track[i,3]=span
    ob.data.attributes.new('Clavicle','FLOAT_COLOR','POINT').data.foreach_set('color',track.ravel())
    ob.data.color_attributes.active_color=ob.data.color_attributes['Col']
    c.clip(0.,1.,out=c)
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    ob.data.update()
def shade():
    import bpy
    tree=bpy.data.materials['BODY_SKIN'].node_tree
    source=next(n for n in tree.nodes if n.type=='VERTEX_COLOR' and n.layer_name=='Col')
    dest=[link.to_socket for link in source.outputs[0].links]
    attribute=tree.nodes.new('ShaderNodeAttribute')
    attribute.attribute_name='Clavicle'
    scale=tree.nodes.new('ShaderNodeValToRGB')
    scale.label='Clavicle • reflected light and contour'
    gradient=scale.color_ramp
    gradient.interpolation='EASE'
    stops=[(.24,(1,1,1)),(.39,(1.11,1.2,1.17)),(.462,(1.01,1.04,1.03)),(.51,(.54,.23,.27)),(.56,(.81,.58,.59)),(.86,(1,1,1))]
    for j,(v,color) in enumerate(stops):
        e=gradient.elements[j] if j<2 else gradient.elements.new(v)
        e.position=v
        e.color=(*color,1)
    mix=tree.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    attribute.location=(-1290,870);scale.location=(-1070,870);mix.location=(-740,830)
    tree.links.new(attribute.outputs['Fac'],scale.inputs[0])
    tree.links.new(attribute.outputs['Alpha'],mix.inputs[0])
    tree.links.new(source.outputs[0],mix.inputs[1])
    tree.links.new(scale.outputs[0],mix.inputs[2])
    for socket in dest:tree.links.new(mix.outputs[0],socket)
if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bodice'))
    apply()
    shade()
