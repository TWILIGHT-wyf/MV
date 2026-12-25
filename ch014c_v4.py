"""CH-014C: layered shoulder-length hair. Blender -b --factory-startup -P ch014c_v4.py"""
from pathlib import Path
from math import sin,cos,pi,radians
import json
import bpy

ROOT=Path(__file__).resolve().parent
ASSET=ROOT/'assets/characters/hero'
OUT=ASSET/'ch014c/v4'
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
hair=(0,0,1,1,2)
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
    # Tapered cloth folds rather than bending the underlying leg.
    for y,d in [(101,6.3),(124,5.35)]:
        patch('Fold.'+side,[(x-4*sign,d-1,y+2),(x,d+.24,y),(x+3*sign,d-.55,y-3),(x,d+.3,y+1)],1)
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
form('Neck',[(25,0,1,4,4),(31,0,.5,3.9,3.9),(35,0,.3,4.25,4.25),(39,0,0,6,5)],(12,13,14,15,15),.23)
form("Chin shadow",[(26,0,1,4.2,4),(30,0,.65,4.05,4.05),(32,0,.5,3.95,3.96)],(12,12,13,13,14),0)
form('Shirt',[(36,0,4,4,1.6),(41,0,6,5.3,1.7),(48,0,7.4,4.6,1.3),
 (54,0,7.1,3.6,1.3),(62,0,6.5,3,.9)],linen,0)
for sign,side in [(-1,'R'),(1,'L')]:
    def panel(name,pts,c):
        patch(name+'.'+side,[(sign*x,d,y) for x,d,y in pts],c)
    panel('Lapel',[(5,6.3,36),(9.7,6.4,42),(8,7,44),(10,7,46),(1.4,8,65),(4,9,48)],3 if sign<0 else 2)
    panel('Lapel piping',[(10,7.2,46),(9.2,7.4,46),(1.2,8.8,65),(2,8.8,65)],1)
    panel('Collar',[(4,5,34.6),(0,8,39),(4.3,9,43),(5.8,7,37)],25)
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
    panel('Elbow fold',[(18.7,4,56),(21.3,5.2,57),(25,3.3,55.8),(21.5,5.2,58.2)],2)
    panel('Sleeve fold',[(20.1,4,61),(23.6,5.6,60),(26,4.5,59.3),(23.4,5.8,61.5)],2)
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
for sign in (-1,1):
    for i in range(2):
        y=69.5+i*2.7
        x=sign*(28.3+i)
        form('Cuff button',[(y,x,5,.52,.6),(y+1.3,x,5,.62,.7)],pants,0,8)
layer=group('03 / Face - lowered gaze')
# Shared ellipses keep the eyelid strips seated on the cheek in profile.
profile=[(9,1,1,5,5),(14,1,1,10,9),(17,1,1,10.15,9.55),
 (20,1,1,10,9.35),(22,1,1.4,9.7,9.1),(24,1,2,8.95,8.6),
 (26,1,3,7.45,7.45),(28,1,4.5,4.9,5.55),(29.7,1,6.4,1.95,2.55)]
form('Face',profile,(12,13,15,15,16),.28,32)

def surface(x,y):
    for r,t in zip(profile,profile[1:]):
        if r[0]<=y<=t[0]:
            u=(y-r[0])/(t[0]-r[0])
            d,w,h=[a+u*(b-a) for a,b in zip(r[2:],t[2:])]
            return d+h*max(0,1-(x/w)**2)**.5
    raise ValueError(y)

def stroke(name,side,cols,color,offset):
    verts=[]
    faces=[]
    for j,(x,y,h) in enumerate(cols):
        for z in (y,y+h):
            verts.append(xyz(1+side*x,surface(x,z)+offset,z))
        if j:
            i=j*2
            q=(i-2,i-1,i+1,i)
            faces.extend([q,q[::-1]])
    mesh(name,verts,faces,(color,),0)

for a in [-1,1]:
    stroke('Brow',a,[(1.6,17.5,.65),(3.6,17,.9),(5.6,16.85,.8),(8,17.4,.2)],12,.24)
    stroke('Socket',a,[(1.5,19.1,1),(4,18.65,1.6),(6,18.6,1.5),(7.7,19,.8)],14,.24)
    stroke('Sclera',a,[(1.8,20,.5),(3,20,1.05),(5,20,1.2),(6.8,19.9,.6)],25,.29)
    stroke('Iris',a,[(3.15,20,1.65),(4.5,20,1.85),(5.75,20,1.6)],1,.41)
    stroke('Upper lid',a,[(1.45,20.05,.45),(3.3,19.55,.95),(5,19.45,1),
                            (6.75,19.4,1),(8,18.9,.4)],0,.54)
    stroke('Under eye',a,[(2,22.1,.18),(4,22.1,.62),(6,21.95,.52),(7,21.45,.16)],14,.24)
    stroke('Jaw shadow',a,[(.1,29.25,.4),(2.8,28.8,.55),(5.1,27.55,.64),
             (7,26,.48),(8.5,24.25,.35)],13,.21)
    form('Ear',[(20,1+a*9.6,1,1,.8),(21,1+a*10,1.7,1.6,1.3),
                (24.5,1+a*9,2.1,.85,.85)],skin,.24)
stroke('Lip',1,[(-2.1,26.65,.32),(-.65,26.1,.82),(.55,26.17,.86),(2,26.65,.32)],12,.3)
stroke('Lower lip',1,[(-1,27,.52),(.1,27,.7),(1.3,27,.35)],14,.25)
form('Nose',[(20.6,1,10,.35,.45),(23.55,1,10.7,.84,1.65),
            (24.35,1,10.4,.75,.65)],(12,14,15,16,17),0,10)
layer=group('04 / Hair - side part and layered ends')
# Off-centre part, exposed temples and a narrower underlayer at the neck.
ink=(0,0,0,1,1)
silk=(0,1,1,2,3)
form('Crown',[(6.34,.55,-.9,2,3),(7,.25,-.55,5.7,6.15),
 (9,.3,-.5,9,8.65),(12,.5,-.6,11.15,10.3),
 (14.6,.7,-1,12.05,10.7),(16.6,1,-2.35,12,9.7)],hair,.33,28)
form('Underlayer',[(11,1,-4,9,6),(16,1,-5,12,7.3),(21,1,-6,12,6.4),
 (26,1,-6.4,10.3,5.4),(30,1,-6,8.7,4.6),(35,1,-5,6.2,3.3),
 (37,1,-4,4.9,1.9)],ink,.32,24)

def lock(name,points,colors=hair):
    # Tapered elliptical sections (x, depth, row, radius, optional depth radius).
    rows=[(p[2],1+p[0],p[1],p[3],p[4] if len(p)>4 else p[3]*.8)
          for p in points]
    form(name,rows,colors,0,10)

lock('Part / sweep',[(2,4,7,.7),(-1,7.4,9,3.6,2.4),(-4,8.7,12,4.3,2.6),
 (-7,8,15,3.15,2.8),(-9,5.9,18,2,2),(-12,4,20.6,.18)],ink)
lock('Part / fall',[(3,4,7,.7),(5,7,9,2.3),(7,8,12,2.5),(8.9,7.5,17,1.65),
 (9.55,6.5,21,1.05),(8.7,6.1,25,.14)],hair)
lock('Fringe / temple',[(-.1,8,10,1.7),(-4,10,13,2),(-6.9,8.45,17,1.35),
 (-8.4,6.95,20,.75),(-10.3,5.6,22.35,.14)],hair)
lock('Fringe / slant',[(2.6,8,9,1.25),(.45,10.65,12,1.55),(-2.7,10.95,15,1.12),
 (-5.9,9.6,18.6,.57),(-7.5,8.1,22,.15)],ink)
lock('Fringe / split',[(2.6,8.5,10,1.3),(2,10.6,13,1.1),(.7,11,16,.6),
 (-.8,11.1,18.7,.13)],hair)
lock('Fringe / bridge',[(3,7,8,1),(4.25,10,12,1.45),(4.15,11,15,1.13),
 (3.3,11,18,.85),(1.1,11.35,21.45,.1)],ink)
lock('Fringe / short',[(5,8,10,1.35),(6,9.8,13,1.3),(6.6,9.4,17,.63),
 (6.3,9.3,19,.11)],silk)

for a in (-1,1):
    def strand(name,points,colors=hair):
        lock(name+('.R' if a<0 else '.L'),[(a*p[0],*p[1:]) for p in points],colors)
    # The upper mass curves back above the ear. Leave a skin gap below it.
    strand('Canopy',[(6,1,9,2),(9,1,12,3.75,6),(11,0,16,2.75,6.6),
      (12,-2,19,2.5,5),(13,-5,22,.9,3),(15,-8,23,.1)],hair)
    strand('Temple curl',[(8,6,13,1.2),(9,5.5,17,1.3),(8.5,5.4,20,.65),
      (7.9,5.85,23,.43),(8.2,5.7,25,.16)],ink)
    strand('Cheek',[(9,4,18,.55),(9,4.4,22,.48),(8.55,4.6,26,.36),
      (7.3,4.6,28,.1)],ink)
    strand('Side veil',[(10,-2,17,2.5,4),(11.1,-2.6,21,2.3,3.55),
      (10.4,-2,25,2.3,3.4),(9,-1.6,29,1.6,2.7),(10.1,-.5,32,.85,1.4),
      (12.2,1,33,.1)],ink)
    strand('Outer flick',[(11,-5,18,1.5),(12.2,-6,23,1.8,3),(13.25,-7,26,1.2,2.5),
      (15,-8,27.5,.82),(15.8,-8.2,28.7+a*.25,.23)],hair)
    strand('Under ear',[(8,-1,22,1.85),(8.4,0,26,1.9,2.3),(7,1,30,1.55),
      (7.6,1.7,33,.82),(9.45,2.6,34.6,.14)],hair)
    strand('Neck wisp',[(7,0,25,.75),(6.5,2.3,28,.53),(6.4,3,32,.32),
      (5.6,3.6,34,.08)],ink)
    strand('Back layer',[(6,-6,11,2.6),(9.5,-7.4,17,2.9,4),(10.8,-7.6,22,2.55,3.3),
      (10.4,-8,27,2.1,3),(11.5,-9.7,30,1.45,2.3),(14,-12,31.7,.13)],hair)
    strand('Nape',[(6,-8,21,3,4),(7.6,-7.8,26,2.8,4.4),(7.5,-6,31,2.35,3.4),
      (8.6,-5,35,1.45,2.3),(11.45,-4,37.5,.14)],ink)
    strand('Collar',[(5,-4,27,1.85),(5.7,-2.9,32,1.7),(6.3,-1,36,1.15),
      (8,.3,39+a,.16)],hair)
    strand('Loose end',[(10,-6,25,1.4),(11,-5,28,1),(11.75,-4,31,.55),
      (13.2,-3,32.7,.14)],silk)
    strand('Flyaway',[(9,0,11,.3),(12.25,1,13,.47),(14,2,16,.36),
      (14.3,2,19,.62),(13.85,2,20.7,.21)],hair)
    # Soft curls clear the collar before turning away from the neck.
    strand('Collar fan',[(8,-6,25,2.1,3),(9.3,-6.5,29,2.1,2.8),
      (9.9,-7.6,32,1.62,2),(11.8,-9.8,34.6,.96,1.6),(14.2,-12,35.5+a*.5,.15)],hair)
    strand('Long wisp',[(10,-3,27,1.1),(11.6,-4,30,1.1),
      (11.6,-5,34,.68),(10.6,-5.5,36.8,.15)],silk)
    strand('Shoulder curl',[(6,-6,29,2.4),(7.8,-7.3,33,2.4,3.5),
      (8.4,-8,35.5,1.6,3),(10.8,-9.3,37.1,1,1.5),(12.7,-10,37.4,.14)],hair)
    strand('Outer ribbon',[(11,-2,17,1.2,2.1),(12,-3,21,1.65,3.3),
      (12.5,-5,24,1.45,3),(12,-6,27,.95,2.2),(10.5,-5,29,.2)],hair)
    strand('Sideburn',[(9.4,3.5,18,1.2),(10.1,4.3,21,.84),
      (9.7,4.75,23.8,.66),(9.35,4.3,26.4,.17)],ink)
    strand('Ear sweep',[(8,4,15,1.5),(10,4.3,18,1.15,1.8),
      (11.2,3.1,20,1.32,2.1),(11.15,2.8,22.5,.29)],ink)
    strand('Loose arc',[(10,1,14,.3),(13,2,16,.65),(14.65,3,19,.66),
      (15,3.5,21,.54),(14.6,4,22,.24)],silk)
    strand('Back light',[(1,-11.6,14,.15),(4,-12,18,.85),(6,-11.85,22,.61),
      (7,-11.6,25,.12)],(1,1,1,2,2))
    strand('Side light',[(7,4,10,.25),(10,5,12,.86),(12.5,3.65,15,.65),
      (13.25,1,17,.14)],silk)
# Light broken into tapered shapes, following the sweep across the part.
for j in range(3):
    lock('Sweep light',[(.6-j*2,9.1,9+j,.12),(-1.4-j*2,10.2,10.7+j,.84),
          (-3.8-j*2,11-j*.48,12.2+j,.51),(-5.5-j*2,10.7-j,13.8+j,.11)],silk)
lock('Ear strand',[(-8,5,15,1.2),(-10,4,18,1.1),(-11.7,2.65,20,.75),
     (-12.3,1,22,.29),(-12.8,0,23,.12)],ink)
# Larger, broken reflections at the part and on the rear waves.
lock('Swept plane',[(1,9.7,8.8,.24),(-1,10.2,10,1.14),(-4,11.1,12.6,1.18),
    (-8.7,9.9,15.4,.14)],(1,1,2,3,3))
lock('Temple sheen',[(-6.3,8.9,12.5,.18),(-9.5,8.8,15.4,.9),
    (-11.4,6,18,.13)],(1,2,2,3,3))
lock('Rear sweep',[(2,-9.6,10,.1),(-2,-11.8,14,1.7),(-6,-12.1,18,1.35),
    (-9,-11.35,22,.45),(-10,-11,24,.12)],(1,1,2,2,3))
lock('Rear lock',[(-3,-10,23,1.5,2.8),(-4,-10,29,1.95,2.15),(-2,-9,33,1.1),
    (1,-8.6,36,.18)],(1,1,1,2,2))
lock('Jaw line',[(-8,5,19,.58),(-8,5.7,22,.64),(-8.2,5.5,25,.54),
    (-7.4,5,28,.42),(-6,4.7,29.2,.11)],ink)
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
s.render.filepath='//previews/ch014c/v4/manual.png'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active
        v.region_3d.view_perspective='CAMERA'
        v.overlay.show_overlays=False
        v.shading.color_type='MATERIAL'
        v.shading.light='FLAT'
        v.shading.show_backface_culling=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'ch014c_neutral_v4.blend'))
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
