"""Overlap the first velvet row behind the narrow centre of the satin inset."""
import numpy as np
def tuck(p):
    x,y,z=p.T
    row=(abs(z+53.24)<.003)&(abs(x)<2.65)&(y< -7.50)
    t=np.clip((2.65-abs(x[row]))/1.70,0.,1.)
    z[row]+=1.48*t*t*(3-2*t)
    return int(sum(row))
def pleats(p):
    # Ease the hanging silk around the clasp while keeping the setting upright.
    a=p[84986+3252:84986+11106]
    x,y,z=a.T.copy()
    turn=-.15
    a[:,0]=x*np.cos(turn)-(z+15.3)*np.sin(turn)
    a[:,2]=x*np.sin(turn)+(z+15.3)*np.cos(turn)-15.3
    a[:,1]-=1.05*np.clip((-y-7.48)/3.1,0,1)
def blend(path):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(path))
    m=bpy.data.objects['CelestialIdol'].data
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    before=p.copy()
    n=tuck(p)
    pleats(p)
    if path.name=='Mimi.blend':
        np.savez('shift.npz',before=before,after=p)
        print('Clasp line',p[3566:3566+108*69:108].shape,p[3566+54:3566+108*69:108,0].round(3))
        print('Brooch centre',p[84986+13248:84986+13368].mean(0))
    print('Raised velvet overlap',n)
    assert 12<=n<=32
    m.vertices.foreach_set('co',p.ravel())
    for key in m.shape_keys.key_blocks:
        key.data.foreach_get('co',p.ravel())
        assert tuck(p)==n
        pleats(p)
        key.data.foreach_set('co',p.ravel())
    m.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
if __name__=='__main__':
    import sys
    from pathlib import Path
    if 'bpy' in sys.modules:
        for arg in sys.argv[sys.argv.index('--')+1:]:blend(Path(arg).resolve())

