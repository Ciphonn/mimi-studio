"""Temple plait, centre part and fine face-framing hair, in head-local cm."""
from mathutils import Vector as V
from math import sin,cos,pi,exp,sqrt

def build(g,fringe):
    from hair import col,mix,clamp,spline,X,Y,Z,TAU
    # The scalp at the widow's peak shows through the two swept roots.
    # Model its transition as short curved hair growing out of a skin-toned base.
    def root(t,u):
        d=2*u-1
        fan=sin(pi*t*.5)
        x=4.27+(1.72+fan*.63)*d*(1-.79*t*t)
        fall=.85*d*d+.17*exp(-(d/.12)**2)
        z=7.42+2.97*t-fall-.024*sin(u*72)*(1-t)**5
        y=-11.59+.37*fan+1.24*t*t+.45*d*d
        edge=clamp((t-.009+.044*sin(u*68+t*2)+.038*cos(27*u-t*3))/.27)
        color=mix(col('de9382'),col('8a293b'),edge)
        color=mix(color,col('51112a'),clamp((t-.21)*2.71))
        return V((x,y,z)),color*(.96+.04*sin(u*71+t*3))
    g.grid(16,90,root,'Roots',False)
    for side in (-1,1):
        for i in range(11):
            k=i/10
            x=4.27+side*(.02+1.64*k)
            z=7.51-.722*k*k-.12*exp(-64*k*k)
            g.lock([(x,-11.69+.3*k,z,.01,.007),(x+.37*side,-11.676+.22*k,z+.4,.104,.038),
                    (x+.88*side,-11.51+.32*k,z+.93,.16,.074),(x+side*1.32,-10.57,z+1.42,.02,.01)],
                    -Y,i,.44,'curl',steps=12,segs=7)
    # Return behind the ear and tuck the ends into the ponytail tie.
    path=[(4.16,-8.77,12.12),(6.31,-10.23,10.37),(8.19,-10.43,7.68),
          (9.25,-10.15,4.52),(9.63,-9.71,1.5),(10.28,-7.41,-.42),
          (10.34,-4.61,-2.57),(10.06,-.86,-1.14),(9.61,3.33,4.48),(8.9,5.4,9)]
    for i in range(3):
        cache={}
        def centre(t):
            p=V(spline(path,t))
            along=(V(spline(path,min(1,t+.001)))-V(spline(path,max(0,t-.001)))).normalized()
            forward=V((.28+t*t,-1+.96*t*t,.2*t))
            wide=forward.cross(along).normalized()
            n=along.cross(wide).normalized()
            a=pi*(5.78*t+1.94*t*t)+i*TAU/3+.61
            size=(1.02-.66*clamp((t-.17)*1.49))*(.29+.71*clamp(t*14))
            p+=size*(wide*.99*cos(a)+n*.49*sin(2*a))
            return p,a,n,size
        def frame(t):
            if t not in cache:
                p,a,n,size=centre(t)
                tang=(centre(min(1,t+.001))[0]-centre(max(0,t-.001))[0]).normalized()
                x=n.cross(tang).normalized()
                front=tang.cross(x)
                width=.55+.29*(.5+.5*sin(2*a+.58))
                cache[t]=p,x*size*width,front*size*.45,a
            return cache[t]
        def plait(t,u):
            p,x,y,a=frame(t)
            h=cos(TAU*u);v=sin(TAU*u)
            b=.5+.5*sin(2*a)
            ridge=.5+.5*sin(2*a+.68*h)
            c=mix(col('54102e'),col('af3056'),.27+.72*ridge)
            c=mix(c,col('fc8398'),ridge**4*(.42+.23*sin(6*h+.7*i)))
            c*=.45+.55*abs(v)+.086*sin(14*h+3*a)
            c=mix(c,col('49122a'),.7*clamp((abs(h)-.78)/.21))
            return p+x*h+y*(v*(1-.53*h*h)-.21*h*h),c
        g.grid(170,22,plait)
        # Fine highlights follow the exposed face of each woven pass.
        for j in range(3):
            def streak(t,u):
                p,x,y,a=frame(t)
                b=.5+.5*sin(2*a)
                f=.154+.097*j+.021*cos(2*a+.27*j)+.008*(2*u-1)*b
                q,c=plait(t,f)
                return q+y.normalized()*.018,mix(c,col('ffb094' if j!=1 else '551328'),b**4*.53)
            g.grid(159,2,streak,'Luster',False)
