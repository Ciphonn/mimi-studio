"""Bake short-range contact shadows into diffuse pigments; no runtime AO pass."""
from math import sin,cos,pi,sqrt
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import numpy as np
import bpy

def contact():
    objects=[o for o in bpy.data.objects if o.type=='MESH' and o.data.color_attributes.active_color and not o.data.materials[0].name.startswith('FaceInk')]
    verts=[];polys=[]
    for ob in objects:
        begin=len(verts)
        verts.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
        polys.extend(tuple(begin+i for i in f.vertices) for f in ob.data.polygons)
    tree=BVHTree.FromPolygons(verts,polys)
    # Visibility in a fixed Fibonacci sphere works for two-sided embroidery.
    count=20
    rays=[]
    for i in range(count):
        z=(i+.5)*2/count-1
        rays.append(V((sqrt(1-z*z)*cos(2.4*i),sqrt(1-z*z)*sin(2.4*i),z)))
    for ob in objects:
        mesh=ob.data
        color=mesh.color_attributes.active_color
        skin=mesh.materials[0].name.startswith('FaceSkin')
        hair=ob.name.startswith(('Swing','Rose'))
        strength=.39 if skin else .72 if hair else .59
        # Swinging gold cannot carry the fixed shadow of a neighbouring curl.
        # Only bake the recesses within each piece, using a shorter ray reach.
        caster,reach=tree,3.5
        if ob.name.startswith('SwingDropEar'):
            caster=BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],
                                        [tuple(p.vertices) for p in mesh.polygons])
            strength,reach=.29,.65
        n=len(mesh.vertices)
        ao=np.zeros(n,dtype=np.float32)
        mat=ob.matrix_world
        for i,v in enumerate(mesh.vertices):
            p=mat@v.co
            normal=v.normal
            amount=0
            for d in rays:
                distance=caster.ray_cast(p+d*.049,d,reach)[3]
                if distance is not None:
                    amount+=(1-distance/reach)
            ao[i]=max(0.,min(1.,(amount/count-.27)*1.82))
        # Blur over two edges on each shell. Do not blur across separated ornaments.
        indices=np.empty(2*len(mesh.edges),dtype=np.int32)
        mesh.edges.foreach_get('vertices',indices)
        a=indices[::2];b=indices[1::2]
        degree=np.bincount(indices,minlength=n)+2
        for _ in range(3):
            ao=(2*ao+np.bincount(a,weights=ao[b],minlength=n)+np.bincount(b,weights=ao[a],minlength=n))/degree
        pixels=np.empty(n*4,np.float32)
        color.data.foreach_get('color',pixels)
        pixels=pixels.reshape(-1,4)
        pixels[:,:3]*=(1-strength*ao[:,None]*np.array([.46 if skin else .84,1,.82]))
        color.data.foreach_set('color',pixels.ravel())
