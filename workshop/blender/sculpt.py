"""Mesh utilities, eyelid closure and a common material palette."""
from pathlib import Path
import json
import numpy as np
import bpy

root=Path(__file__).parent
def smooth(x):
    t=x.clip(0,1)
    return t*t*(3-2*t)

def positions(vertices):
    data=np.empty(3*len(vertices),np.float32)
    vertices.foreach_get('co',data)
    return data.reshape(-1,3).astype(float)

def write(vertices,xyz):
    vertices.foreach_set('co',xyz.astype('f').ravel())

def eyelid_contact(mesh):
    """Close both margins along the same curve even with a smile or brow raise."""
    from collections import Counter
    keys=mesh.shape_keys.key_blocks
    neutral=positions(keys[0].data)
    count=Counter(e for f in mesh.polygons for e in f.edge_keys)
    rim={i for e,n in count.items() if n==1 for i in e}
    for sign,side in [(-1,'Left'),(1,'Right')]:
        # The face builder creates one vertical strip at a time. The rim
        # starts and ends with a shared corner, with paired rows in between.
        ids=sorted(i for i in rim if sign*neutral[i,0]>1 and abs(neutral[i,2])<2 and neutral[i,1]<0)
        a,b=np.asarray(ids[1:-1]).reshape(-1,2).T
        assert len(a)>30 and np.all(b==a+1)
        for name in ('eyeBlink','browDown','cheekSquint','mouthSmile'):
            k=keys.get(name+side)
            if k is None:continue
            target=positions(k.data)
            compare=target if name=='eyeBlink' else target-neutral
            delta=(compare[b]-compare[a])*.5
            # Feather back into the adjacent cheek and brow strips.
            for j,w in enumerate((1.,.7,.37,.12)):
                target[a-j]+=w*delta
                target[b+j]-=w*delta
            write(k.data,target)
    mesh.update()

def pigments(ob,xyz):
    """Adjust textile and hair midtones in the same palette for all views."""
    data=ob.data
    attr=data.color_attributes.active_color
    if not attr or attr.domain!='POINT':return
    n=len(xyz)
    slots=np.empty(len(data.polygons),np.int32)
    loops=np.empty(len(data.loops),np.int32)
    count=np.empty(len(slots),np.int32)
    data.polygons.foreach_get('material_index',slots)
    data.polygons.foreach_get('loop_total',count)
    data.loops.foreach_get('vertex_index',loops)
    index=np.zeros(n,np.int32)
    index[loops]=np.repeat(slots,count)
    colors=np.empty(n*4,np.float32)
    attr.data.foreach_get('color',colors)
    col=colors.reshape(-1,4)[:,:3]
    for i,mat in enumerate(data.materials):
        mask=index==i
        a=col[mask]
        name=mat.name
        if name=='Locks':
            # Raise the plum shadows and temper the broad salmon reflection.
            t=smooth((a[:,0]-.24)/.69)[:,None]
            hi=(.86,.89,.93) if not ob.name.startswith('SwingTail-1') else (.94,1.,.99)
            low=(1.28,1.48,1.36) if ob.name=='SwingFringe' else (1.19,1.32,1.21)
            a=a*((1-t)*low+t*hi)+(.008,.004,.005)
        elif name=='BODY_SKIN':a*=np.array((.974,.89,.885))
        elif name in ('BODY','BODY_LACE','BODY_SILK','BODY_SATIN','BODY_VELVET','BODY_VELVET_PILE'):
            wine=smooth((a[:,0]-a[:,2]-.01)/.074)[:,None]
            silk=smooth((a[:,1]-.13)/.27)[:,None]
            glove=smooth((abs(xyz[mask,0])-22)/5)[:,None]
            base=(1-glove)*(1.14,1.29,1.07)+glove*(.927,1.06,.964)
            dye=(1-wine)*base+wine*(.981,1.47,1.26)
            a*=dye*(1-silk)+silk*(.96,.936,.956)
        elif name=='Velvet':a*=np.array((1.43,1.42,1.25))
        elif name=='Satin':a*=np.array((1.06,1.36,1.25))
        elif name.startswith('FaceInk') and ob.name.startswith('Lashes'):a*=np.array((1.16,1.24,1.19))
        elif ob.name.startswith('Ears'):a*=np.array((1.07,1.09,1.13))
        col[mask]=a.clip(0,1)
    attr.data.foreach_set('color',colors)
