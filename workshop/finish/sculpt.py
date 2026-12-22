from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'blender'))
from core import *
exec(open('forearm.py').read())
def stitch(start,end):
 # Zip differing ring resolutions with mirrored winding.
 i=j=0
 while i<len(start) or j<len(end):
  u,v=start[i%len(start)],end[j%len(end)]
  if (i+.5)/len(start)<(j+.5)/len(end):
   i+=1;yield [u,v,start[i%len(start)]]
  else:
   j+=1;yield [u,v,end[j%len(end)]]
for m,mat,p in parts():
 if m!='Atelier':continue
 att=p['attributes']
 pos,j,w,normal,col=[array(att[k]) for k in ('POSITION','JOINTS_0','WEIGHTS_0','NORMAL','COLOR_0')]
 tri=array(p['indices']).reshape(-1,3)
 before=pos.copy()
 skin=mat=='BODY_SKIN'
 extend={k:[] for k in att}
 newtri=[]
 for side,s in [('.L',1),('.R',-1)]:
  b=lambda x:names.index(x+side)
  U,E,H,B=map(b,('UpperArm','Forearm','Hand','ElbowBend'))
  y=rest[U,:3,1];x=np.array([-y[1],y[0],0])*s;x/=np.linalg.norm(x); z=np.cross(x,y)*s
  f=np.array([x,y,z]).T;q=rest[U,:3,3]
  v=(pos-q)@f
  if skin:
   end=6430 if s==1 else 4926
   assert np.all(j[end-80:end,0]==U)
   def hoop(n,r,d,dep,c):
    t=np.arange(n)*2*np.pi/n
    return np.stack([c+r*np.sin(t),np.full(n,d),-dep*np.cos(t)],1)@f.T+q
   for k,d,r,depth,c,blend in [(5,5.6,3.38,3.64,.36,.22),(4,6.56,3.39,3.65,.28,.54),(3,7.75,3.42,3.58,.19,.83),(2,9.48,3.41,3.53,.11,1),(1,10.6,3.33,3.46,.08,1)]:
    idx=slice(end-80*k,end-80*(k-1))
    pos[idx]+=(hoop(80,r,d,depth,c)-pos[idx])*blend
   # continuous biceps mass under the gathered sleeve, tapering to the elbow
   stop=end+np.arange(24)*s%24
   pos[stop]=hoop(24,2.92,18.37,3.01,.015)
   last=np.arange(end-80,end)
   col[end-80:end]=col[end-160:end-80]*.96
   col[stop]=col[end-80:end].mean(0)
   col[stop+24]=.5*(col[stop]+col[stop+48])
   for k,(n,r,d,dep,c) in enumerate([(80,3.28,11.75,3.43,.065),(56,3.26,13,3.46,.04),(40,3.24,14.38,3.41,.04),(32,3.16,15.78,3.34,.028),(24,3.05,17.12,3.18,.018)]):
    row=len(pos)+sum(len(h) for h in extend['POSITION'])+np.arange(n)
    for key,idx in att.items():
     dat=array(idx);vals=dat[end-80+np.arange(n)*80//n].copy()
     if key=='POSITION':vals[:]=hoop(n,r,d,dep,c)
     if key=='COLOR_0':vals[:]=col[end-80:end].mean(0)*.72+col[stop].mean(0)*.28
     if key=='JOINTS_0':vals[:]=[U,0,0,0]
     if key=='WEIGHTS_0':vals[:]=[1,0,0,0]
     extend[key].append(vals)
    newtri.extend(t[::s] for t in stitch(last,row));last=row
   newtri.extend(t[::s] for t in stitch(last,stop))
   for k,d in enumerate([-6.38,-5.31,-4.32,-3.49,-2.92,-2.52]):
    ids=stop+24*k
    pos[ids],j[ids],w[ids]=elbow_ring(side,d,np.arange(24)*2*np.pi/24)
   ring=len(pos)+sum(len(h) for h in extend['POSITION'])+np.arange(28)
   P,JJ,WW=elbow_ring(side,-2.24,np.arange(28)*2*np.pi/28)
   for key,idx in att.items():
    vals=array(idx)[stop[np.arange(28)*24//28]+24*5].copy()
    if key=='POSITION':vals[:]=P
    if key=='JOINTS_0':vals[:]=JJ
    if key=='WEIGHTS_0':vals[:]=WW
    extend[key].append(vals)
   newtri.extend(t[::s] for t in stitch(stop+24*5,ring))
  else:
   # Seat cuff normal to the humerus. No lower-arm influence above the opening.
   sel=np.isin(j[:,0],[U,b('Puff'),b('CuffOuter'),b('CuffInner')])
   ids=np.where(sel)[0]
   if len(ids):
    X,D,Z=v[ids].T
    low=smooth((D-10.7)/7.55)
    # Restore medial radius lost in the armpit clearance deformation.
    offset=(.34+2.93*smooth((1.8-X)/3.4))*(1-low)
    shift=(.38+.035*(D-18))*low
    newx=X-offset-shift
    newd=D-.3-1.16*low+(.09+.067*(s>0))*low*newx
    pos[ids]=q+np.stack([newx,newd,Z],1)@f.T
    bands=ids[(D>17)&(j[ids,0]==U)&~((j[ids]==b('Puff')).any(1))]
    w[bands]=[1,0,0,0];j[bands]=[U,0,0,0]
   if mat=='BODY_VELVET':
    start=7585 if s==1 else 3498
    sleeve(side,np.arange(start,start+29*17))
    exec(open('fingers.py').read())
    exec(open('web.py').read())
 if skin:
  data={key:np.concatenate([array(idx)]+extend[key]) for key,idx in att.items()}
  tr=np.concatenate([tri,np.array(newtri,dtype=tri.dtype)])
  exec(open('shoulder.py').read())
  nn=normals(data['POSITION'],tr)
  ix=np.unique(newtri)
  print('seam normals',np.mean((data['NORMAL'][ix[ix<len(pos)]]*nn[ix[ix<len(pos)]]).sum(1)))
  data['NORMAL'][ix]=nn[ix]
  data['NORMAL'][active]=nn[active]
  for idx in [6430,4926]:data['NORMAL'][idx-80*5:idx+24*6]=nn[idx-80*5:idx+24*6]
  for key,idx in att.items():replace(idx,data[key])
  replace(p['indices'],tr.reshape(-1,1))
  for t in p['targets']:
   for idx in t.values():replace(idx,np.pad(array(idx),((0,len(nn)-len(pos)),(0,0))))
 elif np.any(before!=pos):
  if mat=="BODY_VELVET":exec(open("handfinish.py").read())
  if mat=="BODY_VELVET":exec(open("detail.py").read())
  if mat=="BODY_VELVET":replace(p["indices"],tri.reshape(-1,1))
  nn=normals(pos,tri)
  ok=((pos!=before).any(1))&((nn*normal).sum(1)>.25)
  normal[ok]=nn[ok]
  if mat=="BODY_VELVET":
   normal[patch]=nn[patch]
   for low in [5884,9971]:normal[low:low+112]=nn[low:low+112]
   for low in [5052,9139]:normal[low+8*52:low+15*52]=nn[low+8*52:low+15*52]
   activeVertex=np.unique(tri);inactive=np.setdiff1d(np.arange(len(pos)),activeVertex)
   normal[inactive]=[0,0,1]
  assert np.isfinite(w).all() and np.abs(w.sum(axis=1)-1).max()<.0001
  a['accessors'][att['POSITION']].update(min=pos.min(0).tolist(),max=pos.max(0).tolist())
exec(open('skeleton.py').read())
exec(open('head.py').read())
replace(a['skins'][mesh['skin']]['inverseBindMatrices'],np.concatenate([ib,ib[[names.index(key+side) for key in ['Forearm','UpperArm'] for side in ['.L','.R']]]]).transpose(0,2,1).reshape(-1,16))
save()
