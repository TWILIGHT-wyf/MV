"""The rooftop becomes a live venue on the cut out of the red rehearsal room."""
from math import sin, cos, pi, radians
import bpy
import bmesh
from mathutils import Vector
from modules.acting_common import Batch, kit, key, paint, lit
from modules.acting_stage import lamp
from modules import acting_direction as d, arena_players, concert_floor
from modules.acting_phrases import ATTACKS

SECTION='10 / Live at midnight'
REVEAL=48


def lamps():
    # Three banks answering each other. A warm centre belongs to the lead.
    def bank(color,off,on,offset):
        seq=[(1,off)]
        for i,f in enumerate(ATTACKS['Midnight']):
            if f<REVEAL or ((i+offset)%3 and f not in (48,239,322,451)):
                continue
            seq.extend(((f-1,off),(f,on),(f+4,off*1.45)))
        return lamp(color,seq)
    return bank('ff365d',1.7,9.2,0),bank('66beff',1.56,8,1),bank('ffbb79',1.9,7.2,2)


def deck(s,lights):
    rose,blue,gold=lights
    ink=lit('0b0b1e',1)
    navy=lit('16162d',1)
    steel=lit('363550',1)
    chrome=lit('757594',1)
    ruby=lit('742041',1.25)
    # Retain the sky and broken reflections, cutting off the old floor at the lip.
    for ob in s.objects:
        if not ob.name.startswith('Water /'):
            continue
        if 'horizon' in ob.name:
            ob.location.z=-1.86
        else:
            me=ob.data
            bm=bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y< -1.23],context='VERTS')
            bm.to_mesh(me)
            bm.free()
    b=Batch()
    b.box(0,1.47,-.155,12.4,5.46,.305,paint('1d192d',0,.32,.33))
    b.box(0,-1.175,-.8,12.4,.146,1.56,ink)
    for j in range(-15,16):
        x=j*.4
        b.box(x,-1.266,-.092,.393,.018,.119,navy)
        b.card(x,-1.28,-.074,.342,.031,blue if j%2 else rose)
        b.box(x,1.42,-.001,.008,5.22,.002,navy)
    b.box(0,-1.27,-.009,12.42,.042,.012,lit('f49870',1.62))
    for sign in (-1,1):
        x=sign*2.06
        h=.2 if sign<0 else .32
        b.box(x,1.8,h/2,2.52,1.87,h,navy)
        b.box(x,.85,h-.027,2.51,.053,.046,steel)
        for i in range(14):
            b.card(x+(i-6.5)*.174,.82,h-.05,.129,.018,blue if sign>0 else rose)
            b.card(x+(i-6.5)*.174,.82,.037,.135,.039,ink)
        b.box(x,1.6,h+.001,1.55,.33,.002,ink)
        # Pair of angled foldback wedges with grille slats and inset handles.
        for cx,y in [(sign*.96,-.86),(sign*3.05,-.64)]:
            b.box(cx,y,.075,.68,.38,.15,ink)
            for i in range(11):
                b.box(cx,y-.19+i*.034,.133+.013*i,.64,.035,.028,navy if i%2 else steel)
            b.card(cx,y-.194,.076,.53,.063,navy)
            b.card(cx,y-.196,.076,.22,.041,ink)
            b.card(cx+.248,y-.198,.076,.017,.012,rose)
        # Real depth behind the decks. Amp racks, speaker cones and gilt corners.
        for cx,cy,levels in [(sign*3.6,1.41,2),(sign*4.29,1.57,3)]:
            for j in range(levels):
                z=.46+.91*j
                b.box(cx,cy,z,.67,.63,.90,ink)
                b.card(cx,cy-.32,z,.605,.82,steel)
                b.card(cx,cy-.324,z,.577,.785,navy)
                for q in (-.175,.175):
                    for r,mat,dy in [(.174,ink,.33),(.15,steel,.335),(.138,ink,.34),(.055,navy,.35)]:
                        b.rod((cx,cy-dy,z+q),(cx,cy-dy-.004,z+q),r,mat,16)
                b.card(cx,cy-.36,z-.37,.111,.022,chrome)
        for j in range(4):
            x=sign*(.69+j*1.12)
            b.box(x,3.31,.455,.88,.58,.91,ink)
            b.card(x,3.01,.446,.78,.69,navy)
            b.card(x,3.005,.826,.78,.045,ruby)
            for k in range(7):
                b.card(x+.042*k,2.98,.827,.018,.016,gold)
    b.box(0,-4.27,-.86,14,.1,1.05,lit('0a0a1e',1))
    b.finish('Risers / PA / apron',SECTION)


def rig(s,lights):
    rose,blue,gold=lights
    steel=lit('494361',1.1)
    dark=lit('151328',1)
    dim=lit('67324c',1.0)
    hazy=lit('5c709e',1.25)
    b=Batch()
    # Open proscenium. The city and record-shaped sun remain visible in the centre.
    for z in (3.63,3.97):
        for y in (2.59,2.88):
            b.rod((-5.55,y,z),(5.55,y,z),.041,steel)
    for i in range(-17,17):
        x=i*.312
        b.rod((x,2.59,3.63+.34*(i%2)),(x+.312,2.59,3.63+.34*((i+1)%2)),.02,steel)
    for sign in (-1,1):
        for k,x in enumerate((1.74,2.25,2.78,3.25,3.77,4.45,5.05)):
            h=(1.76,2.62,3.12,3.31,3.91,4.38,4.81)[k]
            hue=(rose if sign<0 else blue) if k%3 else gold
            b.box(sign*x,3.92,h*.5,.219,.21,h,dark)
            for j in range(int(h/.117)):
                b.card(sign*x,3.799,.1+j*.117,.12,.065,hue if j%6<4 else dim)
        for x in (sign*3.31,sign*4.9):
            for dx in (-.153,.153):
                b.rod((x+dx,2.53,0),(x+dx,2.53,4.18),.039,steel)
            for j in range(12):
                y=2.53
                a=.153*(-1)**j
                b.rod((x+a,y,j*.344),(x-a,y,(j+1)*.344),.017,steel)
            for j in range(6):
                b.rod((x,2.57,.55+j*.55),(x,2.38,.55+j*.55),.175,dark,12)
                b.rod((x,2.37,.55+j*.55),(x,2.35,.55+j*.55),.117,
                      gold if j%2 else rose if sign<0 else blue,16)
        for i in range(3):
            for j in range(4):
                x,z=sign*(3.84+.204*i),2.88+.221*j
                b.rod((x,2.54,z),(x,2.47,z),.095,dark,12)
                b.rod((x,2.46,z),(x,2.45,z),.071,gold,12)
        for i in range(8):
            x=sign*(.48+i*.59)
            hue=(blue,rose,gold)[i%3]
            b.rod((x,2.57,3.52),(x,2.35,3.43),.153,dark,16)
            b.rod((x,2.34,3.43),(x,2.32,3.42),.12,hue,16)
            y=2.935
            b.rod((x,y,.29),(x,y-.2,.345),.124,dark,12)
            b.rod((x,y-.21,.345),(x,y-.24,.35),.084,hue,12)
        # Low bars behind the band create silhouettes without outlining the heroine.
        for i in range(30):
            x=sign*(.84+i*.147)
            b.card(x,3.65,1.14,.112,.043,hazy if i%3 else rose)
    b.finish('Double gantry / pin lights',SECTION)
    smoke=next(o for o in s.objects if o.name.startswith('Smoke'))
    key(smoke,47,scale=(1,1,1),location=(0,0,0))
    key(smoke,48,scale=(1.08,1.24,1.1),location=(0,-.28,0))
    for i in range(8):
        side=(-1 if i<4 else 1)
        n=i%4
        x=side*(1.32+n*.93)
        spot=bpy.data.lights.new('Follow beam','SPOT')
        spot.color=kit.linear(('ff4165','689bff','fff1b4','4489ff')[(i+n//3)%4])
        spot.spot_size=radians(8+2*(i%3))
        spot.spot_blend=.63
        spot.use_shadow=False
        obj=kit.add_object('Moving head',spot,SECTION)
        obj.location=(x,2.38,3.4)
        for f in range(48,494,14):
            phase=(f-48)*pi/84+n*.67
            aim=Vector((side*(1.76+1.93*sin(phase)),-.79+.38*cos(phase),.01))
            key(obj,f,rotation_euler=(aim-obj.location).to_track_quat('-Z','Y').to_euler())
            key(spot,f,energy=(275+265*(1+cos(phase*2)))*(.43 if n==2 else 1))


def cameras(s):
    s.camera.animation_data_clear()
    s.camera.data.animation_data_clear()
    s.timeline_markers.clear()
    d.blocking(s,[
      ('01:02.16 / rehearsal',[
        (1,(.034,0,.88),5.49,0,2,49,1.94,0,(0,0,.004)),
        (31,(.06,0,1.12),3.32,0,1,49,1.8,0,(0,0,.004)),
        (47,(.094,0,1.27),2.61,0,1,49,1.65,0,(0,0,.004))]),
      ('Curtain up / reveal the crowd',[
        (48,(.024,0,1.203),2.69,0,1,49,1.74),
        (71,(.063,0,1.01),5.14,-2,3,45,2.6),
        (105,(.12,0,.865),9.1,-4,6,42,4),
        (126,(.16,0,.815),10.02,-4,6.5,42,4)]),
      ('Duet / near shoulder',[
        (127,(.505,0,1.26),4.48,3,1,50,2.11),
        (162,(.39,0,1.19),4.01,1,1,52,2.33)]),
      ('Two headstocks',[
        (163,(.156,0,.91),2.14,3,1,51,2.62),
        (191,(.175,0,1.06),2.44,0,1,51,2.8)]),
      ('Jump / from the rail',[
        (192,(.08,0,.84),8.42,3,4,44,3.25),
        (221,(.05,0,.89),7.54,1,3,45,3.1),
        (231,(.01,0,1.02),7.01,0,2,45,3.1),
        (242,(0,0,.84),7.22,-1,3,44,3.1),
        (277,(0,0,.79),8.25,-4,6,42,3.74)]),
      ('The downstroke',[
        (278,(.056,0,1.079),3.14,-5,1,53,1.84,-2),
        (321,(-.041,0,1.055),3.48,3,1,53,1.84,1)]),
      ('Split colours / trio',[
        (322,(-.027,0,.84),8.33,4,4,43,3.6),
        (364,(-.025,0,.99),7.36,-3,2,43,3.25)]),
      ('Look up',[
        (365,(.175,0,1.253),2.82,0,1,54,1.59),
        (393,(-.094,0,1.35),2.45,0,1,54,1.59),
        (414,(-.108,0,1.38),2.41,0,1,54,1.59)]),
      ('Encore / crane back',[
        (415,(0,0,.92),5.75,0,2,46,2.88),
        (436,(0,0,.88),8.81,0,5,43,3.73),
        (458,(0,0,.79),12.61,0,7.5,41,4.15),
        (472,(0,0,.78),13.78,0,8.5,41,4.2)])])
    d.mark(s,[(f,'Pick') for f in ATTACKS['Midnight']])


def build(s):
    old=set(s.objects)
    lights=lamps()
    deck(s,lights)
    rig(s,lights)
    arena_players.build(s)
    concert_floor.build(s)
    for obj in set(s.objects)-old:
        key(obj,1,hide_render=True,hide_viewport=True)
        key(obj,REVEAL,hide_render=False,hide_viewport=False)
        obj['arena']=True
    # Move the original red and blue backlights away from the side players'
    # faces. Leave both players in cooler half light behind the singer.
    for ob in old:
        if ob.name.startswith('Rim'):
            sign=1 if ob.location.x>0 else -1
            key(ob,47,location=ob.location.copy())
            key(ob,48,location=(sign*2.82,1.14,1.89))
            key(ob.data,47,energy=ob.data.energy)
            key(ob.data,48,energy=20)
        if ob.name.startswith('Traveller in the smoke'):
            key(ob,162,location=(.67,1.21,.002),scale=(1.30,)*3)
            key(ob,191,location=(0,.25,.002),scale=(1.02,)*3)
            for child in ob.children:
                key(child,191,hide_render=False,hide_viewport=False)
                key(child,192,hide_render=True,hide_viewport=True)
        if ob.name.startswith('Trace /'):
            for child in ob.children:
                nt=child.active_material.node_tree
                em=next(n for n in nt.nodes if n.type=='EMISSION')
                em.inputs[1].default_value=.42
    comp=s.compositor_effects[0].node_group
    for curve in d.curves(comp):
        for k in curve.keyframe_points:
            if k.co.x>=98 and k.co.x!=278:
                k.co.y*=.34
        curve.update()
    cameras(s)
    s.frame_set(231)
    print('Arena objects',len(set(s.objects)-old),flush=True)
