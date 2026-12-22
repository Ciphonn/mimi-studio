"""Orthographic guides are visible from the corresponding modelling axis only."""
import bpy
from mathutils import Vector
from math import pi

def setup(scene,root):
    refs=bpy.data.collections.new("01  ·  Turnaround   |   toggle for tracing")
    views=bpy.data.collections.new("02  ·  Orthographic views")
    scene.collection.children.link(refs)
    scene.collection.children.link(views)
    for direction,normal,center in [('Front',(0,-1,0),510),('Left',(1,0,0),493),('Back',(0,1,0),512),('Right',(-1,0,0),499)]:
        image=bpy.data.images.load(str(root.parent/'art'/(direction.lower()+'.png')))
        image.pack()
        centerZ=(180-768)/8.6
        guide=bpy.data.objects.new('Guide — '+direction,None)
        refs.objects.link(guide)
        guide.empty_display_type='IMAGE'
        guide.data=image
        guide.empty_display_size=1536/8.6
        guide.empty_image_offset=(-center/1024,-.5)
        v=Vector(normal)
        rot=v.to_track_quat('Z','Y').to_euler()
        guide.rotation_euler=rot
        guide.location=-52*v+Vector((0,0,centerZ))
        guide.use_empty_image_alpha=True
        guide.color=(1,1,1,.56)
        guide.empty_image_depth='BACK'
        guide.empty_image_side='FRONT'
        guide.show_empty_image_orthographic=True
        guide.show_empty_image_perspective=False
        guide.show_empty_image_only_axis_aligned=True
        guide.hide_select=True
        guide.hide_render=True
        cam=bpy.data.cameras.new(direction)
        cam.type='ORTHO'
        cam.ortho_scale=1536/8.6
        cam.lens=60
        cam.clip_end=500
        obj=bpy.data.objects.new('Camera — '+direction,cam)
        views.objects.link(obj)
        obj.rotation_euler=rot
        obj.location=v*220+Vector((0,0,centerZ))+rot.to_matrix() @ Vector(((512-center)/8.6,0,0))
        if direction=='Front':scene.camera=obj
        cam.show_background_images=True
        plate=cam.background_images.new()
        plate.image=image;plate.alpha=.45
    scene.render.resolution_x=1024;scene.render.resolution_y=1536
    scene.render.resolution_percentage=100
    scene.render.engine='CYCLES'
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.world=bpy.data.worlds.new('Pearl')
    scene.world.use_nodes=True
    world=scene.world.node_tree.nodes['Background']
    world.inputs[0].default_value=(.95,.89,.97,1)
    world.inputs[1].default_value=.74
    for name,pos,power,size,color in [('Softbox',(-70,-110,56),190000,115,(1,.91,.86)),('Edge',(35,58,44),170000,85,(1,.8,.94))]:
        light=bpy.data.lights.new(name,'AREA')
        light.energy=power
        light.shape='DISK';light.size=size;light.color=color
        ob=bpy.data.objects.new(name,light)
        views.objects.link(ob)
        ob.location=pos
        ob.rotation_euler=(Vector((0,0,-28))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
