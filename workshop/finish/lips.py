from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'blender'))
"""Re-cut Mimi's lips and bake her expressive mouth directly in the performance GLB.
Run on the pre-lip performance mesh once, never on the result.
"""
from geometry import *
from scipy import sparse
from scipy.sparse.linalg import splu
face,p,ft=surface('Portrait')
mouth,q,mt=surface('Smile')
assert 'tongueTip' not in mt
rim,edges=boundary(p)
n=rim.shape[1]
angle=np.linspace(-np.pi/2,np.pi/2,n)
u=np.sin(angle)
a0=abs(u)
c=np.maximum(np.cos(angle),0)
c[[0,-1]]=0
shoulder=np.exp(-((a0-.30)/.235)**2)
# Two arcs with the same end points, sampled by angle to put the most loops at
# the turn of each corner. Common displacement moves both lips without parting.
def arcs(key):
 x=1.77*u
 mid=-5.30+.267*a0**2.6+.021*np.exp(-(u/.155)**2)-.013*shoulder
 z=10.488-.285*u*u
 top=mid+.006*c
 bottom=mid-.006*c
 zt=z+.003*c
 zb=z-.003*c
 if key=='jawOpen':
  x-=.073*u
  top+=-.585+.925*c**.96+.047*c*u*u+.045*shoulder*c-.074*np.exp(-(u/.205)**2)*c
  bottom+=-.585-1.07*c**.94-.018*c*u*u-.026*c*np.exp(-(u/.17)**2)+.006*shoulder*c
  zt+=-.286+.22*c
  zb+=-.286-.43*c
 if key=='mouthFunnel':
  x-=.36*u
  top+=-.172*u*u+.145*c-.022*c*np.exp(-(u/.24)**2)+.012*c*shoulder
  bottom+=-.172*u*u-.276*c-.019*c*np.exp(-(u/.18)**2)+.018*c*shoulder
  zt+=.14+.124*c
  zb+=.14+.115*c
 if key=='mouthPucker':
  x-=.99*u
  top-=.246*u*u+.019*c*np.exp(-(u/.17)**2)
  bottom-=.246*u*u+.019*c*np.exp(-(u/.17)**2)
  zt+=.235+.176*c
  zb+=.235+.196*c
 if key=='roundOpen':
  x-=.245*u
  top+=-.084*u*u+.062*c+.021*c*np.exp(-(u/.21)**2)-.022*shoulder*c
  bottom+=-.084*u*u-.085*c+.006*shoulder*c
  zt+=.088
  zb+=.088
 if key=='laughOpen':
  x+=.117*u
  top+=.081*c+.078*u*u+.022*shoulder*c
  bottom+=-.162*c+.078*u*u
  zt-=.05*u*u
  zb-=.05*u*u
 if key=='mouthClose':
  top+=.054*c
  bottom+=.066*c
  zt+=.074*c
  zb+=.08*c
 for name,dy,dz in [('mouthShrugLower',.145,.052),('mouthShrugUpper',.211,.041),
                    ('mouthRollLower',-.085,-.077),('mouthRollUpper',-.102,-.069),
                    ('jawForward',.10,.38),('lipTremble',.069,.044),('chinTense',.118,.04)]:
  if key==name:
   shift=dy*(1-u*u)-(.108*u*u if name=='chinTense' else 0)
   top+=shift
   bottom+=shift
   zt+=dz*(1-.47*u*u)
   zb+=dz*(1-.47*u*u)
 for sign,side in [(-1,'Left'),(1,'Right')]:
  # Wide feather through the philtrum. Even one-sided raises have a smooth tangent at centre.
  s=sign*u
  w=smooth((s+.69)/1.38)
  pull=smooth((s+.14)/1.18)
  if key in ['jaw'+side,'mouth'+side]:
   dx=sign*(.34 if key.startswith('jaw') else .48)
   x+=dx
   zt-=.29*dx*u
   zb-=.29*dx*u
  if key=='mouthUpperUp'+side:
   top+=w*c*(.582+.121*shoulder-.045*np.exp(-(u/.16)**2))
   zt+=w*c*.035
  if key=='mouthLowerDown'+side:
   bottom-=w*c*(.515+.039*u*u)
   zb-=w*c*.156
  for name,dx,dy,dz in [
     ('mouthSmile',.348,.344,-.16),('mouthFrown',-.062,-.478,-.014),
     ('mouthStretch',.511,.061,-.195),('mouthDimple',.153,.177,-.069),
     ('mouthPress',-.054,-.058,.061),('noseSneer',.024,.135,.04)]:
   if key!=name+side:continue
   x+=sign*dx*pull
   lift=dy*w*a0**2.26
   if name=='mouthSmile':lift+=.151*w
   if name=='mouthFrown':lift+=.045*w*c
   if name=='mouthPress':lift-=.052*w*c
   if name=='noseSneer':lift=.21*c*w*(.53+shoulder*.45)
   top+=lift
   bottom+=lift
   zt+=dz*pull
   zb+=dz*pull
 return np.array([np.column_stack([x,bottom,zb]),np.column_stack([x,top,zt])])

# Preserve chin and cheek movement. Diffuse only the change at the two inner
# edges, on the actual mesh adjacency, so nothing transfers across the slit.
def skin_edge(key):
 # The outer border of the painted line IS the hole in the head.
 pair=arcs(key)
 pair[:,:,0]+=.049*u**5
 pair[0,:,1]-=(.046+.018*c)*c**.57
 pair[1,:,1]+=(.058+.014*c+.009*shoulder)*c**.57
 pair[:,:,2]-=.021*u*u
 return pair
at=p['attributes']
v=array(at['POSITION']).copy()
x,y,z=v.T
fixed=rim.ravel()
fixed,order=np.unique(fixed,return_index=True)
near=(z>8)&(((x/3.94)**2+((y+5.24)/2.13)**2)<1)
free=np.setdiff1d(np.where(near)[0],fixed)
A=sparse.coo_matrix((np.ones(len(edges)),edges.T),shape=(len(v),len(v))).tocsr()
A=A+A.T
L=sparse.diags(np.asarray(A.sum(1)).ravel())-A
outer=np.setdiff1d(np.where(np.asarray(A[free,:].sum(axis=0)).ravel()>0)[0],np.union1d(free,fixed))
border=np.r_[fixed,outer]
B=splu(L[free,:][:,free].tocsc()).solve(A[free,:][:,border].toarray())
def fit(data,goal):
 data=data.copy()
 shift=goal.reshape(-1,3)[order]-data[fixed]
 data[fixed]+=shift
 data[free]=B@data[border]
 return data
rest=skin_edge('')
base=fit(v,rest)
# Fan the first skin rings out around the commissures, keeping the vertical
# tangent clear even when laughing at full jaw travel.
x0,y0=base[free,:2].T
flank=np.exp(-((abs(x0)-1.84)/.76)**2-((y0+5.03)/.94)**2)
base[free,0]+=.179*np.sign(x0)*flank
# Near the corner, redistribute profile depth with the new ring spacing.

def relief(x,y):
 return 10.49-.088*x**2-.576*np.logaddexp(0,(-5.46-y)*8)/8+.064*(y+5.25)**2*smooth((y+5.4)/.82)
surface_z=relief(base[:,0],base[:,1])
base[free,2]+=surface_z[free]-B@surface_z[border]


# Repaint the reflected colour on the roll directly below the vermilion.
colors=array(at['COLOR_0']).copy()
xx,yy,zz=base.T
fade=smooth((2.4-abs(xx))/.75)*smooth((-yy-4.7)/.4)*smooth((yy+7.45)/.68)*smooth((zz-8.5)/.5)
bloom=np.exp(-((yy+5.62-.125*xx*xx)/.283)**2-(xx/.95)**2)
paint=np.array([.95,.649,.588])+bloom[:,None]*np.array([.019,-.258,-.219])
colors+=(paint-colors)*fade[:,None]
at['COLOR_0']=write(at['COLOR_0'],colors)
at['POSITION']=write(at['POSITION'],base)
for k,t in ft.items():
 d=read(t['POSITION'])
 D=fit(d,skin_edge(k)-rest)
 # Retain forward roll at the centre and blend into the convex cheek surface.
 slope=-.176*base[:,0]*D[:,0]+.4*D[:,1]*smooth((-base[:,1]-5.3)/1.12)
 D[free,2]+=slope[free]-B@slope[border]
 if np.max(abs(d-D))>1e-6:
  t['POSITION']=write(t['POSITION'],D)

# Interior is one continuous patch. Boundaries of tongue, palate and teeth are
# actual contour rows, so no floating pieces are visible when the lips part.
def interior(key):
 lo,hi=arcs(key)
 gap=hi[:,1]-lo[:,1]

 rows=[];colors=[];tri=[]
 def rgb(color):
  t=np.array(color)/255
  return np.where(t>.04045,((t+.055)/1.055)**2.4,t/12.92)
 def row(points,color,join=True):
  start=len(rows)*n
  rows.append(points)
  colors.append(rgb(np.broadcast_to(color,(n,3))))
  if join and start:
   for i in range(start,start+n-1):
    tri.extend([[i-n,i-n+1,i],[i,i-n+1,i+1]])
 def blend(one,two,ratio):
  t=np.asarray(ratio).reshape(-1,1)
  return (1-t)*np.array(one)+t*np.array(two)
 def along(fraction,depth=0):
  p=blend(lo,hi,fraction)
  p[:,2]-=gap*depth
  return p
 def shade(col,shade,where=.50):
  return blend(col,shade,smooth((a0-where)/(1-where)))
 # Lip ribbon contours flare around both corners as the jaw opens.
 def line(sign):
  edge=hi if sign>0 else lo
  for f in ([-1,-.48,0] if sign<0 else [0,.54,1]):
   t=abs(f)

   pos=blend(edge,skin_edge(key)[int(sign>0)],t)
   pos[:,2]+=.014*np.sin(t*np.pi)*c
   if sign<0:
    col=blend([168,59,72],[214,97,104],t)
   else:col=blend([107,30,46],[169,61,71],t)
   row(pos,shade(col,[71,22,37],.38))
 line(-1)
 row(along(.055,.037),shade([204,76,97],[78,22,43]))
 row(along(.113,.075),shade([244,122,138],[94,25,49],.28))
 # Tongue rounds into the shadow at each side. Keep an unbroken strip of throat.
 crest=.523-.269*u*u-.036*a0**6-.024*np.exp(-((u+.035)/.183)**2)+.024*u*c
 tongue={'tongueTip':.19,'dentalShow':-.104}.get(key,0)*c**3
 def crest_row(t,depth):
  p=along(.118+(crest-.118)*t,depth)
  p[:,1]+=t*tongue
  p[:,2]+=t*tongue*.084
  return p
 for t,col,depth in [(.68,[252,147,151],.104),(.946,[247,135,147],.128),(1,[244,113,128],.15)]:
  row(crest_row(t,depth),shade(col,[109,29,60],.19))
 row(crest_row(1.045,.171),shade([163,55,82],[82,22,45],.22))
 row(crest_row(1.132,.174),shade([149,46,75],[76,21,43],.21))
 # Upper enamel follows the upper lip with a softly scalloped curved edge.
 reveal={'jawOpen':.201,'laughOpen':.114,'dentalShow':.27,'dentalCover':-.26}.get(key,0)
 if key.startswith('mouthUpperUp'):reveal=.224*smooth(((u if key.endswith('Right') else -u)+.69)/1.38)
 tooth=reveal*(1-smooth((a0-.48)/.40))*(1-.15*u*u-.108*np.exp(-(u/.175)**2)+.063*shoulder)
 def enamel(fraction,depth):
  p=hi.copy()
  p[:,1]-=tooth*fraction
  p[:,2]-=depth*tooth*2.21
  return p
 row(blend(crest_row(1.132,.174),enamel(1.03,.09),.61),shade([116,31,55],[66,17,35]))
 row(enamel(1.03,.101),shade([105,30,50],[60,17,34]))
 row(enamel(1,.099),shade([252,229,228],[70,22,39],.42))
 row(enamel(.68,.067),shade([255,248,244],[73,21,43],.45))
 row(enamel(.18,.018),shade([250,211,215],[65,18,40],.42))
 row(enamel(.05,.005),shade([160,66,86],[62,18,39],.42))
 line(1)
 # Tiny, tapered wet highlights track the lower roll.
 for center,length,h in [(.123,.103,.037),(-.109,.033,.026)]:

  s=center+length*u
  for edge in (-1,1):
   p=np.column_stack([np.interp(s,u,j) for j in lo.T])
   p[:,1]+=-.154+edge*c*h-.009*u
   p[:,2]+=.001
   row(p, [255,247,235],edge==1)
 return np.vstack(rows),np.vstack(colors),np.array(tri)

for k in ['tongueTip','dentalShow','dentalCover']:
 from copy import deepcopy
 t=deepcopy(mt['jawOpen'])
 mt[k]=t
 q['targets'].append(t)
 mouth['extras']['targetNames'].append(k)
 mouth['weights'].append(0.)
mesh,color,tri=interior('')
attr=q['attributes']
for k,data in [('POSITION',mesh),('COLOR_0',color),('NORMAL',np.tile([0,0,1],(len(mesh),1)))]:
 attr[k]=write(attr[k],data)
q['indices']=write(q['indices'],tri.reshape(-1,1))
for k,t in mt.items():
 t['POSITION']=write(t['POSITION'],interior(k)[0]-mesh)
 t['NORMAL']=write(t['NORMAL'],np.zeros_like(mesh))
print(len(mesh),'mouth vertices',len(tri),'faces')
save()
