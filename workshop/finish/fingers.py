# Fit glove in the hand's own metacarpal plane.
O=rest[H,:3,3]
oy=rest[b('Middle1'),:3,3]-O;oy/=np.linalg.norm(oy)
ox=rest[b('Index1'),:3,3]-rest[b('Pinky1'),:3,3];ox-=oy*(ox@oy);ox/=np.linalg.norm(ox)
oz=np.cross(ox,oy)*s
frame=np.stack([ox,oy,oz],1)
prox=[b(name+'1') for name in ('Thumb','Index','Middle','Ring','Pinky')]
ids=np.where(np.isin(j[:,0],[H]+[k+i for k in prox for i in range(3)]))[0]
X,D,Z=((pos[ids]-O)@frame).T
# Medial palm transitions directly into the small finger. Keep the thenar pad off the side plane.
thumb=np.isin(j[ids,0],[prox[0],prox[0]+1,prox[0]+2])
weight=smooth((D-.6)/2.3)*smooth((6.86-D)/1.93)*(~thumb)
cx=-.69*smooth(D/7.)
rad=X-cx
newx=X-rad*weight*(.082+.057*smooth((rad+1)/2.8))
newz=Z*(1-.125*weight)+weight*(.1-.23*np.exp(-((rad-1.25)/.8)**2))
newd=D+.13*smooth((D-4)/2.5)*smooth((9-D)/2.5)*(~thumb)
pos[ids]=O+np.stack([newx,newd,newz],1)@frame.T
# Soften the heel shadow and sculpt subtle ridges toward the knuckles.
line=np.cos((X+.16*D)*4.)
h=.94+.18*smooth(D/4.)+.18*smooth(Z/.78)*weight*line
col[ids]=col[ids]*h[:,None]+np.array([.014,.009,.027])
for dig,k in enumerate(prox):
 ids=np.where(np.isin(j[:,0],[k,k+1,k+2]))[0]
 base=rest[k,:3,3];axis=rest[k,:3,1]
 v0=before[ids]-base;d0=v0@axis;rad=v0-np.outer(d0,axis)
 length=d0.max();t=d0/length
 thick=.067*np.exp(-((t-.23)/.22)**2)-.145*smooth((t-.55)/.45)
 tip=smooth((t-.80)/.20)
 offset=np.outer(-.23*t**2*smooth(t/.4),oz)+np.outer(.145*tip,axis)
 if dig==0:
  thick+=.115*smooth((3.9-d0)/2.2)
  col[ids]+=np.array([.018,.011,.021])*smooth((3.3-d0[:,None])/2.)
  offset+=np.outer(-.13*smooth((3.-d0)/2.4),ox)
 else:
  # A small inward sweep at the tips, most visible on the outside fingers.
  offset+=np.outer((dig-2)*.05*t**2*smooth(t/.45),ox)
 pos[ids]+=rad*thick[:,None]+offset
 col[ids]*=(1+.19*np.exp(-((t-.44)/.12)**2)+.13*np.exp(-((t-.81)/.08)**2))[:,None]
 # Bring the joints along with the shortening so the bend remains at each knuckle.
 scale=[.998,.975,.958,.945,.943][dig]
 pos[ids]+=np.outer(d0*smooth(d0/1.25)*(scale-1),axis)
 for joint in [k+1,k+2]:
  nodes[joint]['translation']=[t*scale for t in nodes[joint]['translation']]
  transform=rest[joint].copy()
  transform[:3,3]=base+(transform[:3,3]-base)*scale
  ib[joint]=np.linalg.inv(transform)
 # Blend the basal rings into the thenar pad on the palm side.
 if dig==0:
  w0=smooth((2.45-d0)/2.8)
  pos[ids]+=np.outer(.31*w0,oz)
  col[ids]*=(1-.15*w0)[:,None]
 else:
  # Keep lateral clearance at the web while preserving pad depth.
  w0=np.exp(-((d0-.38)/.63)**2)
  pos[ids]+=np.outer((rad@ox)*(-.90*np.maximum(0,thick)-.019*w0),ox)
  col[ids]*=(1+.11*w0)[:,None]
