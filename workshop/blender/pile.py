"""Double-width velvet cut from one roll. All lengths in centimetres.
The warp follows the cut of the bodice and flares out at the hem. No
displacement, normal maps or lighting projected from the portrait camera.
"""
import bpy
import numpy as np

name='BODY_VELVET_PILE'
cuts=(0,.12,.24,.39,.53,.67,.8,.87,.91,.951,.97,1)
def pattern(mesh,pieces):
    uv=mesh.uv_layers.active
    slot=mesh.materials.find(name)
    assert slot>=0
    for piece,(first,columns,rows) in enumerate(pieces):
        assert (columns,rows)==[(108,68),(336,11)][piece]
        v=.025+.55*np.linspace(0,1,rows+1) if piece==0 else .62+.35*np.array(cuts)
        for j in range(rows):
            for i in range(columns):
                f=mesh.polygons[first+j*columns+i]
                assert f.material_index==slot and len(f.vertices)==4
                x,y=i/columns,(i+1)/columns
                for h,point in enumerate([(x,v[j]),(x,v[j+1]),(y,v[j+1]),(y,v[j])]):
                    uv.data[f.loop_start+h].uv=point
    mesh.update()

def nap():
    w,h=2048,1536
    rng=np.random.default_rng(724)
    a=np.arange(w,dtype='f')+.5
    b=np.arange(h,dtype='f')+.5
    def field(n,m):
        # Periodic noise at the back join. Hermite interpolation keeps fine
        # mottling independent of triangle boundaries.
        seeds=rng.standard_normal((m,n),dtype='f')
        x,y=a*n/w,b*m/h
        i,j=x.astype(int),y.astype(int)
        x=x-i;y=y-j
        x=x*x*(3-2*x);y=(y*y*(3-2*y))[:,None]
        u=seeds[:,i]*(1-x)+seeds[:,(i+1)%n]*x
        return (u[j]*(1-y)+u[(j+1)%m]*y).astype('f')
    # Short directional tufts broken up by clusters of raised pile.
    raw=rng.standard_normal((h,w),dtype='f')
    nap=.067*field(923,484)+.048*field(560,740)+.024*field(145,121)
    nap+=.028*field(57,32)+.021*field(319,91)
    fibre=sum(np.roll(raw,(i,round(.38*i)),axis=(0,1)) for i in range(-2,3))
    nap+=.052*fibre+.042*raw
    nap+=.017*np.cos(2*np.pi*(a[None,:]*.1875-b[:,None]*.264))
    dye=np.empty((h,w,4),'f')
    dye[:,:,3]=1.
    for channel,factor in enumerate([1.08,1.14,.89]):
        dye[:,:,channel]=.698*(1+factor*.395*nap)
    # Soft compression at seams, marks that follow the grain of the
    # material between stitches, and the weight of the folded hem.
    x=a[None,:]/w
    y=b[:,None]/h
    t=np.clip((y-.025)/.55,0,1)
    ang=np.abs((x-.5)*2*np.pi)
    def line(s,r):return np.exp(-(s/r)**2)
    u=np.clip((y-.62)/.35,0,1)
    crest=np.cos(2*np.pi*x*14+.64*np.sin(8*np.pi*x)+.32*np.cos(14*np.pi*x)+.23)
    border=1-.41*line(u-.967,.013)+.20*line(u-.948,.009)-.22*line(u-.792,.113)
    border=border+.15*line(crest-.92,.23)*line(u-.71,.42)
    border-=.19*line(crest+.7,.19)
    band=1-.26*line(t-.04,.037)-.4*line(t-.988,.008)+.18*line(t-.972,.007)
    band=band-.27*line(ang,.03)+.17*line(ang-.064,.009)
    # Tension from the laced sides shortens the fabric between the stays.
    for c,k,r in [(.421,-.072,.125),(.517,.081,.212),(.588,-.066,.218),(.637,.108,.239),(.697,-.083,.19)]:
        q=t-c+k*(ang-1.32)+.021*np.cos(ang*4.+c*19.)
        fall=line(ang-1.46,r)
        band+=fall*(.43*line(q+.026,.019)-.66*line(q,.018))
    dye[:,:,:3]*=np.where(y<.6,band,border)[:,:,None]
    im=bpy.data.images.new('Velvet • bodice and skirt',width=w,height=h,alpha=False)
    im.pixels.foreach_set(dye.clip(.09,1.).ravel())
    im.pack()
    return im

def attach(mat):
    nodes=mat.node_tree.nodes
    tex=nodes.new('ShaderNodeTexImage')
    tex.name='Welt'
    tex.image=nap()
    tex.location=(-920,-140)
    mat.node_tree.links.new(tex.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])

def tint(mesh):
    ids=np.unique([i for f in mesh.polygons if f.material_index==mesh.materials.find(name) for i in f.vertices])
    attr=mesh.color_attributes.active_color
    rgb=np.empty((len(attr.data),4),'f')
    attr.data.foreach_get('color',rgb.ravel())
    xyz=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    bodice=-xyz[ids,2]<54.
    c=rgb[ids,:3]
    c=np.where(bodice[:,None],c*[1.73,1.72,1.61],c*[1.33,1.44,1.67])
    # Tame the broad specular pale streaks on the outer box pleats.
    f=np.clip((c[:,0]-.08)/.12,0,1)*(~bodice)
    c+=np.clip(((-xyz[ids,2]-40)/10),0,1)[:,None]*np.array([.008,.006,.018])
    c+=f[:,None]*(np.array([.077,.044,.164])-c)*.81
    rgb[ids,:3]=c.clip(0,1)
    attr.data.foreach_set('color',rgb.ravel())
