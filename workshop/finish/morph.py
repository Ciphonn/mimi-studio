from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'blender'))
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
for m in a['meshes']:
 name=m['name'].split(' ')[0]
 if not m.get('extras',{}).get('targetNames'):continue
 if name not in ['Portrait','Eyes','Lashes','Smile','Brows','Petal']:continue
 p=m['primitives'][0];pos=array(p['attributes']['POSITION'])
 keys=m['extras']['targetNames'];deltas={key:read(t['POSITION']) for key,t in zip(keys,p['targets'])}
 if len(sys.argv)<3:
  print(name)
  for k,d in deltas.items():
   if 'Right' in k or k.startswith(('mouthLower','mouthShrug','mouthUpper','mouthPress','mouthRoll','jawLeft','jawForward')):continue
   print(k,d.min(0).round(2),d.max(0).round(2),pos[np.argmax(np.linalg.norm(d,axis=1))].round(1))
 if len(sys.argv)<3:continue
 x,y,z=pos.T
 u=np.abs(x)
 front=smooth((z-5.4)/1.4)
 def add(label,dx=0,dy=0,dz=0):
  d=np.stack([np.broadcast_to(t,len(x)) for t in (dx,dy,dz)],axis=1).astype('<f4')
  assert label not in keys and np.isfinite(d).all()
  target={}
  for field,data in [('POSITION',d),('NORMAL',np.zeros_like(d))]:
   i=len(a['accessors'])
   a['accessors'].append({'componentType':5126,'count':len(pos),'type':'VEC3'})
   if field=='POSITION':
    a['accessors'][i].update(min=[],max=[])
    replace(i,data)
   target[field]=i
  p['targets'].append(target)
  keys.append(label);m['weights'].append(0.)
 for sign,side in [(-1,'Left'),(1,'Right')]:
  s=front*smooth((x*sign-.1)/1.15)
  if name in ['Portrait','Lashes']:
   # Bend both lid margins along one arch, preserving their contact when closed.
   w=s*np.exp(-((u-4.05)/1.92)**2)*smooth((y+2.4)/1.4)*smooth((3.4-y)/1.3)
   add('lidArc'+side,dy=w*.38,dz=w*.034)
   w=s*smooth((u-1.2)/3.8)*np.exp(-((y-.6)/2.1)**4)
   add('lidDroop'+side,dy=-w*.41,dz=w*.055)
   # Lower the inner corner and lift the outer wing together on a tense lid.
   w=s*np.exp(-((y-.85)/1.92)**4)*smooth((7.8-u)/1.4)
   add('lidSlant'+side,dy=.34*w*np.tanh((u-4.3)*.87),dz=.018*w)
  if name in ['Portrait','Petal']:
   w=s*np.exp(-((u-4.6)/1.95)**2-((y+2.5)/1.36)**2)*smooth((-y-.55)/1.1)
   add('cheekLift'+side,sign*w*.065,w*.29,w*.19)
  if name=='Brows':
   w=s*smooth((6.2-u)/4.6)
   add('browPinch'+side,-sign*w*.28,-w*.22,w*.095)
   add('browSorrow'+side,dy=s*(.58*w-.38*smooth((u-2)/2.8)),dz=.045*s)
  if name=='Eyes':
   w=s*smooth((u-1)/.9)
   add('irisTight'+side,-.13*(x-sign*3.99)*w,-.12*(y-.55)*w,.04*w)
 if name in ['Portrait','Smile']:
  w=front*smooth((3.7-u)/1.86)*smooth((-y-3.55)/1.3)*smooth((y+7.15)/1.41)
  # Fit the two nested lip boundaries and the ink, teeth and tongue in the same coordinates.
  jaw=deltas['jawOpen'][:,1]
  down=smooth((-.1-jaw)/1.16)
  edge=smooth(u/1.85)
  add('laughOpen',x*.079*w,w*(.22*edge-.13*down),-.064*w*edge)
  add('roundOpen',-x*w*.24,w*((1-down)*.075-.12*down)*smooth((1.9-u)/.79),w*.095)
  add('lipTremble',dy=w*down*.135,dz=w*down*.072)
  add('chinTense',dy=w*(.105*down-.22*edge),dz=w*.085)
if len(sys.argv)>2:save()
