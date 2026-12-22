import bpy,numpy as np
from pathlib import Path
def apply():
    mesh=bpy.data.objects['CelestialIdol'].data
    p=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',p.ravel())
    with np.load(Path(__file__).with_name('tailor.npz')) as fit:
        i=fit['i'];dp=fit['dp']
        assert abs(p[i]-fit['basis']).max()<.002
        p[i]+=dp
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from stitch import finish
    c=np.empty((len(p),4),'f')
    mesh.color_attributes['Col'].data.foreach_get('color_srgb',c.ravel())
    finish(p,c,i)
    mesh.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    mesh.vertices.foreach_set('co',p.ravel())
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:
            key.data.foreach_get('co',p.ravel())
            p[i]+=dp
            finish(p,None,i)
            key.data.foreach_set('co',p.ravel())
    mesh.update()
if __name__=='__main__':apply()
