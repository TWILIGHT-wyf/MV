"""CH-008 inserts. One pixel unit = 3 mm. Run with Blender 5.3 in background."""
from pathlib import Path
import math
import sys
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from modules.desk_prop_pixels import pixels, palette

OUT = ROOT/'ch008_props.blend'
FPS, END = 24, 120
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine='BLENDER_EEVEE'
s.eevee.taa_render_samples=2
s.render.resolution_x,s.render.resolution_y=640,360
s.render.resolution_percentage=100
s.render.fps=FPS
s.frame_start,s.frame_end=1,END
s.unit_settings.scale_length=.003
s.render.filepath='//previews/ch008/frames/f'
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


def stamp(name,parent,x,y,z,mirror=False):
    grid=pixels(name)
    parts=[]
    for j,row in enumerate(grid):
        if mirror:
            row=row[::-1]
        start=0
        while start<len(row):
            end=start+1
            while end<len(row) and row[end]==row[start]:
                end+=1
            if row[start]>=0:
                parts.append((row[start],rect(x+start,y+len(grid)-1-j,end-start,1)))
            start=end
    return shapes(name,parent,z,parts)


def key(ob,f,xyz=None,rz=None,ry=None):
    if xyz is not None:
        ob.location=xyz
        ob.keyframe_insert(data_path='location',frame=f)
    if rz is not None:
        ob.rotation_euler.z=math.radians(rz)
        ob.keyframe_insert(data_path='rotation_euler',index=2,frame=f)
    if ry is not None:
        ob.rotation_euler.y=math.radians(ry)
        ob.keyframe_insert(data_path='rotation_euler',index=1,frame=f)


def hand(parent,x,y,side,front,back):
    # Local origin at the gripped edge. Thumb and fingers straddle the prop.
    grip=obj('Grip',parent,(x,y,0))
    grip.scale.x=side
    def draw(z,c,*points):
        return shapes('Hand',grip,z,[(c,points)])
    draw(back,0,(-25,-33),(-14,-9),(-10,-6),(-9,5),(-5,12),(-2,13),(3,10),
         (6,1),(3,-7),(-5,-16),(-9,-33))
    draw(back+.03,14,(-14,-11),(-9,-5),(-8,5),(-4,11),(-2,12),(2,10),(5,1),(0,-8),(-6,-15))
    draw(back+.06,15,(-13,-10),(-7,-3),(-8,3),(-4,10),(0,11),(2,6),(-1,0),(1,-5),(-6,-13))
    for i in range(3):
        draw(back+.09,13,(-8+i,2+i*3),(-4+i,5+i*3),(-7+i,4+i*3))
    draw(back+.12,23,(-17,-13),(-13,-8),(-4,-14),(-7,-20))
    draw(back+.15,25,(-16,-13),(-13,-9),(-5,-14),(-7,-18))
    draw(back+.18,0,(-57,-77),(-17,-10),(-4,-17),(-23,-77))
    draw(back+.21,8,(-55,-77),(-17,-11),(-6,-17),(-25,-77))
    draw(back+.24,7,(-38,-77),(-12,-22),(-16,-26),(-7,-17),(-25,-77))
    draw(back+.27,9,(-28,-32),(-17,-12),(-14,-14),(-19,-17))
    for k in range(2):
        box(grip,back+.3,1,-19-2*k,-19-4*k,2,2)
    draw(front,12,(-7,-5),(-6,0),(1,4),(5,5),(7,4),(7,2),(3,-2),(0,-3),(-4,-7))
    draw(front+.03,15,(-7,-5),(-5,0),(2,4),(5,4),(6,3),(2,-1),(-1,-2),(-5,-7))
    draw(front+.06,16,(-7,-3),(-4,0),(2,4),(5,4),(3,2),(-2,0))
    draw(front+.09,17,(2,3),(4,4),(6,3),(4,1),(2,1))
    return grip


def camera(name,x,width):
    cam=obj(name,None,(x,0,150),bpy.data.cameras.new(name))
    cam.data.type='ORTHO'
    cam.data.ortho_scale=width
    return cam


# Cold office, in-tray, desk pad, keyboard, pencil, two stacked statements.
office=obj('02 | Office')
box(office,-10,'46536a',-90,-55,180,110)
box(office,-9,'344157',-90,-47,180,78)
box(office,-8,'52667a',-52,-40,104,67)
box(office,-7,'435b70',-51,-40,102,66)
box(office,-6,6,-29,21,76,21)
box(office,-5,'9698a0',-30,23,76,20)
for j in range(3):
    for i in range(14):
        x=-28+i*5+j
        y=25+5*j
        box(office,-4,8,x,y,4,4)
        box(office,-3,'d5d0c4',x,y+.7,4,3.3)
        box(office,-2,5,x+.8,y+2.6,1, .6)
files=obj('In tray',office,(-54,15,-3))
files.rotation_euler.z=.18
for i,c in enumerate((6,22,24,23)):
    box(files,i*.1,c,-16+i, -32+i,27,49)
for j in range(8):
    box(files,1,5,-10,10-3*j,13-j%3*2,.6)
box(files,1,19,-17,3,26,4)
pen=obj('Pencil',office,(43,3,-3))
pen.rotation_euler.z=-.26
box(pen,0,1,-1,-10,2,25)
box(pen,.1,20,-1,-8,1,21)
box(pen,.2,23,-1,11,2,1)
box(pen,.2,23,-.5,-11,1,2)
paper=obj('Statement',office)
box(paper,-1,6,-31,-21,65,40)
box(paper,-.3,22,-33,-20.8,64,40)
box(paper,-.15,24,-32.7,-20.4,64,40)
stamp('payslip',paper,-32,-20,0)
left=hand(paper,-32,-20,1,.25,-2)
right=hand(paper,32,-20,-1,.25,-2)
for f,x,y,r,tilt in [(1,0,-10,-7,-16),(16,-1,-1,-2,-6),(26,0,1,1,0),
                     (38,.5,1,.5,0),(47,1,0,3,8),(56,0,-1,-1,1)]:
    key(paper,f,(x,y,21),r,tilt)
cam1=camera('Salary',0,130)
for f,w in [(1,130),(56,108)]:
    cam1.data.ortho_scale=w
    cam1.data.keyframe_insert(data_path='ortho_scale',frame=f)

# Warm counter. Positive Z faces the camera. The flap swings above the coins.
shop=obj('05 | Counter',None,(240,0,0))
for i,c in enumerate(('492638','5d2e3a','653541','6c3941','7d4141','8a4941')):
    box(shop,-11+i,c,-90,-50+i*7,180,100-i*14)
for y in (-26,20):
    box(shop,-4,26,-90,y,180,.6)
    box(shop,-3,'ab6651',-90,y+.6,180,.3)
wallet=obj('Wallet',shop)
stamp('wallet_outer',wallet,0,-16,-.2)
stamp('wallet_inner',wallet,0,-16,0)
# Plain lining behind pocket prevents the card slot from cutting through coins.
box(wallet,.05,26,3,1,28,6)
for x,y,z in [(7,-2,.12),(17,-1,.2)]:
    stamp('coin',wallet,x,y,z)
stamp('pocket_front',wallet,0,-16,.28)
flap=obj('Fold',wallet,(0,0,.65))
stamp('wallet_inner',flap,-32,-16,.08,True)
stamp('wallet_outer',flap,-32,-16,-.08)
fixed=hand(wallet,32,-11,-1,1.25,-2)
moving=hand(wallet,-32,-11,1,1.25,-2)
for f,angle in [(57,180),(65,180),(74,140),(83,73),(94,10),(99,0),(120,0)]:
    key(flap,f,ry=angle)
for f,x,y,r in [(57,-16,-4,6),(65,-16,-1,5),(83,-6,1,1),(98,0,0,-3),(120,0,-1,-2)]:
    key(wallet,f,(x,y,0),r)
cam2=camera('Purse',240,119)
for f,w in [(57,119),(98,116),(120,103)]:
    cam2.data.ortho_scale=w
    cam2.data.keyframe_insert(data_path='ortho_scale',frame=f)
s.camera=cam1
for f,cam in [(1,cam1),(57,cam2)]:
    s.timeline_markers.new(cam.name,frame=f).camera=cam
# Follow the hinge in world space. Keep the thumb just outside the closed edge.
palm_layers=[(part,part.location.z) for part in moving.children if part.location.z<0]
for f in range(57,121):
    s.frame_set(f)
    a=flap.rotation_euler.y
    x=-32*math.cos(a)
    z=.65+32*math.sin(a)
    # The palm crosses in front of the cover before the thumb takes its edge.
    overlap=max(0,-math.cos(a))
    # Edge-on the cover is nearly vertical. Move the fingers behind its
    # inner plane while the thumb remains on the leading edge.
    recess=min(z,7*math.tan(a)) if 0<a<=math.pi/2 else 0
    for part,base in palm_layers:
        part.location.z=base-recess
        part.keyframe_insert(data_path='location',index=2,frame=f)
    key(moving,f,(x-5*overlap,-3-8*(1+math.cos(a))/2,z+(4 if a>math.pi/2 else 0)),-13*(1-math.cos(a)))
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='MATERIAL'
        area.spaces.active.shading.light='FLAT'
        area.spaces.active.overlay.show_overlays=False
moving_name=moving.name
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
bpy.ops.wm.open_mainfile(filepath=str(OUT))
s=bpy.context.scene
for f in range(1,121):
    s.frame_set(f)
    assert s.camera.name==('Salary' if f<57 else 'Purse')
    if f>=57:
        a=s.objects['Fold'].rotation_euler.y
        assert -.001<=a<=math.pi+.001
        if f>57:
            assert a<=previous+.001
        assert abs(s.objects[moving_name].location.x - (-32*math.cos(a)-5*max(0,-math.cos(a)))) < .001
        previous=a
print('CH008 prop check PASS',flush=True)
s.frame_set(1)
