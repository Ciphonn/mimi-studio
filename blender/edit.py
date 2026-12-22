import bpy
from pathlib import Path
here=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(here.parent/'public/Mimi.glb'),bone_heuristic='TEMPERANCE',import_pack_images=True)
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE' and o.data.bones.get('Hand.L'))
for side in ['L','R']:
 bones=rig.data.bones
 for a,b in [('Forearm','UpperArm'),('Hand','Forearm'),('ElbowBend','UpperArm')]:
  assert bones[a+'.'+side].parent==bones[b+'.'+side]
 for digit in ['Thumb','Index','Middle','Ring','Pinky']:
  for i in [1,2,3]:
   b=bones[digit+str(i)+'.'+side]
   assert b.parent==bones[('Hand' if i==1 else digit+str(i-1))+'.'+side]
 # Align helper tails with the bind forearm before adding the pose constraints.
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for side in ['L','R']:
 bones=rig.data.edit_bones
 cap=bones['Deltoid.'+side]
 cap.tail=cap.head+(bones['Forearm.'+side].head-cap.head)*.3
 for name in ('Ulna','ElbowBend'):
  bone=bones[name+'.'+side]
  assert bone.parent==bones['UpperArm.'+side]
  bone.tail=bone.head+(bones['Hand.'+side].head-bone.head)*(.53 if name=='Ulna' else .19)
bpy.ops.object.mode_set(mode='POSE')
for side in ['L','R']:
 cap=rig.pose.bones['Deltoid.'+side]
 c=cap.constraints.new('DAMPED_TRACK')
 c.target=rig;c.subtarget='Forearm.'+side;c.track_axis='TRACK_Y';c.influence=.5
 for name,weight in [('Ulna',1.),('ElbowBend',.5)]:
  bone=rig.pose.bones[name+'.'+side]
  c=bone.constraints.new('DAMPED_TRACK')
  c.target=rig;c.subtarget='Hand.'+side;c.track_axis='TRACK_Y';c.influence=weight
bpy.ops.object.mode_set(mode='OBJECT')
print('Verified bilateral arm, elbow helper and all 30 finger bones')
exec((here/'finish.py').read_text())
exec((here/'masters.py').read_text())
rig.data.display_type='STICK'
for sc in bpy.data.screens:
 for area in sc.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active
   sp.overlay.show_overlays=False
   sp.shading.color_type='VERTEX'
   sp.shading.light='FLAT'
   sp.region_3d.view_location=(0,0,-1)
   sp.region_3d.view_distance=32
   sp.region_3d.view_rotation=(.7071068,.7071068,0,0)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here.parent/'review/Mimi.blend'),compress=True)
