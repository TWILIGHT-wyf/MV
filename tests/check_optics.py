"""Verify the saved CX-008 shot with Blender -b marunouchi_optics.blend -P tests/check_optics.py."""
import bpy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules import optics

scene = bpy.context.scene
lens = scene.camera.data.dof
assert lens.use_dof and abs(lens.aperture_fstop-optics.F_STOP)<1e-5
assert lens.focus_object.parent.name.startswith('Billboard')
volume = next(o for o in scene.objects if o.name.startswith('Blue hour'))
shader = next(n for n in volume.active_material.node_tree.nodes if n.type=='PRINCIPLED_VOLUME')
for key,values in [('Density',optics.DENSITY), ('Emission Strength',optics.AIR_LIGHT)]:
    ramp = shader.inputs[key].links[0].from_node
    assert ramp.clamp and ramp.interpolation_type=='SMOOTHSTEP'
    for k,v in zip(['From Min','From Max','To Min','To Max'],optics.STREET_RANGE+values):
        assert abs(ramp.inputs[k].default_value-v)<1e-6
effect = scene.compositor_effects['Midnight print']
assert effect.enable_for_render
node = next(n for n in effect.node_group.nodes if n.type=='GROUP_OUTPUT')
for kind in ('MIX','MIX','COLORBALANCE','GLARE','GLARE','R_LAYERS'):
    node = node.inputs[6 if node.type=='MIX' else 0].links[0].from_node
    assert node.type==kind, (node.name,kind)
    if kind=='GLARE':
        print(node.inputs['Type'].default_value,node.inputs['Strength'].default_value)
for frame in range(1,121):
    scene.frame_set(frame)
    inverse = scene.camera.matrix_world.inverted()
    subject = inverse @ lens.focus_object.parent.matrix_world.translation
    focus = inverse @ lens.focus_object.matrix_world.translation
    assert abs(subject.z-focus.z)<.0001
print('CX-008 compositor, haze and 120 focus checks passed')
