"""Retain the edited GLB's topology, textures, bind conventions and animation channels."""
import struct,json,sys,numpy as np
from pathlib import Path
buf=Path(sys.argv[1]).read_bytes()
n=struct.unpack_from('<I',buf,12)[0]
a=json.loads(buf[20:20+n])
blob=bytearray(buf[28+n:])
def array(i):
 d=a['accessors'][i];v=a['bufferViews'][d['bufferView']]
 assert 'byteStride' not in v
 k={'VEC2':2,'MAT4':16,'VEC3':3,'VEC4':4,'SCALAR':1}[d['type']]
 return np.ndarray((d['count'],k),dtype={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[d['componentType']],buffer=blob,offset=v.get('byteOffset',0)+d.get('byteOffset',0))
mesh=next(o for o in a['nodes'] if o.get('name')=='CelestialIdol')
skin=a['skins'][mesh['skin']]
nodes=[a['nodes'][i] for i in skin['joints']]
names=[i['name'] for i in nodes]
ib=array(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
rest=np.linalg.inv(ib.copy())
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def parts():
 for m in a['meshes']:
  for p in m['primitives']:
   yield m['name'],a['materials'][p['material']]['name'], p
if __name__=='__main__':
 for m,mat,p in parts():
  pos=array(p['attributes']['POSITION'])
  if len(pos)>500:print(m[:21],mat,len(pos),pos.min(0).round(1),pos.max(0).round(1))
 for k,name in enumerate(names):
  if name.endswith('.L'):print(name,rest[k,:3,3].round(2),rest[k,:3,1].round(2))
extra=bytearray()
def replace(idx,x):
 d=a['accessors'][idx]
 v=a['bufferViews'][d['bufferView']].copy() if 'bufferView' in d else {'buffer':0}
 v.update(byteOffset=len(blob)+len(extra),byteLength=x.nbytes)
 d.update(count=len(x),bufferView=len(a['bufferViews']))
 if 'min' in d:d.update(min=x.min(0).tolist(),max=x.max(0).tolist())
 a['bufferViews'].append(v);extra.extend(x.tobytes());extra.extend(b'\0'*(-len(extra)%4))
def save():
 a['buffers'][0]['byteLength']=len(blob)+len(extra)
 s=json.dumps(a,separators=(',',':')).encode()
 s+=b' '*(-len(s)%4)
 with open(sys.argv[2],'wb') as f:
  f.write(struct.pack('<4sIII4s',b'glTF',2,len(s)+len(blob)+len(extra)+28,len(s),b'JSON'))
  f.write(s);f.write(struct.pack('<I4s',len(blob)+len(extra),b'BIN\0'));f.write(blob);f.write(extra)
def normals(pos,tri):
 q=pos[tri]
 nn=np.zeros_like(pos)
 fn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
 for i in range(3):np.add.at(nn,tri[:,i],fn)
 return nn/np.maximum(1e-8,np.linalg.norm(nn,axis=1)[:,None])
