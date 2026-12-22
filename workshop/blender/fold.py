"""An anterior axillary fold shared by the clay and production bodies, in cm."""
import numpy as np,os
def ease(v):
    v=np.clip(v,0,1)
    return v*v*(3-2*v)
def bell(v):return np.exp(-v*v)
def sculpt(p,c,clothed):
    # Keep the rib-to-arm bridge continuous. The upper lip of the fold follows
    # the pectoral and gathers into a soft crease beneath the humeral head.
    a,b,d,e,f=map(float,os.getenv('FOLD','.53,.53,.0,1.50,-.07').split(','))
    ids=np.arange(len(p))
    mask=(ids<3566)|((ids>=39830)&(ids<41190))|((ids>=62408)&(ids<63768))
    if clothed:
        mask|=((ids>=3566)&(ids<39830))|(ids>=98661)
    idx=np.flatnonzero(mask & (p[:,2]<-15.) & (p[:,2]>-38.) & (np.abs(p[:,0])<16.5))
    x,y,z=p[idx].T
    u=abs(x);h=-z
    front=ease((-y-1)/3.5)
    crease=bell((h-23.9)/2.4)*bell((u-11.23)/2.68)*front
    lip=bell((h-25.55)/3.61)*bell((u-10.6)/2.65)*ease((-y-2.8)/3.2)*ease((16.5-u)/2.9)
    lip*=ease((y+14)/4.1)*ease((h-16)/3.4)*ease((36-h)/4.)
    # The stay below the armpit follows the skin until it reaches the
    # top seam. Ease the lateral displacement over the high point of the cup.
    lip*=.42+.58*ease((y+10.65)/4.8)
    # The deep axilla needs free space under compression.
    lip*=ease((-y-1.3)/5.05)
    crease*=ease((-y-1.3)/5.05)
    for start in (39830,62408):
        k,j=np.mgrid[:17,:80]
        # Envelope dies before the elastic, preserving both openings.
        r=ease((k+.9)/6)*ease((15-k)/4.5)
        arm=r*bell(np.sin(np.pi*(j+5)/80)/.67)
        lower=arm*ease((k-4)/6)
        panel=p[start:start+1360].reshape(17,80,3)
        crown=bell((k-7.5)/4.6)*ease(k/4.)*ease((14.3-k)/4.8)*bell(np.sin(np.pi*(j-20)/80)/.55)
        panel[:,:,2]+=crown*a
        panel[:,:,0]+=np.sign(panel[:,:,0])*crown*b
        panel[:,:,1]-=arm*.036
        panel[:,:,0]-=np.sign(panel[:,:,0])*lower*.01
        panel[:,:,2]-=d*arm*bell((k-6.2)/3.4)
    p[idx,0]+=np.sign(x)*lip*e*float(os.environ.get("EASE","1,0.75,1.35").split(",")[0])
    p[idx,1]-=crease*f
    # Ease the scapular spine into the rib cage. The lower angle narrows
    # toward the spine, with a shallow infraspinous plane on either side.
    back=mask[idx] & (y>0)
    gate=ease(y/3.0)*ease((h-14.7)/2.7)*ease((28.5-h)/3.15)*back
    w=2.37+1.02*ease((24.-h)/5.)
    axis=6.55+.275*(21-h)
    blade=bell((u-axis)/w)*bell((h-21.2)/4.31)
    edge=bell((u-axis+2.58)/1.0)*bell((h-21.6)/3.18)
    crest=bell((h-19.6+.31*(u-5.4))/.96)*bell((u-7.2)/3.28)
    p[idx,1]+=gate*(.42*blade+.18*crest-.09*edge-.37*bell((u-6.3-.25*(22-h))/3.04)*bell((h-20.66)/4.13))
    c[idx,:3]+=(gate*(.038*blade-.047*edge+.029*crest))[:,None]*[.45,.94,.81]
    # Shape both cups, lace and internal stays in one continuous field.
    # Broaden the upper arc, round the lower edge, lift the centre fastening.
    face=ease((-y-5.85)/4.42)*ease((h-19.6)/4.45)*ease((37.7-h)/4.6)*ease((14.05-u)/2.6)
    volume=bell((u-6.28)/4.22)*bell((h-27.91)/3.56)
    p[idx,0]+=face*np.sign(x)*(.65*bell((u-8.0)/3.59)*bell((h-27.96)/4.24))
    p[idx,1]-=face*(.61*volume-.24*bell((h-31.09)/1.95)*bell((u-5.)/4.1))
    p[idx,2]+=face*(.44*volume+.76*bell((h-29.82)/2.44)*bell(u/3.32)-.24*bell((h-24.9)/2.38)*bell((u-7.62)/3.22))
    # Leave space for the lining on arm adduction. The inner deltoid,
    # under-sleeve and two scallop rows yield together, with a gradual
    # return to the arm centre at the lower binding.
    keep,give,draw=map(float,os.getenv("EASE","1,0.75,1.35").split(','))
    for start in (39830,62408):
        v=p[start:start+17*80]
        k=np.arange(len(v))//80
        ax=abs(v[:,0])
        sel=ease((k-5.)/6.5)*ease((15.-ax)/2.7)*ease((v[:,1]+5.)/2.0)
        v[:,0]+=np.sign(v[:,0])*sel*give
    if clothed:
        inside=((ids>=41190)&(ids<47910))|((ids>=48698)&(ids<61000))|((ids>=63768)&(ids<70488))|((ids>=71276)&(ids<83578))
        i=np.flatnonzero(inside)
        u0=np.abs(p[i,0]);y0=p[i,1];z0=-p[i,2]
        s0=ease((16.8-u0)/3.)*ease((z0-23.)/3.)*ease((37.-z0)/4.)
        p[i,0]+=np.sign(p[i,0])*s0*draw
    import relief
    relief.shape(p,clothed)
def apply():
    from figure import get
    ob,p,c=get()
    sculpt(p,c,True)
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    ob.data.update()
if __name__=='__main__':
    from pathlib import Path
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bodice'))
    apply()
