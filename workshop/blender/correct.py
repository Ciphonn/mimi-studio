"""Apply the local shoulder-space corrective to the Blender mesh and exported skin."""
import sys,json,struct,numpy as np
from pathlib import Path
source=Path(__file__).with_name('lift.npz')
def install():
    import bpy
    o=bpy.data.objects['CelestialIdol']
    a=np.load(source); ids=a['i']
    p=np.empty((len(o.data.vertices),3),'f');o.data.vertices.foreach_get('co',p.ravel())
    assert np.max(np.abs(p[ids]-a['p']))<.0002
    if not o.data.shape_keys:o.shape_key_add(name='Basis')
    for s,side in [(-1,'R'),(1,'L')]:
        v=p.copy();v[ids]+=a['d']*(s*p[ids,:1]>0)
        key=o.shape_key_add(name='Reach'+side,from_mix=False)
        key.data.foreach_set('co',v.ravel())
        drv=key.driver_add('value').driver
        drv.type='SCRIPTED'
        var=drv.variables.new();var.type='SINGLE_PROP';var.name='w'
        t=var.targets[0];t.id=o.parent;t.data_path='pose.bones["UpperArm.'+side+'"].rotation_quaternion[0]'
        drv.expression='min(1,max(0,(0.875-sqrt(w*w))/0.24))*min(1,max(0,(0.875-sqrt(w*w))/0.24))*(3-2*min(1,max(0,(0.875-sqrt(w*w))/0.24)))'
    bpy.context.view_layer.update()
def patch(src,dest):
    raw=Path(src).read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    a=json.loads(raw[20:20+size]);buf=bytearray(raw[28+size:])
    assert a['buffers'][0]['byteLength']<=len(buf)
    z=np.load(source)
    def coords(v):return np.ascontiguousarray(v[:,[0,2,1]]*[1,1,-1],dtype='<f4')
    def accessor(v):
        m=len(a['accessors'])
        view=len(a['bufferViews'])
        a['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=v.nbytes,target=34962))
        a['accessors'].append(dict(componentType=5126,count=len(v),type='VEC3',bufferView=view,min=v.min(0).tolist(),max=v.max(0).tolist()))
        buf.extend(v.tobytes())
        return m
    def get(pr):
        ac=a['accessors'][pr['attributes']['POSITION']]
        view=a['bufferViews'][ac['bufferView']]
        return np.frombuffer(buf,'<f4',count=3*ac['count'],offset=view['byteOffset']+ac.get('byteOffset',0)).reshape(-1,3).copy()
    def match(pr):return a['materials'][pr['material']]['name']=='BODY_SKIN'
    mesh=next(m for m in a['meshes'] if any(match(pr) for pr in m['primitives']))
    assert 'weights' not in mesh
    mesh['weights']=[0,0];mesh.setdefault('extras',{})['targetNames']=['ReachR','ReachL']
    ends=coords(z['p']);lookup={tuple(row):j for j,row in enumerate(ends)}
    for pr in mesh['primitives']:
        pts=get(pr)
        pr['targets']=[]
        if not match(pr):
            key=len(a['accessors'])
            a['accessors'].append(dict(componentType=5126,count=len(pts),type='VEC3',min=[0]*3,max=[0]*3))
            pr['targets']=[{'POSITION':key},{'POSITION':key}]
            continue
        ix=np.array([lookup.get(tuple(row),-1) for row in pts])
        print('Shoulder vertices matched',len(set(ix[ix>=0])),len(ends))
        assert len(set(ix[ix>=0]))==len(ends)
        for sign in [-1,1]:
            target={}
            for channel,k in [('POSITION','d'),('NORMAL','n')]:
                v=np.zeros_like(pts);sel=(ix>=0)&(sign*pts[:,0]>0)
                v[sel]=coords(z[k])[ix[sel]]
                target[channel]=accessor(v)
            pr['targets'].append(target)
    a['buffers'][0]['byteLength']=len(buf)
    js=json.dumps(a,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    Path(dest).write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(js)+len(buf),len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf)
if __name__=='__main__':
    if 'bpy' in sys.modules:install()
    else:patch(*sys.argv[1:])
