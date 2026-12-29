"""Replace the pedal cutaway on a copy of Drive. Times here are local at 24 fps."""
from math import radians
from modules import acting_phrases as music
try:
    import bpy
except ModuleNotFoundError:
    bpy=None
if bpy:
    from modules import acting_direction as camera
    from modules.acting_common import key, UNIT, shoot

CONTACT = 117  # 786 + 116 = 902. Nearest exposure to the original 00:57.56.
INSERT, OUT = 114, 131
ACCENTS = (131,138,145,150,160,167,174,178)
# Local time, sink, lean, head angle, instrument angle, fretting hand offset.
FOLLOW = [(131,12,18,10,16,22),(135,9,7,6,19,21),(139,5,-8,1,29,15),
          (144,4,-12,-6,35,15),(151,6,-7,-2,31,16),(155,6,1,2,24,20),
          (161,11,16,6,14,23),(166,8,10,9,16,23),(171,5,-5,2,23,19),
          (175,4,-6,0,27,16),(180,6,8,5,20,18),(182,10,16,9,22,20)]


def follow_pose(f,head=None):
    art=music.art
    sink,lean,tilt,angle,fret=[art.value(f,[(k[0],k[j]) for k in FOLLOW]) for j in range(1,6)]
    step=music.Stance(-4,sink,lean,-14,0,6,0,-11,sink)
    hits=(*ACCENTS,182)
    i=max(j for j,t in enumerate(hits) if t<=f)
    t=hits[i]
    length=hits[i+1]-t
    pick=art.value(f-t,[(0,0),(1,4),(2,6 if length>=6 else 3),(length-2,-6),(length-1,-3),(length,0)])
    g=art.play(round(lean/9),int(sink>6),angle,pick,fret,tilt,
               2 if 142<=f<=152 else int(f in (141,153)),int(abs(lean)>8),
               (i//2)%3,tilt>=6,'leather',step,head=head)
    return g


def retake(s, cache):
    # The previous atlas kept a single off-camera pose here. The new section
    # takes over immediately after the heel rises, and rejoins the old take at 182.
    frames=sorted({f for f in music.exposures('Drive') if f<INSERT or f>=182}
                  |set(range(OUT,182,2))|{f+i for f in ACCENTS for i in (-1,0,1,2) if f+i>=OUT})
    rows=(len(frames)+15)//16
    cells=[['.']*(96*16) for _ in range(144*rows)]
    for i,f in enumerate(frames):
        g=follow_pose(f) if OUT<=f<182 else music.pose('Drive',f)
        music.clean_tips(g)
        assert set(g[0]+g[-1])=={'.'} and all(r[0]==r[-1]=='.' for r in g),f
        x,y=(i%16)*96,(i//16)*144
        for v,row in enumerate(g):
            cells[y+v][x:x+96]=row
    path=cache/'Fire.png'
    music.art.b.png(path,cells)
    lead,=[o for o in s.objects if o.get('B3')]
    nt=lead.active_material.node_tree
    tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
    pic=bpy.data.images.load(str(path),check_existing=False)
    pic.pack()
    pic.filepath='//../../../renders/cut03/Fire.png'
    tex.image=pic
    stride=next(n for n in nt.nodes if n.type=='VECT_MATH')
    stride.inputs[1].default_value=(1/16,1/rows,1)
    nt.animation_data_clear()
    for j,f in enumerate(frames):
        key(stride.inputs[2],f,default_value=((j%16)/16,1-(1+j//16)/rows,0))
    camera.stepped(nt)
    camera.emissive_keys({'live':lead},[(1,1.85),(16,2.21),(27,1.62),(66,1.87),
        (78,1.97),(102,1.67),(115,1.58),(131,3.14),(135,1.86),(145,2.24),(151,1.7),
        (160,2.58),(170,1.61),(182,2.64),(193,1.76),(217,2.12),(227,1.79)])
    for ob,x in zip(sorted([o for o in s.objects if o.name.startswith('Sole shadow')],key=lambda o:o.name),
                    (-27.5,21)):
        key(ob,OUT,location=(x*UNIT,0,.001),scale=(.19,.104,1))
        camera.stepped(ob)
    return len(frames)


def close_shoe(s,shoe):
    # One high resolution cel for the insert. The sole sits on local z=0.
    # The shoe follows the character's dark palette, with the LED in the welt.
    from modules.acting_common import Batch, lit
    palette=['090917','141222','211c30','2e293d','4c475b','726a82',
             '577596','a4bfd7','62223a','c34150','eb7260','2c3248']
    colors=[lit(c,1.12) for c in palette]
    pix={}
    def fill(index,*poly):
        for y in range(min(v for _,v in poly),max(v for _,v in poly)):
            cuts=sorted(round(a+(y-b)*(c-a)/(d-b)) for (a,b),(c,d) in
                        zip(poly,poly[1:]+poly[:1]) if min(b,d)<=y<max(b,d))
            for l,r in zip(cuts[::2],cuts[1::2]):
                for x in range(l,r+1):
                    pix[x,y]=index
    fill(0,(-103,1),(-100,94),(-61,94),(-57,39),(-48,28),(-25,21),(-8,21),
         (4,19),(11,15),(14,10),(14,4),(10,0),(-39,0),(-62,4),(-73,4),(-75,1))
    fill(2,(-99,9),(-99,36),(-57,36),(-43,26),(-23,20),(-6,20),(4,18),(10,14),(12,8),
         (7,6),(-38,6),(-62,10))
    fill(1,(-97,11),(-66,27),(-42,23),(-23,17),(-8,14),(-1,8),(-29,6),(-47,8),(-70,12))
    fill(3,(-55,32),(-29,22),(-5,19),(6,16),(2,13),(-24,14),(-44,22))
    fill(4,(-26,20),(-8,20),(5,17),(-9,16),(-14,17))
    fill(6,(-14,20),(-2,19),(7,16),(9,14),(2,16),(-10,17))
    fill(7,(-11,20),(-3,19),(2,18),(-5,18))
    fill(4,(-43,24),(-33,24),(-29,20),(-41,10),(-44,10),(-35,20))
    fill(0,(-43,23),(-40,25),(-34,23),(-45,11),(-48,11))
    fill(6,(-48,28),(-40,27),(-29,23),(-37,23))
    fill(6,(9,14),(12,12),(13,8),(9,8),(7,9))
    fill(8,(-78,10),(-34,6),(7,6),(11,8),(10,5),(-37,4))
    fill(9,(-47,7),(-18,6),(8,6),(6,5),(-26,5))
    fill(10,(-11,6),(2,6),(1,5),(-10,5))
    fill(11,(-100,38),(-96,90),(-63,90),(-58,44),(-51,35),(-66,30),(-84,25),(-100,24))
    fill(1,(-93,85),(-70,80),(-64,50),(-74,41),(-58,43),(-64,36),(-90,29))
    fill(4,(-64,85),(-61,60),(-60,49),(-63,46))
    b=Batch()
    u=.0019
    for y in range(94):
        x=-103
        while x<=14:
            c=pix.get((x,y))
            start=x
            while x<=14 and pix.get((x,y))==c:
                x+=1
            if c is not None:
                b.card((x+start)*.5*u,0,(y+.5)*u,(x-start)*u,1.003*u,colors[c])
    tmp=b.finish('Black loafer / macro', '09 / Macro')
    shoe.data=tmp.data
    bpy.data.objects.remove(tmp,do_unlink=True)



def timing(s):
    # Shoe, switch, lamps and expanding rings all follow the same contact frame.
    shoe=s.objects['B3 / black leather']
    switch=s.objects['Latching switch']
    shoe.animation_data_clear()
    switch.animation_data_clear()
    # Put the switch under the pad of the toe, with the heel closer to the camera.
    close_shoe(s,shoe)
    for f,x,z,tilt in [(1,-.12,.42,-8),(111,-.025,.15,12),(114,-.012,.092,7),
                       (115,-.006,.068,4),(116,0,.0534,0),(117,0,.0474,0),
                       (122,0,.0474,0),(125,0,.0534,0),(128,-.007,.068,-5),
                       (131,-.02,.12,-10),(145,-.17,.4,-12)]:
        key(shoe,f,location=(9+x,-.034,z),rotation_euler=(0,radians(tilt),radians(13)))
        key(switch,f,location=(9,-.034,min(0,z-.0534)))
    for part in (shoe,switch):
        for curve in camera.curves(part):
            for point in curve.keyframe_points:
                point.interpolation='LINEAR'
    for o in s.objects:
        if o.name.startswith('Signal ring'):
            for c in camera.curves(o):
                for point in c.keyframe_points:
                    point.co.x-=34
                c.update()
    lamp=s.objects['Signal'].data
    lamp.animation_data_clear()
    for f,e in [(1,0),(116,0),(117,.72),(120,.12),(126,.045),(131,.25)]:
        key(lamp,f,energy=e)
    led=next(m.node_tree for m in s.objects['ProCo / RAT'].data.materials if m.node_tree.animation_data)
    led.animation_data_clear()
    em=next(n for n in led.nodes if n.type=='EMISSION')
    for f,v in [(1,.14),(116,.14),(117,32),(121,11),(134,16)]:
        key(em.inputs[1],f,default_value=v)
    tree=s.compositor_effects[0].node_group
    tree.animation_data_clear()
    fx=next(n for n in tree.nodes if n.type=='LENSDIST')
    for f,w in [(1,0),(116,0),(117,.042),(121,.008),(128,.012),(131,.156),
                (138,.025),(151,.037),(160,.079),(165,.014),(182,.11),(194,.02),
                (212,.027),(221,.096),(227,.017)]:
        key(fx.inputs['Dispersion'],f,default_value=w)
        key(fx.inputs['Distortion'],f,default_value=-.23*w)


def build(s, cache):
    count=retake(s,cache)
    timing(s)
    for m in list(s.timeline_markers):
        if 114<=m.frame<182:
            s.timeline_markers.remove(m)
    camera.mark(s,[(INSERT,'Boot in motion'),(CONTACT,'00:57.56 / RAT contact'),
                   (OUT,'Release / distortion'),(160,'Neck dive'),*[(f,'Pick') for f in ACCENTS]])
    # Leave the early performance and the established end of Drive intact.
    for owner in (s.camera,s.camera.data):
        for curve in camera.curves(owner):
            for k in reversed(range(len(curve.keyframe_points))):
                pt=curve.keyframe_points[k]
                if 114<=pt.co.x<182:
                    curve.keyframe_points.remove(pt,fast=True)
            curve.update()
    for f,aim,dist,yaw,pitch,lens,stop,roll in [
          (113,(.14,0,.823),5.58,0,3,49,2.3,0),
          (114,(8.967,-.012,.053),.365,-14,38,50,10,0),
          (117,(8.978,-.014,.043),.32,-14,42,50,10,0),
          (121,(8.978,-.014,.043),.32,-14,45,50,10,0),
          (130,(8.994,-.011,.041),.333,-14,57,50,10,0),
          (131,(.033,0,.934),4.91,0,2,47,2.2,-1),
          (145,(.015,0,1.133),3.75,0,1,49,1.96,0),
          (159,(-.053,0,1.128),3.43,0,1,49,1.96,0),
          (160,(.028,0,.875),2.08,0,0,52,2.5,0),
          (181,(.16,0,.978),2.39,0,0,52,2.5,0)]:
        shoot(s,f,aim,dist,yaw,pitch,lens,stop,roll)
    for owner in (s.camera,s.camera.data):
        for curve in camera.curves(owner):
            for pt in curve.keyframe_points:
                if round(pt.co.x) in (113,130,159,181):
                    pt.interpolation='CONSTANT'
                if 113<=pt.co.x<=182:
                    pt.handle_left_type=pt.handle_right_type='AUTO_CLAMPED'
            curve.update()
    s.frame_set(CONTACT)
    print('Drive:',count,'exposures, switch at',CONTACT,flush=True)



