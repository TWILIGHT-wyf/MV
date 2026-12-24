"""CH-003 only: render a static scale proof without saving the test project."""
from pathlib import Path
import json
import bpy

ROOT = Path(__file__).resolve().parent
import sys
variant = 'b' if '--v1' in sys.argv else 'b2' if '--v2' in sys.argv else 'b3'
ART = ROOT / 'assets/characters/hero' / variant
manifest = json.loads((ART/'hero.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'marunouchi_optics.blend'))
s = bpy.context.scene
old = s.objects['01   Idle / sprite']
old.hide_render = True
for o in old.children:
    o.animation_data_clear()
    o.hide_render = True
s.objects['Broken shoe reflections'].hide_render = True
unit = 1.73/132
for i,x in ((2,-13.5 if variant == 'b3' else -8.5),(3,15.5)):
    ob = s.objects['Contact '+str(i)]
    ob.location.x = unit*x
    ob.scale.x = .20
w,h = manifest['canvas']
ax,ay = manifest['anchor']
image = bpy.data.images.load(str(ART / manifest['clips']['stand_3qR'][0]['file']))
assert tuple(image.size)==(w,h)
alpha=image.pixels[:][3::4]
assert set(alpha)=={0.,1.}
opaque=[(idx%w,h-1-idx//w) for idx,v in enumerate(alpha) if v]
assert min(y for x,y in opaque)==6 and max(y for x,y in opaque)==137
print('Bounds',min(x for x,y in opaque),max(x for x,y in opaque),flush=True)
mesh=bpy.data.meshes.new('CH003 / proof')
uv=[(0,0),(1,0),(1,1),(0,1)]
mesh.from_pydata([((u*w-ax)*unit,0,(v*h+ay-h)*unit) for u,v in uv],[],[(0,1,2,3)])
layer=mesh.uv_layers.new()
for loop,p in zip(layer.data,uv):
    loop.uv=p
obj=bpy.data.objects.new('B / 5.5 heads',mesh)
s.collection.objects.link(obj)
obj.parent=old.parent
obj.rotation_euler=old.rotation_euler
obj.visible_shadow=False
mat=bpy.data.materials.new('B / proof')
mesh.materials.append(mat)
mat.surface_render_method='DITHERED'
t=mat.node_tree
t.nodes.clear()
tex=t.nodes.new('ShaderNodeTexImage')
tex.image=image
tex.interpolation='Closest'
emit=t.nodes.new('ShaderNodeEmission')
emit.inputs[1].default_value=1.03
mix=t.nodes.new('ShaderNodeMixShader')
t.links.new(tex.outputs['Color'],emit.inputs[0])
t.links.new(tex.outputs['Alpha'],mix.inputs[0])
t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
t.links.new(emit.outputs[0],mix.inputs[2])
t.links.new(mix.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
s.render.filepath=str(ROOT/f'previews/ch003/{variant}_')
