"""Longitudinal fairing along each lock and welded guide junctions."""
import numpy as np

def fair(name,mesh,co,fairing):
    # Apply longitudinal fairing to each strip in its own parameterization.
    # Retain the full section, especially the keel and the silhouettes at
    # a rolled tip. Leave roots stationary where smaller strands branch.
    from ringlets import strips
    import json
    points=co.reshape((-1,3))
    joins=[]
    primaries={}
    movements={}
    for start,steps,width,index,parent in strips[name]:
        strip=points[start:start+steps*width].reshape(steps,width,3)
        if steps<=3:continue
        sigma=(1 if width==2 else 1.98)*min(1,steps/42)
        # Filter along the length, never between neighbouring locks.
        offset=np.arange(-7,8)
        kernel=np.exp(-.5*(offset/sigma)**2)
        kernel/=kernel.sum()
        source=np.pad(strip,((7,7),(0,0),(0,0)),mode='edge')
        soft=sum(w*source[j:j+steps] for j,w in enumerate(kernel))
        strength=np.minimum(1,np.minimum(np.arange(steps),np.arange(steps)[::-1])/(2.6*sigma))
        strip+=(soft-strip)*strength[:,None,None]*fairing

        if width>=14:primaries[index]=(start,strip)
        if parent is None:continue
        if width>=14:
            root=strip[0].mean(axis=0)
            origin,base=primaries[parent]
            centers=base.mean(axis=1)
            row=int(np.argmin(np.linalg.norm(centers-root,axis=1)))
            movements[index]=centers[row]-root
            joins.append([start,width,origin+row*base.shape[1],base.shape[1]])
        # Fine hairs emerging from the same ring move with the root.
        # The short reflection strips start farther down the strand.
        if width!=2:
            f=(1-np.arange(steps)/min(12,steps-1)).clip(0,1)
            strip+=(f*f*(3-2*f))[:,None,None]*movements[index]
    mesh['junctions']=json.dumps(joins)
    import guides
    guides.fit(name,mesh,points,strips[name])
    # Only the unbranched back and profile guides have a second sweep.
    import returns
    for start,n,w,i in json.loads(mesh['lockSections']):
        if i>=23:
            key=('l' if '-' in name else 'r')+str(i)
            returns.guide(key,points[start:start+n*w].reshape(n,w,3))

    # Refit the interwoven layers after the side and return guides have
    # settled. Carry secondary strands and reflections through the same turn.
    import combing
    combing.apply(name,mesh,points,strips[name])
