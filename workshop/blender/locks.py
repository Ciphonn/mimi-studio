"""Shape the rolled locks where they split away from the main left ponytail."""
import sys,json,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'arc'))
from coiffure import shape,blocks
# Section fraction, half-width, x, y, z (centimetres), relative radius change.
# The section frame rotates with the tangent, including the fine glint strips.
curves={
 2:[(.204,.11,-.14,.22,0,-.034)],
 5:[(.34,.082,.24,0,-.08,.04)],
 6:[(.33,.092,-.28,0,.16,.07)],
 7:[(.61,.084,.06,0,.03,.08)],
 11:[(.267,.066,.15,0,.0,-.068),(.487,.094,.13,0,.12,.31),(.68,.08,-.03,0,.07,-.16)],
 12:[(.43,.204,-.51,.06,.04,.02)],
 14:[(.46,.181,-.29,.04,.11,-.19)],
 24:[(.29,.058,.54,.21,.1,-.49)],
 28:[(.265,.091,.1365,-.09,.0035,-.36)],
}
def dye(me,sections):
    att=me.color_attributes.active_color
    color=np.empty((len(me.vertices),4),'f')
    att.data.foreach_get('color_srgb',color.ravel())
    for k,(a,n,w,i) in enumerate(sections):
        end=sections[k+1][0] if k+1<len(sections) else len(color)
        for pos,cnt,width,f in blocks(a,n,w,end):
            col=color[pos:pos+cnt*width,:3].reshape(cnt,width,3)
            t=f[:,None]
            if i in (0,1,2,4,8,23,24,27,28,30):
                soft=np.exp(-((t-.32)/.29)**2)
                col+=soft[:,:,None]*[.039,.018,.016]
            if i in (5,6,7,11):
                center,band={5:(.517,.06),6:(.329,.06),7:(.515,.053),11:(.232,.043)}[i]
                h=np.cos(2*np.pi*np.arange(width)/width)[None,:] if width>2 else np.array([[.2,.25]])
                crest=center+.026*h-.009*np.sin(10*h+i)
                core=np.exp(-((t-crest)/band)**2)
                flash=np.exp(-((t-crest)/(.52*band))**2)*(.71+.29*np.cos(16*h+i))
                shine=np.clip(.23*core+.46*flash,0,.91)
                col+=(np.array([1.05,.958,.814])-col)*shine[:,:,None]
            if i in (8,9,10,20,21,27,29):
                col+=np.clip((t-.45)/.214,0,1)[:,:,None]*[.044,.015,.017]
    att.data.foreach_set('color_srgb',color.clip(0,1).ravel())
def apply():
    for name in ['SwingTail-1Core','SwingTail-1Outer']:
        me=bpy.data.objects[name].data
        sections=json.loads(me['lockSections'])
        p=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',p.ravel())
        controls={}
        for a,n,w,i in sections:
            u=np.linspace(0,1,n)
            if i not in curves:continue
            change=sum(np.exp(-((u[:,None]-f)/width)**2)*np.array(delta) for f,width,*delta in curves[i])
            t=np.clip(u/.16,0,1)
            controls['l'+str(i)]=change*(t*t*(3-2*t))[:,None]
        # Branch starts move by exactly the displacement of the supporting ring.
        forks={9:(0,77),10:(0,82),11:(4,13),15:(0,21),16:(1,44),18:(8,79),19:(9,29),20:(9,30),21:(2,62),12:(5,50),13:(3,22),14:(5,14),17:(7,48)}
        for a,n,w,i in sections:
            if i not in forks:continue
            parent,j=forks[i]
            base=controls.get('l'+str(parent))
            if base is None:continue
            delta=controls.setdefault('l'+str(i),np.zeros((n,4)))
            delta[:,:3]+=np.exp(-(np.linspace(0,1,n)[:,None]/.19)**2)*base[j,:3]
        coords=shape(p,sections,'l',controls)
        me.vertices.foreach_set('co',coords.astype('f').ravel())
        dye(me,sections)
        me.update()

def tone():
    import palette,os
    palette.apply(Path(__file__).with_name('shades.npz'),float(os.environ.get('STRENGTH','1.32')))
    # The turns on the far ponytail have sharply tapered reflections.
    for name in ['SwingTail1Core','SwingTail1Outer','SwingTail-1Core','SwingTail-1Outer']:
        me=bpy.data.objects[name].data
        att=me.color_attributes.active_color
        color=np.empty((len(me.vertices),4),'f')
        att.data.foreach_get('color_srgb',color.ravel())
        right='-1' not in name
        targets=({3:(.61,.074,9,.37),6:(.453,.071,3,.41),7:(.462,.063,7,.52),
                 8:(.391,.073,7,.28),10:(.355,.071,8,.57),9:(.584,.046,9,.37)} if right else
                 {5:(.518,.059,6,.38),6:(.329,.054,6,.53),7:(.518,.05,5,.42),11:(.23,.045,6,.54)})
        for a,n,w,i in json.loads(me['lockSections']):
            if i not in targets:continue
            center,spread,j,power=targets[i]
            section=color[a:a+n*w,:3].reshape(n,w,3)
            phi=(np.arange(w)-j)[None,:]*(2*np.pi/w)
            t=np.linspace(0,1,n)[:,None]
            peak=center+.023*np.sin(phi)+.016*np.sin(phi*3+i)
            stripe=(.41+.59*np.cos(phi*5+i)**2)*np.maximum(0,np.cos(phi*.99))**1.3
            energy=np.maximum(0,1-np.abs(t-peak)/spread)*stripe*power
            tint=([1.08,.945,.776] if not right or i in (7,10) else [1.08,.739,.79])
            section+=(tint-section)*energy[:,:,None]
        att.data.foreach_set('color_srgb',color.clip(0,1).ravel())
        me.update()
if __name__=='__main__':
    apply()
    tone()
