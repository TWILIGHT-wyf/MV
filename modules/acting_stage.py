"""CH-009. Backlit club, stepped picking, and a switch contact insert."""
from math import sin,cos,pi,radians
from random import Random
import bpy
from mathutils import Vector
from modules.acting_common import (setup,mark,shoot,save,actor,key,kit,lit,paint,light,
                                   Batch,type_mesh)
from assets.characters.hero.b3.build_cel import PAL

RIG = '02  /  Cyclorama & truss'
AMP = '03  /  Backline'
FX = '04  /  Kick lights'
RAT = '05  /  Stompbox'
HIT = 151
X = 9
TOP = .036
RNG = Random(621)


def lamp(color,steps):
    m = lit(color,steps[0][1]).copy()
    node = next(n for n in m.node_tree.nodes if n.type=='EMISSION')
    for f,k in steps:
        key(node.inputs[1],f,default_value=k)
    return m


def cable(name,points,radius,mat,section):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 2
    path = data.splines.new('BEZIER')
    path.bezier_points.add(len(points)-1)
    for pt,xyz in zip(path.bezier_points,points):
        pt.co = xyz
        pt.handle_left_type = pt.handle_right_type = 'AUTO'
    ob = kit.add_object(name,data,section)
    data.materials.append(mat)
    return ob


def stage(s):
    ink = paint('191422',0,.32,.21)
    steel = paint('8c7797',0,.23,.55)
    leather = paint('261d27',0,.58,.08)
    brass = paint('d6944f',0,.26,.45)
    ivory = lit('ffd28b',3.3)
    red = lamp('ff1845',[(1,3),(20,13),(27,3),(50,1),(83,8),(100,2),(114,13),(175,2),
                          (192,25),(200,5),(211,14),(227,4)])
    aqua = lamp('26ccff',[(1,14),(23,3),(41,8),(65,19),(87,2),(111,10),(176,1),
                          (193,3),(210,17),(227,4)])
    b = Batch()
    for i in range(-19,20):
        b.box(0,i*.22,-.057,10,.218,.108,paint(RNG.choice(('342236','302037','211832')),0,.23,.42))
    for j in range(52):
        x = j*.203-5
        b.box(x,3.54,1.9,.196,.1,4,leather)
        b.box(x+.039,3.45,1.9,.091,.13,4,ink)
        if j%6==0:
            b.box(x,3.35,1.44,.037,.036,2.7,red if j%12 else aqua)
    for row in (.24,2.53,2.73):
        for y in (1.96,2.23):
            b.rod((-4,y,row),(4,y,row),.023,steel)
    for i in range(-15,15):
        x = i*.246
        b.rod((x,1.96,2.53+(.2 if i%2 else 0)),(x+.246,1.96,2.53+(.2 if not i%2 else 0)),.011,steel)
    for i in range(-4,5):
        x = .76*i
        for z in (.35,2.35):
            b.rod((x,2.18,z),(x,1.88,z),.14,ink,16)
            b.rod((x,1.88,z),(x,1.84,z),.127,steel,16)
            b.rod((x,1.835,z),(x,1.827,z),.112,red if i%2 else aqua,20)
        if i%2:
            for a in range(3):
                for j in range(5):
                    b.rod((x+.139*a-.139,2.34,1.4+j*.147),
                          (x+.139*a-.139,2.31,1.4+j*.147),.049,ivory,12)
    b.finish('Lamps & truss',RIG)
    for x,y in [(-1.04,.67),(1.43,1.06)]:
        b = Batch()
        b.box(0,0,.427,.83,.37,.802,ink)
        b.box(0,-.183,.427,.767,.025,.741,brass)
        b.box(0,-.205,.427,.754,.019,.728,leather)
        for i in range(88):
            b.card(0,-.217,.076+i*.008,.74,.002,ink)
        for dx in (-.34,.34):
            for dz in (.051,.794):
                b.box(dx,0,dz,.087,.402,.055,steel)
        b.box(0,.01,.962,.784,.328,.25,ink)
        b.box(0,-.158,.914,.728,.023,.082,brass)
        b.box(0,-.143,1.093,.71,.036,.012,brass)
        for j in range(9):
            b.rod((-.18+j*.051,-.169,.91),(-.18+j*.051,-.188,.91),.018,ink)
            b.rod((-.18+j*.051,-.188,.91),(-.18+j*.051,-.192,.91),.013,brass)
        b.card(-.304,-.173,.914,.027,.039,lit('ff3513',8))
        b.finish('Stack',AMP,(x,y,0),bevel=.009)
        logo = type_mesh('Marshall',(x,y-.223,.626),.399,lit('ffeac9',1.14),AMP)
        logo.data.shear = .31
    b = Batch()
    b.rod((.89,-.055,0),(.89,-.055,1.365),.014,steel,12)
    b.rod((.89,-.055,1.365),(.52,-.082,1.501),.012,ink)
    b.rod((.624,-.09,1.51),(.406,-.101,1.535),.032,ink)
    b.rod((.475,-.10,1.53),(.401,-.1,1.54),.041,steel,12)
    for j in range(3):
        a = 2*pi*j/3
        b.rod((.89,-.055,.15),(.89+.255*cos(a),-.055+.255*sin(a),.007),.012,ink)
    b.finish('Vocal boom',AMP,(.12,0,-.004))
    cable('Mic cable',[(.61,-.08,1.513),(.74,-.08,.94),(.836,-.07,.066),
                       (1.08,-.43,.017),(.03,-.39,.017),(-1.35,-.21,.017),(-1.64,.045,.026),(-1.7,.18,.082),
                       (-1.64,.35,.406),(-1.37,.46,.91)],.009,ink,AMP).location.x = .12
    with bpy.data.libraries.load(str(kit.ROOT/'marunouchi_optics.blend')) as (_,dst):
        dst.materials = ['Actress • contact falloff']
    for i,x in enumerate((-.181,.2)):
        b = Batch()
        b.face([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],dst.materials[0])
        ob = b.finish('Sole shadow',AMP,(x,0,.001))
        ob.scale = (.248,.144,1)
        ob.visible_shadow = False
    # Haze catches moving spots without applying a global colour veil to the pedal.
    mist,tree,out = kit.mat_tree('Stage smoke')
    volume = tree.nodes.new('ShaderNodeVolumePrincipled')
    volume.inputs['Density'].default_value = .076
    volume.inputs['Anisotropy'].default_value = .34
    volume.inputs['Color'].default_value = (.77,.68,.85,1)
    tree.links.new(volume.outputs[0],out.inputs['Volume'])
    b = Batch()
    b.box(0,1.85,2.22,10,4.1,4.52,mist)
    b.finish('Smoke',FX).display_type = 'WIRE'
    for i,x in enumerate((-2.08,-1.12,-.38,.38,1.12,2.08)):
        color = 'ff1641' if i%2 else '249aff'
        data = bpy.data.lights.new('Ribbon','SPOT')
        data.color = kit.linear(color)
        data.spot_size = radians(16+4*(i%2))
        data.spot_blend = .44
        data.use_shadow = False
        ob = kit.add_object('Ribbon',data,FX)
        ob.location = (x,1.6,2.62)
        for f in (1,18,33,49,69,85,101,116,188,198,215,227):
            dest = Vector((-x*.88+sin(f*.071+i*1.41),-.81,.08))
            key(ob,f,rotation_euler=(dest-ob.location).to_track_quat('-Z','Y').to_euler())
            key(data,f,energy=RNG.uniform(290,870))
    for x,color in ((-1.6,'ff2349'),(1.6,'368aff')):
        light('Rim',(x,.97,1.56),color,55,.48,(.1,0,.74),True)
    light('Stage key',(0,-1.8,2.89),'ffb776',46,1.4,(0,0,.46),True)
    b = Batch()
    for i in range(390):
        b.card(RNG.uniform(-2.51,2.51),RNG.uniform(-.7,2.94),RNG.uniform(-.4,2.72),
               RNG.uniform(.002,.011),RNG.uniform(.003,.017),RNG.choice((ivory,red,aqua)))
    dust = b.finish('Motes',FX)
    key(dust,1,location=(0,0,0))
    key(dust,227,location=(.89,0,1.04))
    s.eevee.volumetric_samples = 28
    s.eevee.volumetric_tile_size = '4'


def stompbox():
    dark = paint('151322',0,.55,.09)
    black = paint('0f0d18',0,.41,.19)
    metal = paint('beb2b6',0,.18,.63,.1)
    white = lit('fff2da',1.23)
    red = lamp('ff0b18',[(1,.14),(150,.14),(151,40),(154,11),(188,18)])
    b = Batch()
    for j in range(-9,10):
        b.box(0,j*.06,-.018,.98,.0595,.034,paint('3b263c' if j%2 else '261c2b',0,.28,.22))
    b.box(0,0,.018,.095,.115,.036,dark)
    b.box(0,0,.005,.096,.116,.005,black)
    b.box(0,-.031,.036,.092,.044,.0018,black)
    for x in (-.044,.044):
        b.box(x,.018,.036,.0007,.069,.0005,white)
    for y in (-.0165,.0525):
        b.box(0,y,.036,.088,.0007,.0005,white)
    for x in (-.039,.039):
        for y in (-.051,.045):
            b.rod((x,y,.036),(x,y,.037),.002,metal)
            b.box(x,y,.037,.0026,.0004,.0002,black)
    for j,x in enumerate((-.028,0,.028)):
        y = .027
        b.rod((x,y,.036),(x,y,.037),.0111,metal,24)
        b.rod((x,y,.037),(x,y,.05),.0102,black,32)
        b.rod((x,y,.05),(x,y,.0504),.0085,dark,28)
        a = (.86,-.41,.4)[j]
        b.rod((x,y,.0505),(x+.009*sin(a),y+.009*cos(a),.0505),.00075,white)
        for i in range(-5,6):
            a = i*.48
            b.rod((x+.0126*sin(a),y+.0126*cos(a),.0365),
                  (x+.014*sin(a),y+.014*cos(a),.0365),.00038,white,5)
    b.rod((0,-.005,.036),(0,-.005,.038),.0032,metal,18)
    b.rod((0,-.005,.038),(0,-.005,.04),.0025,red,16,.0016)
    b.rod((0,-.034,.036),(0,-.034,.04),.011,metal,6)
    b.rod((0,-.034,.04),(0,-.034,.043),.006,black,16)
    for x in (-.035,.035):
        b.rod((x,.056,.021),(x,.079,.021),.0075,metal,16)
        b.rod((x,.079,.021),(x,.106,.021),.007,black,16)
        d = 1 if x>0 else -1
        cable('Jack',[(X+x,.103,.021),(X+x,.133,.021),(X+d*.082,.175,.012),
                      (X+d*.169,.129,.006),(X+d*.234,-.07,.006)],.0037,black,RAT)
    b.finish('ProCo / RAT',RAT,(X,0,0),bevel=.00065)
    b = Batch()
    b.rod((0,0,.041),(0,0,.05),.0042,metal,16)
    b.rod((0,0,.05),(0,0,.053),.008,metal,20)
    b.rod((0,0,.053),(0,0,.0534),.0064,white,20)
    switch = b.finish('Latching switch',RAT,(X,-.034,0),bevel=.00025)
    for f,d in [(1,0),(150,0),(151,.006),(155,.006),(158,0)]:
        key(switch,f,location=(X,-.034,-d))
    for name,x,y,w in [('DISTORTION',-.028,.046,.023),('FILTER',0,.046,.015),('VOLUME',.028,.046,.018),
                       ('RAT',0,.002,.046),('PRO CO',0,-.012,.013)]:
        ob = type_mesh(name,(X+x,y,.0369),w,white,RAT)
        ob.rotation_euler.x = 0
        if name=='RAT':
            ob.data.shear = .16
            ob.data.offset = .022
    light('Violet edge',(X+.14,.12,.171),'339dff',2.2,.063,(X,0,.02),True)
    light('Crimson edge',(X-.13,.035,.107),'ff1939',1.6,.063,(X,0,.02),True)
    light('Top',(X+.02,-.05,.26),'ffcc9a',.57,.14,(X,0,.01),True)
    flash = light('Signal',(X,-.006,.052),'ff0a12',0,.012)
    for f,e in [(1,0),(150,0),(151,1.6),(155,.071),(176,.12),(182,.25)]:
        key(flash.data,f,energy=e)
    for i in range(4):
        b = Batch()
        for j in range(72):
            def ring(q):
                return (cos(q*pi/36),sin(q*pi/36),0)
            b.rod(ring(j),ring(j+1),.008,lit('ff1034',6),5)
        pulse = b.finish('Signal ring',RAT,(X,-.034,.041))
        for f,w in [(0,.0001),(1,.015),(11,.31),(18,.62)]:
            key(pulse,HIT+i*5+f,scale=(w,)*3)
    shoe(switch)


def shoe(switch):
    # Side insert. A pixel is 3.8 mm. Origin is the sole's contact with the button.
    b = Batch()
    u = .0038
    def fill(c,pts,z):
        for y in range(min(q[1] for q in pts),max(q[1] for q in pts)):
            cuts = sorted(round(a+(y-h)*(x-a)/(k-h)) for (a,h),(x,k) in zip(pts,pts[1:]+pts[:1])
                          if min(h,k)<=y<max(h,k))
            for a,x in zip(cuts[::2],cuts[1::2]):
                b.card((a+x)*u*.5,-z*.0001,(y+.5)*u,(x-a+1)*u,u*1.005,lit(PAL[c],1.1))
    fill('0',[(-53,2),(-49,34),(-51,75),(-21,75),(-22,23),(-10,14),
              (5,11),(10,8),(10,1),(4,0),(-19,0),(-24,2),(-36,2),(-37,0),(-53,0)],0)
    fill('2',[(-51,6),(-48,38),(-48,76),(-23,76),(-24,20),(-15,13),
              (5,10),(8,6),(-9,4),(-24,5)],1)
    fill('1',[(-48,29),(-44,76),(-26,76),(-24,32),(-41,20),(-23,24),(-21,19),(-50,16)],2)
    fill('3',[(-48,19),(-32,27),(-24,26),(-33,24)],3)
    fill('0',[(-49,12),(-47,16),(-24,18),(-19,14),(-26,11),(-33,14)],4)
    fill('4',[(-28,17),(-20,15),(-14,11),(-22,14)],5)
    fill('5',[(-18,12),(2,9),(6,7),(-12,8)],6)
    fill('w',[(-8,10),(3,9),(5,8),(-6,9)],7)
    fill('k',[(-46,5),(-32,4),(-21,4),(3,3),(6,4),(8,6),(-4,5)],8)
    fill('v',[(5,10),(8,9),(10,6),(10,4),(8,5)],8)
    foot = b.finish('B3 / black leather',RAT)
    for f,z,a,dx in [(1,.42,-8,-.12),(136,.30,-7,-.07),(142,.146,8,-.018),
                     (148,.077,5,-.005),(150,.0534,0,0),(151,.0474,0,0),
                     (155,.0474,0,0),(158,.0534,0,0),(163,.108,-7,-.01),
                     (171,.267,-14,-.12),(181,.45,-6,-.21)]:
        key(foot,f,location=(X+dx,-.035,z),rotation_euler=(0,radians(a),0))
    for f in (150,151,155,158):
        kit.scene.frame_set(f)
        assert abs(foot.location.z-(switch.location.z+.0534))<.00001


def distortion(s):
    tree = s.compositor_effects[0].node_group
    out = next(n for n in tree.nodes if n.type=='GROUP_OUTPUT')
    prev = out.inputs[0].links[0].from_socket
    fx = tree.nodes.new('CompositorNodeLensdist')
    fx.location = (1050,400)
    out.location.x = 1290
    tree.links.new(prev,fx.inputs['Image'])
    tree.links.new(fx.outputs[0],out.inputs[0])
    fx.inputs['Fit'].default_value = True
    for f,w in [(1,0),(150,0),(151,.228),(158,.03),(168,.146),(176,.01),
                (190,.042),(192,.184),(212,.027),(221,.096),(227,.017)]:
        key(fx.inputs['Dispersion'],f,default_value=w)
        key(fx.inputs['Distortion'],f,default_value=-.23*w)


def build():
    s = setup('C_drive',227)
    stage(s)
    root,planes = actor(s,[(1,'play','3qR',True)],1.56,tint=(1.09,.86,1.13))
    root.location.z = .004
    for o in planes.values():
        tree = o.active_material.node_tree
        emi = next(n for n in tree.nodes if n.type=='EMISSION')
        for f,v in [(1,1.77),(21,2.6),(25,1.58),(56,1.74),(81,2.36),(94,1.78),
                    (108,2.74),(113,1.62),(191,1.9),(193,3.44),(203,1.67),(227,1.96)]:
            key(emi.inputs[1],f,default_value=v)
    stompbox()
    distortion(s)
    mark(s,[(1,'00:52.71   /   Live'),(31,'Pick'),(49,'Frets'),(65,'Breath'),(89,'Downbeat'),
            (117,'00:57.56   /   RAT'),(141,'Heel'),(151,'Contact'),(176,'Current'),(192,'Return')])
    for f,x,z,d,yaw,pitch,roll in [
        (1,.114,.962,5.35,-11,2,-6),(30,.103,1.148,3.79,1,0,-1),
        (31,-.094,.952,1.45,3,1,3),(48,-.063,.947,1.14,6,0,7),
        (49,.259,1.125,1.339,6,1,2),(64,.266,1.044,1.19,10,1,-5),
        (65,.077,1.466,2.217,-7,0,3),(88,.067,1.477,1.738,-2,1,-7),
        (89,.075,1.157,3.64,-9,1,-7),(116,.158,.895,5.9,8,3,5),
        (192,.113,1.106,3.42,8,3,6),(209,.131,1.196,3.94,-4,2,-3),
        (227,.096,1.01,5.83,-11,4,-7)]:
        shoot(s,f,(x,0,z),d,yaw,pitch,49,1.12,roll,(0,0,.004))
    for f,x,y,z,d,az,el,roll in [
        (117,0,0,.029,.362,-17,58,-7),(140,0,-.003,.031,.276,-4,53,-2),
        (141,-.011,-.022,.048,.293,-14,21,-6),(150,0,-.028,.046,.217,-10,22,-2),
        (151,0,-.028,.039,.198,-10,21,2),(158,-.002,-.024,.049,.229,-9,22,0),
        (175,0,-.012,.045,.327,-1,30,4),(176,0,-.005,.037,.188,2,60,5),
        (191,0,-.005,.037,.144,3,72,-5)]:
        shoot(s,f,(X+x,y,z),d,az,el,40,6.3,roll)
    save(s,16)


