"""Modify the mandible, profile and lip seating in the same local frame."""
import numpy as np
def ease(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def offsets(p,amount=.395,rise=.154,sharpen=.055,depth=0.):
    x,y,z=p.T
    # Preserve both lip edges and the lower face in the same canonical chart.
    lip=ease((-y-7.85)/1.96)*ease((-z-2.38)/2.24)*ease((z+7.87)/1.57)*ease((5.9-abs(x))/3.55)
    # Let the curve grow from the back of the point in the direction of the ear.
    chin=ease((-z-4.9)/3.1)*ease((-y-.3)/3.)
    bend=np.exp(-((y+3.2)/2.64)**2-(x/4.93)**2)*ease((-z-2.78)/3.5)
    dz=rise*lip-amount*bend-sharpen*chin*np.exp(-(x/1.54)**2)
    dx=-x*.025*bend+x*.013*lip
    dy=depth*chin*np.exp(-(x/3.5)**2)
    return np.stack([dx,dy,dz],axis=1)
def apply():
    import bpy
    from pathlib import Path
    for name in ['Portrait • facial surface','Smile • lips & mouth interior','Petal blush • shimmer']:
        me=bpy.data.objects[name].data
        v=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',v.ravel())
        delta=offsets(v.copy().astype(float))
        if name.startswith('Portrait'):
            with np.load(Path(__file__).with_name("fair.npz")) as data:
                assert np.max(abs(v-data['rest']))<.00001
                delta=data['d']
        # Move the resting mouth up with the new chin, retaining its original
        # placement when the smile is engaged. Use the same falloff for teeth.
        x,y,z=v.copy().astype(float).T
        lift=offsets(np.column_stack((x,y,z)),0,1,0,0)[:,2]
        keys=me.shape_keys.key_blocks if me.shape_keys else None
        for side,label in [(-1,'Left'),(1,'Right')]:
            key=keys.get("mouthSmile"+label) if keys else None
            if key is not None:
                key.data.foreach_get('co',v.ravel())
                v[:,2]-=.226*ease(.5+side*x/4.5)*lift
                key.data.foreach_set('co',v.ravel())
        for data in [me.vertices]+([k.data for k in me.shape_keys.key_blocks] if me.shape_keys else []):
            data.foreach_get('co',v.ravel())
            v+=delta
            data.foreach_set('co',v.ravel())
        me.update()
if __name__=='__main__':apply()
