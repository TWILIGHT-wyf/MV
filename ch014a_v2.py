"""CH-014A: B3 proportion study. Blender -b --factory-startup -P ch014a_v2.py"""
from pathlib import Path
from math import sin,cos,pi,radians
import json
import bpy

ROOT=Path(__file__).resolve().parent
ASSET=ROOT/'assets/characters/hero'
OUT=ASSET/'ch014a/v2'
UNIT=1.73/132
VIEWS={'front':0,'3qR':30,'right':90,'back':180}
TIERS={'normal':1,'close':2}
PALETTE=json.loads((ASSET/'b3/hero.json').read_text())['palette']
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'
s.eevee.taa_render_samples=1
s.render.film_transparent=True
s.render.dither_intensity=0
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.color_depth='8'
s.render.fps=24
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Night')
s.world.color=(.04,.06,.09)
mats=[]
for i,h in enumerate(PALETTE):
    m=bpy.data.materials.new(f'B3 {i:02} / {h}')
    rgb=[v/255 for v in bytes.fromhex(h)]
    m.diffuse_color=(*(v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4 for v in rgb),1)
    m.use_nodes=True
    t=m.node_tree
    em=t.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=m.diffuse_color
    t.links.new(em.outputs[0],t.nodes.get('Material Output').inputs[0])
    m.use_backface_culling=True
    mats.append(m)

def group(name):
    c=bpy.data.collections.new(name)
    s.collection.children.link(c)
    return c

def xyz(x,d,y):
    return (x*UNIT,-d*UNIT,(138-y)*UNIT)

suit=(1,2,3,3,4)
pants=(0,1,1,2,3)
skin=(12,13,14,15,16)
hair=(0,1,1,2,3)
linen=(22,22,23,24,25)
red=(18,19,19,20,21)

def mesh(name,verts,faces,colors,edge):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    ob=bpy.data.objects.new(name,data)
    layer.objects.link(ob)
    for i in colors:
        data.materials.append(mats[i])
    for f in data.polygons:
        n=f.normal
        light=-.62*n.x-.44*n.y+.52*n.z
        f.material_index=sum(light>v for v in (-.54,-.12,.25,.68)) if len(colors)>1 else 0
    if edge:
        data.materials.append(mats[0])
        mod=ob.modifiers.new('Ink / inverted hull','SOLIDIFY')
        mod.thickness=edge*UNIT
        mod.offset=1
        mod.use_flip_normals=True
        mod.material_offset=len(colors)
        mod.use_rim=False
    return ob

def form(name,rows,colors,edge=.58,n=16,yaw=0):
    # B3 cross sections: row from top, lateral centre, forward centre, half width/depth.
    verts=[]
    a=radians(yaw)
    for y,x,d,w,r in rows:
        for j in range(n):
            u,v=w*cos(j*2*pi/n),r*sin(j*2*pi/n)
            verts.append(xyz(x+u*cos(a)+v*sin(a),d+v*cos(a)-u*sin(a),y))
    end=len(verts)-n
    faces=[tuple(reversed(range(n))),tuple(range(end,end+n))]
    for k in range(0,end,n):
        for j in range(n):
            i=k+(j+1)%n
            faces.append((k+j,i,i+n,k+j+n))
    return mesh(name,verts,faces,colors,edge)

def patch(name,pts,col):
    # Double-sided thin fabric panels and facial marks.
    v=[xyz(*p) for p in pts]
    face=tuple(range(len(v)))
    return mesh(name,v,[face,face[::-1]],(col,),0)

layer=group('01 / Neutral lower body')
form('Pelvis',[(64,0,0,10.8,6),(72,0,0,11.7,6.25),(81,0,0,12.3,6.4),
               (85,0,0,10,5.7),(87,0,0,4,4)],pants,.35)
for sign,side in [(-1,'R'),(1,'L')]:
    # Align hips, knees and ankles on parallel axes; only vary cloth radius.
    x=sign*6.95
    rows=[(75,0,4.9,4.4),(81,0,5.5,5.15),(82.5,0,6.3,6.5),(87,0,6.55,6.6),
          (95,.25,6.15,6.2),(100,.45,5.9,5.95),(103,.5,5.8,5.9),
          (105,.5,5.75,5.85),(107,.45,5.8,5.65),(110,.1,5.8,5.9),
          (117,-.25,5.72,5.84),(124,0,5.5,5.25),(126,.15,5.85,5.75),
          (128,0,5.64,5.5),(130,0,5.7,5.5)]
    trouser=form('Trouser.'+side,[(y,x,d,w,r) for y,d,w,r in rows],pants,.44,16)
    # Sloped hem folds, independent of leg centreline.
    for v in trouser.data.vertices:
        y=138-v.co.z/UNIT
        if abs(y-126)<.01:
            v.co.z+=.17*sign*(v.co.x-x*UNIT)
    ang=6*sign
    a=radians(ang)
    def shoe(y,t,w,r):
        return y,x+t*sin(a),t*cos(a),w,r
    form('Oxford.'+side,[shoe(128,0,4.35,4.9),shoe(130,0,4.65,5.2),
        shoe(132,1,4.85,6.3),shoe(133,3.55,5.05,8.8),shoe(134,4.1,5.18,9.7),
        shoe(136.2,4.15,5.2,9.8)],(0,1,2,2,4),.35,16,ang)
    form('Sole.'+side,[shoe(136,4.15,5.4,10),shoe(138,4.15,5.4,10)],(0,),0,16,ang)

layer=group('02 / Relaxed A - tailoring')
form('Jacket',[(35,0,0,6,4),(36.7,0,0,12,5),(38,0,0,15,5.6),
 (41,0,0,15.2,6.2),(46,0,.6,13.4,7.6),(51,0,.7,12.75,7.45),
 (56,0,.3,12,6.9),(61,0,0,11.85,6.6),(66,0,0,12.3,6.85),
 (73,0,0,13.85,7.6),(80,0,0,14.55,8),(82,0,0,14.55,8)],(1,2,3,4,4),.55,24)
form('Neck',[(25,0,1,4,4),(31,0,.5,3.9,3.9),(35,0,.3,4.25,4.25),(39,0,0,6,5)],skin,.23)
form('Shirt',[(36,0,4,4,1.6),(41,0,6,5.3,1.7),(48,0,7.4,4.6,1.3),
 (54,0,7.1,3.6,1.3),(62,0,6.5,3,.9)],linen,0)
for sign,side in [(-1,'R'),(1,'L')]:
    def panel(name,pts,c):
        patch(name+'.'+side,[(sign*x,d,y) for x,d,y in pts],c)
    panel('Lapel',[(5,6.3,36),(9.7,6.4,42),(8,7,44),(10,7,46),(1.4,8,65),(4,9,48)],3 if sign<0 else 2)
    panel('Lapel piping',[(10,7.2,46),(9.2,7.4,46),(1.2,8.8,65),(2,8.8,65)],1)
    panel('Collar',[(4,5,34),(0,8,39),(4.3,9,43),(5.8,7,37)],25)
    panel('Pocket',[(11,4.8,68),(5,7.2,67),(5,7.2,69),(11,4.8,70)],2)
    panel('Welt',[(11,5,68),(5,7.4,67),(5,7.4,67.7),(11,5,68.7)],0)
    panel('Notch',[(9.7,6.6,42),(7,7.7,44),(8.5,7.7,44.4)],1)
    panel('Back vent',[(0,-7.7,71),(.85,-7.7,82),(0,-7.7,82)],1)
    # Separate hands and cuffs. Keep sleeves clear of torso for subsequent weighting.
    def limb(name,rows,cols,edge=.45):
        return form(name+'.'+side,[(y,sign*x,d,w,r) for y,x,d,w,r in rows],cols,edge,14)
    limb('Sleeve',[(37.7,14,0,1.9,2.7),(39,15,0,3.6,4.15),(42,16,0,4.4,5.3),
      (48,18.35,0,4.65,5.05),(54,20.5,0,4.55,4.8),(56,21.3,0,4.85,5.1),
      (58,22,0,4.35,4.5),(60,22.75,.25,4.55,4.8),(62,23.5,.45,4.9,5),
      (66,25,1,4.3,4.6),(72,27.2,1.5,3.75,4.1),(75,28.3,1.8,3.6,3.9)],suit)
    limb('Cuff',[(74,28,1.7,3.15,3.55),(76.5,28.7,1.9,3,3.4)],linen,.25)
    limb('Hand',[(76,28.7,1.9,1.9,2.45),(79,29.6,2.1,2.25,3),
      (82,30.5,2.5,2.3,3.1),(85,31,2.95,1.75,2.55),(86,31,3.35,1.1,1.15)],skin,.32)
    for j in range(3):
        x=29.9+j*1.18
        limb('Finger'+str(j),[(84,x,4-j,.75,1.35),(86+j%2,x+.3,4.2-j,.66,1),
              (88+j%2,x+.15,4.6-j,.4,.6)],skin,.11)
    limb('Thumb',[(78,29.4,3.6,1,1),(80,28.7,5.2,1.1,1.2),(83,28.4,6,.65,.7)],skin,.18)
form('Tie',[(38,0,8,2,1),(41,0,8.75,1.3,1),(48,0,9,1.6,.72),(54,0,8.75,1.75,.72),(60,0,8.2,2,1),(64,0,8,.3,.3)],red,.22,8)
patch('Opening',[(0,7.9,63),(.4,8.3,63),(2.8,8.3,82),(-2.8,8.3,82)],0)
patch('Back seam',[(-.3,-7.6,37),(.3,-7.6,37),(.3,-7.6,81),(-.3,-7.6,81)],2)
for y in [65,73]:
    form('Button',[(y,-2,7.7,.55,.55),(y+1,-2,7.7,.92,.92),(y+2,-2,7.7,.5,.5)],pants,0,8)
layer=group('03 / Head proxy')
form('Face',[(9,1,1,5,5),(14,1,1,10,9),(20,1,1,10,9.4),
 (24,1,2,9,8.5),(28,1,4,6,6),(30,1,6,2,3)],skin,.36,24)
for side in [-1,1]:
    def mark(name,x1,x2,y,h,c,d=10.7):
        patch(name+str(side),[(1+side*x,d-.047*x*x,z) for x,z in
             [(x1,y),(x2,y-.35),(x2,y+h),(x1,y+h)]],c)
    mark('Brow',2,7,17,.7,12)
    mark('Lid',1.8,7,20,1,0)
    mark('Iris',3.2,5,21,1,1)
    mark('Shadow',2.4,6,22.4,.55,14)
patch('Mouth',[(-1,10.4,26),(3,10.4,26),(2,10.4,27),(0,10.4,27)],12)
form('Nose',[(21,1,10,.45,.4),(24,1,10.5,1,1.4),(24.6,1,10,.8,.6)],skin,0,8)
layer=group('04 / Hair proxy')
form('Crown',[(6.42,1,0,2,2),(7,1,0,6,6),(10,1,0,10,9.6),(14,1,0,12,11),
 (16,1,-.5,12.6,10.5)],hair,.42,24)
form('Nape',[(13,1,-4,11,7),(20,1,-6,13,7),(26,1,-6,12,6.8),
 (32,1,-6,11,6),(36,1,-6,13,4),(38,1,-6,8,2)],hair,.65)
for a in [-1,1]:
    form('Bob',[(12,1+a*9,0,2,4),(17,1+a*10,1,3,7),(23,1+a*11,0,3.3,6),
      (27,1+a*12,-1,3,5),(29,1+a*15,-3,.6,2)],hair,.46)
    form('Lock',[(19,1+a*10,4,2,3),(26,1+a*10,3,2.2,3),
      (32,1+a*9,1,2,3),(36,1+a*11,0,.4,.5)],hair,.38)
for x,dx,end in [(0,-10,21),(3,-5,17),(5,-1,20),(8,4,23)]:
    form('Fringe',[(9,x,6,2,2),(13,x+dx*.25,9,3,2),(16,x+dx*.6,10,2,1.4),
       (end,x+dx,9,.4,.5)],hair,.2,10)

for a in [-1,1]:
    form('Flyaway',[(11,1+a*8,0,.8,1),(15,1+a*12,1,1.4,2),(21,1+a*14,0,.8,1.5),
      (24,1+a*16,-1,.22,.35)],hair,.18)
    form('Temple',[(13,1+a*8,6,1.5,1.5),(19,1+a*9,6,1.6,2),
      (24,1+a*8.3,7,.35,.65)],hair,.18)
    form('Flick',[(23,1+a*10,-5,2.5,3),(30,1+a*11,-6,2.2,3),
      (33,1+a*13,-7,1.4,1.8),(34,1+a*15,-8,.25,.4)],hair,.25)
    form('Tip',[(30,1+a*9,-3,2,3),(35,1+a*10,-3,2,1.7),
      (39,1+a*12,-5,.25,.3)],hair,.2)
# Centre the whole head block above the neck.
for c in list(s.collection.children)[2:4]:
    for ob in c.objects:
        for v in ob.data.vertices:
            v.co.x-=UNIT
layer=group('05 / Satchel proxy')
layer.hide_render=True
layer.hide_viewport=True
form('Strap',[(36,-10,0,1.5,2),(39,-11,6,1.5,2),(47,-12,9,1.4,1.3),
 (61,-15,9,1.6,1.4),(73,-18,6,1.6,1.4)],pants,.35,8)
form('Rear strap',[(36,-10,0,1.4,2),(41,-11,-6,1.4,1.6),(60,-14,-6,1.4,1.4),
 (73,-18,-5,1.5,1.5)],pants,.3,8)
def bag(y,w,r):
    return y,-18,1,w*1.13,r
form('Satchel',[bag(71,4,7),bag(74,5,10),bag(90,5.6,10),bag(92,5,9)],pants,.76,8)
form('Flap',[bag(72,5,9),bag(74,5.8,10.7),bag(81,5.8,10.7)],(0,1,2,2,3),.4,8)
form('Charm',[(80,-19,12,.5,.6),(84,-19,12,1.9,1),(87,-19,12,.3,.5)],linen,.33,8)
for z in [-3,5]:
    form('Buckle',[(80,-24.3,z,1,1.2),(82,-24.3,z,1,1.2)],(26,27,27,28,28),0,6)
layer=group('06 / Fixed views')
cams={}
for key,deg in VIEWS.items():
    a=radians(deg)
    data=bpy.data.cameras.new(key)
    data.type='ORTHO'
    data.ortho_scale=144*UNIT
    cam=bpy.data.objects.new(key,data)
    layer.objects.link(cam)
    cam.location=(-5*sin(a),-5*cos(a),66*UNIT)
    cam.rotation_euler=(pi/2,0,-a)
    cams[key]=cam
s.camera=cams['front']
s.render.resolution_x,s.render.resolution_y=96,144
s.render.filepath='//previews/ch014a/v2/manual.png'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active
        v.region_3d.view_perspective='CAMERA'
        v.overlay.show_overlays=False
        v.shading.color_type='MATERIAL'
        v.shading.light='FLAT'
        v.shading.show_backface_culling=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'ch014a_neutral_v2.blend'))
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
