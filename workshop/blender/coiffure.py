"""Apply smooth centreline and radius controls to full swept sections."""
import numpy as np
import json
from pathlib import Path
def unit(a):return a/np.maximum(1e-9,np.linalg.norm(a,axis=1,keepdims=True))
def blocks(start,n,w,end):
    yield start,n,w,np.linspace(0,1,n)
    pos=start+n*w
    if pos==end:return
    count=(n-1)//2+1
    for j in range(3 if w==24 else 1):
        yield pos,count,2,.113+.057*j+np.linspace(0,.79-.074*j,count)
        pos+=count*2
    while pos<end:
        yield pos,n,5,np.linspace(0,1,n)
        pos+=n*5
    assert pos==end
def shape(xyz,sections,side,curves):
    xyz=xyz.copy().astype(float)
    for k,(first,n,w,idx) in enumerate(sections):
        key=side+str(idx)
        if key not in curves:continue
        boundary=sections[k+1][0] if k+1<len(sections) else len(xyz)
        center=xyz[first:first+n*w].reshape(n,w,3).mean(1)
        change=curves[key]
        old=unit(np.gradient(center,axis=0))
        new=unit(np.gradient(center+change[:,:3],axis=0))
        for pos,count,width,f in blocks(first,n,w,boundary):
            def sample(values):
                if count==n:return values
                return np.column_stack([np.interp(f,np.linspace(0,1,n),v) for v in values.T])
            view=xyz[pos:pos+count*width].reshape(count,width,3)
            a,b=unit(sample(old)),unit(sample(new))
            c=sample(center)[:,None]
            disp=sample(change)[:,None]
            cross=np.cross(a,b)[:,None]
            spoke=(view-c)*(1+disp[:,:,3:])
            rotate=np.cross(cross,spoke)
            view[:]=c+disp[:,:,:3]+spoke+rotate+np.cross(cross,rotate)/(1+(a*b).sum(1))[:,None,None]
    return xyz
def apply(path=None):
    import bpy
    controls=dict(np.load(path or Path(__file__).with_name('guides.npz')))
    for obj in bpy.data.objects:
        if not obj.name.startswith("SwingTail"):continue
        mesh=obj.data
        pts=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',pts.ravel())
        side='l' if '-1' in obj.name else 'r'
        sections=json.loads(mesh['lockSections'])
        xyz=shape(pts,sections,side,controls)
        mesh.vertices.foreach_set('co',xyz.astype('f').ravel())
        mesh.update()
if __name__=='__main__':
    import os
    apply(os.environ.get('GUIDES'))
