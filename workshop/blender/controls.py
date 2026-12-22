"""Authoring controls added after the neutral pose has been exported for runtime."""
import bpy

def link(head):
    for keys in bpy.data.shape_keys:
        for key in list(keys.key_blocks)[1:]:
            key.value=0.
            if key.name not in head:
                head[key.name]=0.
                head.id_properties_ui(key.name).update(min=0.,max=1.,description='Mimi · '+key.name+'  (0 = neutral)')
            driver=key.driver_add('value').driver
            driver.type='AVERAGE'
            source=driver.variables.new()
            source.name='amount'
            source.type='SINGLE_PROP'
            source.targets[0].id=head
            source.targets[0].data_path='["'+key.name+'"]'
    joint=bpy.data.objects.new('Neck Pivot',None)
    bpy.context.scene.collection.objects.link(joint)
    joint.parent=head.parent
    joint.location=(0,.6,-6.6)
    head.parent=joint
    head.location=-joint.location
    head.empty_display_type='CIRCLE'
    head.empty_display_size=10
    bpy.context.view_layer.objects.active=head
    head.select_set(True)
    notes=bpy.data.texts.new('START HERE')
    notes.write("""MIMI  /  Performance model

All four orthographic A-pose guides and the iris map are packed.
The viewport opens in a flat painted view. F12 renders the front camera.
Enable overlays and use Numpad 1, 3, Ctrl+1, Ctrl+3 for axis guides.
For a clean model view hide the Turnaround collection.
The cameras also have individual reference backgrounds.

Rotate Neck Pivot to pose the head. Select Head in the Outliner and expand Object Properties > Custom Properties.
Each of the 47 sliders drives every corresponding shape key, including the
lash surfaces and mouth cavity. Use 0 for neutral and 1 for full influence.
Left and Right in the face keys refer to screen sides, looking at Mimi.
Select PoseRig and enter Pose Mode for the clavicles, arms and fingers.
Select LegRig to pose the knees and boots. Browser stance is inferred.
Gravity, cloth follow-through and two-bone IK run in the browser.

Use the supplied GLB in the browser. The browser adds directional highlights,
keyline shading, dynamic accessories, arm IK, calibrated tracking and breathing.
The build script exports before adding Blender-only drivers and iris preview.
""")
    bpy.context.view_layer.update()

def render_materials():
    # Preserve painted chroma under studio lighting and soften specular on skin.
    for mat in bpy.data.materials:
        if not mat.node_tree:continue
        tree=mat.node_tree
        shader=tree.nodes.get('Principled BSDF')
        if not shader:continue
        if mat.name=='BODY_SILK':
            # glTF applies the vertex colour to the base texture automatically.
            # Restore the same multiplication explicitly for native rendering.
            import silk
            silk.shade(mat)
        if mat.name in ('BODY_VELVET','BODY_VELVET_PILE'):
            import opera
            opera.shade(mat)
        source=shader.inputs['Base Color']
        if not source.links:continue
        name=mat.name.lower()
        flat='faceink' in name
        skin='skin' in name
        metal='gold' in name or 'metal' in name
        hair='locks' in name or 'roots' in name
        amount=1. if flat else .90 if name=='body_silk' else .81 if skin else .35 if metal else .58 if hair else .78 if name=='body_velvet_pile' else .6
        roughness={'body_satin':.38,'body_silk':.45,'body_lace':.78,'body_velvet':.83,'body_velvet_pile':.9,
                   'beretvelvet':.83,'velvet':.83,'satin':.38,'body_gem':.19}
        shader.inputs['Roughness'].default_value=roughness.get(name,.29 if metal else .59 if hair else .7)
        shader.inputs['Specular IOR Level'].default_value=.48 if metal else .018 if name=='body_silk' else .21 if name in ('body_satin','satin') else .08
        out=tree.nodes.get('Material Output')
        emission=tree.nodes.new('ShaderNodeEmission')
        emission.location=(310,-135)
        tree.links.new(source.links[0].from_socket,emission.inputs[0])
        add=tree.nodes.new('ShaderNodeMixShader')
        add.location=(570,200);out.location=(805,220)
        add.inputs[0].default_value=amount
        tree.links.new(shader.outputs[0],add.inputs[1])
        tree.links.new(emission.outputs[0],add.inputs[2])
        tree.links.new(add.outputs[0],out.inputs[0])
    import finish
    finish.surfaces()
    if 'BODY_VELVET' in bpy.data.materials:
        import opera
        opera.selvedge(bpy.data.materials['BODY_VELVET'])
    finish.backdrop(bpy.context.scene)
