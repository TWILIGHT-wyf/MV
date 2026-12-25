"""CH-014D V5.1. Fit a copy of the neutral V5 garment. Run in background."""
import bpy
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'assets/characters/hero/ch014d/v51'
UNIT=1.73/132
SHOULDER=.92
WAIST=.92
SLEEVE=.88
NECK=.90
DROP=1.35
TIERS={'normal':1,'close':2}
PALETTE=json.loads((ROOT/'assets/characters/hero/b3/hero.json').read_text())['palette']

def ramp(y,points):
    for (a,u),(b,v) in zip(points,points[1:]):
        if y<=b:
            return u+(v-u)*max(0,(y-a)/(b-a))
    return points[-1][1]

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'ch014d_neutral_v5.blend'))
s=bpy.context.scene
cams={key:s.objects[key] for key in ('front','3qR','right','back')}
tailoring=bpy.data.collections['02 / Relaxed A - tailoring']
for ob in tailoring.objects:
    name=ob.name
    if name.startswith(('Hand','Finger','Thumb','Cuff','Silk tie','Tie knot')):
        continue
    for v in ob.data.vertices:
        x,d,z=v.co/UNIT
        y=138-z
        side=-1 if x<0 else 1
        if name in ('Neck','Chin shadow'):
            scale=ramp(y,[(26,1),(30,NECK),(35,NECK),(39,1)])
            x*=scale
            d*=scale
        elif name.startswith(('Sleeve','Elbow fold')):
            # Taper about the sleeve axis, returning to the original wrist position.
            axis=ramp(y,[(37.9,14.6),(39,15.3),(42,16),(58,22),(75,28.3)])
            shift=ramp(y,[(38,14.6*(1-SHOULDER)),(49,1),(61,.55),(74,0)])
            scale=ramp(y,[(38,SLEEVE),(56,SLEEVE),(65,.91),(74,1)])
            x=side*(axis-shift+(abs(x)-axis)*scale)
            d*=scale
            y+=DROP*ramp(y,[(38,1),(44,.6),(54,0)])
        else:
            # Blend to the original hip width before the hem clears the trousers.
            scale=ramp(y,[(34,1),(38,SHOULDER),(43,SHOULDER),(50,.95),
                          (60,WAIST),(65,WAIST),(73,.98),(79,1)])
            outer=ramp(abs(x),[(4,0),(11,1)])
            y+=DROP*outer*ramp(y,[(38,1),(45,.45),(52,0)])
            x*=1+(scale-1)*(.55+.45*outer)
            d*=ramp(y,[(36,1),(46,.965),(60,.96),(74,1)])
        v.co=(x*UNIT,d*UNIT,(138-y)*UNIT)
    ob.data.update()

s.render.filepath='//previews/ch014d/v51/manual.png'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'ch014d_neutral_v51.blend'))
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
