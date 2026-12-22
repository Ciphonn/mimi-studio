import bpy,math
h=bpy.data.objects['Head']
controls=bpy.data.objects['Expressions']
assert len(controls.keys())==25 and len(h.keys())==68
keys=[k for ob in h.children_recursive if ob.type=='MESH' and ob.data.shape_keys for k in list(ob.data.shape_keys.key_blocks)[1:]]
for label in list(controls.keys()):
 for k in controls.keys():controls[k]=float(label==k)
 controls.update_tag();bpy.context.view_layer.update()
 active=[k.name for k in keys if k.value>.01]
 print(label,len(active))
 assert active and all(math.isfinite(k.value) and 0<=k.value<=1.00001 for k in keys)
 if label=="Voice TH":assert "tongueTip" in active
 if label=="Voice O":assert "dentalCover" in active
 if label=="Voice FF":assert "dentalShow" in active
 if label=='Joy':assert 'lidArcLeft' in active
 if label=='Angry':assert 'lidSlantRight' in active
 if label=='Surprise':assert 'roundOpen' in active
print('Verified',len(keys),'shape key drivers')
for ob in h.children_recursive:
 if ob.type=='MESH' and ob.data.shape_keys:
  assert all(f.driver.is_valid for f in ob.data.shape_keys.animation_data.drivers)
assert not bpy.utils.blend_paths(absolute=True,packed=False), 'external resource'
for name in ('front','left','back','right'):
 assert bpy.data.images[name+'.png'].packed_file
assert {'PoseRig','LegRig','Head','Neck Pivot','Expressions'} <= set(bpy.data.objects.keys())
