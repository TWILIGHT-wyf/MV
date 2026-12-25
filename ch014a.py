"""CH-014A: B3 proportion study. Blender -b --factory-startup -P ch014a.py"""
from pathlib import Path
from math import sin,cos,pi,radians
import json
import bpy

ROOT=Path(__file__).resolve().parent
ASSET=ROOT/'assets/characters/hero'
OUT=ASSET/'ch014a'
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

layer=group('01 / Stance')
form('Pelvis',[(65,3,0,10,6),(73,3,0,12,7),(83,3,0,11,6),(88,3,0,7,5)],pants)
for side,x,ankle,depth,ang in [('R',-2,-14,1,-76),('L',11,11,-1,18)]:
    knee=(x+ankle)*.5
    bend=1 if side=='R' else 0
    form('Trouser.'+side,[(76,x,0,5.7,6),(84,x,0,6.6,6.4),(94,knee+1.8,1,6.4,6),
        (105,knee,depth+bend,6,5.9),(109,knee-.5*bend,depth,5.6,5.3),
        (120,ankle+1.4*bend,depth-.4,5.9,5.5),(124,ankle+.5,depth,5.6,5.4),
        (127,ankle,depth,6.3,5.9),(130,ankle,depth,5.8,5.4)],pants,.72,12)
    a=radians(ang)
    def shoe(y,t,w,r):
        return y,ankle+t*sin(a),depth+t*cos(a),w,r
    form('Oxford.'+side,[shoe(128,0,4.4,5),shoe(132,1,5,6),shoe(134,4,5.1,9),
        shoe(135.8,5,5.3,10.2)],(0,1,2,2,4),.52,16,ang)
    form('Sole.'+side,[shoe(135.7,5,5.4,10.3),shoe(138,5,5.4,10.3)],(0,),0,16,ang)

layer=group('02 / Torso and sleeves')
form('Jacket',[(35,1,0,6,4),(37,1,0,12,5.4),(40,1,0,14,6),
 (47,1,.6,13,7.7),(52,1,.6,12.7,7.6),(60,2,0,12,6.6),
 (67,3.6,0,12.5,6.7),(78,4,0,14,7.6),(82,4,0,14,7.5)],suit,.8)
form('Neck',[(25,1,1,4,4),(34,1,.7,4.4,4),(39,1,0,6,5)],skin,.25)
patch('Shirt',[(-6,6,36),(6,6,37),(6,9,53),(3,9,65),(-4,9,51)],24)
for sign in [-1,1]:
    def panel(name,pts,c):
        patch(name+str(sign),[(1+sign*x,d,y) for x,d,y in pts],c)
    panel('Lapel',[(6,7,36),(10,7,42),(8,8,44),(10,8,46),(2,9,64),(5,9,48)],4 if sign<0 else 2)
    panel('Collar',[(4,6,34),(0,9,39),(4,10,43),(6,8,37)],25)
form('Tie',[(38,1,9,2,1),(41,1,9.6,1.3,1),(60,2,9.5,2,1),(65,2,9,0.3,.3)],red,.26,6)
for side,rows in [('R',[(38,-12,0,2,2),(40,-13,0,4.4,5),(51,-15,1,4.6,5),
 (58,-17,3,5.3,5.4),(64,-17,5,5,5),(66,-16,5,3,4)]),
 ('L',[(39,14,0,2,2),(41,15,0,4,5),(52,16,0,4.6,5),(60,18,1,5,5),
 (65,18,3,5,5),(68,17,4,4,4)])]:
    form('Upper sleeve.'+side,rows,suit,.58,12)
form('Forearm.R',[(51,-12,11,3,3),(54,-13,11,4.5,4),(59,-16,10,5.1,4.8),
 (63,-17,7,5,5),(66,-17,5,3.5,4)],suit)
form('Forearm.L',[(58,18,2,4,4),(62,18,5,5.3,5),(66,16,7,4.8,4),(69,15,7,3.6,3)],suit)
form('Cuff.R',[(49,-12,11,3,3),(53,-12,11,3.6,3.3)],linen,.26)
form('Grip.R',[(43,-11,11,2,2),(45,-11,11,3.2,3.3),(49,-12,11,3,3),(52,-12,11,2.4,2)],skin,.38)
form('Cuff.L',[(66,15,8,3.6,3),(69,14,8,3,3)],linen,.24)
form('Pocket.L',[(69,14,8,2.6,2),(73,13,6,2,1)],skin,.35)

# Jacket opening, overlapping edges and pocket line follow the pose.
patch('Opening',[(2,8,63),(3,8,63),(7,8,82),(-.3,8,82)],0)
patch('Facing',[(2,8.2,64),(3,8.2,68),(2,8.2,82),(-1,8.2,82)],2)
patch('Welt',[(-10,5.4,67),(-3,7.3,67),(-3,7.3,69),(-10,5.4,69)],1)
form('Button',[ (68,0,8.4,.6,.6),(69,0,8.4,.9,.9),(70,0,8.4,.5,.5)],pants,0,8)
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
form('Nape',[(13,1,-4,11,7),(20,1,-6,13,7),(26,0,-6,12,6.8),
 (32,0,-6,11,6),(36,0,-6,13,4),(38,0,-6,8,2)],hair,.65)
for a in [-1,1]:
    form('Bob',[(12,1+a*9,0,2,4),(17,1+a*10,1,3,7),(23,1+a*11,0,3.3,6),
      (27,1+a*12,-1,3,5),(29,1+a*15,-3,.6,2)],hair,.46)
    form('Lock',[(19,1+a*10,4,2,3),(26,1+a*10,3,2.2,3),
      (32,1+a*9,1,2,3),(36,1+a*11,0,.4,.5)],hair,.38)
for x,dx,end in [(0,-10,21),(4,-3,18),(6,1,20),(8,4,22)]:
    form('Fringe',[(9,x,6,2,2),(13,x+dx*.25,9,3,2),(16,x+dx*.6,10,2,1.4),
       (end,x+dx,9,.4,.5)],hair,.2,10)

layer=group('05 / Satchel proxy')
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
s.camera=cams['3qR']
s.render.resolution_x,s.render.resolution_y=96,144
s.render.filepath='//previews/ch014a/manual.png'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        v=area.spaces.active
        v.region_3d.view_perspective='CAMERA'
        v.overlay.show_overlays=False
        v.shading.color_type='MATERIAL'
        v.shading.light='FLAT'
        v.shading.show_backface_culling=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'ch014a_base.blend'))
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
