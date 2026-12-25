"""CH-014D: open vintage suit. Blender -b --factory-startup -P ch014d_v5.py"""
from pathlib import Path
from math import sin,cos,pi,radians
import json
import bpy

ROOT=Path(__file__).resolve().parent
ASSET=ROOT/'assets/characters/hero'
OUT=ASSET/'ch014d/v5'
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
          (117,-.25,5.72,5.84),(123,0,5.78,5.6),(125,0,5.5,5.25),(126,.15,6.02,5.95),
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
    patch('Ankle crease.'+side,[(x-4.5*sign,4,127.5),(x,6.3,123),
        (x+4*sign,4.5,120),(x+.5*sign,6.4,125)],0)
    patch('Press.'+side,[(x-3.4*sign,5.8,83),(x-1*sign,6.95,85),
        (x+1.3*sign,6.55,97),(x-.8*sign,6.7,92)],1)
    ang=6*sign
    a=radians(ang)
    def shoe(y,t,w,r):
        return y,x+t*sin(a),t*cos(a),w,r
    form('Oxford.'+side,[shoe(128,0,4.35,4.9),shoe(130,0,4.65,5.2),
        shoe(132,1,4.85,6.3),shoe(133,3.55,5.05,8.8),shoe(134,4.1,5.18,9.7),
        shoe(136.2,4.15,5.2,9.8)],(0,1,2,2,4),.35,16,ang)
    form('Sole.'+side,[shoe(136,4.15,5.4,10),shoe(138,4.15,5.4,10)],(0,),0,16,ang)

layer=group('02 / Relaxed A - tailoring')
# Open jacket: row, half width, depth, front gap on each side.
# The edge follows the chest, then hangs clear of the trouser waistband.
from math import asin
cut=[(34.8,6,5,4.2),(36.4,12,6.1,5.2),(38.1,16,6.8,5.6),
     (41,16.4,7.6,5.5),(46,14.6,8.7,5.25),(51,14,8.8,4.9),
     (57,13.3,8.1,4.4),(61,13.15,7.8,4.1),(66,13.6,8.1,4.15),
     (72,14.5,8.6,4.65),(78,15,8.8,5.1),(82.5,15.25,8.8,5.45)]
steps=32
vs=[]
qs=[]
for row,(y,w,d,gap) in enumerate(cut):
    start=asin(gap/w)
    for j in range(steps+1):
        a=start+(2*pi-2*start)*j/steps
        u=sin(a)
        vs.append(xyz(w*u,d*cos(a),y+.85*abs(u) if row==0 else y))
        if row and j:
            i=len(vs)-1
            qs.append((i-1,i,i-steps-1,i-steps-2))
coat=mesh('Open blazer',vs,qs,(1,2,3,3,4),0)
coat.data.materials.append(mats[0])
lining=coat.modifiers.new('Lining','SOLIDIFY')
lining.thickness=.55*UNIT
lining.offset=-1
lining.material_offset=5
lining.material_offset_rim=5
form('Ivory blouse',[(35.5,0,0,5,5),(39,0,0,10,6.75),(46,0,.45,11.8,7.75),
     (51,0,.4,11.7,7.65),(57,0,.25,10.9,7.15),(59,0,.35,11.4,7.2),
     (61.25,0,0,10.8,6.9)],(20,22,23,24,24),.15,20)
form('Waistband',[(61,0,0,11,7.1),(64,0,0,11.2,7),(66,0,0,11.5,6.8)],pants,.22)
patch('Belt clasp',[(-1.8,7.35,61.5),(1.8,7.35,61.5),(1.8,7.35,63.4),(-1.8,7.35,63.4)],4)
patch('Fly',[(0,6.7,64),(.9,6.7,64),(.7,6.8,74),(0,6.8,75)],0)
form('Neck',[(25,0,1,4,4),(31,0,.5,3.9,3.9),(35,0,.3,4.25,4.25),(39,0,0,6,5)],(12,13,14,15,15),.23)
form("Chin shadow",[(26,0,1,4.2,4),(30,0,.65,4.05,4.05),(32,0,.5,3.95,3.96)],(12,12,13,13,14),0)
for sign,side in [(-1,'R'),(1,'L')]:
    def panel(name,pts,c):
        patch(name+'.'+side,[(sign*x,d,y) for x,d,y in pts],c)
    # Follow the jacket surface with a strip of short facets from notch to waist.
    lapel=[(35,4.85,5.7,5.45,5.5),(41,5.2,7.7,10.3,6.55),
           (43,5.1,8.2,7.45,7.7),(44.4,5,8.6,10.4,7.1),
           (48,4.7,9,9.55,7.5),(52,4.5,9,8.3,7.85),
           (57,4.2,8.4,6.2,8),(61.5,4.05,8,4.3,7.95)]
    for upper,lower in zip(lapel,lapel[1:]):
        def section(row):
            y,x,d,u,v=row
            return (x,d,y),(u,v,y),(u-.85,v+.32,y)
        a,b,c=section(upper)
        f,g,h=section(lower)
        panel('Lapel',[a,b,g,f],4 if sign<0 else 3)
        if upper[0]>=43:
            panel('Roll line',[b,c,h,g],1)
    panel('Notch',[(10.3,6.9,40.6),(7.45,8,43),(10.6,7.7,44.7),
                   (8.6,7.9,43),(10.4,7,41.6)],1)
    panel('Collar shadow',[(4.4,5.7,35),(0,8.2,39),(4.2,8,44),(5.4,7,38)],22)
    panel('Collar',[(4,5,34.6),(0,8,39),(4.3,8.4,42.6),(5.4,7,37)],25)
    panel('Facing',[(4.1,8.3,60),(4.8,8.3,61),(6.1,8.6,82.3),(5.3,8.6,82.3)],1)
    panel('Pocket',[(13,4.5,68),(6.5,7.95,68),(6.5,8.2,71),(13,4.9,71)],3)
    panel('Welt',[(13,4.6,68),(6.5,8.05,68),(6.5,8.1,69),(13,4.8,69)],0)
    panel('Pocket shadow',[(13,4.9,70.5),(6.5,8.35,70.5),(6.5,8.35,71.2),(13,4.9,71.2)],2)
    panel('Shirt tuck',[(1,7.8,59),(4.5,7.4,56),(3,7.9,59),(1,7.3,61)],23)
    panel('Trouser pleat',[(3,6.8,63),(3.7,6.9,67),(3,6.5,75),(2.7,6.7,69)],2)
    panel('Back shoulder',[(11,-4.9,41),(10,-6.65,53),(8.8,-6.7,49)],1)
    panel('Lower drape',[(13,5.3,78),(11,6.5,76),(9,7.8,71),(10,7.4,76)],2)
    panel('Shoulder seam',[(12,4.5,38),(14.4,4.6,42),(14.2,5.3,46),(13.2,5.2,42)],2)
    panel('Back drape',[(8.7,-7.1,49),(5.8,-7.8,57),(.8,-8.1,63),(4.5,-7.9,57)],1)
    panel('Vent fold',[(10,-6.55,61),(9,-7.1,69),(4.1,-8.65,78),(6,-8.45,71)],2)
    # Separate hands and cuffs. Keep sleeves clear of torso for subsequent weighting.
    def limb(name,rows,cols,edge=.45):
        return form(name+'.'+side,[(y,sign*x,d,w,r) for y,x,d,w,r in rows],cols,edge,14)
    limb('Sleeve',[(37.9,14.6,0,1.85,2.7),(39,15.3,0,4,4.8),(42,16,0,4.95,5.6),
      (48,18.35,0,5,5.45),(54,20.5,0,4.9,5.2),(56,21.3,0,5.55,5.55),
      (58,22,0,4.35,4.5),(60,22.75,.25,5.2,5.1),(62,23.5,.45,5.3,5.55),
      (65,24.65,.85,4.5,4.8),(67,25.4,1,4.95,5.1),(72,27.2,1.5,3.75,4.1),(75,28.3,1.8,3.6,3.9)],suit)
    panel('Elbow fold',[(17.1,3.6,55.8),(20.8,5.75,56.5),(24.8,4.2,54),(21.4,5.7,58.2)],1)
    panel('Sleeve fold',[(19.7,4.8,62.5),(23.6,6.05,59),(26,4.5,58.6),(23.4,6.2,60.8)],1)
    limb('Cuff',[(74,28,1.7,3.15,3.55),(76.5,28.7,1.9,3,3.4)],linen,.25)
    limb('Hand',[(76,28.7,1.9,1.9,2.45),(79,29.6,2.1,2.25,3),
      (82,30.5,2.5,2.3,3.1),(85,31,2.95,1.75,2.55),(86,31,3.35,1.1,1.15)],skin,.32)
    for j in range(3):
        x=29.9+j*1.18
        limb('Finger'+str(j),[(84,x,4-j,.75,1.35),(86+j%2,x+.3,4.2-j,.66,1),
              (88+j%2,x+.15,4.6-j,.4,.6)],skin,.11)
    limb('Thumb',[(78,29.4,3.6,1,1),(80,28.7,5.2,1.1,1.2),(83,28.4,6,.65,.7)],skin,.18)
form('Tie knot',[(38,0,8.55,2,1),(39.7,0,8.7,2.15,1.1),(41.3,0,8.65,1.2,.84)],red,.23,8)
form('Silk tie',[(41,0,8.6,1.25,.65),(48,0,9,1.36,.75),(54,0,8.7,1.5,.7),
     (59,.2,8.4,1.85,.75),(62.2,.2,8.3,1.9,.6),(64,.2,8.1,.2,.2)],(18,19,19,19,20),.2,8)
for top,bottom in zip(cut,cut[1:]):
    y,_,d,_=top
    t,_,e,_=bottom
    patch('Back seam',[(-.4,-d-.1,y),(.4,-d-.1,y),(.4,-e-.1,t),(-.4,-e-.1,t)],1)
for y in (61,69):
    form('Button',[(y,-5.85,7.65,.68,.68),(y+1,-5.85,7.65,1,1),
         (y+2,-5.85,7.65,.62,.65)],pants,.14,8)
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
s.render.filepath='//previews/ch014d/v5/manual.png'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active
        v.region_3d.view_perspective='CAMERA'
        v.overlay.show_overlays=False
        v.shading.color_type='MATERIAL'
        v.shading.light='FLAT'
        v.shading.show_backface_culling=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'ch014d_neutral_v5.blend'))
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
