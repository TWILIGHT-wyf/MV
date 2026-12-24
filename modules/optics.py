"""CX-008. Street-depth haze and optical finishing for the C camera."""


F_STOP = .51
STREET_RANGE = (2.5, 23.0)
DENSITY = (.008, .044)
AIR_LIGHT = (.0015, .008)
# Threshold, strength, normalized radius
HALATION = (.83, .41, .39)
BLOOM = (1.32, .17, .32)
GRADE = {
    'Lift': (.993, 1.001, 1.009),
    'Gamma': (1.012, 1.003, .99),
    'Gain': (1.045, 1.012, .977),
}


def haze(scene):
    obj = next(o for o in scene.objects if o.name.startswith('Blue hour'))
    tree = obj.active_material.node_tree
    volume = next(n for n in tree.nodes if n.type == 'PRINCIPLED_VOLUME')
    geo = tree.nodes.new('ShaderNodeNewGeometry')
    geo.location = (-880, 70)
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    split.location = (-670, 70)
    tree.links.new(geo.outputs['Position'], split.inputs[0])
    # Fixed street coordinates avoid changing the fog at the subject during the push.
    for name, values, y in [('Density', DENSITY, 300), ('Emission Strength', AIR_LIGHT, -100)]:
        ramp = tree.nodes.new('ShaderNodeMapRange')
        ramp.label = 'Street Y / '+name
        ramp.location = (-355, y)
        ramp.interpolation_type = 'SMOOTHSTEP'
        ramp.clamp = True
        for key, value in zip(('From Min','From Max','To Min','To Max'), STREET_RANGE+values):
            ramp.inputs[key].default_value = value
        tree.links.new(split.outputs['Y'], ramp.inputs['Value'])
        tree.links.new(ramp.outputs['Result'], volume.inputs[name])
    volume.inputs['Anisotropy'].default_value = .23


def finish(scene):
    tree = scene.compositor_effects['Midnight print'].node_group
    glow = next(n for n in tree.nodes if n.type=='GLARE')
    targets = [link.to_socket for link in glow.outputs['Image'].links]
    bloom = tree.nodes.new('CompositorNodeGlare')
    bloom.label = 'Bright practicals only'
    bloom.location = (-458, 410)
    for n, kind, params in ((glow,'Fog Glow',HALATION),(bloom,'Bloom',BLOOM)):
        n.inputs['Type'].default_value = kind
        n.inputs['Quality'].default_value = 'Medium'
        for key,value in zip(('Threshold','Strength','Size'),params):
            n.inputs[key].default_value = value
    tree.links.new(glow.outputs['Image'],bloom.inputs['Image'])
    grade = tree.nodes.new('CompositorNodeColorBalance')
    grade.location = (-105, 520)
    grade.label = 'Indigo shadows / warm window'
    for key, color in GRADE.items():
        socket = next(i for i in grade.inputs if i.name==key and i.type=='RGBA')
        socket.default_value = (*color,1)
    tree.links.new(bloom.outputs['Image'],grade.inputs['Image'])
    for socket in targets:
        tree.links.new(grade.outputs[0],socket)


def apply(scene):
    lens = scene.camera.data.dof
    if not lens.focus_object:
        raise ValueError('Missing heroine focus target')
    lens.use_dof = True
    lens.aperture_fstop = F_STOP
    lens.aperture_blades = 9
    haze(scene)
    finish(scene)
