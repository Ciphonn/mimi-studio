"""Fit the cheeks with local quadratic patches in the neutral head frame."""
from collections import Counter
from mathutils.kdtree import KDTree
import numpy as np
from sculpt import positions,write,smooth

def tree(vertices):
    index=KDTree(len(vertices))
    for i,p in enumerate(vertices):index.insert(p,i)
    index.balance()
    return index

def unit(v):
    return v/max(1.e-8,np.linalg.norm(v))

def fair(ob,makeup):
    mesh=ob.data
    mesh.update()
    keys=mesh.shape_keys.key_blocks
    poses=np.stack([positions(k.data) for k in keys])
    rest=poses[0]
    normal=np.empty(3*len(rest),'f')
    mesh.vertices.foreach_get('normal',normal)
    normal=normal.reshape(-1,3).astype(float)
    count=Counter(edge for poly in mesh.polygons for edge in poly.edge_keys)
    edge=sorted({v for pair,n in count.items() if n==1 for v in pair})
    boundary=tree(rest[edge])
    d=np.fromiter((boundary.find(p)[2] for p in rest),float)
    x,y,z=rest.T
    # Keep the eye and lip margins, chin pole, nose tip and cranium in place.
    fade=smooth((-y-2.)/3.5)*smooth((2.45-z)/2.4)*smooth(d/.78)
    fade*=smooth((z+9.13)/1.32)
    fade*=1-.94*np.exp(-((z+2.8)/1.52)**4-(x/.93)**4)
    fade[edge]=0
    # Weight by patch area. The front quad strips are denser beside the lids.
    quads=np.array([tuple(f.vertices) for f in mesh.polygons if len(f.vertices)==4])
    a,b,c,e=rest[quads].transpose(1,0,2)
    areas=np.linalg.norm(np.cross(c-a,e-b),axis=1)/8
    cells=np.bincount(quads.ravel(),weights=areas.repeat(4),minlength=len(rest))
    radius=1.33
    surface=tree(rest)
    field=poses.transpose(1,0,2).reshape(len(rest),-1)
    fitted=field.copy()
    for i in np.flatnonzero(fade>0):
        ids=sorted(j for _,j,_ in surface.find_range(rest[i],radius*2.95))
        delta=(rest[ids]-rest[i])/radius
        weights=cells[ids]*np.exp(-2.1*np.square(delta).sum(axis=1))
        n=unit(weights@normal[ids])
        u=unit(np.cross(n,[0,0,1]))
        v=np.cross(n,u)
        a,b=delta@u,delta@v
        basis=np.stack([np.ones_like(a),a,b,a*a,a*b,b*b])
        system=basis*weights@basis.T
        system[3:,3:]+=np.eye(3)*weights.sum()*.008
        # Use exactly the same coordinates for every expression, so mixing
        # the keys before or after fitting gives the same surface.
        coeff=(np.linalg.solve(system,[1.,0.,0.,0.,0.,0.])@basis)*weights
        fitted[i]+=fade[i]*(np.einsum('i,ij->j',coeff,field[ids])-field[i])
    result=fitted.reshape(len(rest),-1,3).transpose(1,0,2)
    assert np.array_equal(poses[:,edge],result[:,edge])
    for key,data in zip(keys,result):write(key.data,data)
    write(mesh.vertices,result[0])
    mesh.update()
    # Keep the tiny cheek strokes seated just above the skin.
    delta=result[0]-rest
    paint=makeup.data
    xyz=positions(paint.vertices)
    shift=np.zeros_like(xyz)
    for i,p in enumerate(xyz):
        near=surface.find_n(p,8)
        ds=np.array([d for _,_,d in near])
        weight=1/(.006+ds**2)
        shift[i]=weight@delta[[j for _,j,_ in near]]/weight.sum()
    write(paint.vertices,xyz+shift)
    for key in paint.shape_keys.key_blocks:write(key.data,positions(key.data)+shift)
    paint.update()
