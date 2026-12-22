from pathlib import Path
import sys
from core import *
def read(i):
 d=a['accessors'][i]
 if 'bufferView' in d:return array(i).copy()
 x=np.zeros((d['count'],3),'f')
 if 'sparse' in d:
  sp=d['sparse']
  def data(key,dtype):
   part=sp[key];view=a['bufferViews'][part['bufferView']]
   return np.frombuffer(blob,dtype=dtype,offset=view['byteOffset']+part.get('byteOffset',0),count=sp['count']*(3 if key=='values' else 1))
  x[data('indices',{5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']])]=data('values','<f4').reshape(-1,3)
 return x

# New attributes get private accessors. Other meshes may reuse original zero deltas.
def write(i,data):
 d=a['accessors'][i].copy()
 d.pop('sparse',None)
 d.pop('byteOffset',None)
 d.pop('bufferView',None)
 j=len(a['accessors'])
 a['accessors'].append(d)
 data=np.ascontiguousarray(data,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[d['componentType']])
 assert np.isfinite(data).all()
 if d['type']=='VEC3' and np.max(abs(data))==0 and 'min' not in d:
  d.update(count=len(data))
 else:replace(j,data)
 return j

def surface(name):
 m=next(m for m in a['meshes'] if m['name'].startswith(name+' '))
 p=m['primitives'][0]
 return m,p,dict(zip(m['extras']['targetNames'],p['targets']))

def boundary(p):
 v=array(p['attributes']['POSITION'])
 t=array(p['indices']).reshape(-1,3)
 e,c=np.unique(np.sort(t[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)),axis=0,return_counts=True)
 x,y,z=v.T
 ids=np.unique(e[c==1])
 ids=ids[(abs(x[ids])<2.8)&(y[ids]<-4)&(y[ids]>-6)&(z[ids]>8)]
 links=e[(c==1)&np.isin(e[:,0],ids)]
 cycle=[ids[x[ids].argmin()]]
 while len(cycle)<len(ids):
  nbr=set(links[(links==cycle[-1]).any(1)].ravel())-set(cycle)
  cycle.append(min(nbr))
 mid=len(cycle)//2
 assert np.argmax(x[cycle])==mid==38
 lower,upper=cycle[:mid+1],cycle[:mid-1:-1] # close the second arc at the same two corners
 upper=[cycle[0]]+upper
 if y[lower[mid//2]]>y[upper[mid//2]]:lower,upper=upper,lower
 return np.array([lower,upper]),e.astype(int)
