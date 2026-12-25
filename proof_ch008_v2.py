"""CH-008 inserts. One pixel unit = 1 mm. Run with Blender 5.3 in background."""
from pathlib import Path
import math
import sys
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from modules.desk_prop_pixels import palette
from modules import insert_art as art

V3 = '--v3' in sys.argv
if V3:
    from modules import insert_hands as hands
else:
    hands = art
OUT = ROOT/('ch008_props_v3.blend' if V3 else 'ch008_props_v2.blend')
FPS, END = 24, 120
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine='BLENDER_EEVEE'
s.eevee.taa_render_samples=2
s.render.resolution_x,s.render.resolution_y=960,540
s.render.resolution_percentage=100
s.render.fps=FPS
s.frame_start,s.frame_end=1,END
s.unit_settings.scale_length=.001
s.render.filepath='//previews/ch008/v3/frames/f' if V3 else '//previews/ch008/v2/frames/f'
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Ink')
s.world.color=(.008,.007,.016)
materials={}


def mat(c):
    color=palette()[c] if isinstance(c,int) else c
    if color not in materials:
        m=bpy.data.materials.new(color)
        t=m.node_tree
        t.nodes.clear()
        emit=t.nodes.new('ShaderNodeEmission')
        rgba=[((b/255+.055)/1.055)**2.4 for b in bytes.fromhex(color)]+[1]
        emit.inputs[0].default_value=rgba
        m.diffuse_color=rgba
        t.links.new(emit.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
        materials[color]=m
    return materials[color]


def obj(name,parent=None,xyz=(0,0,0),data=None):
    ob=bpy.data.objects.new(name,data)
    s.collection.objects.link(ob)
    ob.parent=parent
    ob.location=xyz
    return ob


def shapes(name,parent,z,parts):
    verts,faces,colors=[],[],[]
    for c,points in parts:
        first=len(verts)
        verts.extend([(x,y,0) for x,y in points])
        faces.append(list(range(first,len(verts))))
        colors.append(c)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    ob=obj(name,parent,(0,0,z),mesh)
    slots=list(dict.fromkeys(colors))
    for c in slots:
        mesh.materials.append(mat(c))
    for poly,c in zip(mesh.polygons,colors):
        poly.material_index=slots.index(c)
    return ob


def rect(x,y,w,h):
    return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]


def box(parent,z,c,x,y,w,h):
    return shapes('Block',parent,z,[(c,rect(x,y,w,h))])


def key(ob,f,xyz=None,rz=None,ry=None):
    if xyz is not None:
        ob.location=xyz
        ob.keyframe_insert(data_path='location',frame=f)
    if rz is not None:
        ob.rotation_euler.z=math.radians(rz)
        ob.keyframe_insert(data_path='rotation_euler',index=2,frame=f)
        if V3 and ob.name.startswith('Thumb') and ob.parent:
            for part in ob.parent.children:
                if part.name.startswith('Thumb shadow'):
                    part.rotation_euler.z=ob.rotation_euler.z
                    part.keyframe_insert(data_path='rotation_euler',index=2,frame=f)
    if ry is not None:
        ob.rotation_euler.y=math.radians(ry)
        ob.keyframe_insert(data_path='rotation_euler',index=1,frame=f)


def camera(name,x,width):
    cam=obj(name,None,(x,0,450),bpy.data.cameras.new(name))
    cam.data.type='ORTHO'
    cam.data.ortho_scale=width
    return cam



def ink(name,cel,parent,x,y,z):
    rows={}
    for (i,j),c in cel.ink.items():
        rows.setdefault(j,[]).append((i,c))
    parts=[]
    for j,row in rows.items():
        row.sort()
        start,shade=row[0]
        last=start
        for i,c in row[1:]+[(row[-1][0]+1,None)]:
            if i!=last+1 or shade!=c:
                parts.append((shade,rect(start,-j-1,last-start+1,1)))
                start,shade=i,c
            last=i
    ob=shapes(name,parent,z,parts)
    ob.location.xy=(x,y)
    return ob


def grip(parent,x,y,side):
    g=obj('Grip',parent,(x,y,0))
    g.scale.x=side
    ink('Sleeve and palm',hands.palm(),g,0,0,-5)
    thumb=hands.thumb()
    sh=art.Cel()
    sh.ink={(i+1,j+2):'884b44' for i,j in thumb.ink if i>=0}
    sh_ob=ink('Thumb shadow',sh,g,0,0,22)
    finger=ink('Thumb',thumb,g,0,0,23)
    if V3:
        # Rotate about the base of the thumb instead of its tip.
        for item in (finger,sh_ob):
            for v in item.data.vertices:
                v.co.x+=21
                v.co.y+=13
            item.location.x=-21
            item.location.y=-13
    return g,finger


desk=obj('Office')
box(desk,-30,'30374b',-300,-170,600,340)
for j,c in enumerate(('3b4858','425561','465e69','4d6672')):
    box(desk,-29+j,c,-250+j*12,-150+j*12,500-24*j,300-24*j)
pad=obj('Tray',desk,(-190,70,-22))
pad.rotation_euler.z=.23
for i,c in enumerate(('273448','a6937c','d6c4a9','f4dbb5')):
    box(pad,i,c,-36+i*2,-136+i*3,76,184)
for j in range(12):
    box(pad,5,'867980',-10,17-j*8,38-j%5*4,1)
box(pad,6,19,-31,-23,76,12)
board=obj('Keyboard',desk,(-93,75,-17))
board.rotation_euler.z=-.035
for i,c in enumerate(('293347','636477','aaa49e')):
    box(board,i,c,0,i*3,229,79)
for j in range(4):
    for i in range(13):
        x,y=i*17+5,j*17+10
        box(board,3,7,x,y,16,16)
        box(board,4,'d2ccbf',x+1,y+3,13,12)
        box(board,5,'77727b',x+3,y+10,4,2)
pen=obj('Burgundy',desk,(146,3,-15))
pen.rotation_euler.z=-.22
for z,c,x,w in [(0,0,-4,9),(1,19,-3,6),(2,21,-2,1)]:
    box(pen,z,c,x,-51,w,122)
for y in (-50,30,34,62):
    box(pen,3,28,-4,y,9,2)
box(pen,3,22,-2,-57,5,7)
box(pen,4,29,0,38,1,24)
paper=obj('Statement',desk,(0,0,30))
for i,c in enumerate(('283042','ac948a','dec4a2','a4897a','ead5b6')):
    box(paper,-4+i*.5,c,-110-i,-70+i*.5,224,132)
ink('Statement ink',art.payslip(),paper,-112,66,0)
a,thumb=grip(paper,-112,-49,1)
b,_=grip(paper,112,-52,-1)
for f,x,y,rz,ry in [(1,-2,-23,-6,-8),(18,0,-1,-1,0),(29,0,0,1,1),(42,0,0,1,1),(56,2,-6,-2,6)]:
    key(paper,f,(x,y,32),rz,ry)
for f,ang in [(1,-8),(18,0),(41,0),(55,7)]:
    key(thumb,f,rz=ang*.45)
cam1=camera('Salary',0,411)
for f,w in [(1,411),(56,360)]:
    cam1.data.ortho_scale=w
    cam1.data.keyframe_insert(data_path='ortho_scale',frame=f)

shop=obj('Counter',None,(750,0,0))
for i,c in enumerate(('1a1527','25182a','321b2b','3d202c','48232e','542833','602f36','693737')):
    box(shop,-28+i,c,-270,-180+i*27,540,360-i*27)
for y in (-89,85):
    box(shop,-17,'240f1d',-240,y,480,3)
    box(shop,-16,'a95f48',-240,y+3,480,1)
for x in (-190,159):
    box(shop,-16,'382033',x,-150,2,300)
    box(shop,-15,'93544a',x+2,-150,1,300)
wallet=obj('Bifold',shop)
box(wallet,-3,'19111e',-4,-55,12,111)
ink('Tray',art.leather('tray'),wallet,0,56,0)
cover=obj('Fold',wallet)
ink('Card slots',art.leather('cards'),cover,-111,56,0)
ink('Outside',art.leather('outer'),cover,-111,56,-1)
for j,(value,x,y,angle) in enumerate([(100,36,16,12),(10,76,17,-14)]):
    token=ink('Yen '+str(value),art.coin(value),wallet,x,y,.35+j*.25)
    for f,dy,da in ((57,11,-25),(86+j*3,11,-25),(94+j*3,0,0),(97+j*3,1,-3),(101+j*3,0,0)):
        key(token,f,(x,y+dy,.35+j*.25),angle+da)
pouch=obj('Pouch',wallet,(0,-55,1))
ink('Leather lip',art.leather('pocket'),pouch,0,54,0)
for f,ang in [(57,0),(85,0),(98,18),(108,13),(120,14)]:
    pouch.rotation_euler.x=math.radians(ang)
    pouch.keyframe_insert(data_path='rotation_euler',frame=f)
left,lt=grip(wallet,-111,-22,1)
# Curl fingertips around the moving edge before they disappear behind the cover.
palm=next(o for o in left.children if o.name.startswith('Sleeve'))
palm.shape_key_add(name='Rest')
curl=palm.shape_key_add(name='Wrap')
for v in curl.data:
    x,y,z=v.co
    if x>-22:
        v.co.x -= .32*(x+22)
        v.co.y -= max(0,y-3)*(.05 if V3 else .19)
for f,w in [(57,.15),(65,.2),(72,.45),(75,.95),(76,1),(87,0)]:
    curl.value=w
    curl.keyframe_insert(data_path='value',frame=f)
right,rt=grip(wallet,112,-40,-1)
# Pivot the two leaves around the spine. Keep hands attached to their edges.
for f,ay,az in [(57,143,5),(64,138,4),(79,70,-1),(91,12,-4),(100,0,-1),(120,2,1)]:
    key(cover,f,ry=ay)
    key(wallet,f,(-54*min(1,1-math.cos(math.radians(ay))),-2,0),az)
# The left palm stays camera-facing while the cover passes through edge-on.
for f in range(57,121):
    s.frame_set(f)
    angle=cover.rotation_euler.y
    outer=max(0,-math.cos(angle))
    depth=111*math.sin(angle)
    key(left,f,(-111*math.cos(angle)-18*outer,-19+30*outer,depth),-14*outer)
    for part in left.children:
        if part.name.startswith('Sleeve'):
            part.location.z=8 if angle>math.pi/2 else -depth-6
            part.keyframe_insert(data_path='location',index=2,frame=f)
        elif V3 and part.name.startswith('Thumb'):
            # Pinch the inside of the flap with the thumb until it turns.
            folded=max(0,min(1,(angle-math.radians(78))/math.radians(23)))
            part.scale.x=part.scale.y=1-.86*folded
            part.keyframe_insert(data_path='scale',frame=f)
            part.location.z=(-depth-7 if angle>math.pi/2 else 23) - int('shadow' in part.name)
            part.keyframe_insert(data_path='location',index=2,frame=f)
for f,ang in [(57,-4),(85,0),(105,-9),(120,-6)]:
    key(rt,f,rz=ang*.44 if V3 else ang)
    key(lt,f,rz=-ang*.45 if V3 else -ang)
cam2=camera('Purse',750,373)
for f,w in [(57,373),(84,365),(120,330)]:
    cam2.data.ortho_scale=w
    cam2.data.keyframe_insert(data_path='ortho_scale',frame=f)
s.camera=cam1
for f,cam in ((1,cam1),(57,cam2)):
    s.timeline_markers.new(cam.name,frame=f).camera=cam
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='MATERIAL'
        area.spaces.active.shading.light='FLAT'
        area.spaces.active.overlay.show_overlays=False
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

bpy.ops.wm.open_mainfile(filepath=str(OUT))
s=bpy.context.scene
for f in range(1,END+1):
    s.frame_set(f)
    assert s.camera.name==('Salary' if f<57 else 'Purse')
    if f>=57:
        angle=s.objects['Fold'].rotation_euler.y
        assert 0<=angle<=math.pi
        if f<=100 and f>57:
            assert angle<=last+.001
        last=angle
        assert abs(s.objects['Grip.002'].location.x+111*math.cos(angle)+18*max(0,-math.cos(angle)))<.001
        for name in ('Yen 100','Yen 10'):
            assert s.objects[name].location.y>=15.99
print('CH008 V3 PASS' if V3 else 'CH008 V2 PASS',flush=True)
s.frame_set(1)
