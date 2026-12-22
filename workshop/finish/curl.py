# Sweep the tips around the cheekbones and away from the lip silhouette.
if (m in ('RoseCrown','SwingCurl1','SwingCurl-1','SwingSweep','SwingFringe') and mat in ('Locks','Luster')):
 org=np.array(next(n for n in a['nodes'] if n['name']==m).get('translation',[0.,0.,0.]))
 x,y,z=(P+org).T
 u=np.abs(x);s=np.sign(x)
 loose=smooth((u-8.3)/4.35)*smooth((7.1-y)/6.5)
 if m.startswith('SwingCurl'):
  t=smooth((2.4-y)/6.65)*smooth((z-3.6)/3.)*(1-smooth((u-8.4)/2.2))
  x+=s*t*1.26
  z-=t*3.18
 elif m!='SwingFringe':
  t=smooth((5.65-y)/8.6)*smooth((z-3.1)/3.64)*smooth((u-2.25)/1.75)*(1-smooth((u-8.9)/3.4))
  x+=s*t*2.13*smooth((8.83-u)/4.4)
  z-=t*(2.24+.73*smooth((z-8)/2.55))
  y-=.48*t
 else:
  y+=.43*smooth((3.3-y)/4.4)
  z-=.19*smooth((z-10.5)/1.9)
 z-=loose*smooth((z-2.5)/5.4)*4.03
 y+=.4*loose
 P[:]=np.stack([x,y,z],1)-org
