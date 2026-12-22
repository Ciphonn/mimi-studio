# Round the lower occipital plane and separate the cheek mass from the gonial angle.
X,Y,Z=P.T.copy()
low=smooth((-Y+3.5)/8.5)
back=smooth((-Z-2)/5.8)
P[:,2]+=.95*back*smooth((-Y+.5)/5.)
P[:,1]+=.53*back*smooth((-Y+2.)/5.2)
P[:,0]*=1-.055*low*back
Aface=adjacency(array(p['indices']).reshape(-1,3),len(P))
active=np.maximum(back*.88, smooth((np.abs(X)-3.3)/2.1)*smooth((-Y-.8)/1.8))
active=np.maximum(active,smooth((-Y-5.98)/1.04)*smooth((9.4-Z)/2.))
relax(P,Aface,active*.52,13)
# The malar region and lower lip must not read as two continuous horizontal ridges.
x,y,z=P.T.copy()
support=smooth((-y-1.25)/1.55)*smooth((y+8.5)/1.1)*smooth((z-5.)/2.4)
cheek=smooth((np.abs(x)-1.62)/1.25)
depth=.33*np.exp(-((y+4.94)/1.05)**2)+.12*np.exp(-((y+2.28)/.56)**2)
P[:,2]-=support*cheek*depth
# Average tangent normals only after re-fitting the cheek at the mandible.
relax(P,Aface,.56*support*cheek,8)
