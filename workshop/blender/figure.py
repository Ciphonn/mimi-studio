"""Mimi upper-body blockout and shared deformation fields in centimetres."""
import bpy,numpy as np
from mathutils import Matrix, Vector, Quaternion
from math import pi
def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)
def bell(x):return np.exp(-x*x)
def unit(v):return v/np.linalg.norm(v)
def get():
    ob=bpy.data.objects['CelestialIdol']
    m=ob.data
    assert m['neckband']==84986
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    c=np.empty((len(p),4),'f')
    m.color_attributes['Col'].data.foreach_get('color_srgb',c.ravel())
    return ob,p,c
def torso(p,c,cloth=False):
    # The same shoulder cap and upper ribcage for bind, posed and clothed models.
    ids=np.arange(len(p))
    skin=(ids<3566)|((ids>=39830)&(ids<41190))|((ids>=62408)&(ids<63768))
    i=np.where(skin)[0]
    x,y,z=p[i].T;a=abs(x);h=-z
    front=smooth((-y-.2)/3.6)
    rear=smooth((y-.2)/2.7)
    band=smooth((h-14.95)/1.65)*smooth((26.2-h)/2.9)
    outer=smooth((a-5.)/6.)
    # S-shaped clavicle, acromion and anterior deltoid.
    line=17.97-.184*a+.25*np.sin(a*.61)
    ridge=bell((h-line)/.55)*smooth(a/2)*smooth((12.9-a)/3)
    hollow=bell((h-line+.71)/.52)*smooth((a-1)/3)*smooth((12.4-a)/3)
    notch=bell(a/1.26)*bell((h-17.6)/.69)
    groove=bell((a-11.5+.41*(h-18))/.87)*bell((h-20.)/2.44)
    cap=bell((a-13.24)/2.39)*bell((h-19.73)/3.61)
    p[i,0]+=np.sign(x)*band*(.57*cap+.26*outer*bell((h-18.1)/3.2))
    p[i,2]+=band*outer*(.46*bell((h-17.84)/2.35)-.26*bell((h-21.3)/2.01))
    p[i,1]+=band*front*(-.205*ridge+.108*hollow+.20*notch+.27*groove-.58*cap)
    # Blades fan out at the top. Feather the inner borders toward the spine.
    axis=6.3+.25*(22-h)
    blade=bell((a-axis)/3.04)*bell((h-20.66)/4.13)
    spine=bell(a/1.37)*bell((h-20)/6.1)
    border=bell((a-axis+2.54)/.92)*bell((h-21.7)/3.17)
    scap=bell((h-18.56+.24*(a-6))/.82)*bell((a-7.)/4)
    p[i,1]+=band*rear*(.84*blade+.17*scap-.24*spine-.11*border+.31*cap)
    # Shading follows the landmarks on both sides of the body.
    lift=(ridge*.055-hollow*.105-notch*.088-groove*.073+cap*.021)*front
    lift+=rear*(.027*scap-.053*spine-.037*border+.024*blade)
    c[i,:3]+=band[:,None]*lift[:,None]*[.45,1.,.86]
    # Round the lower cup and lift the upper pole into the chest.
    # Carry piping and lace with the surface, avoiding any deformation of the clasp.
    region=(skin|((ids<39830)|(ids>=98661))) if cloth else skin
    i=np.flatnonzero(region&(p[:,2]<-17.)&(p[:,2]>-38.)&(p[:,1]<-2.1))
    x,y,z=p[i].T;a=abs(x);h=-z
    side=np.tanh(x/2.6)
    outer=smooth((-y-2.1)/5.4)*smooth((14-a)/3.)
    volume=bell((a-5.35)/5.0)
    # Ease the abrupt bridge at the sternum without erasing the centre seam.
    center=bell(x/1.88)*bell((h-27.2)/4.45)
    top=bell((h-23.8)/3.42)
    cup=bell((h-28.3)/4.6)
    lower=bell((h-31.8)/2.08)
    p[i,1]+=outer*(volume*(.48*cup-.68*top-.52*lower)+1.02*center)
    p[i,0]+=outer*(-.34*side*cup*smooth((a-5.5)/4.1)-.36*cup*smooth(a/5.))
    p[i,2]+=outer*(.65*side*top-.76*volume*lower+.49*lower*bell(a/2.4)+.22*volume*cup)
    c[i,:3]-=(skin[i]*outer*center)[:,None]*[.018,.064,.052]
    c.clip(0,1,out=c)
sides=[(-1,39830,47910,59820,'R'),(1,62408,70488,82398,'L')]
def joints(s):
    shoulder=np.array([12.56*s,0.,-19.7])
    elbow=np.array([19.68*s,-.4,-43.4])
    wrist=np.array([30.13*s,-.64,-61.8])
    return shoulder,elbow,wrist
def section(s,d,a):
    shoulder,elbow,wrist=joints(s)
    u=unit(elbow-shoulder);v=unit(wrist-elbow)
    h=np.linalg.norm(elbow-shoulder)
    t=d-h
    tangent=unit(u+(v-u)*smooth((t+3.1)/6.2))
    center=shoulder+u*d+(v-u)*(.5*(t+np.sqrt(t*t+.83)))
    side=unit(np.cross(tangent,[0,1,0]))
    back=np.cross(side,tangent)
    # Oval biceps, triceps sweep, epicondyles, olecranon and forearm taper.
    profile=np.array([[6,3.64,3.72],[8,3.53,3.66],[10,3.39,3.52],[13,3.21,3.58],[15,3.11,3.55],[18,2.91,3.24],[20.4,2.76,2.93],[22.9,2.47,2.47],[24.25,2.49,2.30],[25.1,2.43,2.24],[26.6,2.39,2.28],[29.5,2.63,2.43],[31,2.67,2.41],[34,2.43,2.17],[37,2.01,1.83],[40,1.78,1.53],[43,1.56,1.34],[46,1.55,1.29]])
    r,l=[np.interp(d,profile[:,0],col) for col in profile.T[1:]]
    sin,cos=np.sin(a),np.cos(a)
    across=sin*(r+.135*bell((t+.46)/1.08)*sin**4)
    depth=-cos*l+.39*np.maximum(-cos,0)**4*bell((t-.06)/1.13)+.155*bell((t+.64)/.83)*np.maximum(cos,0)**3
    depth-=.19*bell((d-14.3)/3.8)*np.maximum(cos,0)**2
    across+=s*.21*bell((t-5.)/3.94)
    return center+across[:,None]*side+depth[:,None]*back
def hands(p,c):
    for s,cap,arm,start,label in sides:
        wrist=joints(s)[2]
        rot=np.array(Matrix.Rotation(-.417*s,3,'Y') @ Matrix.Rotation(1.14*s,3,'Z'))
        sl=slice(start,start+2588)
        q=(p[sl]-wrist)@rot/.947
        # Refine the palm arch and the web, with a softer taper into the wrist.
        x,y,z=q[:887].copy().T
        f=smooth((-z-1.12)/3.41)
        q[:887,0]*=1-.045*f
        q[:887,1]+=f*(.15*(x/3.3)**2-.081*bell((x+1.9*s)/1.32))
        q[:887,1]*=1-.057*f
        j=887
        for digit,n in enumerate((22,21,21,21,21)):
            rings=q[j:j+n*16].reshape(n,16,3)
            ctr=rings.mean(1,keepdims=True)
            outer=rings-ctr
            v=np.arange(n)
            blend=smooth(v/5.)
            radius=1-.074*blend-.044*smooth((v-10)/6.)+.072*bell((v-n+4)/1.7)
            # Eliminate the lopsided curl in the last phalanx. Taper to an oval pad.
            # The pad rolls around the nail instead of ending in a cone.
            radius[-5:]*=[1.14,1.44,1.87,2.42,3.34]
            forward=unit(ctr[-2,0]-ctr[-6,0])
            ctr[-5:]-=np.array([.003,.014,.047,.093,.155])[:,None,None]*forward
            aligned=.5*outer+.25*(np.roll(outer,1,1)+np.roll(outer,-1,1))
            outer+=(aligned-outer)*smooth((v-n+9.)/5.)[:,None,None]*1.41
            rings[:]=ctr+outer*radius[:,None,None]
            if digit:
                rings[:,:,0]-=.045*ctr[0,0,0]*(1-blend[:,None])
            else:
                rings[:,:,:2]+=[.09*s,-.045]
            tip=q[j+n*16]
            tip[:]=rings[-1].mean(0)+unit(ctr[-1,0]-ctr[-3,0])*.036
            j+=n*16+1
        assert j==len(q)
        # Keep a cylindrical wrist below the glove gathering.
        rows=q[55:55+52*10].reshape(10,52,3)
        for k,row in enumerate(rows[:8]):
            angle=(np.arange(52)-12)*pi/26
            row[:,0]=np.sin(angle)*(1.631+.031*k)
            row[:,1]=-np.cos(angle)*(1.337+.013*k)
            row[:,2]=row[:,2].mean()
        p[sl]=wrist+q@rot.T*.947
def shoulder_weights(ob):
    # Blend the acromion around the head of the humerus. Spread the last
    # 8 percent of clavicle motion over four more rings past the shoulder.
    for side,start,_,_,suffix in sides:
        upper=ob.vertex_groups['UpperArm.'+suffix]
        clav=ob.vertex_groups['Clavicle.'+suffix]
        for k in range(17):
            for j in range(80):
                idx=start+k*80+j
                w={g.group:g.weight for g in ob.data.vertices[idx].groups}
                a=w.get(upper.index,0);b=w.get(clav.index,0)
                t=max(0,np.sin(j*pi/40))**1.5
                amount=.135*bell((k-9.65)/2.55)*t
                if k>=13:amount=0.
                if k>=14:amount=(1-a)-[.040,.014,0][k-14]
                v=min(b,max(-a,amount))
                if abs(v)<1e-5:continue
                upper.add([idx],float(a+v),'REPLACE')
                clav.add([idx],float(b-v),'REPLACE')

def dress():
    ob,p,c=get()
    torso(p,c,cloth=True)
    hands(p,c)
    shoulder_weights(ob)
    for s,cap,arm,start,suffix in sides:
        upper=ob.vertex_groups['UpperArm.'+suffix]
        fore=ob.vertex_groups['Forearm.'+suffix]
        # Reuse the clay study sections at the two sleeve openings.
        for j,d in enumerate([6.8,8,10.67]):
            a=s*np.arange(80)*pi/40
            sl=slice(cap+(14+j)*80,cap+(15+j)*80)
            # The gathered elastic draws the hidden arm in under the sleeve.
            target=section(s,d,a)
            p[sl]+=[.86,.47,.04][j]*(target-p[sl])
        # Fan the two tails outward from the knot, leaving the knot pinned.
        for start in (start-306,start-153):
            for offset,width in [(0,5),(85,4)]:
                sl=slice(start+offset,start+offset+width*17)
                t=np.repeat(np.arange(17)/16,width)
                p[sl,0]+=s*(.39 if s<0 else .12)*smooth(t)
                p[sl,1]-=.11*smooth(t)
        def rotate(ids,t):
            upper.add(ids,float(1-t),'REPLACE')
            fore.add(ids,float(t),'REPLACE')
        for j,d in enumerate((18.25,20.18,21.64,23.16,24.69,26.41)):
            a=np.arange(24)*pi/12
            i=arm+j*24
            pts=section(s,d,a)
            ctr=pts.mean(0)
            p[i:i+24]=ctr+(pts-ctr)*(1-.16*smooth((d-22.1)/2.6)-.09*smooth((21.1-d)/2.7))
            if j<2:p[i:i+24,0]+=s*.43*smooth((21.18-d)/2.8)
            for k,angle in enumerate(a):
                rotate([i+k],smooth(.5+(d-24.75)/(16.65+1.6*np.cos(angle))))
        # Recut the top of each glove about the same elbow plane.
        # Preserve the rolled edge, letting the top edge sit just above the elbow.
        rows=[24.65,24.79,25.11,25.42,25.64,25.81,26.05,26.44,26.68,26.86,27.05,27.41,28.14,30.15,33.04,36,39]
        thickness=[.16,.35,.39,.38,.21,.41,.54,.42,.23,.39,.54,.41,.32,.25,.22,.20,.17]
        for j,(h,allowance) in enumerate(zip(rows,thickness)):
            a=np.arange(28)*pi/14
            i=arm+144+j*28
            d=h-.94*smooth((31-h)/5.)
            pts=section(s,d,a)
            ctr=pts.mean(0)
            axis=unit(joints(s)[2]-joints(s)[1])
            fold=(.149*np.sin(a*s+.53)+.052*np.cos(2*a+.55*(d-26)))*bell((d-26.1)/2.1)
            pts=pts+(pts-ctr)*allowance/2.5+fold[:,None]*axis
            p[i:i+28]+=smooth((40-d)/5.)*(pts-p[i:i+28])
            for k,angle in enumerate(a):
                rotate([i+k],smooth(.5+(d-24.75)/(16.65+1.6*np.cos(angle))))
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    ob.data.update()
if __name__=='__main__':dress()
