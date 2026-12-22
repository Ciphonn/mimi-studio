import bpy,numpy as np,os
def waist():
 o=bpy.data.objects['CelestialIdol']
 rib=o.vertex_groups.get('Portrait • rib bend')
 if not rib:return
 m=o.data
 p=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',p.ravel())
 def ramp(k):
  v=np.clip(k,0,1);return v*v*(3-2*v)
 x,y,z=p.T
 u=abs(x);d=-y;h=-z
 side=ramp((u-2.46)/6)*ramp((d-4.)/4.8)
 influence=side*ramp((36.-h)/4.8)
 g=rib.index;buckets={}
 strength=float(os.getenv('WAIST','.43'))
 pivot=bpy.data.objects['Portrait • rib bend']
 pivot.rotation_euler.y=-.096
 pivot.location.x+=.34
 for i in np.flatnonzero(influence>0):
  w=next((r.weight for r in m.vertices[i].groups if r.group==g),0.)
  if w:buckets.setdefault(round(500*w*(1.-strength*influence[i])),[]).append(int(i))
 for w,ids in buckets.items():rib.add(ids,w/500,'REPLACE')
 bpy.context.view_layer.update()
if __name__=='__main__':waist()
