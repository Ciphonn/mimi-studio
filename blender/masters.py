import json
poses=json.loads((here/'controls.json').read_text())
master=bpy.data.objects.new('Expressions',None)
bpy.context.scene.collection.objects.link(master)
master.empty_display_type='CIRCLE'
master.empty_display_size=.5
for label in poses:
 master[label]=0.
 master.id_properties_ui(label).update(min=0.,max=1.)
for obj in head.children_recursive:
 if obj.type!='MESH' or not obj.data.shape_keys:continue
 for key in list(obj.data.shape_keys.key_blocks)[1:]:
  driver=key.driver_add('value').driver
  driver.type='SCRIPTED'
  terms=['face']
  for i,(label,recipe) in enumerate(poses.items()):
   weight=recipe.get(key.name,0)
   if weight<.0001:continue
   var=driver.variables.new()
   var.name=f'p{i}'
   var.targets[0].id=master
   var.targets[0].data_path='["'+label+'"]'
   terms.append(f'{weight:.4f}*{var.name}')
  driver.expression='min(1,'+'+'.join(terms)+')'
bpy.data.texts['Studio notes'].write("""
Select Expressions > Object Properties > Custom Properties to blend eleven poses and fourteen spoken shapes.
Keep all sliders at zero for neutral. Head has the individual regional controls.
Blush, flowing tears and time-varying lip tremble are animated by the studio.
""")
bpy.ops.object.select_all(action='DESELECT')
master.select_set(True)
bpy.context.view_layer.objects.active=master
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='PROPERTIES':area.spaces.active.context='OBJECT'
