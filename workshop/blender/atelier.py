"""Construct smooth guide curves, trim and expression surfaces in the bind pose."""
import bpy

def assemble(root):
    import sculpt
    bpy.context.view_layer.update()
    import parting, profile_fit, json
    import numpy as np
    frame=json.loads((root/'blender'/'pose-guide.json').read_text())
    for name in ['SwingSweep','SwingFringe','RoseCrown','SwingCurl-1','SwingCurl1']:
        mesh=bpy.data.objects[name].data
        xyz=sculpt.positions(mesh.vertices)
        parting.part(name,mesh,xyz,np.array(frame['parts'][name]))
        sculpt.write(mesh.vertices,xyz)
        mesh.update()
    parting.ear_return()
    profile_fit.adjust()
    profile_fit.open_profile()
    import earrings
    earrings.fit()
    sculpt.eyelid_contact(bpy.data.objects['Portrait • facial surface'].data)
    import planes
    planes.fair(bpy.data.objects["Portrait • facial surface"],bpy.data.objects["Petal blush • shimmer"])
    import refine
    for ob in bpy.data.objects:
        if ob.type!='MESH':continue
        mesh=ob.data
        p=sculpt.positions(mesh.vertices)
        sculpt.pigments(ob,p)
        if ob.name.startswith('SwingTail'):
            refine.fair(ob.name,mesh,p.ravel(),.8)
            sculpt.write(mesh.vertices,p)
            mesh.update()
    import pile
    pile.tint(bpy.data.objects['CelestialIdol'].data)
    parting.glints()
    parting.fringe_dye()
    parting.brow_fringe()
    import tresses
    tresses.comb()

