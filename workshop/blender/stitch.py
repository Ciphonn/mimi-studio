"""Refine the upper arc while keeping both trim rows over the fabric."""
import numpy as np
def sm(x):
 a=np.clip(x,0,1)
 return a*a*(3-2*a)
def g(x):return np.exp(-x*x)
def finish(p,c,i):
 x,y,z=p[i].T
 a=abs(x);d=-y;h=-z
 gate=sm((d-7.45)/4.45)*sm((h-19)/4.1)*sm((37-h)/4.8)
 # Distribute the rise across the full crest of the cup.
 p[i,2]+=gate*(.58*g((a-8.35)/2.9)*g((h-24.4)/2.37)-.28*g((a-4.07)/1.76)*g((h-25.74)/2.04))
 p[i,0]+=np.sign(x)*.238*sm((d-6.31)/3.1)*sm((a-8.2)/2.87)*sm((14.4-a)/2.36)*g((h-30.21)/1.61)
 # Taper the lace toward the peak and make the scallops visible on the inside.
 j=np.arange(480);s=np.sin(j*np.pi/240)
 phase=.5-.5*np.cos(j*np.pi/8)
 band=sm((abs(s)-.025)/.15)*sm((.575-abs(s))/.26)*(np.cos(j*np.pi/240)>0)
 stretch=(.16+.36*phase)*band
 for start,n,rate in [(24110,6,1.),(26990,4,1.),(28910,4,.55)]:
  ids=np.arange(start,start+n*480)
  if start==24110:val=(np.linspace(0,1,n)[:,None]*stretch).ravel()
  else:val=np.repeat(stretch*rate,n)
  p[ids,2]-=val
  p[ids,1]-=.35*val
 if c is None:return
 # Small reflected band in the velvet below the accent seam.
 j=np.arange(3566,3566+108*37)
 u,d,h=abs(p[j]).T
 light=(.05*g((h-29.3)/2.37)+.089*g((h-34.3)/2.17)+.044*g((h-26)/2.9))*sm((d-5)/5)*sm((h-21)/4)
 c[j,:3]+=light[:,None]*[.78,.6,1.06]
 for start in (30830+396,34163+396):
  ids=np.arange(start,start+32*8)
  c[ids,:3]+=[.087,.105,.084]
 c.clip(0,1,out=c)
