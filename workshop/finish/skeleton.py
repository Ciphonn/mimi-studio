# Adjust bind pivots without displacing child origins, including attachment bones.
def move_origin(idx,delta):
 node=nodes[idx]
 parent=next(i for i,o in enumerate(nodes) if a['skins'][mesh['skin']]['joints'][idx] in o.get('children',[]))
 node['translation']=(node['translation']+rest[parent,:3,:3].T@delta).tolist()
 for nodeId in node.get('children',[]):
  child=a['nodes'][nodeId]
  child['translation']=(child.get('translation',[0.,0.,0.])-rest[idx,:3,:3].T@delta).tolist()
 M=rest[idx].copy()
 M[:3,3]+=delta
 ib[idx]=np.linalg.inv(M)
for side,s in [('.L',1),('.R',-1)]:
 b=lambda x:names.index(x+side)
 move_origin(b('Clavicle'),np.array([-.35*s,-3.2,2.95]))
 move_origin(b('UpperArm'),np.array([.57*s,-.26,.14]))
for side in ['.L','.R']:
 a['nodes'][a['skins'][mesh['skin']]['joints'][deltoid[side]]]['translation']=nodes[names.index('UpperArm'+side)]['translation']
