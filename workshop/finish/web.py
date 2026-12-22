# Remove the floating cone at the thumb. Open a socket in the radial side
# of the palm and loft the first metacarpal into its perimeter.
palm=lambda r,k:(9139+52*r+k%52 if s>0 else 5052+52*r+(24-k)%52)
thumb=lambda r,k:(9971+16*r+k%16 if s>0 else 5884+16*r+(6-k)%16)
patch=np.array([palm(r,k) for r in range(8,13) for k in range(-11,4)])
thumbpatch=np.array([thumb(r,k) for r in range(7) for k in range(16)])
keep=~(np.isin(tri,patch).all(1)|np.isin(tri,thumbpatch).all(1))
tri=tri[keep]
# Follow the cut edge backwards so the stitch winding matches the palm.
loop=[palm(8,k) for k in range(-11,3)]+[palm(r,3) for r in range(8,12)]+[palm(12,k) for k in range(3,-11,-1)]+[palm(r,-11) for r in range(12,8,-1)]
# Ensure the group can bend away from the palm even at the root.
end=np.array([thumb(6,k) for k in range(16)])
# Place the first metacarpal in opposition before fitting the web.
from scipy.spatial.transform import Rotation
root=prox[0];a0=rest[root,:3,3]
rot=Rotation.from_rotvec(s*(-.57*oz-.32*ox))
turn=rot.as_matrix()
sel=np.isin(j[:,0],[root,root+1,root+2])
pos[sel]=a0+(pos[sel]-a0)@turn.T
R=rest[H,:3,:3]
nodes[root]['rotation']=Rotation.from_matrix(R.T@turn@rest[root,:3,:3]).as_quat().tolist()
for k in range(root,root+3):
 M=np.linalg.inv(ib[k])
 M[:3,:3]=turn@M[:3,:3];M[:3,3]=a0+turn@(M[:3,3]-a0)
 ib[k]=np.linalg.inv(M)
start=np.array(loop)
def resample(i):
 u=np.arange(16)*len(i)/16
 return pos[i[np.floor(u).astype(int)]]*(1-(u%1)[:,None])+pos[i[np.ceil(u).astype(int)%len(i)]]*(u%1)[:,None]
start=min([np.roll(start,i) for i in range(len(start))],key=lambda l:np.linalg.norm(resample(l)-pos[end]))
anchor=resample(start)
rim=pos[end].copy()
j[start]=[H,prox[0],0,0];w[start]=[.94,.06,0,0]
last=start;bridge=[]
for k in range(7):
 ring=np.array([thumb(k,i) for i in range(16)])
 u=(k+1)/7
 pos[ring]=anchor*(1-u)+rim*u+np.sin(np.pi*u)*(.04*ox-.31*oz)
 j[ring]=[H,prox[0],0,0]
 f0=.06+.91*u
 w[ring]=[1-f0,f0,0,0]
 col[ring]=.5*col[end].mean(0)+.5*col[start].mean(0)
 bridge.extend(t[::s] for t in stitch(last,ring));last=ring
tri=np.concatenate((tri,np.array(bridge,dtype=tri.dtype)))
