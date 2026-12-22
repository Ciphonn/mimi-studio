"""Jaw contour, neck profile and shadow transition in anatomical coordinates."""
import numpy as np,bpy
from sculpt import positions,write,smooth

def pigment(me):
    col=me.color_attributes.active_color
    colors=np.empty((len(me.vertices),4),'f')
    col.data.foreach_get('color_srgb',colors.ravel())
    return colors*255
def store(me,colors):
    me.color_attributes.active_color.data.foreach_set('color_srgb',(colors/255).clip(0,1).ravel())

def cap(ob):
    """Replace the tiny closing polygon by staggered rings, with progressively
    fewer sectors. Sample the same cage in every morph target."""
    mesh=ob.data
    ids=np.array(mesh.polygons[-1].vertices)[::-1]
    assert len(ids)==162
    skip=set(ids.tolist())
    keep=np.array([k for k in range(len(mesh.vertices)) if k not in skip])
    ix=np.zeros(len(mesh.vertices),int);ix[keep]=np.arange(len(keep))
    faces=[tuple(ix[i] for i in p.vertices) for p in mesh.polygons if not skip.intersection(p.vertices)]
    rows=ids[None,:]+np.arange(1,10)[:,None]
    points=np.stack([positions(k.data) for k in mesh.shape_keys.key_blocks])
    colors=pigment(mesh)
    # A gentle improvement in longitudinal spacing keeps the tight strips by
    # the mouth at the lip, while untangling them as they approach the chin.
    assert abs(points[0,ids[66],0])<.02 and points[0,ids[132],0]>0
    for j,ring in enumerate(rows):
        p=points[0,ring]
        chord=np.linalg.norm(p-np.roll(p,1,axis=0),axis=1)
        t=np.r_[0,np.cumsum(np.roll(chord,-1))]
        target=np.r_[np.linspace(0,t[132],133)[:-1],np.linspace(t[132],t[-1],31)[:-1]]
        alpha=[.95,.89,.76,.55,.36,.207,.10,.04,.01][j]
        # Resample on the current surface. Motion deltas use identical weights.
        u=t[:-1]+alpha*(target-t[:-1])
        i=np.searchsorted(t,u,'right')-1
        f=((u-t[i])/(t[i+1]-t[i]))[:,None]
        aa=ring[i];bb=ring[(i+1)%len(p)]
        points[:,ring]=points[:,aa]*(1-f)+points[:,bb]*f
        colors[ring]=colors[aa]*(1-f)+colors[bb]*f
    # Reduce three outer sectors to one per band around the chin tip.
    # Give the bowl a quadratic falloff in height as its radius shrinks.
    centre=np.array([0.,-8.124,-9.49])
    nv=len(keep)
    pos=[points[:,keep]]
    pigment_layers=[colors[keep]]
    outer=ix[rows[0]]
    for n,radius in [(54,.63),(18,.33),(6,.15)]:
        inner=np.arange(nv,nv+n)
        i=rows[0][(np.arange(n)*162//n+162//(2*n))%162]
        pp=points[:,i].copy()
        delta=pp[0]-centre
        pp+=delta*[radius-1,radius-1,radius*radius-1]
        pos.append(pp);pigment_layers.append(colors[i])
        for k in range(n):
            a,b,c=outer[k*3:k*3+3]
            d=outer[(k*3+3)%len(outer)]
            s=inner[k];t=inner[(k+1)%n]
            faces.extend([(b,a,s),(c,b,s),(d,c,s,t)])
        outer=inner
        nv+=n
    faces.extend([tuple(outer[[3,2,1,0]]),tuple(outer[[0,5,4,3]])])
    coords=np.concatenate(pos,axis=1)
    new=bpy.data.meshes.new('Mandible')
    new.from_pydata(coords[0].tolist(),[],faces)
    new.materials.append(mesh.materials[0])
    new.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    attr=new.color_attributes.new(name='Pigment',type='BYTE_COLOR',domain='POINT')
    new.color_attributes.active_color=attr
    store(new,np.concatenate(pigment_layers))
    shell=bpy.data.objects.get(ob.name+' • contour')
    if shell:
        m=shell.material_slots[0].material
        shell.data=new
        shell.material_slots[0].link='OBJECT'
        shell.material_slots[0].material=m
    ob.data=new
    for old,data in zip(mesh.shape_keys.key_blocks,coords):
        k=ob.shape_key_add(name=old.name,from_mix=False)
        write(k.data,data);k.value=old.value
    bpy.data.meshes.remove(mesh)
    new.name=ob.name
    new["capStart"]=len(keep)
    new.update()

def mandible():
    cap(bpy.data.objects["Portrait • facial surface"])
    me=bpy.data.objects['Portrait • facial surface'].data
    pts=positions(me.vertices)
    x,y,z=pts.T
    # Round off the chin with an even roll into the jaw, holding the entire
    # lip opening and the ears. Work in neutral space for all morphs.
    low=smooth((-z-5.68)/2.2)*smooth((-y-1.45)/3.2)
    side=np.exp(-((abs(x)-2.68)/2.34)**2)
    dx=low*(.231*side*np.tanh(x/.95)+.058*np.tanh(x/.32))
    dz=low*(-.102*side+.018*np.exp(-(x/.41)**2)+.075*np.tanh(-x/.86))
    delta=np.column_stack((dx,np.zeros(len(x)),dz))
    for key in me.shape_keys.key_blocks:
        write(key.data,positions(key.data)+delta)
    write(me.vertices,pts+delta)
    col=pigment(me)
    # Keep the lip tint local and reduce the pale strip at the point.
    chin=low*smooth((-y-5.4)/2.5)
    col[:,:3]+=chin[:,None]*[0,4,6]
    store(me,col)
    me.update()

def throat():
    me=bpy.data.objects['CelestialIdol'].data
    xyz=positions(me.vertices)
    n=14*112
    x,y,z=xyz[:n].copy().T
    h=-z
    angle=np.arange(n)*2*np.pi/112
    assert np.allclose(h.reshape(-1,112)[:,0],[5,7,8.5,9,9.6,10,10.5,11,11.5,12,12.5,13,13.6,14.2])
    upper=smooth((h-6.)/2.1)*smooth((13.33-h)/.95)
    xyz[:n,0]+=upper*(.119+.344*np.sin(angle))
    write(me.vertices,xyz)
    # The sharp boundary belongs in the pixel shader, interpolating
    # signed distance avoids discontinuities at the coarse neck rings.
    weight=smooth((h-6.3)/1.65)*smooth((13.56-h)/1.26)
    weight*=smooth((np.cos(angle)+.92)/.45)
    lit=x+.813*(h-10.84)-.015
    offset=np.clip(.5+lit*.08,0,1)
    uv=me.uv_layers['Pleat']
    loops=np.empty(len(me.loops),'i')
    me.loops.foreach_get('vertex_index',loops)
    coords=np.empty((len(me.loops),2),'f')
    uv.data.foreach_get('uv',coords.ravel())
    # Other skin vertices use a constant UV outside this mask.
    slots=np.empty(len(me.polygons),'i')
    counts=np.empty(len(slots),'i')
    me.polygons.foreach_get('material_index',slots)
    me.polygons.foreach_get('loop_total',counts)
    skin=np.repeat(slots,counts)==me.materials.find('BODY_SKIN')
    coords[skin]=0
    assert skin[loops<n].all()
    coords[loops<n]=np.column_stack((offset,weight))[loops[loops<n]]
    uv.data.foreach_set('uv',coords.ravel())
    col=pigment(me)
    a=col[:n,:3]
    shadow=smooth((11.55-h)/2.49)
    turn=smooth((-np.sin(angle)-.34)/.58)
    warm=np.array([226,155,144])-shadow[:,None]*[31,38,35]
    warm-=np.exp(-((x+2.35)/1.1)**2)[:,None]*[11,9,6]
    warm+=turn[:,None]*[3,6,6]
    a+=(warm-a)*weight[:,None]
    store(me,col)
    me.update()

def shade():
    mat=bpy.data.materials['BODY_SKIN']
    tree=mat.node_tree
    def node(kind):
        n=tree.nodes.new('ShaderNode'+kind)
        n.location=(-5650+255*(len(tree.nodes)-start),-1320)
        return n
    start=len(tree.nodes)
    uv=node('UVMap');uv.uv_map='Pleat'
    sep=node('SeparateXYZ')
    tree.links.new(uv.outputs[0],sep.inputs[0])
    edge=node('MapRange');edge.interpolation_type='SMOOTHSTEP'
    edge.inputs[1].default_value=.48
    edge.inputs[2].default_value=.52
    # Project a short virtual chin lever onto the local shadow direction.
    # Read quaternion components in Blender axes and bound the shadow travel.
    shift=node('Math');shift.operation='SUBTRACT';shift.label='Chin shadow'
    shift.name='Chin shadow'
    tree.links.new(sep.outputs[0],shift.inputs[0])
    off=shift.inputs[1]
    drv=off.driver_add('default_value').driver
    drv.type='SCRIPTED'
    for i,key in enumerate('wxyza'):
        var=drv.variables.new()
        var.name=key;var.type='SINGLE_PROP'
        target=var.targets[0]
        target.id=bpy.data.objects['Head' if key=='a' else 'Neck Pivot']
        target.data_path='["jawOpen"]' if key=='a' else 'rotation_quaternion[%d]'%i
    drv.expression='0.08*min(1.55,max(-1.55,0.215*(-17.44*(x*y-z*w)-5.78*(x*z+y*w))-0.41*(-17.44*(y*z+x*w)+5.78*(x*x+y*y))+0.245*a+0.59))'
    tree.links.new(shift.outputs[0],edge.inputs[0])
    strength=node('Math');strength.operation='MULTIPLY'
    tree.links.new(sep.outputs[1],strength.inputs[0])
    tree.links.new(edge.outputs[0],strength.inputs[1])
    result=node('MixRGB')
    ink=tree.nodes['Principled BSDF'].inputs[0].links[0].from_node
    assert ink.type=='MIX_RGB' and ink.blend_type=='MIX'
    src=ink.inputs[1].links[0].from_socket
    tree.links.new(strength.outputs[0],result.inputs[0])
    tree.links.new(src,result.inputs[1])
    result.inputs[2].default_value=(1.,.704,.656,1)
    tree.links.new(result.outputs[0],ink.inputs[1])

def collar(first):
    # Roll the neckband down at the throat and up at the shoulders.
    # Keep the upper piping exactly on the same section as the edge.
    me=bpy.data.objects['CelestialIdol'].data
    xyz=positions(me.vertices)
    col=pigment(me)
    # Ease the sides into the shoulders below the binding, preserving
    # the dimension and angle of the visible neck above the collar.
    a=np.arange(112)*np.pi/56
    for j,(w,d) in enumerate([(.163,.028),(.49,.16),(.39,.097)],12):
        row=xyz[j*112:(j+1)*112]
        row[:,0]-=1.06*w*np.sin(a)
        row[:,1]+=1.06*d*np.cos(a)
    assert np.allclose(xyz[first],(0.,-3.44,-12.84),atol=.02)
    for base,n,m,v in [(first+j*80,80,1,v) for j,v in enumerate([0,.11,.57,.64,.66,.92,1])]+[(first+560,72,6,.648),(first+992,72,6,1),(first+1424,72,6,0)]:
        s=slice(base,base+n*m)
        a=np.repeat(np.arange(n)*2*np.pi/n,m)
        x,y,z=xyz[s].T
        dz=(.21*np.exp(-((np.sin(a)+.701)/.39)**2)-.26*np.exp(-(np.sin(a)/.27)**2))*smooth(np.cos(a)*2)
        dz-=.14*smooth(np.sin(a)*1.6)
        z+=dz*(1-.77*v)
        # Flare the lower binding around the trapezius. Apply the same
        # displacement to the matching 72-section gold trim.
        x+=1.06*(.53+.285*np.sin(a))*np.sin(a)*v**1.6
        y-=1.06*.12*np.cos(a)*v**1.6
        z+=1.06*.15*np.sin(a)**2*v**1.7
        if m==1:
            col[s,:3]*=[.87,.92,.99]
    write(me.vertices,xyz)
    store(me,col)
    me.update()
