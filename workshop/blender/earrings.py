"""Mimi's double-sided compass drops and the three locks around the left stud."""
import bpy
from hair import X,Y,Z,V,TAU,sin,cos,mix,col

def aurora(g,anchor,L):
    """Pierced chain, double-sided star and two gold cut beads over a crystal."""
    end=anchor-Z*L
    center=anchor-Z*1.815
    # A band along the star's perimeter makes an edge at grazing angles.
    def ray(u):
        i=round(u*16)
        radius=1.124*(1 if i%4==0 else .72 if i%2==0 else .36)
        return radius*(X*sin(u*TAU)+Z*cos(u*TAU))
    g.grid(1,16,lambda t,u:(center+ray(u)+Y*(t-.5)*.13,col('be5a26')),'Gold')
    for sign in [-1,1]:
        for i in range(16):
            def blade(t,u):
                wing=ray(i/16).lerp(ray((i+1)/16),u)
                pt=center+wing*(1-.996*t)+Y*(.065+.35*t)*sign
                shade=col('ffcf64' if i%2 else 'b15217')
                return pt,mix(shade,col('ffffeb'),t*.8)
            g.grid(1,2,blade,'Gold',False)
        g.bead(center+Y*.41*sign,.139,'ffffef','Gem',8)
    def ring(depth,i):
        at=anchor-Z*depth
        axis=(X+(-1 if i%2 else 1)*Y).normalized()
        g.tube(lambda t:at+.209*axis*cos(TAU*t)+Z*.309*sin(TAU*t),.068,'e59934',n=14,sides=6)
    ring(.49,0)
    for i in range(5):ring(2.93+.423*i,i)
    for dz in [5.13,6.86]:
        for i in range(6):
            for side in [-1,1]:
                def kite(t,u):
                    a=(i+u)*TAU/6
                    p=anchor-Z*(dz+side*.69*t)+(.49*sin(a)*X+.49*cos(a)*Y)*(1-.997*t)
                    tone=['ec9a36','fcdf84','a05219','ffdc8a','ce7626','ffd272'][i]
                    return p,mix(col(tone),col('fff9ed'),.56 if side<0 else .03)
                g.grid(1,2,kite,'Gold',False)
        for i in range(6):
            a=i*TAU/6
            g.tube(lambda t:anchor-Z*(dz+1.38*(t-.5))+(.49*sin(a)*X+.49*cos(a)*Y)*(1-abs(2*t-1)),.036,'9e4e18',n=4,sides=5)
        g.tube(lambda t:anchor-Z*dz+.49*(sin(t*TAU)*X+cos(t*TAU)*Y),.037,'a4561d',n=6,sides=5)
    for d in [6.,7.84]:
        g.bead(anchor-Z*d,.188,'e58c2f','Gold',10)
    g.tube(lambda t:anchor-Z*(4.38+3.91*t),.047,'e39438',n=4,sides=6)
    # Triangular facets share one girdle. Clock the six pavilion facets
    # halfway between the crown facets for opposed violet and pink flashes.
    def crystal(band,j):
        a=TAU*j/6+(.48 if band%2 else 0)
        r=(.007,.326,.615,.32,.007)[band]
        z=(0,.64,1.12,1.6,2.27)[band]
        return end+r*(sin(a)*X+cos(a)*Y)-Z*z
    for j in range(6):
        for k in range(4):
            for face in range(2):
                a,b,c,d=crystal(k,j),crystal(k,j+1),crystal(k+1,j+1),crystal(k+1,j)
                tri=(a,b,c) if face==0 else (a,c,d)
                hue=['7143e5','fff2df','c1adff','ff8ed9','7699ff','f7e5ff','ffd161','ffa8fa'][(3*j+2*k+face*5)%8]
                start=len(g.v)
                for i,p in enumerate(tri):
                    g.v.append(tuple(p-g.origin))
                    g.uv.append((0,0))
                    tint=mix(col(hue),col('fffffe'),(.18,.54,.22)[i])
                    g.c.append((*tint,1))
                g.f.append((start,start+1,start+2))
                g.m.append('Gem')
        if j%3:
            g.tube(lambda t:crystal(min(3,int(t*4)),j).lerp(crystal(min(3,int(t*4))+1,j),4*t-min(3,int(t*4))),.019,'eea74d','Gold',8,4)
    g.bead(end-Z*.02,.132,'ffdb80','Gold',8)

# The shell, seat and pivot all use the same head coordinate system.
mounts=[(-1,107194,(-.0655,-.2463,.1232)),(1,109171,(-.5188,.1763,-.0895))]

def return_locks():
    """Ease the two rear hooks back, carrying all three highlights per hook."""
    import numpy as np
    mesh=bpy.data.objects['SwingCurl-1'].data
    pos=np.empty(3*len(mesh.vertices),np.float32)
    mesh.vertices.foreach_get('co',pos)
    for start in [7436,8704]:
        for count,width,lo,hi in [(55,20,0,1),(28,2,.065,.71),(28,2,.25,.95),(28,2,.3,.52)]:
            t=np.clip((np.linspace(lo,hi,count)-.19)/.46,0,1)
            end=start+count*width
            pos.reshape(-1,3)[start:end,1]+=1.24*np.repeat(t*t*(3-2*t),width)
            start=end
    mesh.vertices.foreach_set('co',pos)
    mesh.update()

def side_wisp():
    from sculpt import positions,write,smooth
    import numpy as np
    mesh=bpy.data.objects['RoseCrown'].data
    pos=positions(mesh.vertices)
    start=37936
    for count,width,lo,hi in [(55,20,0,1),(28,2,.065,.71),(28,2,.25,.95),(28,2,.3,.52)]:
        t=np.linspace(lo,hi,count)
        end=start+count*width
        bend=smooth((t-.49)/.37)
        pos[start:end]+=np.repeat(bend,width)[:,None]*np.array([-1.77,-.18,.33])
        start=end
    write(mesh.vertices,pos)
    mesh.update()

def fit():
    side_wisp()
    return_locks()
    crown=bpy.data.objects['RoseCrown'].data
    for sign,start,adjust in mounts:
        drop=bpy.data.objects['SwingDropEar'+str(sign)]
        for v in crown.vertices[start:start+198]:v.co+=V(adjust)
        drop.location+=V(adjust)
    crown.update()
    bpy.context.view_layer.update()

