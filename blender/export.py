"""Export the saved renderable mesh and its skin. Never resave the source here."""
import bpy, sys, json, struct, math, os
from pathlib import Path
from mathutils import Vector
directory=Path(sys.argv[-1])
scene=bpy.context.scene
assert scene['review_id']==json.loads((directory/'approval.json').read_text())['id']
assert not bpy.utils.blend_paths(absolute=True,packed=False), 'Pack external resources first'
meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
assert meshes, 'No visible mesh. Build the character first.'
for obj in meshes:
    assert obj.data.polygons and all(math.isfinite(f) for v in obj.data.vertices for f in v.co),obj.name
    assert all(math.isfinite(f) for row in obj.matrix_world for f in row),obj.name
    assert not obj.data.validate(verbose=True,clean_customdata=False), 'Invalid mesh: '+obj.name
target=directory/'candidate.glb'
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_animations=False,
    use_renderable=True,export_cameras=False,export_lights=False,export_skins=True,
    export_morph=True,export_morph_normal=False,export_vertex_color='ACTIVE',export_yup=True)
data=target.read_bytes()
magic,version,size,n,kind=struct.unpack_from('<4sIII4s',data)
assert (magic,version,size,kind)==(b'glTF',2,len(data),b'JSON')
doc=json.loads(data[20:20+n])
assert doc.get('meshes') and doc.get('scenes')
assert not any('uri' in item for i in ('images','buffers') for item in doc.get(i,[]))
report={k:len(doc.get(k,[])) for k in ('meshes','nodes','skins','materials','images')}
report['morphChannels']=sorted(set(k for m in doc['meshes'] for k in m.get('extras',{}).get('targetNames',[])))
report['bones']=[doc['nodes'][i].get('name') for skin in doc.get('skins',[]) for i in skin['joints']]
report['approval']=scene['review_id']
(directory/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')
os.replace(target,directory/'avatar.glb')
print('GLB exported. See inventory.json. Inspect appearance and articulation separately.')
