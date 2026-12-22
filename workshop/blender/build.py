"""blender -b -t 6 --factory-startup --python-exit-code 1 -P blender/build.py
Pass -- face,body /tmp/preview.glb to export a subset for look development.
"""
import sys, bpy, importlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
(root/'public').mkdir(exist_ok=True)
sys.path.insert(0,str(root/'blender'))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
parts=args[0].split(',') if args else ['face','body','hair','legs']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
scene.view_settings.view_transform='Standard'
def empty(name,parent=None):
    obj=bpy.data.objects.new(name,None)
    scene.collection.objects.link(obj)
    obj.parent=parent
    return obj
torso=empty('Torso')
head=empty('Head',torso)
for part in parts:
    importlib.import_module(part).build()
if {"face","hair","body"} <= set(parts):
    import atelier
    atelier.assemble(root)
bpy.context.view_layer.update()
if not args:
    import references
    import bake,os
    if not os.getenv("MIMI_QUICK"):bake.contact()
    import polish
    polish.refine()
    polish.dye()
    import pearl
    pearl.apply()
    import sakura
    sakura.mandible()
    sakura.throat()
    sakura.collar(bpy.data.objects["CelestialIdol"].data["neckband"])
    import petal
    petal.apply()
    import balance
    balance.apply()
    import mount
    mount.fit()
    import groom, expression
    groom.apply()
    expression.apply()
    import chin, junction
    chin.apply()
    junction.apply()
    import fit
    fit.apply()
    import coiffure, palette
    coiffure.apply()
    palette.apply()
    from sculpt import eyelid_contact
    eyelid_contact(bpy.data.objects["Portrait • facial surface"].data)
    import arc
    arc.apply()
    import figure
    figure.dress()
    import crease
    crease.apply()
    import form, jabots, weave
    form.apply()
    import fold
    fold.apply()
    import couture
    couture.apply()
    import tuck
    tuck.apply()
    import volume
    volume.apply()
    jabots.apply()
    jabots.finish()
    import contour
    contour.apply()
    import darts
    darts.apply()
    import armhole, dome
    armhole.apply()
    dome.apply()
    import tailor
    tailor.apply()
    import center
    center.apply()
    import press, bounce
    press.apply()
    bounce.apply()
    import gorget
    gorget.apply()
    weave.pattern()
    import pigment
    pigment.apply()
    pigment.temple()
    import comb
    comb.apply()
    import locks
    locks.apply()
    locks.tone()
    references.setup(scene,root)
    bpy.context.preferences.filepaths.save_version=0
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                sp=a.spaces.active
                sp.overlay.show_overlays=False
                sp.shading.color_type='VERTEX';sp.shading.light='FLAT'
                sp.region_3d.view_location=(0,0,-24)
                sp.region_3d.view_distance=122
                sp.region_3d.view_rotation=(.7071068,.7071068,0,0)
                sp.region_3d.view_perspective='ORTHO'
for keys in bpy.data.shape_keys:
    for key in list(keys.key_blocks)[1:]:key.value=0.
bpy.context.view_layer.update()
target=args[1] if len(args)>1 else str(root/'public'/'Mimi.glb')
bpy.ops.export_scene.gltf(filepath=target,export_format='GLB',export_animations=False,
    export_vertex_color='ACTIVE',export_morph=True,export_morph_normal=True,
    export_all_vertex_colors=False,export_extras=True,export_yup=True)
print('MIMI EXPORT',len(bpy.data.objects),'objects', sum(len(p.vertices)-2 for m in bpy.data.meshes for p in m.polygons),'triangles',target)

if not args:
    import face
    if hasattr(face,'blend_preview'):face.blend_preview()
    import controls
    controls.link(head)
    weave.shader()
    controls.render_materials()
    sakura.shade()
    import glints
    glints.apply()
    darts.shade()
    dome.shade()
    import correct
    correct.patch(target,target)
    correct.install()
    import expose
    expose.export(target)
    expose.install()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'blender'/'Mimi.blend'),compress=True)
