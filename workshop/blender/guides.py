"""Place each lock along a smooth spatial guide in the rest pose."""
import json
import numpy as np
from pathlib import Path

def unit(a):
    return a/np.maximum(1.e-8,np.linalg.norm(a,axis=1,keepdims=True))

def ease(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

def fit(name,mesh,points,book):
    plan=json.loads(Path(__file__).with_name('groom.json').read_text())
    recipe=plan['settings']
    width=recipe.get('spacing',4.5)
    lead=recipe.get('moveStart',4.)
    guides=plan['controls']
    side='l' if '-' in name else 'r'
    links={a:(s,m) for a,w,s,m in json.loads(mesh['junctions'])}
    frame=None
    for start,n,w,index,parent in book:
        block=points[start:start+n*w].reshape(n,w,3)
        if w>=14:
            strokes=0
            key=side+str(index)
            curve=block.mean(axis=1)
            pathlen=np.r_[0,np.cumsum(np.linalg.norm(np.diff(curve,axis=0),axis=1))]
            # Controls are 3D translations in centimetres, uniformly spaced
            # by original arc length. A branch starts at its parent's new
            # section centre. A primary lock stays seated in the elastic.
            controls=np.asarray(guides[key])
            anchors=np.linspace(0,pathlen[-1],len(controls))
            f=np.exp(-.5*((pathlen[:,None]-anchors)/(.83*anchors[1]))**2)
            blend=f@controls/f.sum(axis=1,keepdims=True)
            if start in links:
                at,count=links[start]
                root=points[at:at+count].mean(axis=0)-curve[0]
                blend=root+(blend-root)*ease(pathlen/(1.23*width))[:,None]
            else:
                blend*=ease((pathlen-.19*lead)/(1.66*lead))[:,None]
            tangent=unit(np.gradient(curve,axis=0))
            target=unit(np.gradient(curve+blend,axis=0))
            normal=unit(tangent+recipe.get('rot',1.)*(target-tangent))
            # Apply the shortest rotation from tangent to normal using
            # Rodrigues' formula. Each ring remains rigid under its rotation.
            short=np.cross(tangent,normal)
            denom=(1+np.sum(tangent*normal,axis=1))[:,None]
            frame=index
        assert index==frame
        # Each fine reflection begins partway along its own parent lock.
        sample=np.linspace(0,1,n)
        if w==2:
            j=strokes
            strokes+=1
            sample=(.113+.057*j)+(.79-.074*j)*sample
        def value(a):
            if len(a)==n and w!=2:return a
            return np.stack([np.interp(sample,np.linspace(0,1,len(a)),q) for q in a.T],axis=1)
        centre=value(curve)[:,None,:]
        axis=value(short)[:,None,:]
        radial=block-centre
        v=np.cross(axis,radial)
        turn=v+np.cross(axis,v)/value(denom)[:,None,:]
        if w>=14:
            # Guard against stretching the ring during the fitting pass.
            squared=np.sum(radial*radial,axis=2)
            after=np.sum((radial+turn)**2,axis=2)
            assert np.max(np.abs(squared-after))<1.e-8,(name,index)
        block+=value(blend)[:,None,:]+turn
