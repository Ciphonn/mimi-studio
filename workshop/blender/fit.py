"""Pair the stud and pendulum pivots with mirrored attachment points on the lobes."""
import bpy, numpy as np
from mathutils import Vector
def apply():
    ear=bpy.data.objects['Ears • helix'].data
    pos=np.empty((len(ear.vertices),3),'f')
    ear.vertices.foreach_get('co',pos.ravel())
    pos[:,2]=1.109*pos[:,2]-.159
    col=np.empty((len(pos),4),'f')
    dye=ear.color_attributes.active_color
    dye.data.foreach_get('color_srgb',col.ravel())
    for group in col.reshape(2,-1,4):
        # Emphasize the inner ridge and helix with a warm reflected edge.
        group[54*6:54*10,:3]=.32*group[54*6:54*10,:3]+.68*np.array([1.,.875,.832])
        group[54*14:,:3]=.18*group[54*14:,:3]+.82*np.array([1.,.859,.805])
    ear.vertices.foreach_set('co',pos.ravel())
    dye.data.foreach_set('color_srgb',col.ravel())
    ear.update()
    crown=bpy.data.objects['RoseCrown'].data
    for s,i in [(-1,107194),(1,109171)]:
        drop=bpy.data.objects['SwingDropEar'+str(s)]
        p=Vector((s*7.2,-1.93,-4.98))
        offset=p-drop.location
        for v in crown.vertices[i:i+198]:v.co+=offset
        drop.location=p
    crown.update()
    bpy.context.view_layer.update()
if __name__=='__main__':apply()
