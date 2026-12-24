"""Run in a new Blender process with marunouchi_surface.blend open."""
import bpy
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.pixel_surface import sample

sizes={'slate':(195,156),'wine':(132,108),'amber':(80,128),'wood':(80,128)}
for k,size in sizes.items():
    im=bpy.data.images['CX007 / '+k]
    assert im.packed_file and tuple(im.size)==size and im.alpha_mode=='CHANNEL_PACKED'
    rows=sample(k)
    assert rows==sample(k) and rows!=sample(k,seed=25)
    assert len(rows)==size[1] and all(len(r)==size[0] for r in rows)
    assert all(0<=i<6 for row in rows for i in row)
    print(k,tuple(im.size),im.packed_file.size)
mats=[m for m in bpy.data.materials if m.name.startswith('CX007 /')]
assert len(mats)==5
for m in mats:
    tex=next(n for n in m.node_tree.nodes if n.type=='TEX_IMAGE')
    assert tex.interpolation=='Closest' and tex.extension=='REPEAT'
assert not bpy.utils.blend_paths(absolute=True,packed=False)
s=bpy.context.scene
assert s.camera.data.lens==50 and abs(s.view_settings.exposure-.04)<1e-5
assert len(s.objects['MV_Ripple_Surface'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.loop_triangles)==4328
print('Packed tiles, material slots, camera, exposure and ripples OK')
