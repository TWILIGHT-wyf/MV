"""Blocking and camera pass for B3. Load the approved sets; only write v2 copies."""
from math import cos, sin, pi, radians
import bpy
from mathutils import Vector
from modules import acting_detail as detail
from modules.acting_common import (SHOTS, UNIT, kit, actor, key, shoot, mark, save, Batch,
                                   paint, lit, light)
from modules.acting_street import shop

V2 = SHOTS / 'v2'
MANIFEST = detail.OUTPUT / 'hero.json'
SHOP_YAW = -kit.SHOP_ANGLE
WALK_YAW = 9
FLOOR = .141
STREET_END = Vector((.34, .08, FLOOR))
SETTINGS = {
    # Source set / local poster / emission / tint
    'Tokyo': ('B_window',104,1.53,(.88,.96,1.09)),
    'Salary': ('A_salary',27,1.41,(.81,1,1.23)),
    'Window': ('B_window',187,1.48,None),
    'Backline': ('B_side',31,1.42,(1.16,.89,.71)),
    'Drive': ('C_drive',13,1.75,(1.09,.86,1.13)),
}


def curves(owner):
    anim = owner.animation_data
    if anim and anim.action:
        for layer in anim.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    if bag.slot_handle == anim.action_slot_handle:
                        yield from bag.fcurves


def stepped(owner):
    for curve in curves(owner):
        for pt in curve.keyframe_points:
            pt.interpolation = 'CONSTANT'


def blocking(s, shots):
    """Each shot has an explicit in and out. Don't spline through the next set."""
    last = 0
    ends = set()
    for label, poses in shots:
        first = poses[0][0]
        assert first == last+1 and poses[-1][0] > first, label
        mark(s,[(first,label)])
        for f, *args in poses:
            assert f > last
            shoot(s, f, *args)
            last=f
        ends.add(last)
    assert last == s.frame_end
    for owner in (s.camera, s.camera.data):
        for curve in curves(owner):
            for pt in curve.keyframe_points:
                if round(pt.co.x) in ends:
                    pt.interpolation = 'CONSTANT'
                else:
                    pt.interpolation = 'BEZIER'
                # No inherited pan velocity from the shot on the other side of a cut.
                if round(pt.co.x) in ends or round(pt.co.x)-1 in ends:
                    pt.handle_left_type = pt.handle_right_type = 'AUTO_CLAMPED'
                    pt.handle_left_type = pt.handle_right_type = 'FREE'
                    pt.handle_left.y = pt.handle_right.y = pt.co.y
            curve.update()


def street_basis(yaw):
    a = radians(yaw)
    return Vector((cos(a),-sin(a),0)), Vector((-sin(a),-cos(a),0))


def foot_keys(s, root, opening=False, inside=False):
    """Root travel and shadow contacts use the same support foot as the cel."""
    yaw = 0 if inside else WALK_YAW
    side, front = street_basis(yaw)
    end = Vector((0,0,.004)) if inside else STREET_END
    if inside:
        contacts = [s.objects[k] for k in ('Sole shadow','Sole shadow.001')]
    else:
        contacts = [s.objects['Contact 2'],s.objects['Contact 3']]
    for ob in [root,*contacts]:
        ob.animation_data_clear()
    start = 1 if opening or inside else 125
    count = detail.STEPS if opening else 2
    unit_x = detail.STEP_SIDE if opening else 32
    unit_z = detail.STEP_DEPTH if opening else 0
    for i in range(-1, count*8+8):
        f = max(1,start+i*2) if i>=0 else 1
        if i<0 and start==1:
            continue
        weight = min(count*8,max(0,i))/8-count
        pos = end+UNIT*weight*(unit_x*side+unit_z*front)
        key(root,f,location=pos)
        offsets = [15.5,-13.5]
        lifts = [0,0]
        if 0<=i<count*8:
            support,j = (i//8)%2, i%8
            swing, lift, *_ = detail.gait.STEP[j]
            if opening:
                offsets = [10,-10]
                offsets[support] += 4-j
                offsets[1-support] += round(swing/4)
                lift = round(.73*lift)
            else:
                offsets[support] = 16-j*4
                offsets[1-support] = swing
            lifts[1-support] = lift
        for j,(ob,u,lift) in enumerate(zip(contacts,offsets,lifts)):
            x = u*UNIT
            location = (x+pos.x,0,.001) if inside else (x,0,.0006+.0002*j)
            key(ob,f,location=location,scale=(.163-.009*lift,.104-.006*lift,1))
    for ob in [root,*contacts]:
        stepped(ob)


def emissive_keys(planes, stops):
    for ob in planes.values():
        emit = next(n for n in ob.active_material.node_tree.nodes if n.type=='EMISSION')
        for f,v in stops:
            key(emit.inputs[1],f,default_value=v)


def passer(s):
    # One umbrella clears the lens, revealing the lone walker beyond it.
    for o in [ob for ob in s.objects if ob.name.startswith('Commuter')]:
        for part in [*o.children,o]:
            if o.name=='Commuter 05':
                part.animation_data_clear()
                part.hide_render = part.hide_viewport = False
            else:
                bpy.data.objects.remove(part,do_unlink=True)
    o = s.objects['Commuter 05']
    o.scale = (-1.09,1.09,1.09)
    for f in range(1,65,2):
        phase = (f-1)*pi/11
        key(o,f,location=(-.91-.098*(f-1),-5.48,.147-.036*abs(sin(phase))))
        for j,leg in enumerate(o.children):
            key(leg,f,rotation_euler=(0,(-1)**j*.42*sin(phase),0))


def studio_sign():
    """At the shop's side door, a cellar sign gives the pan a destination."""
    sec = '14  /  Basement studio'
    b = Batch()
    steel,night = paint('916740',0,.26,.53), paint('211824',0,.34,.17)
    gold, red = lit('ffcc78',3.1),lit('ff543b',2.45)
    b.box(0,.031,0,.936,.087,.45,night)
    b.card(0,-.016,0,.89,.416,lit('53192a',.62))
    for d in (-1,1):
        b.box(0,-.021,.201*d,.889,.016,.012,steel)
        b.box(.44*d,-.021,0,.012,.016,.41,steel)
        b.card(0,-.032,.188*d,.846,.005,red)
    kit.lettering(b,'STUDIO',.091,-.022,.054,.108,gold,spacing=2)
    kit.lettering(b,'B1',.082,-.022,-.083,.087,red,spacing=3)
    for i in range(6):
        b.card(-.292,-.026,.111-.027*i,.026,.027,red)
        for d in (-1,1):
            b.card(-.292+d*.014*i,-.026,-.106+.014*i,.025,.024,red)
    for j in (0,1):
        b.card(-.292,-.026,-.052-j*.028,.026,.029,red)
    b.finish('B1 / rehearsal',sec,shop(4.709,-.034,1.541),kit.SHOP_ANGLE)
    light('Basement spill',shop(4.67,-.31,1.41),'ff7031',4,.29,shop(4.68,0,1.13),False)


def tokyo(s, root, planes):
    passer(s)
    foot_keys(s,root,opening=True)
    # Ease from the depth of the block to the pause outside the shop.
    s.frame_set(1)
    p0 = tuple(root.location)
    s.frame_set(89)
    pm = tuple(root.location)
    s.frame_set(161)
    p1 = tuple(root.location)
    blocking(s,[
        ('00:20   /   Last train',[
            (1,(.15,1.13,1.58),10.95,WALK_YAW,5.6,39,2.8,0,p0),
            (89,(.31,.53,1.36),8.43,WALK_YAW,5.2,39,2.2,0,pm),
            (161,(.52,.08,1.18),5.46,WALK_YAW,4,39,1.85,0,p1),
            (179,(.52,.08,1.18),5.32,WALK_YAW,4,39,1.85,0,p1)]),
    ])
    mark(s,[(27,'Street clears'),(161,'Brake'),(175,'Blink to the office')])
    emissive_keys(planes,[(1,1.25),(52,1.58),(114,1.43),(161,1.53)])


def salary(s, root, planes):
    # Tilt only as far as the next copy. All three identical numbers stay readable.
    face = (0,0,-.205)
    blocking(s,[
        ('00:27.47   /   Lift the payslip',[
            (1,(.04,0,1.129),4.61,-6,8,51,1.16,0,face),
            (40,(.085,0,1.119),3.82,-6,8,51,1.16,0,face)]),
        ('April, May, June   /   Same figure',[
            (41,(9.031,-.047,1.139),1.68,4,0,52,4),
            (64,(9.062,-.047,1.025),1.68,4,0,52,4),
            (73,(9.062,-.047,1.025),1.68,4,0,52,4)]),
        ('Lower the paper   /   Look outside',[
            (74,(.116,0,1.15),2.62,-6,4,51,1.42,0,face),
            (101,(.116,0,1.174),2.52,-6,4,51,1.42,0,face),
            (119,(.116,0,1.174),2.52,-6,4,51,1.42,0,face)]),
    ])


def window(s, root, planes):
    studio_sign()
    foot_keys(s,root)
    # Finish the last crossing over the cut. Earlier walkers are already off set.
    for coat in [o for o in s.objects if o.name.startswith('Commuter ')]:
        s.frame_set(121)
        prior = [leg.rotation_euler.y for leg in coat.children]
        s.frame_set(123)
        x0 = coat.location.x
        s.frame_set(125)
        x,y,z = coat.location
        if abs(x)>6:
            continue
        now = [leg.rotation_euler.y for leg in coat.children]
        for obj in [coat,*coat.children]:
            key(obj,125,hide_render=False,hide_viewport=False)
            key(obj,180,hide_render=True,hide_viewport=True)
        for f in range(127,181,2):
            phase = (f-125)*pi/8
            swings = [v*cos(phase)-u*sin(phase) for u,v in zip(prior,now)]
            for leg,turn in zip(coat.children,swings):
                key(leg,f,rotation_euler=(0,turn,0))
            key(coat,f,location=(x+(f-125)*(x-x0)/2,y,.147-.068*abs(swings[0]/.47)))
    x,y,z = STREET_END
    p = tuple(STREET_END)
    s.frame_set(1)
    start = tuple(root.location)
    # Preserve one screen direction through the pull-back, first step and glance.
    # The wallet remains below the face when cutting back from the price.
    blocking(s,[
        ('00:32.43   /   Leave her in the crowd',[
            (1,(start[0]+.11,start[1],1.531),3.03,WALK_YAW,4,51,1.24,0,start),
            (110,(start[0]+.36,start[1],1.29),9.19,WALK_YAW,6,51,1.4,0,start),
            (124,(start[0]+.36,start[1],1.29),9.22,WALK_YAW,6,51,1.4,0,start)]),
        ('00:37.58   /   Walk into the window light',[
            (125,(.34,.11,1.223),7.02,WALK_YAW,5,50,1.8,0,start),
            (157,(.756,.08,1.223),6.48,WALK_YAW,5,50,1.8,0,p),
            (172,(.78,.08,1.223),6.46,WALK_YAW,5,50,1.8,0,p)]),
        ('Eyes lead   /   Find the red guitar',[
            (173,(x+.233,y,1.518),2.73,14,3,54,1.5,0,p),
            (189,(x+.233,y,1.518),2.73,14,3,54,1.5,0,p),
            (204,(x+.324,y,1.518),2.73,14,3,54,1.7,0,shop(.84,.24,1.10))]),
        ('Cresting wave   /   Follow the strings',[
            (205,shop(.79,.18,1.162),2.99,SHOP_YAW,0,37,3.1),
            (228,shop(.82,.18,.94),1.86,SHOP_YAW,0,37,3.1)]),
        ('00:41.91   /   Count the change',[
            (229,(x+.132,y,1.163),1.51,14,3,55,1.9,0,p),
            (251,(x+.132,y,1.239),1.47,14,3,55,1.9,0,p),
            (256,(x+.132,y,1.239),1.47,14,3,55,1.9,0,p)]),
        ('The wish   /   Chrome',[
            (257,shop(.859,.18,.817),1.49,SHOP_YAW,0,55,2.6),
            (265,shop(.859,.18,.817),1.49,SHOP_YAW,0,55,2.6)]),
        ('The cost   /   Read the tag',[
            (266,shop(1.12,-.02,.598),.966,SHOP_YAW,0,55,2.6),
            (280,shop(1.12,-.02,.598),.966,SHOP_YAW,0,55,2.6)]),
        ('Close the purse   /   Follow her gaze',[
            (281,(x+.175,y,1.445),2.69,14,3,54,1.7,0,p),
            (315,(x+.175,y,1.445),2.69,14,3,54,1.7,0,p)]),
        ('00:45.54   /   Ochanomizu',[
            (316,shop(1.21,-.43,2.46),5.06,27,-4,39,2.1),
            (333,shop(2.69,-.43,2.36),5.06,27,-4,39,2.1)]),
        ('Across the display   /   Down to B1',[
            (334,shop(2.044,.04,1.313),3.36,29,1,38,2),
            (351,shop(4.181,.04,1.431),2.94,31,1,38,2),
            (366,shop(4.705,-.04,1.53),1.873,33,1,38,2),
            (372,shop(4.709,-.04,1.53),1.855,33,1,38,2)]),
    ])


def build(name):
    source, poster, gain, tint = SETTINGS[name]
    bpy.ops.wm.open_mainfile(filepath=str(SHOTS/(source+'.blend')))
    s = kit.scene = bpy.context.scene
    kit.groups.clear()
    kit.materials.clear()
    s.name = name
    s.frame_end = detail.LENGTHS[name]
    s.frame_set(1)
    s.timeline_markers.clear()
    s.render.filepath = '//../../../renders/direction/'+name+'/f'
    s.camera.animation_data_clear()
    s.camera.data.animation_data_clear()
    s.camera.data.dof.focus_object = None
    root = next(ob.parent for ob in s.objects if ob.get('B3'))
    root.animation_data_clear()
    for ob in list(s.objects):
        if ob.get('B3'):
            bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    close = name=='Window'
    root,planes = actor(s, [(1,name,'3qR',False)], gain, root, tint,
                        MANIFEST.with_name('close.json') if close else MANIFEST,
                        'close' if close else 'normal')
    globals()[name.lower()](s,root,planes)
    save(s,poster,V2)


# In the shot before the lights change, the wrist is already up. Match projection
# across this cut, changing only the clothes, colour and practical lighting.
STRIKE = ((.07,0,.855),5.3,0,2,49,1.84,0,(0,0,.004))


def stage_pedal(s):
    # Use the actual insert prop as a small practical at the right shoe.
    # Parent only copies, so the macro set and the foot contact stay untouched.
    sec = '08  /  Onstage pedal'
    root = kit.add_object('Pedal under toe',None,sec)
    root.location = (.28,-.205,.003)
    root.rotation_euler.z = radians(166)
    for name in ('ProCo / RAT','Latching switch','DISTORTION','FILTER','VOLUME','RAT','PRO CO','Jack','Jack.001'):
        origin = s.objects[name]
        ob = origin.copy()
        ob.animation_data_clear()
        ob.parent=root
        ob.location.x -= 9
        if name=='ProCo / RAT':
            # The original mesh also contains the close-up studio floor.
            ob.data=origin.data.copy()
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z < 0],context='VERTS')
            bm.to_mesh(ob.data)
            bm.free()
        kit.groups[sec].objects.link(ob)


def drive(s,root,planes):
    stage_pedal(s)
    # Dim just the centre footlight behind the player's stance.
    truss=s.objects['Lamps & truss'].data
    truss.materials.append(paint('312a43',0,.4,.45))
    for face in truss.polygons:
        x,y,z=face.center
        if abs(x)<.12 and 1.82<y<1.84 and abs(z-.35)<.12:
            face.material_index=len(truss.materials)-1
    for index,name in enumerate(('Sole shadow','Sole shadow.001')):
        shadow=s.objects[name]
        shadow.animation_data_clear()
        for f in (*range(1,117,2),*range(192,228,2)):
            step=detail.stance(f)
            x,lift=((-13.5+step.left,step.lift_l),(15+step.right,step.lift_r))[index]
            key(shadow,f,location=(x*UNIT,0,.001),scale=(.20-.009*lift,.112-.006*lift,1))
        stepped(shadow)
    emissive_keys(planes,[(1,1.83),(6,2.24),(18,1.67),(49,1.76),
                           (74,1.91),(99,1.71),(116,1.58),(191,1.6),
                           (192,2.63),(202,1.86),(227,1.79)])
    # The insert alternates once from above to the contact plane. Hold through
    # the hit, then follow the pulse back to its source at the downstroke.
    blocking(s,[
        ('00:52.71   /   First downstroke',[
            (1,*STRIKE),(17,(.035,0,.805),5.47,0,2,49,1.85,0,(0,0,.004)),
            (30,(.035,0,.805),5.47,0,2,49,1.85,0,(0,0,.004))]),
        ('Pick to frets   /   Travel with the slide',[
            (31,(-.081,0,.879),1.63,0,0,50,2.4),
            (43,(-.081,0,.879),1.63,0,0,50,2.4),
            (59,(.162,0,.942),1.63,0,0,50,2.4),
            (64,(.162,0,.942),1.63,0,0,50,2.4)]),
        ('Eyes shut   /   Let the phrase breathe',[
            (65,(.102,0,1.352),2.16,0,2,50,1.46,0,(0,0,.004)),
            (88,(.102,0,1.352),2.04,0,2,50,1.46,0,(0,0,.004))]),
        ('Look down   /   Locate the switch',[
            (89,(.136,0,.97),5.73,0,4,49,2.3,0,(0,0,.004)),
            (105,(.136,0,.97),5.73,0,4,49,2.3,0,(0,0,.004)),
            (116,(.166,0,.814),5.73,0,4,49,2.3,0,(0,0,.004))]),
        ('00:57.56   /   RAT',[
            (117,(9,.002,.032),.361,-6,58,49,6.3),
            (139,(9,-.009,.034),.306,-6,58,49,6.3)]),
        ('Sole   /   Stay on contact',[
            (140,(8.992,-.023,.053),.277,-4,17,49,6.3),
            (151,(8.992,-.023,.053),.277,-4,17,49,6.3),
            (158,(8.992,-.023,.053),.277,-4,17,49,6.3),
            (167,(8.992,-.023,.053),.277,-4,17,49,6.3)]),
        ('Signal   /   The wave runs out',[
            (168,(9,-.008,.038),.277,-6,58,49,6.3),
            (191,(9,-.008,.038),.447,-6,58,49,6.3)]),
        ('Rebound   /   Return to the player',[
            (192,(.076,0,.963),3.85,0,2,49,1.75,-1.4,(0,0,.004)),
            (206,(.034,0,.88),5.49,0,2,49,1.94,0,(0,0,.004)),
            (227,(.034,0,.88),5.49,0,2,49,1.94,0,(0,0,.004))]),
    ])
    mark(s,[(15,'Plant'),(19,'First lunge'),(109,'Lift'),(151,'Contact  /  Click'),
            (158,'Release'),(206,'Throw back'),(220,'Second lunge')])


def rehearsal_guitar(s):
    """Repeat the window silhouette beside the stack before she takes it."""
    with bpy.data.libraries.load(str(SHOTS/'B_window.blend'),link=False) as (_,dst):
        dst.objects=['620  /  six strings']
    guitar=dst.objects[0]
    s.collection.objects.link(guitar)
    guitar.name='The red guitar  /  before the first chord'
    guitar.location=(.744,.317,.13)
    guitar.scale=(1.087,)*3
    guitar.rotation_euler=(radians(-8),radians(-9),radians(-6))
    key(guitar,1,hide_render=False,hide_viewport=False)
    key(guitar,80,hide_render=True,hide_viewport=True)
    metal=paint('54465a',0,.3,.6)
    b=Batch()
    for sign in (-1,1):
        b.rod((.724,.386,.389),(.724+sign*.207,.23,.02),.012,metal)
        b.rod((.724+sign*.095,.44,.137),(.724+sign*.095,.246,.137),.012,metal)
        b.rod((.724+sign*.095,.246,.137),(.724+sign*.095,.246,.19),.011,metal)
    b.rod((.724,.386,.389),(.724,.6,.019),.012,metal)
    b.rod((.724,.386,.389),(.644,.456,.734),.012,metal)
    b.finish('Guitar cradle','07  /  Before the lights')
    light('Fireglo bounce',(.39,-.27,.82),'ff9160',8,.4,(.744,.317,.34))


def pinch_shapes():
    """Local pixels at the Volume axis. Negative y goes up to the index finger."""
    return [
        ('0',[-110,38,-65,13,-58,1,-51,-6,-43,-14,-31,-21,-15,-23,1,-23,7,-20,9,-16,5,-13,-13,-13,-25,-10,-19,4,-13,9,1,9,10,12,10,17,4,21,-11,24,-27,32,-43,35,-85,65,-110,70]),
        ('c',[-98,39,-62,12,-53,-3,-34,-17,-14,-20,-7,-17,-23,-9,-20,4,-14,10,2,10,9,13,9,17,3,20,-16,25,-29,31,-44,34,-92,65]),
        ('d',[-58,10,-52,-3,-37,-15,-26,-15,-22,-7,-21,1,-18,7,-12,11,-13,19,-31,25,-45,25]),
        ('e',[-58,9,-51,-2,-38,-12,-33,-11,-33,0,-27,2,-27,6,-17,10,-11,11,-10,19,-29,28,-46,30]),
        ('f',[-87,32,-61,12,-54,1,-43,-7,-36,-5,-34,10,-28,11,-23,15,-20,23,-44,30,-82,52]),
        ('g',[-83,31,-58,10,-49,2,-46,6,-50,14,-40,12,-41,18,-59,24,-77,42]),
        ('c',[-56,3,-43,-14,-30,-21,-15,-22,1,-22,7,-19,8,-16,4,-14,-13,-14,-28,-10,-42,3]),
        ('f',[-56,3,-43,-13,-30,-20,-14,-21,2,-21,7,-18,6,-16,-14,-16,-28,-12,-44,2]),
        ('g',[-55,0,-43,-13,-29,-20,-12,-21,2,-21,5,-19,-15,-19,-29,-16,-42,-9]),
        ('h',[-40,-15,-32,-20,-18,-21,-21,-19,-33,-17]),
        ('j',[-2,-21,3,-21,7,-19,8,-16,4,-16,0,-18]),
        ('l',[1,-21,4,-20,5,-19,2,-19]),
        ('d',[-50,2,-42,-5,-32,-10,-26,-10,-26,-6,-34,-4,-43,3]),
        ('f',[-42,-3,-36,-7,-28,-8,-28,-6,-37,-2,-44,5]),
        ('c',[-45,6,-35,2,-29,2,-27,5,-37,6,-43,8]),
        ('f',[-40,5,-33,3,-29,4,-35,5]),
        ('d',[-39,16,-31,10,-21,11,-15,10,1,10,8,13,8,17,3,19,-15,23,-24,28,-30,27]),
        ('f',[-43,18,-32,11,-20,12,-13,11,1,11,7,13,7,17,0,18,-15,21,-28,27,-38,27]),
        ('g',[-43,17,-32,12,-21,12,-15,11,1,11,6,13,-13,14,-26,16,-34,22]),
        ('j',[-2,13,5,12,9,14,9,17,5,18,-2,18,-4,16]),
        ('l',[-1,13,5,13,8,15,0,15]),
        ('h',[-2,13,2,13,2,14,-2,14]),
        ('m',[-92,27,-65,10,-50,34,-78,55]),
        ('o',[-86,25,-65,11,-61,18,-83,38]),
        ('0',[-130,34,-70,9,-51,42,-89,85,-130,85]),
        ('8',[-128,37,-71,11,-54,42,-89,82,-130,82]),
        ('9',[-122,36,-71,11,-67,18,-92,33]),
        ('7',[-119,65,-65,31,-54,42,-93,78]),
    ]


def volume_knob(s):
    """Pinch the physical knob. Pointer and pads share their rotation centre."""
    sec='09  /  Volume'
    cx=1.454
    b=Batch()
    ink,brass=paint('211624',0,.29,.42),paint('eaaf68',0,.27,.42,.16)
    b.rod((0,.005,0),(0,0,0),.0184,ink,40)
    b.rod((0,0,0),(0,-.001,0),.0155,brass,40)
    b.rod((0,-.0011,0),(0,-.0015,0),.0137,paint('8b5238',0,.25,.37,.23),40)
    b.rod((0,-.0016,.002),(0,-.0016,.014),.00125,lit('fff1cb',2.6),6)
    knob=b.finish('Volume / live pointer',sec,(cx,.864,.91))
    b=Batch()
    unit=.00124
    # A small cel on the macro set. Batch its scanlines into one object.
    for k,(color,points) in enumerate(pinch_shapes()):
        pts=list(zip(points[::2],points[1::2]))
        mat=lit(detail.b.PAL[color],1.25)
        for y in range(min(points[1::2]),max(points[1::2])):
            cuts=sorted(round(x+(y-v)*(u-x)/(w-v)) for (x,v),(u,w) in zip(pts,pts[1:]+pts[:1])
                        if min(v,w)<=y<max(v,w))
            for x,u in zip(cuts[::2],cuts[1::2]):
                b.card((x+u)*unit/2,-k*.000035,-(y+.5)*unit,(u-x+1.01)*unit,unit*1.01,mat)
    hand=b.finish('Index and thumb / burgundy nail',sec)
    hand.visible_shadow=False
    for f,tx,tz,a in [(60,-.128,-.082,-13),(62,-.078,-.041,-13),(66,-.008,-.002,-13),
                      (68,0,0,-13),(70,0,0,-13),(77,0,0,11),(79,0,0,11),
                      (82,-.036,-.02,11),(85,-.13,-.09,11)]:
        key(hand,f,location=(cx+tx,.859,.91+tz),rotation_euler=(0,radians(a),0))
    for f,ang in [(60,-8),(70,-8),(77,16)]:
        key(knob,f,rotation_euler=(0,radians(ang),0))
    key(hand,1,hide_render=True,hide_viewport=True)
    key(hand,60,hide_render=False,hide_viewport=False)
    key(hand,86,hide_render=True,hide_viewport=True)
    glow=light('Tube flare',(1.461,.687,.962),'ff7924',0,.075)
    for f,e in [(1,0),(70,0),(77,1.23),(85,.25),(86,0)]:
        key(glow.data,f,energy=e)
    # Start the lens effect at the gesture, rather than drifting on the logo.
    tree=s.compositor_effects[0].node_group
    fx=next(n for n in tree.nodes if n.type=='LENSDIST')
    tree.animation_data_clear()
    for f,v in [(1,0),(70,0),(78,.039),(85,.055),(86,.007),(108,.002),(115,.015)]:
        key(fx.inputs['Dispersion'],f,default_value=v)
        key(fx.inputs['Distortion'],f,default_value=-.45*v)


def backline(s,root,planes):
    foot_keys(s,root,inside=True)
    rehearsal_guitar(s)
    volume_knob(s)
    blocking(s,[
        ('00:47.92   /   See the borrowed guitar',[
            (1,(.151,0,.993),6.59,0,3,47,2.1,0,(-.8,0,.004)),
            (33,(.49,0,.993),6.06,0,3,47,2.1,0,(0,0,.004)),
            (42,(.49,0,.993),6.06,0,3,47,2.1,0,(0,0,.004))]),
        ('Follow her glance   /   Marshall',[
            (43,(1.4,.85,.717),1.95,7,2,51,2.8),
            (59,(1.423,.85,.752),1.722,7,2,51,2.8)]),
        ('Reach   /   Turn up',[
            (60,(1.454,.861,.909),.282,1,0,51,3.2),
            (85,(1.454,.861,.909),.282,1,0,51,3.2)]),
        ('Find the strings   /   Wrist rises',[
            (86,(.093,0,1.13),3.43,0,2,49,1.62,0,(0,0,.004)),
            (109,*STRIKE),(115,*STRIKE)]),
    ])
    mark(s,[(70,'Pinch'),(77,'Voltage'),(110,'Anticipation')])

