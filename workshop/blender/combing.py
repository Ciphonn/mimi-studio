"""Re-route complete hair sections, including their highlights and filaments."""
from pathlib import Path
import numpy as np

def unit(v):
    return v/np.maximum(1.e-8,np.linalg.norm(v,axis=-1,keepdims=True))

def apply(name,mesh,points,book):
    # The four columns of each control are a centre offset in centimetres
    # followed by a fractional change to the radius of the complete ring.
    # Forks inherit the parent's offset at their common section.
    with np.load(Path(__file__).with_name('clearance.npz')) as corrections:
        separate(name,points,book,corrections)
    tint(name,mesh,book)

def separate(name,points,book,corrections):
    side='l' if '-' in name else 'r'
    for start,n,w,index,parent in book:
        strip=points[start:start+n*w].reshape(n,w,3)
        if w>=14:
            key=side+str(index)
            center=strip.mean(axis=1)
            shift=corrections[key]
            assert shift.shape==(n,4)
            old=unit(np.gradient(center,axis=0))
            target=unit(np.gradient(center+shift[:,:3],axis=0))
            band=0
        fraction=np.linspace(0,1,n)
        if w==2:
            fraction=(.113+.057*band)+(.79-.074*band)*fraction
            band+=1
        def sample(values):
            if len(values)==n and w!=2:return values
            return np.stack([np.interp(fraction,np.linspace(0,1,len(values)),v) for v in values.T],axis=1)
        # Interpolate tangents before rotating so each section keeps its
        # original profile and the filament tips follow the same frame.
        a,b=unit(sample(old)),unit(sample(target))
        axis=np.cross(a,b)[:,None,:]
        c=sample(center)[:,None,:]
        delta=sample(shift)[:,None,:]
        radius=(strip-c)*(1+delta[:,:,3:])
        turn=np.cross(axis,radius)
        strip[:]=c+delta[:,:,:3]+radius+turn+np.cross(axis,turn)/(1+(a*b).sum(axis=1))[:,None,None]

# Paint by distance along a lock, including its underside. The constants
# are the centre, falloff and change of diffuse pigment in stops of light.
tones={
    'l0':[(.59,.113,.38,.28,.19)],
    'l2':[(.12,.10,-.34,-.12,-.14),(.77,.12,.4,.56,.31)],
    'l5':[(.31,.138,-.25,-.68,-.63),(.507,.113,.08,-.18,-.48)],
    'l6':[(.238,.077,-.16,-.87,-.81),(.341,.066,.46,.57,.21),(.57,.151,-.58,-.62,-.68)],
    'l7':[(.524,.143,.03,-.15,-.43),(.703,.112,-.44,-.56,-.47)],
    'l8':[(.327,.072,.48,.26,.23),(.458,.068,-1.02,-1.86,-1.52),(.596,.116,-.19,-.56,-.49),(.81,.115,.26,.21,.16)],
    'l11':[(.113,.174,.31,.49,.18),(.335,.075,-.19,-.16,-.34),(.467,.105,.31,.48,.14),(.638,.087,-.48,-.41,-.55),(.831,.087,-.61,-.48,-.55)],
    'l14':[(.26,.141,.24,.6,.24)],
    'l24':[(.278,.15,.44,.53,.22),(.51,.115,-.32,-.23,-.35)],
    'l28':[(.34,.076,-.48,-.83,-.71),(.533,.067,-.96,-1.4,-1.22)],
    'l29':[(.26,.07,-.46,-.97,-.9)],
    'l32':[(.25,.067,-.45,-.7,-.62),(.646,.094,.73,.68,.41)],
    'r3':[(.466,.133,.66,.41,.29),(.744,.091,-.31,-.54,-.42)],
    'r4':[(.203,.104,-.33,-.47,-.42),(.869,.096,.48,.38,.27)],
    'r6':[(.456,.092,.04,-.27,-.23),(.783,.086,.31,.34,.28)],
    'r7':[(.381,.128,-.23,-.86,-.72)],
    'r8':[(.148,.066,-.35,-.32,-.46),(.42,.106,-.17,-.43,-.41)],
    'r10':[(.17,.094,.32,.43,.32)],
    'r11':[(.228,.131,-.26,-.59,-.51),(.549,.084,-.21,-.48,-.42)],
    'r25':[(.255,.096,.74,.51,.35),(.622,.091,.58,.58,.42)]
}

def tint(name,mesh,book):
    attr=mesh.color_attributes.active_color
    values=np.empty(4*len(attr.data),np.float32)
    attr.data.foreach_get('color',values)
    side='l' if '-' in name else 'r'
    for start,n,w,index,parent in book:
        if w<14:continue
        key=side+str(index)
        if key not in tones:continue
        t=np.linspace(0,1,n)
        bands=sum(np.exp(-((t-u)/r)**2)[:,None]*rgb for u,r,*rgb in tones[key])
        rows=values.reshape(-1,4)[start:start+n*w,:3].reshape(n,w,3)
        rows[:]=np.minimum(1,rows*np.exp2(bands[:,None,:]))
    attr.data.foreach_set('color',values)
