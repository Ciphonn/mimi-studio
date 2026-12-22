# Passive parallel deform joint follows ulna only, no palm roll.
ulna={}
for side in ['.L','.R']:
 hinge=nodes[names.index('ElbowBend'+side)]
 nodes[names.index('UpperArm'+side)]['children'].append(len(a['nodes']))
 ulna[side]=len(a['skins'][mesh['skin']]['joints'])
 a['skins'][mesh['skin']]['joints'].append(len(a['nodes']))
 a['nodes'].append(dict(hinge,name='Ulna'+side))
# The final upper-arm ring and the initial forearm ring use one shared surface definition.
# Hold the humerus and the ulna straight outside the short transition about the hinge.
def elbow_ring(side,d,t):
 s=1 if side=='.L' else -1
 u=names.index('UpperArm'+side);e=names.index('Forearm'+side);b=names.index('ElbowBend'+side)
 mid=rest[e,:3,3]
 direct=lambda v:v/np.linalg.norm(v)
 upper=direct(mid-rest[u,:3,3]-[.57*s,-.26,.14])
 fore=direct(rest[e,:3,1])
 mix=smooth((d+3.3)/6.6)
 Y=direct((1-mix)*upper+mix*fore)
 X=direct(np.array([-Y[1],Y[0],0])*s);Z=np.cross(Y,X)*s
 # Asymmetric musculature. The belly of the flexors rises below the medial epicondyle.
 width=np.interp(d,[-6.4,-4.2,-2.9,-1.8,-.65,0,1.,2.,3.5,5.5,8.3,11.3,14.25],
   [2.92,2.76,2.61,2.51,2.46,2.45,2.47,2.52,2.61,2.65,2.51,2.2,1.9])
 depth=width+.11*np.exp(-((d-5.)/3.)**2)-.055*np.exp(-(d/2.)**2)
 t0=np.sin(t);t1=np.cos(t)
 centre=mid+d*Y
 P=centre+np.outer(t0*width,X)+np.outer(t1*depth,Z)
 # Keep the half-angle cap centered on the hinge. Carry palm roll down the radius.
 wt=np.interp(abs(d),[0,.55,1.35,2.3,3.4,4.55,5.9],[0.,.24,.53,.78,.93,.987,1.])
 twist=smooth((d-4.9)/11.2)
 joints=[b,u if d<0 else ulna[side],e,0]
 weights=[1-wt,wt*(1-twist),wt*twist,0]
 return P,joints,weights
def sleeve(side,ids):
 s=1 if side=='.L' else -1
 angle=np.delete(np.arange(29),-1)
 angle=np.insert(angle,14,14)*np.pi*s/14
 for i,d in enumerate([-2.24,-1.91,-1.57,-1.2,-.81,-.42,0.,.43,.88,1.42,2.08,2.89,3.97,5.64,8.3,11.27,14.25]):
  ix=ids[29*i:29*(i+1)]
  pos[ix],j[ix],w[ix]=elbow_ring(side,d,angle)
deltoid={}
for side in ['.L','.R']:
 joint=nodes[names.index('UpperArm'+side)]
 nodes[names.index('Clavicle'+side)]['children'].append(len(a['nodes']))
 deltoid[side]=len(a['skins'][mesh['skin']]['joints'])
 a['skins'][mesh['skin']]['joints'].append(len(a['nodes']))
 a['nodes'].append({k:v for k,v in dict(joint,name='Deltoid'+side).items() if k!='children'})
