"""Refine individual guide rings after fitting the head. Width corrections
also affect the fine strands and reflected strips that share the same lock."""
from pathlib import Path
from mathutils import Vector
import bpy,json
import numpy as np
from sculpt import positions,write,smooth
root=Path(__file__).parent

# (width at the free end, nine guide positions from root to tip).
# Coordinates use the portrait fitting frame with an origin at (190,0).
bangs={
0:(.79,[(375,120),(369,98),(346,71),(312,79),(277,112),(253,164),(242,214),(222,261),(203,307)]),
3804:(.83,[(372,119),(355,91),(311,99),(288,143),(285,183),(293,227),(312,259),(335,287),(355,309)]),
5670:(.77,[(376,130),(353,99),(324,112),(312,162),(321,220),(334,259),(350,284),(372,300),(393,298)]),
7536:(.74,[(368,117),(318,98),(286,153),(291,206),(307,247),(328,275),(349,295),(373,309),(393,313)]),
9402:(.67,[(370,121),(350,99),(324,111),(316,172),(322,216),(338,260),(355,290),(378,301),(394,297)]),
11268:(.55,[(372,128),(360,108),(343,103),(339,132),(346,180),(363,212),(370,239),(365,271),(352,288)]),
13134:(.38,[(373,128),(363,117),(350,113),(352,151),(364,191),(375,219),(374,251),(368,269),(351,288)]),
15000:(.49,[(374,122),(352,85),(319,79),(300,108),(297,163),(315,193),(337,219),(363,232),(383,224)]),
16866:(.59,[(359,99),(334,85),(301,94),(282,128),(283,177),(298,219),(317,247),(333,265),(348,280)]),
18732:(.71,[(313,109),(290,166),(300,220),(325,263),(341,292),(342,306),(334,320),(324,329),(316,330)]),
20598:(.68,[(279,142),(271,181),(274,221),(280,249),(286,267),(293,280),(301,290),(312,297),(321,304)]),
22464:(.67,[(264,170),(254,199),(251,229),(253,251),(259,269),(261,282),(264,293),(270,299),(277,301)]),
24330:(.6,[(295,147),(290,190),(299,231),(314,256),(336,279),(349,295),(365,306),(385,313),(397,308)])}
sweep={
0:(.64,[(320,67),(312,86),(290,135),(263,192),(235,241),(217,273),(196,299),(174,312),(157,300)]),
780:(.73,[(325,84),(308,97),(291,134),(279,177),(264,228),(247,262),(222,291),(195,309),(165,308)]),
2046:(.46,[(335,72),(277,96),(227,145),(204,203),(184,263),(162,297),(128,330),(111,360),(115,387)]),
3314:(.53,[(310,80),(257,109),(224,173),(215,223),(208,292),(183,344),(152,375),(117,386),(99,380)]),
4582:(.63,[(309,86),(289,99),(253,125),(232,163),(201,205),(176,229),(150,241),(130,246),(123,241)]),
5850:(.47,[(264,115),(262,150),(251,210),(231,254),(209,285),(190,307),(166,318),(149,317),(139,307)]),
7118:(.52,[(300,92),(281,135),(255,189),(238,228),(219,264),(205,290),(188,307),(170,312),(160,304)]),
8386:(.56,[(248,126),(241,171),(231,221),(221,257),(210,283),(196,300),(181,311),(166,311),(159,304)]),
10922:(.4,[(224,145),(211,178),(198,218),(171,251),(145,278),(128,302),(114,323),(109,346),(111,368)]),
12190:(.22,[(279,135),(244,195),(220,266),(224,323),(236,350),(250,371),(276,385),(298,387),(311,375)]),
13458:(.62,[(225,214),(221,252),(219,292),(211,319),(200,346),(192,357),(189,373),(194,382),(204,393)])}
temple={
33352:(.44,[(233,144),(220,189),(206,242),(211,274),(220,305),(232,339),(251,360),(274,369),(300,369)]),34132:(.76,None),41740:(.68,[(268,189),(248,238),(230,287),(221,318),(227,348),(242,369),(269,381),(294,386),(309,375)]),44276:(.36,[(239,232),(225,261),(218,303),(225,334),(235,358),(255,376),(280,382),(301,381),(311,371)]),
43008:(.49,[(393,83),(427,120),(454,155),(473,202),(487,236),(488,276),(478,310),(462,333),(445,342)]),
45544:(.4,[(375,128),(391,111),(414,126),(443,162),(469,208),(480,252),(477,296),(465,331),(444,341)]),
46812:(.55,[(379,120),(391,89),(419,100),(451,142),(475,190),(480,232),(483,273),(479,306),(462,346)]),48080:(.79,None)}
def curve(arr,t):
    x=t*(len(arr)-1)
    i=np.minimum(len(arr)-2,x.astype(int))
    h=(x-i)[:,None]
    a,b,c,d=[arr[np.clip(i+k,0,len(arr)-1)] for k in [-1,0,1,2]]
    return b+h*.5*((c-a)+h*(2*a-5*b+4*c-d+h*(-a+3*b-3*c+d)))
def part(name,mesh,xyz,m,custom=None):
    hooks={
    0:(.49,[(168,269),(202,314),(221,348),(238,373),(266,386),(295,395),(316,407),(323,425),(312,451)]),
    870:(.46,[(164,261),(201,319),(227,355),(240,371),(264,384),(289,393),(313,406),(319,423),(314,440)]),
    1740:(.58,[(212,259),(188,335),(205,427),(249,477),(242,521),(222,547),(233,573),(268,577),(278,557)]),
    3320:(.51,[(213,266),(185,328),(204,433),(258,476),(246,519),(218,546),(227,575),(262,582),(283,564)]),
    4900:(.65,[(156,271),(162,342),(165,405),(215,448),(242,495),(219,542),(233,582),(269,600),(289,589)])}
    if name=="SwingCurl1":
        custom={
          0:(.867,[(471,207),(486,241),(487,285),(480,317),(465,343),(456,371),(461,389),(475,396),(485,388)]),
          870:(1.22,[(469,203),(491,238),(494,283),(487,322),(470,357),(461,390),(469,417),(484,432),(499,427)])}
    controls=custom or {'SwingFringe':bangs,'SwingSweep':sweep,'RoseCrown':temple,'SwingCurl-1':hooks}[name]
    for start,(width,guide) in controls.items():
        n,w=(68,24) if name=='SwingFringe' and start>=3804 else (36,18) if (name=='SwingSweep' and start<1560) or (name=='RoseCrown' and start==33352) else (54,20)
        if name.startswith("SwingCurl") and start<4900:n,w=(50,14) if start<1740 else (82,16)
        v=xyz[start:start+(n+1)*w].reshape(n+1,w,3)
        center=v.mean(axis=1)
        span=center@m[:3,:3].T+m[:3,3]
        q=np.linspace(0,1,n+1)
        plane=np.stack([371+16.92*(span[:,0]+3.21),701-16.92*(span[:,2]+24.62)],axis=1)
        shift=np.zeros_like(center)
        if guide:
            move=(curve(np.array(guide),q)-plane)*smooth(q*6)[:,None]
            depth={3314:3.2,10922:2.14,780:2.12}.get(start,0) if name=="SwingSweep" else 0
            if name=='RoseCrown':
                depth={43008:2.37,45544:2.47,46812:2.18,41740:1.15,44276:1.18}.get(start,0.)
            advance=depth*smooth((q-.27)/.39)
            if name=="SwingCurl-1" and start<1740:
                advance=4.16*smooth((q-.24)/.27)
            if name=="SwingCurl1":
                advance=1.59+.36*smooth((q-.12)/.28)
            shift=np.column_stack((move[:,0],-16.92*advance,-move[:,1]))@m[:3,:3]/16.92
        # Suppress the ripple introduced by the large-scale silhouette
        # adjustment, without flattening the third dimension of the arc.
        path=center+shift
        # The narrow return at the part changes direction over fewer
        # rings. Round its turn without widening the tip.
        passes=13 if name=="SwingFringe" and start==13134 else 5
        for _ in range(passes):
            path[1:-1]=.24*(path[:-2]+path[2:])+.52*path[1:-1]
        def change(strip,t):
            t=t.clip(0,1)
            reduction=(1-width)*smooth((t-.19)/.74)
            origin=curve(center,t)
            strip[:]=curve(path,t)[:,None,:]+(strip-origin[:,None,:])*(1-reduction[:,None,None])
        change(v,q)
        cursor=start+(n+1)*w
        for begin,end in ((.065,.71),(.25,.95),(.3,.52)):
            rows=max(18,n//2)+1
            change(xyz[cursor:cursor+rows*2].reshape(rows,2,3),np.linspace(begin,end,rows))
            cursor+=rows*2

def glints():
    # Warm backlight on the fine loose strands. Interpolate along the
    # spine, and roll the reflection around one side of the strand.
    mesh=bpy.data.objects['SwingSweep'].data
    attr=mesh.color_attributes.active_color
    data=np.empty(4*len(mesh.vertices),np.float32)
    attr.data.foreach_get('color',data)
    rgb=data.reshape((-1,4))[:,:3]
    for start,n,w,t,span,power in [(3314,55,20,.69,.154,.87),(10922,55,20,.742,.132,.96),(780,37,18,.81,.19,.67),(7118,55,20,.81,.18,.71),(8386,55,20,.77,.16,.53)]:
        strip=rgb[start:start+n*w].reshape(n,w,3)
        highlight=np.exp(-((np.linspace(0,1,n)-t)/span)**2)[:,None]
        gleam=.28+.72*np.maximum(0,np.cos(np.arange(w)*2*np.pi/w-.6))**2
        weight=(highlight*gleam*power)[:,:,None]
        strip+=weight*(np.array([1.,.61,.41])-strip)
    attr.data.foreach_set('color',data)
    mesh.update()

def ear_return():
    """Set the helix, stud and pivot together. The nape lies behind the
    earring. The outer hook turns in front of the shell and cheek."""
    frame=json.loads((root/'pose-guide.json').read_text())
    name='SwingCurl-1'
    mesh=bpy.data.objects[name].data
    xyz=positions(mesh.vertices)
    hooks={
      6168:(1.21,[(223,274),(217,327),(219,365),(228,392),(250,414),(279,423),(309,433),(330,452),(339,478)]),
      7436:(1.27,[(218,267),(226,313),(225,355),(222,384),(241,403),(275,419),(300,441),(317,465),(306,508)]),
      8704:(1.06,[(214,260),(236,300),(227,345),(213,376),(234,411),(276,434),(285,457),(305,478),(308,496)])}
    part(name,mesh,xyz,np.array(frame['parts'][name]),hooks)
    seat(xyz)
    write(mesh.vertices,xyz)
    mesh.update()
    # Both the fixed seat and the free pivot are in head-local space.
    delta=np.array([-.54,-.68,-.073])
    bpy.data.objects['SwingDropEar-1'].location+=Vector(delta)
    mesh=bpy.data.objects['RoseCrown'].data
    xyz=positions(mesh.vertices)
    xyz[107194:107392]+=delta
    write(mesh.vertices,xyz)
    mesh.update()
    # The two anatomical ear shells are mirrored in face.ears. Only the
    # hanging earring has a side-specific attachment in this fitting.

def seat(v):
    # Seat the gathered temple locks outside the scalp, under the fixed
    # crown. Move complete guide rings and their three highlight ribbons
    # together. Leave the tips and the shoulder contact pose unchanged.
    for start,n,w,reach in [(1740,82,16,1.24),(3320,82,16,1.03),
                            (6168,54,20,1.64),(7436,54,20,1.51),(8704,54,20,1.82)]:
        cursor=start
        for count,width,a,b in [(n+1,w,0,1)]+[(n//2+1,2,a,b) for a,b in ((.065,.71),(.25,.95),(.3,.52))]:
            t=np.linspace(a,b,count)
            fade=1-smooth((t-.041)/(.25 if n==82 else .44))
            v[cursor:cursor+count*width,0]-=reach*fade.repeat(width)
            cursor+=count*width

def frame_hooks(xyz):
    """Sweep the shoulder curls after the centre guides have been fitted.
    A section stays perpendicular to the new path even inside the hook.
    Carry the specular inlays on the same ellipse as the lock."""
    def unit(x):
        return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-9)
    def blend(strip,target,t):
        w=smooth((t-.31)/.19)
        strip+=w[:,None,None]*(target-strip)
    for a,seed in ((1740,7),(3320,8)):
        rings=xyz[a:a+1328].reshape(83,16,3)
        c=rings.mean(axis=1)
        d=unit(np.gradient(c,axis=0))
        u=unit(np.cross([0.,-1.,0.],d))
        v=np.cross(d,u)
        theta=np.arange(16)*(2*np.pi/16)
        def axis(direction,basis):
            width=np.linalg.norm(np.einsum('tnj,n->tj',rings-c[:,None],basis)/8,axis=1)
            return direction*width[:,None]
        x,y=axis(u,np.cos(theta)),axis(v,np.sin(theta))
        def surface(c,x,y,phi):
            return c[:,None]+x[:,None]*np.cos(phi)[...,None]+y[:,None]*np.sin(phi)[...,None]
        blend(rings,surface(c,x,y,theta),np.linspace(0,1,83))
        cursor=a+1328
        s=np.linspace(0,1,42)
        for j,(lo,hi) in enumerate(((.065,.71),(.25,.95),(.3,.52))):
            strip=xyz[cursor:cursor+84].reshape(42,2,3)
            t=lo+(hi-lo)*s
            mid=.19+.14*j+.037*np.sin(seed*11+j)+.023*np.sin(t*6+j)
            wid=np.sin(s*np.pi)*(.002 if j==1 else .004)
            phi=np.column_stack([mid-wid,mid+wid])*2*np.pi
            pts=surface(curve(c,t),curve(x,t),curve(y,t),phi)
            blend(strip,pts+.011*unit(curve(v,t))[:,None],t)
            cursor+=84

def fringe_dye():
    # Lay a narrow, broken highlight over the arcs of the central part.
    # Each band belongs to a single guide and follows its motion.
    ob=bpy.data.objects['SwingFringe']
    mesh=ob.data
    attr=mesh.color_attributes.active_color
    array=np.empty(len(mesh.vertices)*4,'f')
    attr.data.foreach_get('color',array)
    colors=array.reshape(-1,4)[:,:3]
    for k,mid in enumerate([29,26,17,25,32,26,33,31]):
        a=3804+k*1866
        strip=colors[a:a+69*24].reshape(69,24,3)
        t,h=np.arange(69)[:,None],np.cos(np.arange(24)*np.pi/12)[None,:]
        width=1.06+.97*np.cos(6*h+2*k)+.47*np.sin(13*h)
        fall=smooth((.96-np.abs(h))*3.9)
        ribbon=smooth((np.maximum(.58,width)+.7-np.abs(t-mid-.98*np.sin(5*h+k)-.4*np.sin(14*h)))*1.27)*fall
        strip[:]*=1-.48*smooth((strip[:,:,1:2]-.047)*4.8)
        strip[:]+=ribbon[:,:,None]*np.array([.45,.109,.087])
        strip[:]+=np.maximum(0,np.cos(12*h+k+.041*t))[:,:,None]**7*np.array([.093,.021,.023])*fall[:,:,None]
    attr.data.foreach_set('color',array)
    mesh.update()

def brow_fringe():
    """Carry the front locks across the inner brow and widen the ribbon at the part."""
    mesh=bpy.data.objects['SwingFringe'].data
    points=positions(mesh.vertices)
    across=np.array([.945,.111,-.307])
    for start,span,reach,mid,scale in [(11268,.44, -.23,.57,.22),(13134,.13,-.139,.46,.235),
            (5670,.41,.225,.59,.218),(9402,.18,.27,.574,.232),(7536,.01,.06,.72,.151),
            (3804,.06,.09,.568,.24),(16866,.21,.145,.62,.24)]:
        centre=points[start:start+1656].reshape(69,24,3).mean(axis=1)
        for n,w,lo,hi in [(69,24,0,1),(35,2,.065,.71),(35,2,.25,.95),(35,2,.3,.52)]:
            t=np.linspace(lo,hi,n)
            amount=np.exp(-((t-mid)/scale)**2)*smooth(t/.28)*smooth((1-t)/.18)
            plane=curve(centre,t)[:,None,:]
            end=start+n*w
            vertices=points[start:end].reshape(n,w,3)
            dist=(vertices-plane)@across
            vertices+=amount[:,None,None]*(reach+span*dist)[:,:,None]*across
            start=end
    write(mesh.vertices,points)
    mesh.update()
    attr=mesh.color_attributes.active_color
    array=np.empty(len(mesh.vertices)*4,'f')
    attr.data.foreach_get('color',array)
    colors=array.reshape(-1,4)[:,:3]
    for k,mid in enumerate([29,26,17,25,32,26,33,31,20,17,17,18]):
        start=3804+k*1866
        block=colors[start:start+69*24].reshape(69,24,3)
        t=np.arange(69)[:,None]
        h=np.cos(np.arange(24)*np.pi/12)[None,:]
        bloom=np.exp(-((t-mid)/4.)**2)
        fall=smooth((1-np.abs(h))*4)
        width=1.34+1.06*np.sin(7*h+k*.88)+.34*np.cos(13*h)
        ribbon=smooth((width+1.-np.abs(t-mid-.92*np.sin(3*h-k)))*1.55)*fall
        wash=smooth((t-9)/20)
        block[:]+=((1-block[:,:,:1])*.15+.04)*wash[:,:,None]*np.array([1.,.26,.235])
        block[:]+=bloom[:,:,None]*fall[:,:,None]*np.array([.13,.016,.02])
        block[:]+=ribbon[:,:,None]*np.array([.56,.122,.102])
    attr.data.foreach_set('color',array)
    mesh.update()
