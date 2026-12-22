"""Release baked contact shadow as the shoulder opens in a reach."""
from pathlib import Path
import sys,numpy as np,struct,json
def field():
    f=np.load(Path(__file__).with_name('light.npz'))
    return f['p'],f['i'],f['amount']*.81
def export(path):
    src=Path(path)
    b=src.read_bytes()
    size=struct.unpack_from('<I',b,12)[0]
    a=json.loads(b[20:20+size])
    buf=bytearray(b[28+size:])
    p,i,ao=field()
    table={tuple(v):gain for v,gain in zip(p[:,[0,2,1]]*np.array([1,1,-1],'f'),ao)}
    pr,=[pr for m in a['meshes'] for pr in m['primitives'] if a['materials'][pr['material']]['name']=='BODY_SKIN']
    if '_FOLD' in pr['attributes']:return
    ac=a['accessors'][pr['attributes']['POSITION']]
    index=a['bufferViews'][ac['bufferView']]
    v=np.frombuffer(buf,'<f4',offset=index.get('byteOffset',0)+ac.get('byteOffset',0),count=3*ac['count']).reshape(-1,3).copy()
    value=np.array([table.get(tuple(q),0.) for q in v],'<f4')
    assert (value>0).sum()>=np.sum(ao>0)
    pr['attributes']['_FOLD']=len(a['accessors'])
    a['accessors'].append(dict(bufferView=len(a['bufferViews']),type='SCALAR',componentType=5126,count=len(v)))
    a['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=value.nbytes,target=34962))
    buf.extend(value.tobytes())
    a['buffers'][0]['byteLength']=len(buf)
    js=json.dumps(a,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    src.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(js)+len(buf),len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf)
    print('Skin',len(v),'contact samples',np.sum(value>0))
def install():
    import bpy
    ob=bpy.data.objects['CelestialIdol'];m=ob.data
    tree=bpy.data.materials['BODY_SKIN'].node_tree
    if tree.nodes.get('Release contact.R'):return
    p,i,ao=field()
    k=tree.nodes['Color Attribute']
    outs=[edge.to_socket for edge in k.outputs[0].links]
    col=k.outputs[0]
    for step,(sign,side) in enumerate([(-1,'R'),(1,'L')]):
        name='Release contact.'+side
        rgb=np.ones((len(m.vertices),4),'f')
        rgb[i,:3]=np.exp((ao*(p[:,0]*sign>0))[:,None]*[.95,2.33,2.47])
        m.attributes.new(name,'FLOAT_COLOR','POINT').data.foreach_set('color',rgb.ravel())
        node=tree.nodes.new('ShaderNodeAttribute')
        node.attribute_name=name;node.location=(-1800+step*370,-1160)
        mix=tree.nodes.new('ShaderNodeMixRGB');mix.name=name;mix.label=name
        mix.blend_type='MULTIPLY';mix.location=(-1600+step*370,-945)
        tree.links.new(col,mix.inputs[1]);tree.links.new(node.outputs['Color'],mix.inputs[2])
        d=mix.inputs[0].driver_add('default_value').driver
        d.type='SCRIPTED'
        var=d.variables.new();var.name='opening';var.type='SINGLE_PROP'
        t=var.targets[0];t.id_type='KEY';t.id=m.shape_keys
        t.data_path='key_blocks["Reach'+side+'"].value'
        d.expression='0.92*opening'
        col=mix.outputs[0]
    for out in outs:tree.links.new(col,out)
    m.color_attributes.active_color=m.color_attributes['Col']
    bpy.context.view_layer.update()
if __name__=='__main__':
    if 'bpy' not in sys.modules:export(sys.argv[1])
    else:
        import bpy
        for path in sys.argv[sys.argv.index('--')+1:]:
            bpy.ops.wm.open_mainfile(filepath=str(Path(path).resolve()))
            install()
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(Path(path).resolve()),compress=True)
