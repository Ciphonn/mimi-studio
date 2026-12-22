"""Original concept matching camera. No artwork is composited into the render."""
import sys,os,bpy
from mathutils import Vector as V,Quaternion as Q
from pathlib import Path
from math import pi
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'blender'))
o=bpy.data.objects
s=bpy.context.scene
def q(a,b,c):
    return Q((0,1,0),c)@Q((0,0,1),b)@Q((1,0,0),-a)
def rot(obj,ori):
    obj.rotation_mode='QUATERNION';obj.rotation_quaternion=ori
def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global s,o
    s=bpy.context.scene;o=bpy.data.objects
    s.view_settings.view_transform='Standard'
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=.01
    for name in ('Torso','Head'):
        obj=bpy.data.objects.new(name,None);s.collection.objects.link(obj)
    o['Head'].parent=o['Torso']
    import importlib
    for part in os.getenv('PARTS','face,body,hair').split(','):importlib.import_module(part).build()
    if {"face","hair","body"} <= set(os.getenv("PARTS","face,body,hair").split(",")):
        import atelier
        atelier.assemble(root)
    import references,controls,face
    references.setup(s,root)
    if os.getenv('AO'):
        import bake
        bpy.context.view_layer.update();bake.contact()
    if 'face' in os.getenv('PARTS','face,body,hair'):face.blend_preview()
    controls.link(o['Head']);controls.render_materials()
if os.getenv('FRESH'):fresh()
a,b,c=[float(v) for v in os.getenv('HEAD','-.003,-.118,-.312').split(',')]
turn,lean=[float(v) for v in os.getenv('CHEST','.488,.092').split(',')]
torso=q(0,turn,lean)
head=q(a,b,c)
rot(o['Torso'],torso)
rot(o['Neck Pivot'],torso.inverted()@head)
o['Neck Pivot'].location.z+=.148
o['Neck Pivot'].location.x-=.031
# Pose the same clavicle and elbow controls used by the browser.
if 'PoseRig' in o:
    arm=o['PoseRig']
    def offset(name,axis,angle):
        bone=arm.pose.bones[name]
        rest=bone.bone.matrix_local.to_quaternion()
        rot(bone,rest.inverted()@Q(axis,angle)@rest)
    # Shoulder height and individual hand placement in the original.
    # Solve a depth for each joint from the measured bind length.
    from mathutils import Euler
    from math import sqrt
    def point(b):return arm.matrix_world@b.head
    def aim(name,x,y,sign,roll=0.):
        bpy.context.view_layer.update()
        bone=arm.pose.bones[name]
        start=point(bone)
        direction=arm.matrix_world@bone.tail-start
        dx=(x-561)/16.92-3.21-start.x
        dz=(701-y)/16.92-24.62-start.z
        target=V((dx,sign*sqrt(max(.02,direction.length_squared-dx*dx-dz*dz)),dz))
        delta=Q(target.normalized(),roll)@direction.rotation_difference(target)
        bind=(arm.matrix_world@bone.matrix).to_quaternion()
        rot(bone,bind.inverted()@delta@bind)
    bpy.context.view_layer.update()
    # The tails have independent pivots. Rotate each through the depth
    # of the bow as well as across the picture to separate the layers.
    def ribbon(name,angles):
        bone=arm.pose.bones[name]
        rest=bone.bone.matrix_local.to_quaternion()
        rot(bone,rest.inverted()@Euler(angles).to_quaternion()@rest)
    # Both clavicles rotate about their anatomical roots.
    sx,sy,ex,ey,twist=map(float,os.getenv('NEAR_ARM','430,563,292,962,-.24').split(','))
    aim('Clavicle.R',sx,sy,-1)
    aim('UpperArm.R',ex,ey,-1,twist)
    aim('Forearm.R',149.035,1212.812,-1,0.15)
    ribbon('CuffInner.R',(-0.33,0.078,0.16))
    ribbon('CuffOuter.R',(0.05,0.222,-0.035))
    aim('Clavicle.L',751,628,1)
    aim('UpperArm.L',806,1030,1,.233)
    aim('Forearm.L',957.768,1288.063,-1,0.34)
    ribbon('CuffInner.L',(.303,-.118,-.023))
    ribbon('CuffOuter.L',(.220,-.069,.022))
    offset('Puff.R',(0,1,0),float(os.getenv('PUFF','-.077')))
    offset('Puff.L',(0,1,0),-.041)
    # Palm rotations and per-finger spread and flexion in radians. Solved
    # against the hand silhouettes and knuckles with fixed phalanx lengths.
    def glove(sign,palm,angles):
        side='R' if sign<0 else 'L'
        hand=arm.pose.bones['Hand.'+side]
        bpy.context.view_layer.update()
        basis=Q((0,1,0),-.417*sign)@Q((0,0,1),1.14*sign)
        current=(arm.matrix_world@hand.matrix).to_quaternion()
        rest=hand.bone.matrix_local.to_quaternion()
        rot(hand,hand.rotation_quaternion@current.inverted()@Q(palm).normalized()@basis.inverted()@rest)
        for digit,(spread,*curl) in zip(('Thumb','Index','Middle','Ring','Pinky'),angles):
            for j,angle in enumerate(curl):
                bone=arm.pose.bones[digit+str(j+1)+'.'+side]
                rest=bone.bone.matrix_local.to_quaternion()
                local=Q((0,1,0),spread*sign if j==0 else 0)@Q((1,0,0),angle)
                rot(bone,rest.inverted()@basis@local@basis.inverted()@rest)
    glove(-1, (0.744474, -0.409505, 0.324918, -0.415321), [
        (-0.089967, 0.254313, 0.0, 0.047982),
        (-0.038849, 0.258344, 0.558547, 0.06557),
        (0.322517, 0.737145, 0.467689, 0.343236),
        (0.045029, 0.760119, 1.265309, 0.0),
        (0.179479, 0.706866, 1.257931, 0.012712)])
    glove(1, (0.774166, -0.523535, -0.28433, 0.213857), [
        (-0.25308, -0.03003, 0.218986, 0.466399),
        (-9.3e-05, 0.1259, 0.469112, 0.189402),
        (0.260234, 0.700028, 0.507172, 0.211613),
        (0.345132, 0.683784, 0.938096, 0.008423),
        (-0.024449, 0.402403, 0.391842, 0.0)])
    # The lower binding rests above the lifted side of the chest.
    for name,z in [('Bow.R',-.084),('Bow.L',-.097)]:
        bone=arm.pose.bones[name]
        rest=bone.bone.matrix_local.to_quaternion()
        rot(bone,rest.inverted()@Q((1,0,0),-.088)@Q((0,0,1),z)@rest)
    offset('Pelvis',(0,1,0),-.17)
    bpy.context.view_layer.update()
    bone=arm.pose.bones['Pelvis']
    basis=(arm.matrix_world@bone.matrix).to_quaternion()
    delta=Euler((-.154,.079,-.047)).to_quaternion()
    rot(bone,bone.rotation_quaternion@basis.inverted()@delta@basis)
    bpy.context.view_layer.update()
    if 'LegRig' in o:
        o['LegRig'].matrix_basis=bone.matrix@bone.bone.matrix_local.inverted()
    # A second lateral bend between the ribs and hip. The neutral runtime
    # has a single spinal segment. In the portrait the performer holds a
    # counter-lean. Pose only the torso weights, including sewn filigree.
    from math import exp
    cloth=o['CelestialIdol']
    # Pose the rolled velvet on each forearm separately. This sits after
    # the armature, so the folds move down the posed elbow axis together.
    for label,start,travel in [('L',70488,1.44),('R',47910,.57)]:
        sleeve=cloth.vertex_groups.new(name='Portrait • glove gather.'+label)
        for j in range(16):
            gather_start=start+144+j*28
            u=min(1.,max(0.,(j-8.)/8.))
            sleeve.add(list(range(gather_start,gather_start+28)),1-u*u*(3-2*u),'REPLACE')
        slider=bpy.data.objects.new(sleeve.name,None)
        s.collection.objects.link(slider)
        slider.parent=arm
        forearm=arm.pose.bones['Forearm.'+label]
        slider.location=forearm.head.copy()
        bpy.context.view_layer.update()
        fold=cloth.modifiers.new(sleeve.name,'HOOK')
        fold.object=slider
        fold.vertex_group=sleeve.name
        fold.matrix_inverse=slider.matrix_world.inverted()@cloth.matrix_world
        upper=arm.pose.bones['UpperArm.'+label]
        slider.location+=forearm.vector.normalized().lerp(upper.vector.normalized(),.48).normalized()*travel
    bpy.context.view_layer.update()
    chest=cloth.vertex_groups.new(name='Portrait • rib bend')
    groups={g.index for g in cloth.vertex_groups if g.name in ('Dress','Pelvis','Bodice.L','Bodice.R')}
    # Fan the three loose drops out from each pin in this pose.
    # Apply the rib hook uniformly over a setting and its moving parts
    # so the bend cannot pull the gold bezel away from the chain.
    # The long left drop rests on a raised pleat in the held pose.
    for side,angles in [('R',[(-.246,.084),(-.214,.014),(-.12,.028)]),
                        ('L',[(-.258,-.014),(-.26,.014),(-.292,-.086)])]:
        for end,(turn_angle,lift) in zip(('Inner','Outer','Long'),angles):
            bone=arm.pose.bones['GemFront'+end+'.'+side]
            basis=bone.bone.matrix_local.to_quaternion()
            rot(bone,basis.inverted()@Q((1,0,0),lift)@Q((0,0,1),turn_angle)@basis)
    # Blend the spine into the pelvis above the skirt clasps.
    # The clasps, links and drops below the waistband stay rigid.
    buckets={}
    for v in cloth.data.vertices:
        w=sum(g.weight for g in v.groups if g.group in groups)
        h=-v.co.z
        t=min(1.,max(0.,(49.-h)/9.3))
        influence=w*exp(-((h-39.6)/10.71)**4)*t*t*(3-2*t)
        weight=round(500*influence)
        if weight:buckets.setdefault(weight,[]).append(v.index)
    for w,ids in buckets.items():chest.add(ids,w/500,'REPLACE')
    pivot=bpy.data.objects.new('Portrait • rib bend',None)
    s.collection.objects.link(pivot)
    pivot.parent=arm
    pivot.location.z=-38.4
    bpy.context.view_layer.update()
    hook=cloth.modifiers.new('Portrait • lateral bend','HOOK')
    hook.object=pivot
    hook.vertex_group=chest.name
    hook.matrix_inverse=pivot.matrix_world.inverted()@cloth.matrix_world
    pivot.location.x+=float(os.getenv('BEND','2.28'))
    pivot.location.y-=.49
    pivot.rotation_euler.z=.071
    bpy.context.view_layer.update()
    # Turn the upper rib cage around its own axis. The armholes share
    # the chest influence. Let the waist and collar stay in place.
    ribs=cloth.vertex_groups.new(name='Portrait • chest turn')
    rows={}
    def fade(t):
        t=max(0.,min(1.,t))
        return t*t*(3-2*t)
    for v in cloth.data.vertices:
        h=-v.co.z
        if not 14.7<h<42:continue
        w=sum(g.weight for g in v.groups if g.group in groups)
        w*=1-.77*fade((abs(v.co.x)-7.7)/3.05)*fade((v.co.y+9.5)/5)*fade((30-h)/4.9)
        weight=round(500*w*fade((h-14.7)/9.6)*fade((42-h)/10))
        if weight:rows.setdefault(weight,[]).append(v.index)
    for w,ids in rows.items():ribs.add(ids,w/500,'REPLACE')
    spine=bpy.data.objects.new('Portrait • chest turn',None)
    s.collection.objects.link(spine)
    spine.parent=arm
    spine.location.z=-27
    bpy.context.view_layer.update()
    turn_hook=cloth.modifiers.new('Portrait • chest turn','HOOK')
    turn_hook.object=spine
    turn_hook.vertex_group=ribs.name
    turn_hook.matrix_inverse=spine.matrix_world.inverted()@cloth.matrix_world
    spine.location.x-=float(os.getenv('RIB_X','.37'))
    spine.location.y-=float(os.getenv('RIB_Y','1.18'))
    spine.location.z+=float(os.getenv('RIB_LIFT','-.185'))
    spine.rotation_euler.y=float(os.getenv('RIB_ANGLE','.093'))
    spine.rotation_euler.z=float(os.getenv('RIB_TURN','-.081'))
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shellfit'))
    import waist
    waist.waist()
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"gorget"))
    import gorget
    gorget.pose()
    bpy.context.view_layer.update()

for obj in list(o):
    name=obj.name
    if name.startswith('SwingDrop'):rot(obj,head.inverted()@q(0,b,0))
    if name.startswith('SwingCurl'):rot(obj,head.inverted()@q(a*.93,b,c*.98))
    if name=='SwingCurl-1':rot(obj,head.inverted()@q(.168,b,c*.986))
    if name.startswith('SwingTail'):rot(obj,head.inverted()@q(0,.0517,-.03494))
if 'SwingCurl-1' in o:
    # The long temple lock rides over the forward shoulder. Keep each section
    # and its highlights together as the guide bends out from the fixed root.
    def drape_lock(c,sections,travel):
        import math
        group=c.vertex_groups.new(name='Portrait • shoulder contact')
        for start,n,w in sections:
            idx=start
            for lo,hi,rows,count in [(0,1,n+1,w),(.065,.71,n//2+1,2),(.25,.95,n//2+1,2),(.30,.52,n//2+1,2)]:
                for j in range(rows):
                    u=lo+(hi-lo)*j/(rows-1)
                    t=min(1.,u/.74)
                    group.add(list(range(idx,idx+count)),.5-.5*math.cos(math.pi*t),'REPLACE')
                    idx+=count
        pin=bpy.data.objects.new('Portrait • shoulder contact',None)
        s.collection.objects.link(pin)
        pin.parent=c.parent
        pin.location=c.location
        bpy.context.view_layer.update()
        hook=c.modifiers.new('Portrait • shoulder contact','HOOK')
        hook.object=pin
        hook.vertex_group=group.name
        hook.matrix_inverse=pin.matrix_world.inverted()@c.matrix_world
        pin.location+=pin.parent.matrix_world.to_quaternion().inverted()@V(travel)
        bpy.context.view_layer.update()

    drape_lock(o['SwingCurl-1'],[(1740,82,16),(3320,82,16),(4900,54,20)],tuple(map(float,os.getenv('DRAPE','2.39,-6.25,-1.45').split(','))))
    drape_lock(o['SwingCurl-1'],[(7436,54,20)],(.88,-.61,-.24))
for k,v in dict(mouthRight=.545,jawOpen=.64,mouthSmileLeft=.71,mouthSmileRight=.74,gazeRight=.13,gazeDown=.65,eyeSquintLeft=.66,eyeSquintRight=.61,browDownLeft=.275,browDownRight=.22).items():
    if k in o['Head']:o['Head'][k]=v
o['Head'].update_tag()
bpy.context.view_layer.update()
# A soft, low left rim lights the edges of the curls and the gathered silk.
def edge_light(name,pos,at,power,size,color):
    data=bpy.data.lights.new(name,'AREA')
    data.shape='DISK'
    data.size=size
    data.energy=power
    data.color=color
    lamp=bpy.data.objects.new(name,data)
    s.collection.objects.link(lamp)
    lamp.location=pos
    lamp.rotation_euler=(V(at)-V(pos)).to_track_quat('-Z','Y').to_euler()
edge_light('Apricot rim',(-59,31,11),(-21,11,-23),float(os.getenv('KICK','194000')),27,(1,.58,.32))
edge_light('Rose reflection',(61,12,-11),(15,6,-27),31500,39,(1,.37,.54))
# Side fill on the plummy undersides and the dark inner folds.
edge_light('Silk bounce',(-53,-10,-22),(-24,18,-19),28300,47,(1,.54,.67))
o['Softbox'].data.energy=128000
s.camera=o['Camera — Front']
cx,cz,ppcm=map(float,os.getenv('FRAME','-3.21,-24.62,16.92').split(','))
s.camera.data.ortho_scale=1402/ppcm
s.camera.location.x=cx;s.camera.location.z=cz
s.camera.data.show_background_images=False
s.render.resolution_x=1122;s.render.resolution_y=1402
s.render.resolution_percentage=int(os.getenv('RES','72'))
s.cycles.samples=int(os.getenv('SAMPLES','4'))
s.cycles.max_bounces=3
s.cycles.filter_width=.95
s.cycles.use_denoising=not os.getenv("RAW")
s.render.filepath=os.getenv('OUT',str(root/'review'/'concept.png'))
if os.getenv('SAVE'):
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active.region_3d
                view.view_perspective='CAMERA'
                view.view_camera_zoom=9
    bpy.data.texts['START HERE'].write('''
This file is the posed portrait. Press F12 to render the concept camera.
The four orthographic guides are hidden from the render.
Use the workshop Mimi.blend for neutral.
Select Portrait • rib bend for the lateral waist pose.
Select Portrait • chest turn for the upper torso rotation.
Select Portrait • glove gather.L or .R to move the gathered velvet.
The handles and the set angles of the ribbon ends are for this still.
''')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'],compress=True)
if os.getenv('CROP'):
    xmin,ymin,w,h=map(int,os.getenv('CROP').split(','))
    s.render.use_border=s.render.use_crop_to_border=True
    s.render.border_min_x=xmin/1122;s.render.border_max_x=(xmin+w)/1122
    s.render.border_min_y=1-(ymin+h)/1402;s.render.border_max_y=1-ymin/1402
if not os.getenv('NO_RENDER'):bpy.ops.render.render(write_still=True)
