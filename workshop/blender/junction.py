"""Seat the top of the neck inside the skull throughout a head turn."""
import bpy,numpy as np
def apply():
    me=bpy.data.objects['CelestialIdol'].data
    rgb=me.color_attributes.active_color
    xyz=np.empty((len(me.vertices),3),'f')
    col=np.empty((len(me.vertices),4),'f')
    me.vertices.foreach_get('co',xyz.ravel())
    rgb.data.foreach_get('color_srgb',col.ravel())
    rings=xyz[:4*112].reshape(4,112,3)
    assert np.allclose(-rings[:,0,2],[5,7,8.5,9])
    # Give the nape and throat a rounded insertion. The two rows below
    # the jaw retain their radius at the collar.
    a=np.arange(112)*np.pi/56
    for i,(h,k) in enumerate([(-.45,.245),(4.30,1.235),(7.47,1.032)]):
        u=rings[i]
        u[:,:2]=[0,.6]+(u[:,:2]-[0,.6])*k
        u[:,0]+=[.16,.123,.045][i]
        u[:,2]=-h
        col[i*112:(i+1)*112,:3]=np.array([[227,155,150],[232,163,155],[212,141,134]][i])/255+np.cos(a[:,None])*[.015,.01,.01]
    # Fade the directional band at the top of the throat. Otherwise
    # the exposed underside of the jaw has a bright triangle next to it.
    uv=me.uv_layers["Pleat"]
    loops=np.empty(len(me.loops),'i')
    me.loops.foreach_get('vertex_index',loops)
    coords=np.empty((len(loops),2),'f')
    uv.data.foreach_get('uv',coords.ravel())
    for i,mask in enumerate([0.,0.,.45,.92]):
        coords[loops//112==i,1]*=mask
    uv.data.foreach_set('uv',coords.ravel())
    me.vertices.foreach_set('co',xyz.ravel())
    rgb.data.foreach_set('color_srgb',col.ravel())
    me.update()
if __name__=='__main__':apply()
