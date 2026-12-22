"""Rebalance shoulder transitions and volume of the front panels in rest space."""
from pathlib import Path
import numpy as np,os
def sm(t):
    v=np.clip(t,0.,1.)
    return v*v*(3-2*v)
def g(x):return np.exp(-x*x)
def apply():
    from figure import get
    ob,p,c=get()
    ids=np.arange(len(p))
    skin=(ids<3566)|((ids>=39830)&(ids<41190))|((ids>=62408)&(ids<63768))
    x,y,z=p.T.copy();u=abs(x);h=-z;d=-y
    # Refit a single, soft clavicle over the anterior shoulder.
    shoulder=skin*sm((u-2.35)/2.8)*sm((18.65-u)/3.1)*sm((h-13.65)/2.2)*sm((22.2-h)/3.8)
    axilla=skin*sm((u-7.5)/2.84)*sm((h-18.45)/3.1)*sm((30.5-h)/2.3)*sm((15.68-u)/2.6)*sm((d+.25)/2.1)
    w=np.maximum(shoulder,axilla)
    edges=np.empty((len(ob.data.edges),2),'i')
    ob.data.edges.foreach_get('vertices',edges.ravel())
    a,b=edges[(w[edges]>0).any(axis=1)].T
    a,b=np.r_[a,b],np.r_[b,a]
    i=np.flatnonzero(w);count=np.bincount(a)[i]
    for j in range(9):
        mean=np.stack([np.bincount(a,weights=v[b])[i]/count for v in p.T],1)
        p[i]+=(mean-p[i])*(.65*shoulder[i]+.13*axilla[i])[:,None]
    grad=sm((d-.6)/2.7)*sm((u-1.6)/2.4)*sm((12.3-u)/4.28)
    line=18.63-.184*u+.16*np.sin(.69*u)
    delta=h-line
    p[:,1]-=shoulder*grad*(.128*g(delta/.628)-.026*g((delta-.67)/.62))
    mix=np.maximum(shoulder*sm((d+2.4)/3.45),axilla)
    tone=1.-.028*sm((u-8)/4)*sm((h-21.1)/3.7)*g((d-3.72)/2.76)
    paint=np.stack((.978-(1.-tone)*.51,.827+tone-1.,.785-(1.-tone)*.91),1)
    c[:,:3]+=mix[:,None]*(paint-c[:,:3])*.965
    # The occlusion follows the depth of the fold. Keep the stylized rim
    # off the concave side of the shoulder, where it reads as a split.
    inside=skin*sm((u-7.2)/2.6)*sm((16.25-u)/3.92)*sm((h-18.55)/4.43)*sm((30.6-h)/3.54)*sm((d+1.4)/4.)
    shade=g((d-4.8)/1.76)*g((u-11.72)/1.26)*g((h-24.58)/2.69)
    c[:,:3]-=(inside*shade)[:,None]*[.072,.17,.153]
    ob.data.attributes.new('FoldSoftness','FLOAT','POINT').data.foreach_set('value',np.asarray(inside,'f'))
    v=ob.data.attributes['Clavicle']
    track=np.zeros_like(c);track[:,:3]=np.clip(.5+(delta[:,None]-.32)/3.9,0,1)
    track[:,3]=grad*skin*.85
    v.data.foreach_set('color',track.ravel())
    # Refit the entire velvet shell in spherical coordinates. All subordinate
    # layers sample the same source radius so pleats and piping retain depth.
    width,depth,height,amount=map(float,os.getenv('FORM2','5.92,5.56,5.16,.94').split(','))
    i=np.flatnonzero(((ids<39830)|(ids>=98661))&(d>5.7)&(h>17)&(h<37)&(u<14.3))
    a,b,t=u[i],d[i],h[i]
    v=np.column_stack((a-6.15,b-10.,t-27.35))
    direction=v/np.maximum(np.linalg.norm(v,axis=1)[:,None],.05)
    uv=direction[:,[0,2]]/np.maximum(.1,1+direction[:,1:2])
    xy=np.clip((uv+1.4)*50,0,139.999)
    j,k=xy.astype(int).T
    U,V=xy.T-[j,k]
    with np.load(Path(__file__).with_name('envelope.npz')) as data:curve=data['r']
    def f(l,m):return curve[(x[i]>0).astype(int),j+l,k+m]
    shell=(1-U)*((1-V)*f(0,0)+V*f(0,1))+U*((1-V)*f(1,0)+V*f(1,1))
    radius=np.sum((direction/[width,depth,height])**2,axis=1)**-.5
    gate=sm((b-6.3)/3.6)*sm((14.3-a)/2.45)*sm((t-20.85)/3.36)*sm((35.6-t)/3.62)
    gate*=sm((direction[:,1]+.5)/.64)*sm((a-.31)/3.12)
    shift=np.clip(radius-shell,-1.75,1.52)*gate*amount
    p[i]+=direction*np.column_stack((np.sign(x[i]),-np.ones(len(i)),-np.ones(len(i))))*shift[:,None]
    # Follow the outer arc through the underwire with a softened inner return.
    x1,d1,h1=np.abs(p[i]).T
    outer=sm((a-6.0)/4.45)*sm((b-6.5)/3.96)*sm((14.6-a)/2.35)
    p[i,0]+=np.sign(x[i])*outer*(.16*g((t-28.35)/1.95)-.21*g((t-25.5)/1.6))
    p[i,1]+=outer*.19*g((t-30.41)/2.31)
    p[i,2]+=outer*(.42*g((t-29.66)/3.1)-.36*g((t-24.35)/2.6))
    p[i,2]+=gate*.43*g((a-5.94)/3.24)*g((t-28.45)/3.5)
    p[i,1]-=.40*g((a-5.13)/3.47)*g((t-22.14)/1.85)*sm((b-6)/4.)
    # Sculpt the medial arc of the neckline and round the lower contour.
    p[i,2]+=gate*(.36*g((a-4.45)/2.22)*g((t-25.2)/2.16)+.28*g((a-5.47)/2.87)*g((t-31.39)/1.71))
    p[i,1]-=.38*g((a-6.34)/3.5)*g((t-23.16)/1.76)*sm((b-7)/4.)
    p[i,2]-=.085*sm((b-8)/4)*g((a-8.92)/1.91)*g((t-24.13)/1.72)
    p[i,2]+=.52*sm((b-9)/3.7)*g((a-8.55)/1.65)*g((t-23.84)/2.14)
    p[i,1]-=.18*sm((b-9)/3.7)*g((a-7.98)/1.88)*g((t-25.6)/2.29)
    # A reflected highlight and soft shadow on the velvet.
    cloth=(i>=3566)&(i<3566+25*108)
    tone=cloth*(.095*g((a-6.49)/4.09)*g((t-26.66)/2.49)-.056*g((t-31.36)/1.04))
    c[i,:3]+=tone[:,None]*[.78,.58,1.38]
    c.clip(0.,1.,out=c)
    ob.data.vertices.foreach_set('co',p.ravel())
    ob.data.color_attributes['Col'].data.foreach_set('color_srgb',c.ravel())
    ob.data.update()
def shade():
    import bpy
    n=bpy.data.materials['BODY_SKIN'].node_tree.nodes
    n['Math.003'].inputs[1].default_value= .26
    n['Math'].inputs[1].default_value= .28
    for e,col in zip(n['Color Ramp'].color_ramp.elements,[(1,1,1),(1.07,1.12,1.11),(1.,1.,1.),(.74,.45,.42),(.93,.77,.75),(1,1,1)]):
        e.color=(*col,1.)
    tree=bpy.data.materials['BODY_SKIN'].node_tree
    mask=n.new('ShaderNodeAttribute');mask.attribute_name='FoldSoftness'
    amount=n.new('ShaderNodeMath');amount.operation='MULTIPLY';amount.inputs[1].default_value=.876
    shade=n.new('ShaderNodeMixRGB')
    shade.label='Diffuse light in the axillary fold'
    mask.location=(-540,-870);amount.location=(-290,-870);shade.location=(-45,-810)
    tree.links.new(mask.outputs['Fac'],amount.inputs[0])
    tree.links.new(amount.outputs[0],shade.inputs[0])
    tree.links.new(n['Mix (Legacy).002'].outputs[0],shade.inputs[1])
    tree.links.new(n['Color Attribute'].outputs[0],shade.inputs[2])
    tree.links.new(shade.outputs[0],n['Principled BSDF'].inputs['Base Color'])
    tree.links.new(shade.outputs[0],n['Emission'].inputs['Color'])
if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'bodice'))
    apply();shade()
