import runpy
# Recreate the orthographic cameras and four packed design plates.
runpy.run_path(str(here.parent/'blender/references.py'))['setup'](bpy.context.scene,here.parent)
bpy.context.view_layer.update()
head=bpy.data.objects['Head']
from mathutils import Vector
pivot=bpy.data.objects.new('Neck Pivot',None)
bpy.context.scene.collection.objects.link(pivot)
pivot.empty_display_type='SPHERE'
pivot.empty_display_size=.72
pivot.parent=head.parent
pivot.location=(0,.7,-4.47)
head.parent=pivot
head.location-=Vector(pivot.location)
bpy.context.view_layer.update()
for obj in head.children_recursive:
 if obj.type!='MESH' or not obj.data.shape_keys:continue
 for key in list(obj.data.shape_keys.key_blocks)[1:]:
  name=key.name
  if name not in head:
   head[name]=0.
   head.id_properties_ui(name).update(min=0.,max=1.)
  driver=key.driver_add('value').driver
  driver.type='AVERAGE'
  var=driver.variables.new()
  var.name='face'
  var.targets[0].id=head
  var.targets[0].data_path='["'+name+'"]'
print('Head properties',len(head.keys()),'pivot location',pivot.matrix_world.translation,'head origin',head.matrix_world.translation)
# A clean front view and a separate set of reusable design guides.
bpy.context.scene.render.film_transparent=True
bpy.context.scene.view_settings.view_transform='Standard'
bpy.data.texts.new("Studio notes").write("""Mimi | Anatomy study
Use PoseRig in Pose Mode for the arms, wrists and fingers. Deltoid, ElbowBend and Ulna are driven by constraints.
Rotate Neck Pivot to pose the head. The shared facial controls are on Head under Custom Properties.
Four reference drawings are packed into collection 01. Enable overlays in corresponding axis-aligned orthographic views to compare them.
The studio adds real-time hair, cloth and arm controls and its own lighting.
""")
