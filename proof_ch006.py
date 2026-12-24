"""CH-006 contact proof on a simple station platform, no external assets."""
from pathlib import Path
import sys
import json
import math
import random
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from modules.sprite_player import build_player, compile_sheet, HEIGHT

ART = ROOT/'assets/characters/hero'
V2 = '--v2' in sys.argv
SOURCE = ART/('locomotion_v2.json' if V2 else 'locomotion.json')
UNIT = HEIGHT/132
CUES = [(1,'walk','3qR',True),(97,'brake','3qR',False),
        (133,'stop','3qR',False),(149,'idle','3qR',True)]
END = 200
TARGET = ROOT/('ch006_walk_v2.blend' if V2 else 'ch006_walk.blend')
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.frame_start,s.frame_end = 1,END
s.render.fps = 24
s.render.engine = 'BLENDER_EEVEE'
s.eevee.taa_render_samples = 1
s.render.resolution_x,s.render.resolution_y = 640,360
s.render.resolution_percentage = 100
s.render.filepath = '//previews/ch006/v2/frames/f' if V2 else '//previews/ch006/frames/f'
s.render.image_settings.file_format = 'PNG'
s.view_settings.view_transform = 'Standard'
s.world = bpy.data.worlds.new('Midnight')
s.world.color = (.005,.009,.025)
cam = bpy.data.objects.new('Dolly',bpy.data.cameras.new('Lens'))
s.collection.objects.link(cam)
s.camera = cam
cam.rotation_euler.x = math.pi/2
cam.data.lens = 48
for f,y in [(1,-8.2),(133,-5.45),(END,-5.3)]:
    cam.location = (.12 if f==1 else -.23,y,.77)
    cam.keyframe_insert(data_path='location',frame=f)

# Simple luminous sets keep the contact test cheap. Fixed seams expose foot drift.
mats = {}
def panel(name,x,y,z,w,h,color,flat=False):
    if color not in mats:
        m = bpy.data.materials.new(color)
        tree = m.node_tree
        tree.nodes.clear()
        e = tree.nodes.new('ShaderNodeEmission')
        e.inputs[0].default_value = [((c/255+.055)/1.055)**2.4 for c in bytes.fromhex(color)]+[1]
        tree.links.new(e.outputs[0],tree.nodes.new('ShaderNodeOutputMaterial').inputs[0])
        mats[color] = m
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x+i*w,y+j*h if flat else y,z if flat else z+j*h)
                      for i,j in [(0,0),(1,0),(1,1),(0,1)]],[],[(0,1,2,3)])
    ob = bpy.data.objects.new(name,mesh)
    s.collection.objects.link(ob)
    mesh.materials.append(mats[color])
    return ob

panel('Sky',-12,6,-2,24,9,'243558')
rng = random.Random(6)
for i in range(15):
    x = i*.82-6
    height = rng.uniform(1.6,4)
    panel('Tower',x,5,0,.8,height,'172340')
    for j in range(6):
        panel('Window',x+.1+(j%2)*.32,4.99,height-.22-.24*(j//2),.24,.09,
              rng.choice(['354664','354664','202f50','d59f69']))
panel('Wall',-6,1.4,-1,12,2.36,'384761')
panel('Rail',-6,1.37,1.32,12,.06,'10182f')
panel('Edge',-6,1.36,1.38,12,.014,'7586a3')
panel('Skirt',-6,1.36,0,12,.23,'222f49')
for i in range(-7,8):
    panel('Seam',i*.8,1.35,.23,.012,1.09,'2a3851')
for x in (-2.42,1.35,2.9):
    panel('Pier',x,1,0,.21,4,'121b32')
    panel('Trim',x,.99,0,.03,4,'895044')
    panel('Lamp',x+.05,.98,.84,.092,1.26,'ffc897')
    panel('Core',x+.07,.97,.87,.04,1.2,'ffe6b3')
panel('Paving',-7,-4,0,14,6,'283650',True)
for i in range(-10,10):
    panel('Joint',i*32*UNIT,-3,.0004,.012,4.4,'101b33',True)
for i in range(-5,3):
    panel('Joint',-6,i*.56,.0005,12,.012,'121d38',True)
panel('Line',-6,-.52,.001,12,.033,'c78a59',True)
panel('Line',-6,-.59,.001,12,.015,'9b6547',True)
shadow = panel('Contact',-.28,-.07,.002,.56,.14,'101527',True)
root, planes = build_player(s,SOURCE,CUES)
sheet = compile_sheet(s,json.loads(SOURCE.read_text()),CUES)
meta = {p['file']:p for p in json.loads((ART/('walk_v2' if V2 else 'walk')/'motion.json').read_text())}
pos = -256
expected = {}
for f in range(1,END+1):
    if f in sheet:
        name = sheet[f]
        row = meta.get(Path(name).name)
        x = pos
        if row:
            pos += row['advance']
    expected[f] = (name,x,row)
    for ob in (root,shadow):
        ob.location.x = x*UNIT
        ob.keyframe_insert(data_path='location',index=0,frame=f)
for ob in (root,shadow):
    action = ob.animation_data.action
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation = 'CONSTANT'
for f,label in [(1,'Walk'),(97,'Brake'),(133,'Settle'),(149,'Idle')]:
    s.timeline_markers.new(label,frame=f)
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(TARGET))
bpy.ops.wm.open_mainfile(filepath=str(TARGET))
s = bpy.context.scene
root = s.objects['Hero / feet']
sprites = [o for o in s.objects if o.name.startswith('hero_')]
previous = None
for f,(name,x,row) in expected.items():
    s.frame_set(f)
    for attr in ('hide_render','hide_viewport'):
        assert [o.name for o in sprites if not getattr(o,attr)] == [Path(name).name], f
    assert abs(root.location.x/UNIT-x)<.0001
    if row:
        contact = root.location.x/UNIT+row['sole']
        if previous == row['support']:
            assert abs(contact-last)<.0001, f
        previous,last = row['support'],contact
assert pos == 0
s.frame_set(1)
print('CH-006 PASS',flush=True)
