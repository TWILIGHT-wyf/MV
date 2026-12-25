"""CH-007 acting study. Keep the approved V4 walk untouched."""
from pathlib import Path
import sys
import math
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from assets.characters.hero.b3 import build_cel as art

V3 = '--v3' in sys.argv
V2 = V3 or '--v2' in sys.argv
if V2:
    from modules.window_turn import TURN,face as draw_face,torso
OUT = ROOT/'ch007_window_v2.blend' if V2 else ROOT/'ch007_window.blend'
if V3:
    from modules.window_turn import TURN_FINE as TURN, HEAD_TIMES, acting_face as draw_face
    OUT = ROOT/'ch007_window_v3.blend'
FIRST,LAST = 89,216
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'ch006_walk_v4.blend'))
s = bpy.context.scene
s.frame_start,s.frame_end = FIRST,LAST
s.render.filepath = '//previews/ch007/v2/frames/f' if V2 else '//previews/ch007/frames/f'
if V3:
    s.render.filepath = '//previews/ch007/v3/frames/f'
# Keep the rail below the collar throughout the push-in.
for ob in s.objects:
    if ob.name.split('.')[0] in {'Rail','Edge','Wall','Seam'}:
        ob.location.z -= .36
s.eevee.taa_render_samples = 3
rig = s.objects['B3 | walking rig']
pb = rig.pose.bones
cam = s.camera
cam.animation_data_clear()
for frame,x,y,z in [(89,-.25,-6.1,.79),(142,.32,-5.55,.83),
                    (168,.51,-4.96,.95),(216,.57,-3.58,1.26)]:
    cam.location = (x,y,z)
    cam.keyframe_insert(data_path='location',frame=frame)


def pose(name,f,angle):
    b = pb[name]
    b.rotation_euler.z = math.radians(angle)
    b.keyframe_insert(data_path='rotation_euler',index=2,frame=f)


# Head leads. The neck stays connected and shoulders settle a beat later.
for frame,angles in [
    (149,(0,0,0,0,0,0)),(154,(0,-1,-1,0,0,0)),
    (161,(-1,-1,1,1,-1,-1)),(169,(-2,2,4,4,-3,3)),
    (177,(-1,4,7,3,-2,6)),(185,(-.5,3,6,2,-2,4)),
    (198,(-1,3,6.5,2,-2,4.4)),(216,(-.6,3,6,2,-2,4))]:
    for name,val in zip(('Spine','Neck','Head','Sleeve','Pocket','Bag'),angles):
        if V3 and name=='Head':
            val *= .8
        if V2 and name=='Bag':
            val *= .25
        pose(name,frame,val)
if V2:
    # Limit the hip shift to the range permitted by the planted feet.
    for f,x,y in [(150,0,63.92),(164,.45,63.64),(176,1.3,63.4),(187,1,63.6),(216,1,63.6)]:
        pb['Pelvis'].location=(x,y-63,0)
        pb['Pelvis'].keyframe_insert(data_path='location',frame=f)


def ramp(a):
    return min(1,max(0,a))


# Shoulder foreshortening around the collar, continuous with the same armature.
for name in ('Tailoring','Satchel'):
    ob = s.objects[name]
    ob.shape_key_add(name='Rest')
    key = ob.shape_key_add(name='Turn to glass')
    for p in key.data:
        x,y,z = p.co
        if name=='Satchel':
            p.co.x += 14 if V2 else 5
        else:
            upper = ramp((y-52)/28)
            near = ramp((5-x)/13)
            p.co.x += (4.3*near-3*ramp((x-9)/10)+2)*(.55+.45*upper)
            p.co.y += (near-.5)*upper*2
    keys=[(154,0),(162,.25),(174,1),(184,.94),(216,.94)]
    if V2:
        keys=[(155,0),(162,.26),(170,.8),(178,1),(187,.97),(216,.97)]
    if V3:
        keys=[(155,0),(162,.19),(170,.67),(179,1),(189,.94),(216,.96)]
    for f,t in keys:
        key.value=t
        key.keyframe_insert(data_path='value',frame=f)


def profile(stage):
    art.grid = [['.']*96 for _ in range(144)]
    art.drawing_body = False
    art.head()
    line,shape,dot = art.line,art.shape,art.dot
    if stage == 0:
        line('o',(0,14),(2,14))
        line('i',(3,14),(4,14))
    else:
        # Keep the nape and shoulder locks. Replace the cheek and the fringe.
        for y in range(7,24):
            for x in range(-7,17):
                dot(x,y,'0' if x<=10 else '.')
        shape('0',8,3,11,5,13,11,11,16,8,16)
        shape('c',-3,16,6,6,11,10,11,18,9,23,6,23,-2,19)
        shape('f',-2,15,6,6,11,11,11,18,9,22,6,22,0,19)
        shape('g',3,12,8,8,11,12,11,15,13,16,11,17,10,21,8,22,5,20)
        line('h',(11,14),(13,16))
        dot(11,17,'d')
        line('c',(9,19),(11,19))
        dot(10,20,'e')
        shape('e',-4,15,-2,14,0,18,-3,17)
        dot(-3,16,'c')
        line('c',(4,10),(9,11))
        line('0',(4,12),(5,13),(9,13))
        line('o',(6,14),(7,14))
        line('i',(8,14),(9,14))
        line('e',(6,15),(9,15))
        if stage==1:
            line('0',(11,13),(12,13))
            dot(11,14,'i')
        else:
            shape('0',-7,10,5,5,1,14,0,16,-2,13,-6,16)
            line('0',(1,13),(2,17),(3,18))
        shape('0',-8,9,4,4,9,5,4,11,1,14,1,11,-4,15,-6,16)
        line('2',(-9,13),(-3,10),(2,6))
        line('3',(-10,11),(-5,8),(-3,8))
        line('0',(8,6),(8,10),(6,12))
        line('s',(11,5),(13,10),(13,12))
        line('0',(-3,18),(0,21),(0,24))
        line('2',(-6,17),(-4,22),(-5,25))
        if stage==1:
            for y in range(6,24):
                row=art.grid[y+6]
                row[42:65]=row[43:66]
        # A loose lock in front of the ear and a shaded jaw.
        line('0',(-1,14),(0,18),(2,20))
        line('1',(-5,17),(-4,22),(-2,25))
        line('c',(5,22),(8,23))
        line('0',(-6,20),(-6,23),(-4,26))
    return art.grid


def head_mesh(stage,body=False):
    verts,faces,colors,lookup = [],[],[],{}
    rows = torso(TURN[stage][1],refined=V3) if body else draw_face(stage) if V2 else profile(stage)
    for j,row in enumerate(rows):
        for i,c in enumerate(row):
            if c=='.':
                continue
            face=[]
            for pt in ((i-48,137-j),(i-47,137-j),(i-47,138-j),(i-48,138-j)):
                if pt not in lookup:
                    lookup[pt]=len(verts)
                    verts.append((*pt,.65 if body else .8))
                face.append(lookup[pt])
            faces.append(face)
            colors.append(c)
    mesh=bpy.data.meshes.new(('Turn ' if body else 'Gaze ')+str(stage))
    mesh.from_pydata(verts,[],faces)
    ob=bpy.data.objects.new(mesh.name,mesh)
    s.collection.objects.link(ob)
    ob.parent=rig
    slots=list(dict.fromkeys(colors))
    for c in slots:
        if 'B3 '+c not in bpy.data.materials:
            m=bpy.data.materials['B3 g'].copy()
            m.name='B3 '+c
            m.diffuse_color=[((v/255+.055)/1.055)**2.4 for v in bytes.fromhex(art.PAL[c])]+[1]
            next(n for n in m.node_tree.nodes if n.type=='EMISSION').inputs[0].default_value=m.diffuse_color
        mesh.materials.append(bpy.data.materials['B3 '+c])
    for poly,c in zip(mesh.polygons,colors):
        poly.material_index=slots.index(c)
    for name in (('Pelvis','Spine') if body else ('Neck','Head')):
        group=ob.vertex_groups.new(name=name)
        for (_,y),idx in lookup.items():
            w=ramp((y-57)/31) if body else ramp((y-103)/8)
            group.add([idx],w if name in ('Head','Spine') else 1-w,'REPLACE')
    ob.modifiers.new('Native deformation','ARMATURE').object=rig
    return ob


times = HEAD_TIMES if V3 else (151,156,161)
heads=[s.objects['Hair and face']]+[head_mesh(i) for i in range(len(times))]
for i,ob in enumerate(heads):
    for active,f in enumerate((FIRST,*times)):
        for attr in ('hide_render','hide_viewport'):
            setattr(ob,attr,i!=active)
            ob.keyframe_insert(data_path=attr,frame=f)


if V2:
    jackets=[s.objects['Tailoring']]+[head_mesh(i,True) for i in range(len(TURN))]
    for i,ob in enumerate(jackets):
        for active,f in enumerate([FIRST]+[k[0] for k in TURN]):
            for attr in ('hide_render','hide_viewport'):
                setattr(ob,attr,i!=active)
                ob.keyframe_insert(data_path=attr,frame=f)

# An amber display case and an original double-cutaway guitar as a gaze target.
mats={}
def poly(label,points,y,color):
    if color not in mats:
        mat=bpy.data.materials.new('Window '+color)
        t=mat.node_tree
        t.nodes.clear()
        emit=t.nodes.new('ShaderNodeEmission')
        rgba=[((c/255+.055)/1.055)**2.4 for c in bytes.fromhex(color)]+[1]
        emit.inputs[0].default_value=rgba
        mat.diffuse_color=rgba
        t.links.new(emit.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
        mats[color]=mat
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata([(x,y,z) for x,z in points],[],[list(range(len(points)))])
    ob=bpy.data.objects.new(label,mesh)
    s.collection.objects.link(ob)
    mesh.materials.append(mats[color])


def rect(x,z,w,h,y,color):
    poly('Showcase',[(x,z),(x+w,z),(x+w,z+h),(x,z+h)],y,color)


rect(.61,0,2.6,2.8,.68,'201526')
rect(.67,.18,2.5,2.3,.65,'6e3636')
rect(.72,.37,2.4,1.84,.63,'ac5940')
for i,c in enumerate(('b56041','c26b46','cd784a','d88650','e39358','eba160')):
    rect(.74+i*.05,.39+i*.1,1.35-i*.1,1.8-i*.1,.62-i*.01,c)
if V3:
    # Recessed tobacco-coloured panel and a warm pool behind the guitar.
    for i,c in enumerate(('864439','9b4d39','af593a','c6683f','d77c48','e59153','f0a65f')):
        u=.73+.037*i
        rect(u,.43+.036*i,1.19-.074*i,1.6-.036*i,.566-.005*i,c)
    for x in (.745,1.87):
        rect(x,.43,.018,1.63,.52,'532837')
        rect(x+.02,.43,.006,1.63,.51,'f5b36b')
    for x in (1.13,1.51):
        rect(x,2.005,.15,.035,.32,'ffeab1')
for x in (.65,1.96):
    rect(x,0,.058,2.7,.2,'351e2d')
    rect(x,0,.011,2.7,.19,'e4a66d')
rect(.7,.34,2.4,.058,.18,'452029')
rect(.7,.4,2.4,.014,.17,'ffce83')
rect(.7,2.05,2.4,.05,.18,'ffda8e')
rect(.7,2.1,2.4,.1,.17,'482233')
for x in (.8,1.7):
    poly('Glass',[(x,.44),(x+.03,.44),(x+.22,2.03),(x+.19,2.03)],.5,'efab73')


def guitar(points,d,c):
    poly('Electric guitar',[(1.24+u+(v-.9)*.14,v) for u,v in points],d,c)


def part(u,v,w,h,d,c):
    guitar([(u,v),(u+w,v),(u+w,v+h),(u,v+h)],d,c)


outline=[(-.18,.82),(-.21,.89),(-.19,.98),(-.13,1.05),(-.12,1.11),
         (-.17,1.19),(-.16,1.28),(-.1,1.34),(-.085,1.24),(-.04,1.21),
         (.045,1.21),(.11,1.29),(.16,1.24),(.17,1.17),(.12,1.08),
         (.14,1.03),(.2,.96),(.21,.87),(.17,.8),(.08,.765),(-.07,.765)]
if V3:
    guitar([(u+.052,v-.048) for u,v in outline],.49,'a65037')
    part(.018,1.09,.07,.72,.485,'a65037')
for y,k,c in [(.46,1.07,'3e1d2b'),(.45,1.025,'ffe6ac'),(.44,1,'821f32'),(.43,.88,'c63432')]:
    guitar([(u*k,1.04+(v-1.04)*k) for u,v in outline],y,c)
part(-.036,1.13,.072,.62,.42,'43202a')
for j in range(18):
    part(-.036,1.19+j*.029,.072,.005,.41,'cf9c75')
guitar([(-.035,1.71),(-.066,1.81),(-.05,1.91),(.06,1.89),(.05,1.73)],.4,'792334')
for u in (-.087,.046):
    for v in (1.76,1.81,1.86):
        part(u,v,.04,.02,.39,'ffe7ae')
guitar([(-.05,1.17),(.05,1.17),(.126,1.09),(.16,.95),(.1,.87),(.04,1),(-.05,1)],.38,'ffe3aa')
for v in (.91,1,1.11):
    part(-.06,v,.12,.04,.36,'2a1a2b')
    part(-.047,v+.01,.094,.021,.35,'d2b39e')
for u in (-.016,0,.016):
    part(u,.91,.004,.82,.33,'ffdeab')
for u,v in ((.08,.9),(.12,.94),(.085,.85)):
    part(u,v,.025,.025,.31,'422339')
rect(1.52,.56,.26,.13,.32,'ffe6b6')
for j in range(3):
    rect(1.56,.59+.03*j,.12+.02*j,.009,.3,'985348')

if V3:
    # Padded wall hanger underneath the headstock.
    guitar([(-.094,1.645),(.094,1.645),(.094,1.725),(-.094,1.725)],.48,'57313a')
    for u in (-.073,.043):
        part(u,1.68,.03,.06,.29,'281d2b')
        part(u+.004,1.728,.022,.009,.28,'f0b775')
    for v in (1.27,1.36,1.45,1.54,1.63):
        part(-.009,v,.018,.012,.32,'fff3c6')
    guitar([(-.17,.9),(-.144,.968),(-.107,1),(-.139,.936)],.345,'f07749')
    # Slim reflections on the front pane, offset from the eye line.
    for u in (.81,.837,1.795):
        poly('Glass edge',[(u,.54),(u+.007,.54),(u+.14,1.92),(u+.133,1.92)],.16,'ffcb87')
s.timeline_markers.clear()
for f,label in [(89,'Approach'),(133,'Stop'),(151,'Notice'),(161,'Turn'),(177,'Lift'),(186,'Hold')]:
    s.timeline_markers.new(label,frame=f)
s.frame_set(FIRST)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
bpy.ops.wm.open_mainfile(filepath=str(OUT))
s=bpy.context.scene
pb=s.objects['B3 | walking rig'].pose.bones
for f in range(FIRST,LAST+1):
    s.frame_set(f)
    for attr in ('hide_render','hide_viewport'):
        assert sum(not getattr(s.objects[n],attr) for n in ['Hair and face']+['Gaze '+str(i) for i in range(len(times))])==1
        if V2:
            assert sum(not getattr(s.objects[n],attr) for n in ['Tailoring']+['Turn '+str(i) for i in range(len(TURN))])==1
    if V2:
        for side in ('near','far'):
            assert (pb['Shin.'+side].tail-pb['Foot.'+side].head).length<.01,f
    assert (pb['Head'].head-pb['Neck'].tail).length<.001
    if f>=149:
        for side,x in [('near',-11),('far',13)]:
            assert abs(pb['Foot.'+side].head.x-x)<.001
print('CH-007 PASS',flush=True)
s.frame_set(FIRST)
