"""CH-006 V3: native planar armature, no drivers or handlers. Run in Blender."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from assets.characters.hero.b3 import build_cel as art

V4 = '--v4' in sys.argv
VERSION = 'v4' if V4 else 'v3'
UNIT = 1.73/132
OUTPUT = ROOT/f'ch006_walk_{VERSION}.blend'
PREVIEW = ROOT/f'previews/ch006/{VERSION}'
STEPS = [1,17,33,49,65,81,97,113,133]
SIDES = ('far','near')
# Preserve the original camera, markers, set and colour management.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'ch006_walk_v2.blend'))
s = bpy.context.scene
old = s.objects['Hero / feet']
for ob in [*old.children,old]:
    bpy.data.objects.remove(ob,do_unlink=True)
shadow = s.objects['Contact']
shadow.animation_data_clear()
s.render.filepath = f'//previews/ch006/{VERSION}/frames/f'
rig = bpy.data.objects.new('B3 | walking rig',bpy.data.armatures.new('B3 planar skeleton'))
s.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
rig.rotation_euler.x = math.pi/2
rig.scale = (UNIT,)*3
rig.data.display_type = 'STICK'
rig.show_in_front = True
bpy.ops.object.mode_set(mode='EDIT')


def bone(name,start,end,parent=None,connected=False):
    b = rig.data.edit_bones.new(name)
    b.head = (*start,0)
    b.tail = (*end,0)
    if parent:
        b.parent = rig.data.edit_bones[parent]
        b.use_connect = connected
    return b


bone('Pelvis',(0,63),(0,72))
bone('Spine',(0,72),(0,102),'Pelvis',True)
bone('Neck',(0,102),(0,111),'Spine',True)
bone('Head',(0,111),(0,131),'Neck',True)
bone('Bag',(-10,97),(-19,54),'Spine')
bone('Sleeve',(-11,98),(-19,75),'Spine')
bone('Pocket',(14,97),(20,75),'Spine')
for side,h in zip(SIDES,(1,-1)):
    bone('Thigh.'+side,(h,63),(h+8,34.5),'Pelvis')
    bone('Shin.'+side,(h+8,34.5),(h,6),'Thigh.'+side,True)
    bone('Foot.'+side,(h,6),(h,17))
bpy.ops.object.mode_set(mode='POSE')
pb = rig.pose.bones
for b in pb:
    b.rotation_mode = 'XYZ'
    b.lock_ik_x = b.lock_ik_y = True
    b.ik_stretch = 0
for side in SIDES:
    ik = pb['Shin.'+side].constraints.new('IK')
    ik.target,ik.subtarget,ik.chain_count = rig,'Foot.'+side,2
    ik.use_stretch = False
    ik.iterations = 160
bpy.ops.object.mode_set(mode='OBJECT')

# Each pixel island is an actual coloured face. The suit uses shared vertices
# so its lapels and sleeves cannot pull apart when their bone weights differ.
palette = {}
def material(key):
    if key not in palette:
        m = bpy.data.materials.new('B3 '+key)
        rgb = bytes.fromhex(art.PAL[key])
        color = [((v/255+.055)/1.055)**2.4*1.03 for v in rgb]+[1]
        m.diffuse_color = color
        t = m.node_tree
        t.nodes.clear()
        e = t.nodes.new('ShaderNodeEmission')
        e.inputs[0].default_value = color
        t.links.new(e.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
        palette[key] = m
    return palette[key]


def skin(name, pixels, depth, weights, project=lambda x,y:(x,y)):
    verts, faces, colors, lookup = [],[],[],{}
    for (x,y),c in pixels.items():
        face = []
        for pt in ((x,y),(x+1,y),(x+1,y+1),(x,y+1)):
            if pt not in lookup:
                lookup[pt] = len(verts)
                verts.append((*project(*pt),depth))
            face.append(lookup[pt])
        faces.append(face)
        colors.append(c)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    obj = bpy.data.objects.new(name,mesh)
    s.collection.objects.link(obj)
    obj.parent = rig
    slots = list(dict.fromkeys(colors))
    for c in slots:
        mesh.materials.append(material(c))
    for poly,c in zip(mesh.polygons,colors):
        poly.material_index = slots.index(c)
    for pt,index in lookup.items():
        for key,value in weights(*pt).items():
            if value>0:
                group = obj.vertex_groups.get(key) or obj.vertex_groups.new(name=key)
                group.add([index],value,'REPLACE')
    obj.modifiers.new('Native deformation','ARMATURE').object = rig
    return obj


def layer(draw):
    art.grid = [['.']*96 for _ in range(144)]
    art.drawing_body = draw != art.head
    draw()
    if draw == art.suit:
        art.relax_shoulders()
    return {(x-48,137-y):c for y,row in enumerate(art.grid)
            for x,c in enumerate(row) if c!='.'}


def ramp(t):
    return max(0,min(1,t))


def jacket(x,y):
    upper = ramp((y-57)/31)
    arm = ramp((-x-4)/10)*ramp((104-y)/10)
    far = ramp((x-10)/9)*ramp((104-y)/12)
    strap = ramp((-x-6)/6)*ramp((82-y)/12)
    return {'Bag':strap,'Sleeve':arm*(1-strap),'Pocket':far,
            'Spine':upper*(1-arm-far)*(1-strap),
            'Pelvis':(1-upper)*(1-arm-far)*(1-strap)}


def head(x,y):
    w = ramp((y-103)/8)
    return {'Head':w,'Neck':1-w}


skin('Tailoring',layer(art.suit),.65,jacket)
skin('Hair and face',layer(art.head),.8,head)
skin('Satchel',layer(art.satchel),.95,lambda x,y:{'Bag':1})
# Backfill the collar behind the original neck silhouette.
skin('Collar lining',{(x,y):'c' for x in range(-2,4) for y in range(101,108)},
     .55,lambda x,y:{'Neck':1})


def limb(name,depth,lower,near):
    b = rig.data.bones[name]
    start = b.head_local.xy
    direction = (b.tail_local.xy-start).normalized()
    across = Vector((-direction.y,direction.x))
    pixels = {}
    for y in range(-4,32 if lower else 35):
        width = 6 if lower else 7
        if y < -2 or (not lower and y>32):
            width -= 2
        for x in range(-width,width+1):
            c = '1'
            if -width+1<=x<=-2-y//14:
                c = '2' if near else '6'
            if x== -width+2 and 5<y<20:
                c = '3'
            if lower and y+x//2 in (23,26):
                c = '3' if x<2 else '0'
            if y in (0,1) and lower and x>=0:
                c = '0'
            if abs(x)==width or (lower and y==31):
                c = '0'
            if lower and x==(-width if near else width) and 6<y<22:
                c = 'v' if near else 'r'
            pixels[x,y]=c
    skin(name,pixels,depth,lambda x,y:{name:1},
         lambda x,y:start+across*x+direction*y)


def shoe(side,h,z,reverse=False):
    pixels = {}
    for y,row in enumerate(['0000000000000000000','0011111111111111110',
                            '0222222222222222220','022222222222555550',
                            '0222222222222220','0222444442220',
                            '022222222220','022222222220','000000000000']):
        for x,c in enumerate(row):
            pixels[h+(5-x if reverse else x-6),y] = c
    return skin('Loafer '+side,pixels,z,lambda x,y:{'Foot.'+side:1})


for side,h,z in zip(SIDES,(1,-1),(.05,.34)):
    if V4:
        from modules.walk_cloth import trouser, stride
        trouser(skin,side,h,z+.06)
        shoe(side,h,z)
        continue
    limb('Thigh.'+side,z+.08,False,side=='near')
    limb('Shin.'+side,z+.04,True,side=='near')
    loafer = shoe(side,h,z)
    if side=='near':
        for obj,flip in [(loafer,False),(shoe(side,h,z,True),True)]:
            for f,hidden in [(1,flip),(139,not flip)]:
                obj.hide_render = obj.hide_viewport = hidden
                for prop in ('hide_render','hide_viewport'):
                    obj.keyframe_insert(data_path=prop,frame=f)

def move(name,f,x,y):
    b = pb['Foot.'+name if name in SIDES else name]
    b.location = (x-b.bone.head_local.x,y-b.bone.head_local.y,0)
    b.keyframe_insert(data_path='location',frame=f)


def rotate(name,f,degrees):
    pb[name].rotation_euler.z = math.radians(degrees)
    pb[name].keyframe_insert(data_path='rotation_euler',index=2,frame=f)


def body(f,x,height,phase,weight):
    move('Pelvis',f,x,height)
    shadow.location.x = x*UNIT
    shadow.keyframe_insert(data_path='location',index=0,frame=f)
    swing = math.cos(phase)*weight
    delay = math.sin(phase)*weight
    tilt = -2.5*weight-2.3*swing
    rotate('Spine',f,tilt)
    rotate('Neck',f,-.45*tilt-.65*delay)
    rotate('Head',f,-.55*tilt-1.4*weight+.85*delay)
    rotate('Sleeve',f,6*swing+1.3*delay)
    rotate('Pocket',f,-3*swing)
    rotate('Bag',f,3.6*math.cos(phase-.95)*weight)


pins = []
for i,(f,g) in enumerate(zip(STEPS,STEPS[1:])):
    lead,trail = SIDES[i%2],SIDES[1-i%2]
    start = -256+32*i
    front = start+16
    pins.append((lead,f,g,front))
    for j,(height,foot,lift) in enumerate([(61.5,0,0),(61.2,6,3),(63.95,27,6),
                                            (63,52,3),(61.5,64,0)]):
        toe = (0,-10,-7,6,0)[j]
        if V4:
            height,foot,lift,toe = stride(j)
        frame = f+round((g-f)*j/4)
        move(lead,frame,front,6)
        rotate('Foot.'+lead,frame,0)
        rotate('Foot.'+trail,frame,toe)
        move(trail,frame,front-32+foot-(3 if i==7 and j==4 else 0),6+lift)
        body(frame,start+8*j,height,(i+j/4)*math.pi,1)
    if V4:
        # Release the heel early. Keep the passing foot under the knee until
        # the last few frames so the leg doesn't snap straight before landing.
        move(trail,f+2,front-31,7.7)
        rotate('Foot.'+trail,f+2,-6)
        move(trail,g-2,front+(25 if i==7 else 28),7.45)
        rotate('Foot.'+trail,g-2,4)
pins.append(('far',133,200,13))
for frame,foot,lift,y,w in [(133,-16,0,61.5,1),(136,-17,2,61.7,.8),
                            (139,-15,4,62,.55),(143,-11,0,62.9,.25),
                            (149,-11,0,62.9,0),(200,-11,0,62.9,0)]:
    move('near',frame,foot,6+lift)
    move('far',frame,13,6)
    if V4:
        y = {133:62.35,136:62.85,139:63.5,143:63.65,149:63.92,200:63.92}[frame]
        rotate('Foot.near',frame,{136:-6,139:3}.get(frame,0))
    body(frame,0,y,(frame-133)*.2,w)
for frame,angle in [(149,0),(166,-.75),(188,.2),(200,0)]:
    rotate('Spine',frame,angle)
    rotate('Head',frame,-angle*.8)
pins.append(('near',143,200,-11))
for obj in (rig,shadow):
    for layer in obj.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = 'BEZIER'
                        key.handle_left_type = key.handle_right_type = 'AUTO_CLAMPED'
s.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.shading.color_type = 'MATERIAL'
        area.spaces.active.shading.light = 'FLAT'
        area.spaces.active.overlay.show_overlays = False
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
bpy.ops.wm.open_mainfile(filepath=str(OUTPUT))
s = bpy.context.scene
pb = s.objects['B3 | walking rig'].pose.bones
errors = []
for f in range(1,201):
    s.frame_set(f)
    for side in SIDES:
        if V4:
            foot = pb['Foot.'+side]
            assert foot.tail.y > foot.head.y+10
        ankle = pb['Shin.'+side].tail
        goal = pb['Foot.'+side].head
        hip = pb['Thigh.'+side].head
        knee = pb['Thigh.'+side].tail
        errors.append(((ankle-goal).length,f,side))
        assert knee.x > (ankle.x+hip.x)/2-.01,(f,side,knee)
    for side,start,end,x in pins:
        if start<=f<=end:
            assert (pb['Foot.'+side].head-Vector((x,6,0))).length<.001,(side,f)
    for a,b in [('Spine','Neck'),('Neck','Head')]:
        assert (pb[a].tail-pb[b].head).length<.001
print('Max ankle residual in pixels:',max(errors),flush=True)
assert max(errors)[0]<.01
s.frame_set(1)
