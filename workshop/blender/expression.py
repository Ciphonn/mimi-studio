"""Smile and eyelid articulation. All edits live in the native shape keys."""
import bpy
import numpy as np

def xyz(data):
    points=np.empty((len(data),3),'f')
    data.foreach_get('co',points.ravel())
    return points.astype(float)
def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)
def pigment(mesh):
    att=mesh.color_attributes.active_color
    col=np.empty((len(mesh.vertices),4),'f')
    att.data.foreach_get('color_srgb',col.ravel())
    return col*255
def store(mesh,col):
    mesh.color_attributes.active_color.data.foreach_set('color_srgb',(col/255).clip(0,1).ravel())

def apply(lift=.315,raise_corner=.167,width=.079,drop=.173,depth=.084,narrow=.43,brow=.285):
    for layer in ['Eyes • amethyst','Eyes • sclera']:
        mesh=bpy.data.objects[layer].data
        for data in [mesh.vertices]+([k.data for k in mesh.shape_keys.key_blocks] if mesh.shape_keys else []):
            pts=xyz(data)
            pts[:,1]+=depth
            data.foreach_set('co',pts.astype('f').ravel())
        mesh.update()
    white=bpy.data.objects['Eyes • sclera'].data
    color=pigment(white)
    u,y,z=xyz(white.vertices).T
    color[:,:3]-=np.array([47,42,32])*smooth((z+.44)/1.08)[:,None]
    color[:,:3]-=np.array([23,30,34])*smooth((3.14-abs(u))/1.2)[:,None]
    store(white,color)
    lashes=bpy.data.objects['Lashes • layered plumes'].data
    c=pigment(lashes)
    for start in (0,1560):
        c[start:start+135,:3]-=[10,6,5]
        c[start+135:start+270,:3]-=[37,25,16]
        c[start+345:start+840,:3]-=[10,4,2]
    store(lashes,c)
    for name in ('Portrait • facial surface','Smile • lips & mouth interior','Lashes • layered plumes',
                 'Eyes • amethyst','Eyes • sclera','Brows • arches','Petal blush • shimmer'):
        mesh=bpy.data.objects[name].data
        if not mesh.shape_keys:continue
        keys=mesh.shape_keys.key_blocks
        rest=xyz(keys[0].data)
        x,y,z=rest.T
        if name=='Brows • arches':
            d=-brow*smooth((abs(x)-.85)/1.56)
            for data in [mesh.vertices]+[k.data for k in keys]:
                v=xyz(data)
                v[:,2]+=d
                v[:,1]+=.062*d
                data.foreach_set('co',v.astype('f').ravel())
            mesh.update()
        for sign,label in [(-1,'Left'),(1,'Right')]:
            key=keys.get('mouthSmile'+label)
            if not key:continue
            target=xyz(key.data)
            # Blend across the midline with horizontal first derivatives at both corners.
            weight=smooth(.5+sign*x/4.5)
            region=smooth((-z-2.03)/2.18)*smooth((z+8.67)/2.01)*smooth((4.58-abs(x))/2.24)*smooth((-y-4)/2)
            u=np.clip(abs(x)/1.97,0,1.2)
            target[:,2]+=weight*region*(lift+raise_corner*u**1.7)
            target[:,0]+=weight*region*x*width
            # The upper lid settles into the smile. Keep the canthi attached.
            w=sign*x
            # Translate both margins by the same amount. The engaged lower
            # lid controls the aperture through the separate squint channel.
            mask=smooth((w-.3)/1.32)*smooth((8.07-w)/1.39)*smooth((3.54-abs(z-.55))/1.91)*smooth((-y-3.1)/2.2)
            dz=-drop*mask
            target[:,2]+=dz
            target[:,1]+=mask*(-.04-.025*z)
            squint=keys.get('eyeSquint'+label)
            if squint:
                q=xyz(squint.data)
                q[:,2]-=mask*narrow
                q[:,1]-=.046*mask
                squint.data.foreach_set('co',q.astype('f').ravel())
            key.data.foreach_set('co',target.astype('f').ravel())
        mesh.update()
