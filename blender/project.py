"""Create a non-destructive scene with the concept and four approved plates."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector

folder, start = sys.argv[sys.argv.index('--')+1:]
folder = Path(folder)
meta = json.loads((folder/'project.json').read_text())
board = json.loads((folder/'board.json').read_text())
approval = json.loads((folder/'approval.json').read_text())
assert board['id'] == approval['id']
out = folder/'avatar.blend'
assert not out.exists()
if start == 'empty':
    bpy.ops.wm.read_factory_settings(use_empty=True)
else:
    for obj in list(bpy.data.objects):
        if obj.type == 'CAMERA' or obj.type == 'EMPTY' and obj.empty_display_type == 'IMAGE':
            bpy.data.objects.remove(obj, do_unlink=True)
    for image in list(bpy.data.images):
        if image.users == 0:
            bpy.data.images.remove(image)
    for col in list(bpy.data.collections):
        if not col.objects and not col.children:
            bpy.data.collections.remove(col)
scene = bpy.context.scene
scene.name = meta['name']
scene['review_id'] = board['id']
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .01
scene.render.resolution_x = board['width']
scene.render.resolution_y = board['height']
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.render.film_transparent = True
refs = bpy.data.collections.new('Approved references')
scene.collection.children.link(refs)
refs.hide_render = True
cams = bpy.data.collections.new('Review cameras')
scene.collection.children.link(cams)
def plate(name, path, normal, x=0):
    image = bpy.data.images.load(str(path))
    image.name = name + ' reference'
    image.pack()
    guide = bpy.data.objects.new('Guide - '+name, None)
    refs.objects.link(guide)
    guide.empty_display_type = 'IMAGE'
    guide.data = image
    guide.empty_display_size = 180
    guide.empty_image_depth = 'BACK'
    guide.empty_image_side = 'FRONT'
    guide.use_empty_image_alpha = True
    guide.color = (1,1,1,.5)
    guide.hide_select = guide.hide_render = True
    guide.show_empty_image_only_axis_aligned = True
    guide.show_empty_image_perspective = False
    v = Vector(normal)
    center = Vector((x,0,-68))
    guide.rotation_euler = v.to_track_quat('Z','Y').to_euler()
    guide.location = center-v*100
    if name == 'concept':
        return
    cam = bpy.data.cameras.new(name)
    cam.type, cam.ortho_scale, cam.clip_end = 'ORTHO', 180, 1000
    ob = bpy.data.objects.new('Camera - '+name, cam)
    cams.objects.link(ob)
    ob.location = center+v*300
    ob.rotation_euler = guide.rotation_euler
    cam.show_background_images = True
    bg = cam.background_images.new()
    bg.image, bg.alpha, bg.display_depth = image, .4, 'FRONT'
    if name == 'front':
        scene.camera = ob
for name,axis in [('front',(0,-1,0)),('back',(0,1,0)),('left',(1,0,0)),('right',(-1,0,0))]:
    plate(name,folder/'art'/(name+'.png'),axis)
plate('concept',folder/meta['concept'],(0,-1,0),-170)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=True
            space.region_3d.view_perspective='ORTHO'
            space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
            space.region_3d.view_location=(0,0,-68)
            space.region_3d.view_distance=145
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
