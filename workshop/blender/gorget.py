"""Fit the gathered silk behind the rigid star and seat the knot on its collar."""
import bpy, os, numpy as np

def finish_bow(q):
    # Equal folded satin wings, including the back panels and rolled selvedges.
    left=q[1996:2576]
    x,y,z=left.T
    x[:]=1.18*(x+.14)+.19*(z+15.65)
    z[:]=-15.54+1.09*(z+15.65)-.04*x
    y[:]-=.45
    right=q[2576:3156]
    right[:]=left
    right[:,0]*=-1
    # The opposite sheet has reversed winding. The round trim instead
    # uses the same winding, so reverse the ring order on the reflection.
    rings=right[408:].reshape(-1,4,3)
    rings[:]=rings[:,[0,3,2,1]].copy()
    # Tuck the short return under the long pleat. Bring the point of
    # the rolled hem in under the brooch, preserving the outer fan.
    tab=q[11007:11106]
    tab[:,2]=-23.68+(tab[:,2]+24)*.38
    tab[:,1]+=1.35
    x,y,z=q[3252:11106].T
    t=np.clip((-z-18.4)/8,0,1)
    x-=.83*(1-t)+.32*t+1.36*np.exp(-((z+26.45)/2.25)**2)
    z+=.48*t-.061*x*t
def fit(p):
    q=p[84986:98661]
    gem=q[13248:13368].mean(0)
    # Lower the hidden button, narrow the attachment, lift both wings.
    q[1856:1926,2]=-15.1+(q[1856:1926,2]+14.54)*.63
    q[1856:1926,0]*=.70
    loop=q[1926:3252]
    loop[:,0]-=.85
    loop[:,2]+=.29-.20*loop[:,0]
    loop[:,0]*=.902
    # Tailor the gather, fading to the original hem.
    silk=q[3252:11106]
    x,y,z=silk.T
    t=np.clip((z+21.65)/3.7,0,1)
    y+=float(os.getenv('SETBACK','1.51'))*t*t*(3-2*t)*np.exp(-(x/3.7)**4)
    fall=np.clip((-z-17)/7,0,1)
    z-=float(os.getenv('FALL','1.36'))*fall
    x-=float(os.getenv('SWAY','.73'))*fall
    y-=float(os.getenv('DEPTH','1.52'))*np.clip((-z-19)/5,0,1)**1.3
    # Tilt the whole plate, including the gem and front of the mounting pin.
    star=q[11106:]
    a=float(os.getenv('TILT','.055'))
    x,y,z=(star-gem).T.copy()
    star[:,1]=gem[1]+np.cos(a)*y-np.sin(a)*z-float(os.getenv('STAND','.96'))
    star[:,2]=gem[2]+np.sin(a)*y+np.cos(a)*z
    # Roll the setting about its optical centre.
    r=float(os.getenv('ROLL','-.138'))
    x=star[:,0].copy()
    z=star[:,2]-gem[2]
    star[:,0]=np.cos(r)*x-np.sin(r)*z
    star[:,2]=gem[2]+np.sin(r)*x+np.cos(r)*z
    star[20:30,0]-=.85
    star[20:30,1]+=.65
    star[20:30,2]+=.94
    finish_bow(q)
def apply():
    o=bpy.data.objects['CelestialIdol']
    m=o.data
    assert m['neckband']==84986
    p=np.empty((len(m.vertices),3),'f')
    for target in [m.vertices]+([k.data for k in m.shape_keys.key_blocks] if m.shape_keys else []):
        target.foreach_get('co',p.ravel())
        fit(p)
        target.foreach_set('co',p.ravel())
    m.update()
def pose():
    cloth=bpy.data.objects['CelestialIdol']
    arm=cloth.parent
    ids=list(range(84986+1856,98661))
    for label in ['Portrait • chest turn','Portrait • rib bend']:
        cloth.vertex_groups[label].remove(ids)
    group=cloth.vertex_groups.new(name='Portrait • collar turn')
    group.add(ids,1,'REPLACE')
    pivot=bpy.data.objects.new(group.name,None)
    bpy.context.scene.collection.objects.link(pivot)
    pivot.parent=arm
    pivot.location.z=-15
    bpy.context.view_layer.update()
    hook=cloth.modifiers.new(group.name,'HOOK')
    hook.object=pivot
    hook.vertex_group=group.name
    hook.matrix_inverse=pivot.matrix_world.inverted()@cloth.matrix_world
    pivot.rotation_euler.z=float(os.getenv('YAW','-.255'))
    pivot.location.z+=float(os.getenv('LIFT','.31'))
    pivot.location.y-=float(os.getenv('OUTWARD','.31'))
    bpy.context.view_layer.update()
if __name__=='__main__':
    apply()
    if 'Portrait • chest turn' in bpy.data.objects:pose()
