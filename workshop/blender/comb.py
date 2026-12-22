"""Wrap the plait over the helix. Sweep the temple hair back under the tie."""
import bpy,numpy as np
from mathutils import Vector
from math import pi,sin,cos

def plait():
    from parting import curve
    me=bpy.data.objects['RoseCrown'].data
    v=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',v.ravel())
    q=np.mean([v[i:i+3762].reshape(171,22,3).mean(1) for i in (56684,61406,66128)],axis=0)
    # Keep both pin seats fixed. Parallel-transport all three threads and their
    # highlight ribbons about the common centreline through the ascending arc.
    target=np.array([[9.7,-7.9,1.9],[9.72,-6.54,1.28],[9.7,-5.05,1.14],[9.78,-3.6,1.16],
                     [9.96,-2.17,1.35],[10.17,-.72,1.91],[10.42,.62,2.66],
                     [10.57,2.1,3.74],[10.14,4.01,5.21],[9.2,5.1,6.8],[8.9,5.5,8.9]])
    final=q.copy()
    t=np.arange(101)/100
    final[70:]=curve(target,t)
    final[70:81]+=np.array(q[70]-target[0])*(1-t[:11,None]*10)**2
    final[67:75]=(q[67:75]+final[67:75])*.5
    for i in range(3):final[66:-1]=.25*(final[65:-2]+2*final[66:-1]+final[67:])
    for a in (56684,61406,66128):
        for n,w in [(171,22),(160,2),(160,2),(160,2)]:
            t=np.linspace(0,1,n)
            src=curve(q,t);dst=curve(final,t)
            path=v[a:a+n*w].reshape(n,w,3)
            for j,(old,new) in enumerate(zip(np.gradient(src,axis=0),np.gradient(dst,axis=0))):
                if t[j]<.37:continue
                rot=np.asarray(Vector(old).rotation_difference(Vector(new)).to_matrix())
                path[j]=(path[j]-src[j])@rot.T+dst[j]
            a+=n*w
    # Carry the two short ends back into the tied hair instead of leaving
    # two stubs poking out at right angles through the combed surface.
    for a,n,w,dy in [(32572,37,18,4.85),(39204,55,20,4.22)]:
        for count,width,lo,hi in [(n,w,0,1),(n//2+1,2,.065,.71),(n//2+1,2,.25,.95),(n//2+1,2,.3,.52)]:
            t=np.repeat(np.linspace(lo,hi,count),width)
            t=np.clip((t-.29)/.71,0,1)
            weight=t*t*(3-2*t)
            v[a:a+len(t)] += weight[:,None]*[-1.21,dy,2.68]
            a+=len(t)
    me.vertices.foreach_set('co',v.ravel())
    me.update()

def sweep():
    from hair import Group
    fan=Group('Temple • swept roots')
    paths=[
      [(6.2,-9.7,8.4,.17,.06),(8.42,-8.1,7.4,1.18,.44),(9.28,-4.7,6.0,1.56,.55),(9.86,-.8,5.88,1.31,.46),(10.0,3.34,6.47,.82,.28),(9.4,5.5,7.2,.03,.02)],
      [(6.4,-9.6,7.75,.12,.03),(8.6,-7.35,5.73,1.14,.47),(9.26,-4.7,4.32,1.63,.52),(9.67,-1.,4.26,1.44,.52),(10.,2.6,5.39,1.03,.42),(9.5,5.58,7,.05,.01)],
      [(6.88,-9.2,7.21,.12,.03),(8.42,-7.08,4.24,1.23,.42),(9.0,-4.8,2.87,1.71,.6),(9.57,-1.8,2.72,1.56,.53),(9.94,1.4,3.61,1.2,.42),(9.6,4.65,6.16,.02,.01)],
      [(7.07,-8.56,5.65,.04,.01),(8.35,-6.53,2.62,.97,.37),(8.72,-4.7,1.53,1.2,.56),(9.0,-2.41,1.26,1.26,.62),(9.46,-.22,1.84,1.31,.51),(9.7,2.55,3.96,.16,.03)],
      [(7.45,-7.97,4.,.08,.03),(8.19,-6.2,1.18,.81,.4),(8.44,-4.7,.44,.75,.43),(8.76,-3.52,.23,.85,.49),(8.91,-1.94,.44,.69,.44),(9.36,.45,1.24,.1,.02)],
      [(7.73,-6.9,2.2,.06,.03),(8.21,-5.2,.33,.6,.29),(8.28,-4.3,-.34,.68,.39),(8.36,-3.45,-.63,.54,.28),(8.46,-2.8,-.6,.15,.09),(8.31,-2.46,-.37,.01,.01)]]
    paths.append([(6.03,-9.28,8.3,.16,.07),(7.54,-8.53,6.41,.9,.46),(8.32,-7.96,4.32,1.14,.47),(8.86,-6.73,2.94,1.0,.43),(8.97,-5.16,2.44,.6,.32),(8.64,-3.91,2.3,.01,.01)])
    for i,guide in enumerate(paths):
        fan.lock(guide,Vector((1,-.19,.06)),i+4,.92-.06*i,'curl',steps=48,segs=16)
    ob=fan.finish()
    me=ob.data
    response=me.uv_layers.new(name='SilkResponse')
    response.data.foreach_set('uv',np.tile(np.array([.51,.32],'f'),len(me.loops)))
    me.uv_layers.active_index=0
    me.uv_layers[0].active_render=True
    me.update()
def apply():
    plait()
    sweep()
if __name__=='__main__':
    import sys,os
    sys.path.insert(0,os.environ['MIMI_SOURCE']+'/blender')
    apply()
