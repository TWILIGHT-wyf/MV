"""CH-014D V5.2. Refine facial contours on a copy of V5.1. Run in background."""
import bpy
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'assets/characters/hero/ch014d/v52'
UNIT=1.73/132
# Scale only the lower facial rings. Preserve brow and cranial width.
WIDTH=[(17,1),(20,.975),(22,.94),(24,.902),(26,.89),(28,.94),(29.7,1.08)]
LENGTH=[(21,0),(24,.13),(26,.38),(28,.53),(29.7,.65)]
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
    for v in ob.data.vertices:
        x,d,z=v.co/UNIT
        y=138-z
        w=ramp(y,WIDTH)
        dy=ramp(y,LENGTH)
        if part=='Ear':
            x*=.958
            dy=0
        elif part in ('Face','Jaw shadow'):
            x*=w
            d+=ramp(y,[(24,0),(27,.15),(29.7,.32)])
        elif part in ('Lip','Lower lip'):
            d+=.12
            x*=1.06
            dy+=(26.65-y)*.18-.21
        elif part=='Nose':
            d+=max(0,-d-10.65)*.17
        else:
            x*=w
            if part=='Under eye':
                # Short warm accent under the iris.
                x*=.94
                dy+=.08
        v.co=(x*UNIT,d*UNIT,(138-y-dy)*UNIT)
    ob.data.update()

s.render.filepath='//previews/ch014d/v52/manual.png'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'ch014d_neutral_v52.blend'))
for tier,k in TIERS.items():
    d=OUT/tier
    d.mkdir(exist_ok=True,parents=True)
    s.render.resolution_x,s.render.resolution_y=96*k,144*k
    clips={}
    for key,cam in cams.items():
        s.camera=cam
        name=f'hero_stand_{key}_001.png'
        clips['stand_'+key]=[dict(file=name,frames=1)]
        s.render.filepath=str(d/name)
        bpy.ops.render.render(write_still=True)
    manifest=dict(canvas=[96*k,144*k],anchor=[48*k,138*k],palette=PALETTE,fps=24,clips=clips)
    (d/'hero.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
