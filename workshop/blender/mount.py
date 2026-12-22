import bpy,numpy as np
from mathutils import Vector
def fit():
    mesh=bpy.data.objects['RoseCrown'].data
    # The plait and its two slides are rigidly attached to the same skull.
    # Bend the shank around the section, transporting each circular ring
    # and rotating each solid decorative end about its socket.
    guides=[
       [(8.59,-10.01,3.38),(9.27,-10.25,3.57),(9.86,-10.00,3.66),(10.33,-9.45,3.69),(10.62,-8.756,3.68)],
       [(7.98,-10.33,4.57),(8.64,-10.752,4.94),(9.31,-10.884,5.17),(9.99,-10.732,5.28),(10.39,-10.174,5.31)]
    ]
    for first,guide in zip((106668,106931),guides):
        vertices=mesh.vertices[first:first+263]
        p=np.array([v.co[:] for v in vertices])
        path=p[:35].reshape(5,7,3).mean(1)
        def align(a,b):
            return np.asarray(Vector(a).rotation_difference(Vector(b)).to_matrix()).T
        for j,(a,b) in enumerate(zip(np.gradient(path,axis=0),np.gradient(guide,axis=0))):
            sl=slice(j*7,j*7+7)
            p[sl]=(p[sl]-path[j])@align(a,b)+guide[j]
        p[35:191]+=guide[0]-path[0]
        p[191:]=(p[191:]-path[4])@align((.93,.37,0),(.73,.68,0))+guide[4]
        for v,xyz in zip(vertices,p):v.co=xyz
    mesh.update()
