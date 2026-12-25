"""CH-014D V5.3. Refine facial contours on a copy of V5.1. Run in background."""
import bpy
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'assets/characters/hero/ch014d/v53'
UNIT=1.73/132
# Correction for the fixed, unparented orthographic sprite cameras.
from math import radians
EXTRA=.95
TIERS={'normal':1,'close':2}
PALETTE=json.loads((ROOT/'assets/characters/hero/b3/hero.json').read_text())['palette']

def ramp(y,points):
    for (a,u),(b,v) in zip(points,points[1:]):
        if y<=b:
            return u+(v-u)*max(0,(y-a)/(b-a))
    return points[-1][1]

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'ch014d_neutral_v51.blend'))
s=bpy.context.scene
cams={key:s.objects[key] for key in ('front','3qR','right','back')}
portrait=bpy.data.collections['03 / Face - lowered gaze']

for ob in portrait.objects:
    part=ob.name.split('.')[0]
    if part not in ('Face','Jaw shadow','Lip','Lower lip'):
        continue
    ob.shape_key_add(name='Basis')
    key=ob.shape_key_add(name='Front length')
    for v in key.data:
        y=138-v.co.z/UNIT
        amount=ramp(y,[(22,0),(24,.10),(26,.31),(28,.66),(29.7,1)])
        v.co.z-=UNIT*EXTRA*amount

def choose(cam):
    # Update explicitly on export; changing Scene.camera alone may not invalidate drivers.
    s.camera=cam
    t=min(1,abs(cam.rotation_euler.z)/radians(30))
    weight=1-t*t*(3-2*t)
    for ob in portrait.objects:
        keys=ob.data.shape_keys
        if keys and 'Front length' in keys.key_blocks:
            keys.key_blocks['Front length'].value=weight
    bpy.context.view_layer.update()
    print('WEIGHT',cam.name,weight,flush=True)

choose(cams['3qR'])
s.render.filepath='//previews/ch014d/v53/manual.png'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'ch014d_neutral_v53.blend'))
for tier,k in TIERS.items():
    d=OUT/tier
    d.mkdir(exist_ok=True,parents=True)
    s.render.resolution_x,s.render.resolution_y=96*k,144*k
    clips={}
    for key,cam in cams.items():
        choose(cam)
        name=f'hero_stand_{key}_001.png'
        clips['stand_'+key]=[dict(file=name,frames=1)]
        s.render.filepath=str(d/name)
        bpy.ops.render.render(write_still=True)
    manifest=dict(canvas=[96*k,144*k],anchor=[48*k,138*k],palette=PALETTE,fps=24,clips=clips)
    (d/'hero.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')

# Temporary cameras are never written to the saved blend.
from math import sin,cos
review=ROOT/'previews/ch014d/v53'
review.mkdir(parents=True,exist_ok=True)
cam=cams['front'].copy()
s.collection.objects.link(cam)
for angle in (10,20):
    a=radians(angle)
    cam.rotation_euler.z=-a
    cam.location.xy=(-5*sin(a),-5*cos(a))
    choose(cam)
    s.render.filepath=str(review/f'yaw{angle}.png')
    bpy.ops.render.render(write_still=True)
