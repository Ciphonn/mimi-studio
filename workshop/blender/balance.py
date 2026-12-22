"""Symmetric ear helix, orbital volumes and level binding in object space."""
import numpy as np
import bpy
from sculpt import positions,write,smooth

def apply():
    for name in ['Portrait • facial surface','Smile • lips & mouth interior','Lashes • layered plumes',
                 'Eyes • amethyst','Eyes • sclera','Brows • arches','Petal blush • shimmer']:
        me=bpy.data.objects[name].data
        def fit(data):
            p=positions(data)
            x,y,z=p.T
            u=abs(x)
            gate=smooth((-y-3.8)/1.95)*smooth((7.94-u)/1.4)
            v=z-.23
            lid=smooth((u-.56)/.98)*smooth((2.52-abs(v))/1.28)
            dz=.34*smooth((z+4.8)/4.1)*smooth((7.-z)/3.8)
            dz+=.217*lid*v
            if name=="Eyes • amethyst":dz=.34+.09*v
            dz*=gate
            y+=.033*((z+dz)**2-z**2)*smooth((u-.3)/1.2)*smooth((3.38-abs(z))/1.5)
            z+=dz
            write(data,p)
        if me.shape_keys:
            for key in me.shape_keys.key_blocks:fit(key.data)
        fit(me.vertices)
        me.update()
    band()
    lower_face()
    polish()
    # Blended expressions must still close exactly after the socket remap.
    from sculpt import eyelid_contact
    eyelid_contact(bpy.data.objects["Portrait • facial surface"].data)

def band():
    me=bpy.data.objects['CelestialIdol'].data
    first=me['neckband']
    xyz=positions(me.vertices)
    for base,n,m,v in [(first+j*80,80,1,v) for j,v in enumerate([0,.11,.57,.64,.66,.92,1])]+[(first+560,72,6,.648),(first+992,72,6,1),(first+1424,72,6,0)]:
        sl=slice(base,base+n*m)
        a=np.repeat(np.arange(n)*2*np.pi/n,m)
        x,y,z=xyz[sl].T
        dz=(.21*np.exp(-((np.sin(a)+.701)/.39)**2)-.26*np.exp(-(np.sin(a)/.27)**2))*smooth(np.cos(a)*2)
        dz-=.14*smooth(np.sin(a)*1.6)
        z-=dz*(1-.77*v)
        x+=(.103-1.06*.285*v**1.6)*np.sin(a)**2
        z+=.17*np.sin(a)+.18*(1-v)
    write(me.vertices,xyz)
    me.update()

def lower_face():
    for name in ['Portrait • facial surface','Smile • lips & mouth interior','Petal blush • shimmer']:
        me=bpy.data.objects[name].data
        p=positions(me.vertices)
        x,y,z=p.T
        front=smooth((-y-2.3)/4.7)
        # A single field transports the lip margins, teeth, and coloured accents.
        lip=smooth((-z-1.4)/3.44)*smooth((z+8.51)/2.76)*smooth((4.87-abs(x))/2.46)
        dx=-.052*x*lip
        dz=-.627*lip+.152*(1-np.exp(-(x/1.52)**2))*lip
        # Gently roll the central chin and fill out the jaw on either side.
        jaw=smooth((-z-4.69)/3.89)
        # The angle of the mandible rises continuously from the chin towards
        # the masseter. Free the lower rear skull from the old horizontal shelf.
        dz+=jaw*(.315*np.exp(-(x/1.84)**2)-.247*(1-np.exp(-(x/2.3)**2))-.075*np.tanh(-x/.86))
        dz=dz*front
        dz+=1.59*smooth((y+7.42)/10.85)*smooth((-z-1.83)/4.13)
        # The profile needs a shallow lip shelf, then a gentle indent above the chin.
        dy=(.61*np.exp(-((z+5.19)/1.38)**2)+.21*np.exp(-((z+3.62)/1.72)**2))*np.exp(-(x/2.93)**2)*front
        dy-=.25*np.exp(-((z+7.48)/.96)**2-(x/2.54)**2)*front
        d=np.column_stack((dx*front,dy,dz))
        if me.shape_keys:
            for key in me.shape_keys.key_blocks:write(key.data,positions(key.data)+d)
        write(me.vertices,p+d)
        me.update()


def polish():
    # Fit local patches across the underside. Use the shared neutral topology
    # to avoid introducing changes of vertex correspondence between expressions.
    from planes import tree,unit
    me=bpy.data.objects['Portrait • facial surface'].data
    me.update()
    keys=me.shape_keys.key_blocks
    poses=np.stack([positions(k.data) for k in keys])
    rest=poses[0]
    normals=np.empty((len(rest),3),'f')
    me.vertices.foreach_get('normal',normals.ravel())
    surf=tree(rest)
    x,y,z=rest.T
    mask=smooth((-z-5.6)/2.1)*(1-smooth((-y-8.8)/.98)*smooth((z+7.58)/.76))
    tri=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',tri.ravel())
    a,b,c=rest[tri].transpose(1,0,2)
    areas=np.linalg.norm(np.cross(b-a,c-a),axis=1)/6
    mass=np.bincount(tri.ravel(),weights=areas.repeat(3),minlength=len(rest))
    field=poses.transpose(1,0,2).reshape(len(rest),-1)
    out=field.copy()
    radius=1.72
    for i in np.flatnonzero(mask>.0001):
        ids=np.array([j for _,j,_ in surf.find_range(rest[i],radius*2.2)])
        diff=(rest[ids]-rest[i])/radius
        weights=mass[ids]*np.exp(-2.13*(diff**2).sum(1))
        n=unit(weights@normals[ids])
        u=unit(np.cross(n,[0,1,0] if abs(n[1])<.9 else [1,0,0]))
        v=np.cross(n,u)
        a,b=diff@u,diff@v
        B=np.stack((np.ones_like(a),a,b,a*a,a*b,b*b))
        A=B*weights@B.T
        A[3:,3:]+=np.eye(3)*weights.sum()*.015
        coef=(np.linalg.solve(A,[1.,0.,0.,0.,0.,0.])@B)*weights
        out[i]+=mask[i]*.952*(np.einsum('i,ij->j',coef,field[ids])-field[i])
    result=out.reshape(len(rest),-1,3).transpose(1,0,2)
    for key,data in zip(keys,result):write(key.data,data)
    write(me.vertices,result[0])
    me.update()
