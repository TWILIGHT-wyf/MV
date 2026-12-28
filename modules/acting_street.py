"""CH-007 / CH-008. Original glass, lamps, wet stone and rain stay in the frozen source."""
from math import pi, sin, cos, radians
import random
import json
import bpy
from modules.acting_common import (kit, Batch,paint,lit,setup,shoot,mark,key,save,
                                   actor,ART,UNIT,type_mesh)
from modules.sprite_player import compile_sheet

SHOP = '12  /  620  •  Fireglo'
CROWD = '13  /  Last train'
ANGLE = kit.SHOP_ANGLE
shop = kit.local_shop


def electric():
    # Metres. Cresting wave, 629 mm scale, 21 frets and 3+3 head.
    old = next(o for o in bpy.data.objects if o.name.startswith('01  •  Electric'))
    old.hide_viewport = old.hide_render = True
    b = Batch()
    black = paint('17101d',0,.24,.22)
    nickel = paint('ebe3d5',0,.2,.56,.23)
    binding = paint('fff1d2',0,.27,.04,.36)
    glow = lit('ffeecb',.79)
    wine = paint('711024',0,.19,.21)
    red = paint('dd1925',0,.21,.13,.29)
    maple = paint('fa5722',0,.23,.07,.2)
    board = paint('592733',0,.32,.05,.17)
    outline = [(0,.003),(-.048,.004),(-.102,.018),(-.144,.046),(-.163,.078),
               (-.169,.112),(-.162,.143),(-.135,.189),(-.112,.219),(-.103,.241),
               (-.107,.265),(-.128,.294),(-.14,.326),(-.138,.351),(-.123,.375),
               (-.095,.387),(-.081,.388),(-.089,.378),(-.091,.363),(-.079,.348),
               (-.055,.338),(.03,.336),(.051,.315),(.072,.309),(.092,.317),
               (.106,.337),(.11,.355),(.122,.354),(.145,.338),(.153,.312),
               (.15,.29),(.123,.24),(.116,.215),(.125,.186),(.15,.15),
               (.166,.111),(.168,.087),(.161,.06),(.144,.036),(.119,.019),
               (.067,.006)]
    def plate(poly,d,color,k=1):
        b.face([(x*k,d,(z-.19)*k+.19) for x,z in reversed(poly)],color)
    for p,q in zip(outline,outline[1:]+outline[:1]):
        b.face([(x,d,z) for (x,z),d in ((p,.016),(q,.016),(q,-.016),(p,-.016))],wine)
    plate(outline,-.016,binding)
    for depth,mat,k in [(-.0166,wine,.977),(-.0172,red,.945),(-.0179,maple,.74)]:
        inner = [(x,min(z,.314)+max(z-.314,0)*(1 if k>.9 else .48)) for x,z in outline]
        # Keep the colour layers inside both cutaways.
        plate([(x,z if z<.314 or k>.9 else .314) for x,z in inner],depth,mat,k)
    plate([(-.024,.317),(.036,.31),(.09,.296),(.128,.313),(.099,.224),
           (.133,.125),(.13,.079),(.107,.047),(.074,.039),(.064,.056),
           (.086,.127),(.06,.161),(-.024,.169)],-.019,binding)
    plate([(.016,.305),(.073,.288),(.119,.314),(.091,.234),(.082,.192),(.026,.182)],-.022,glow)
    b.box(0,0,.534,.051,.032,.442,binding)
    b.box(0,-.019,.534,.046,.011,.442,board)
    for i in range(1,22):
        z = .126+.629*2**(-i/12)
        b.card(0,-.025,z,.048,.00145,nickel)
        if i in (3,5,7,9,12,15,17,19,21):
            b.face([(-.022,-.0252,z+.002),(.022,-.0252,z+.003),
                    (-.022,-.0252,z+.629*2**(-i/12)*.054)],glow)
    b.box(0,-.013,.755,.049,.03,.005,binding)
    plate([(-.023,.754),(-.042,.809),(-.042,.893),(-.029,.94),(.012,.916),
           (.051,.918),(.043,.831),(.022,.754)],-.014,wine)
    plate([(-.019,.764),(-.011,.843),(.025,.898),(.011,.818),(.016,.764)],-.016,binding)
    for z in (.183,.281):
        b.box(0,-.025,z,.096,.018,.041,nickel)
        b.box(0,-.036,z,.077,.008,.026,black)
        for i in range(6):
            b.card((i-2.5)*.011,-.041,z,.005,.005,glow)
    b.box(0,-.024,.126,.085,.02,.024,nickel)
    b.box(0,-.036,.126,.072,.006,.011,black)
    for i in range(6):
        x = (i-2.5)*.009
        d = (-1,1)[i//3]
        z = .805+.042*(i%3)
        b.rod((d*.034,0,z),(d*.056,0,z),.004,nickel)
        b.box(d*.06,0,z,.011,.014,.022,nickel)
        b.rod((d*.031,-.013,z),(d*.031,-.032,z),.006,nickel,12)
        b.card(x,-.04,.126,.006,.013,nickel)
        b.rod((x,-.045,.057),(x*.73,-.032,.755),.00068,glow,5)
        b.rod((x*.73,-.032,.755),(d*.031,-.032,z),.00068,glow,5)
    for x,z in ((.098,.08),(.119,.106),(.079,.097),(.10,.125),(.062,.126)):
        b.rod((x,-.021,z),(x,-.043,z),.013,black,16)
        b.rod((x,-.043,z),(x,-.045,z),.008,nickel,12)
    b.rod((.077,-.025,.158),(.077,-.054,.151),.005,black)
    for pts in [[(-.033,.061),(-.017,.023),(.02,.023),(.034,.061),(-.033,.061)],
                [(-.013,.025),(-.011,.055),(.011,.055),(.015,.045),(-.01,.041),(.014,.027)]]:
        for (x,z),(u,v) in zip(pts,pts[1:]):
            b.rod((x,-.043,z),(u,-.043,v),.0035,nickel)
    ob = b.finish('620  /  six strings',SHOP,shop(.865,.24,.515),ANGLE)
    ob.rotation_euler.y = radians(-8)
    ob.scale = (1.44,)*3
    b = Batch()
    b.box(0,0,0,.354,.024,.175,paint('341721'))
    b.box(0,-.015,0,.337,.009,.155,lit('ffe5ae',1.31))
    b.card(0,-.022,.017,.304,.0025,lit('881322',.74))
    b.finish('Price card',SHOP,shop(1.14,.003,.597),ANGLE)
    for text,z,w,color in [('MODEL    620     /     FG',.64,.23,'451129'),('¥190,000',.568,.286,'981022')]:
        type_mesh(text,shop(1.14,-.021,z),w,lit(color,.96),SHOP,ANGLE)


def pedestrians(s):
    rng = random.Random(902)
    steel = paint('8386a2',0,.25,.46)
    for i,at in enumerate((-7,14,18,22,29,39,42,51,61,64,73,82,86,93,104,108,115,127)):
        # Foreground wipes and background walkers use opposite lanes.
        near = i in (1,5,8,13,16)
        side = -1 if near or i%3==1 else 1
        ink = rng.choice(('1b1d39','191528','253457','332239','362134'))
        cloth = paint(ink,0,.55,.1,.21)
        trim = paint(rng.choice(('395786','7a394a','385479','484468')),0,.34,.2,.12)
        y = rng.uniform(-1.82,-1.22) if near else rng.uniform(.66,2.05)
        b = Batch()
        def face(poly,mat,depth=0):
            b.face([(x,depth,z) for x,z in poly],mat)
        shade = paint('161327',0,.53,.03,.23)
        skin = paint('734651' if near else '976261',0,.7,0,.15)
        # Stepped, hand-authored silhouettes with different collars, hair and coats.
        def ink_shape(points,mat,depth):
            for z in range(min(p[1] for p in points),max(p[1] for p in points)):
                cuts = sorted(round(x+(z-y)*(a-x)/(d-y)) for (x,y),(a,d) in zip(points,points[1:]+points[:1])
                              if min(y,d)<=z<max(y,d))
                for x,u in zip(cuts[::2],cuts[1::2]):
                    b.card((x+u)*.01,depth,(z+.5)*.02,(u-x+1)*.02,.0201,mat)
        hem = (28,23,36)[i%3]
        ink_shape([(-13,hem),(-9,48),(-8,63),(-4,68),(0,70),(7,66),(9,58),
                   (7,49),(10,hem+3)],cloth,0)
        ink_shape([(-13,hem),(-8,47),(-9,57),(-7,63),(-6,48),(-10,hem+1)],trim,-.008)
        ink_shape([(-2,68),(-3,77),(1,82),(7,80),(8,76),(10,74),(8,73),
                   (7,70),(3,70),(3,66)],skin,-.012)
        ink_shape([(-5,71),(-7,77),(-5,82),(1,85),(6,84),(9,81),(10,78),
                   (6,79),(5,77),(3,78),(2,74),(0,76),(-1,73),(0,70),(-4,68)],shade,-.016)
        ink_shape([(-6,78),(-4,82),(2,84),(7,82),(0,82)],trim,-.018)
        if i%2:
            ink_shape([(-6,77),(1,75),(-1,68),(-6,64),(-12,63),(-7,68)],shade,-.02)
        ink_shape([(-6,68),(-4,71),(4,68),(5,62),(0,66)],trim,-.022)
        ink_shape([(-6,62),(-3,65),(0,64),(2,54),(8,56),(9,53),(0,49),(-4,52)],shade,-.029)
        ink_shape([(-6,62),(-3,65),(0,64),(-4,62),(-4,56)],trim,-.032)
        b.box(.184,-.03,1.103,.069,.044,.094,skin)
        if i%3!=1:
            canopy = paint(rng.choice(('304269','394366','611735','256073')),0,.34,.22,.26)
            b.rod((.17,.02,1.039),(.17,.02,2.071),.009,steel)
            for j in range(10):
                a,t = 2*pi*j/10,2*pi*(j+1)/10
                def edge(r,ang,z):
                    return (.17+r*cos(ang),.02+r*sin(ang),z)
                b.face([(.17,.02,2.055),edge(.39,a,1.968),edge(.39,t,1.968)],canopy)
                b.face([edge(.39,a,1.968),edge(.624,a,1.78),edge(.624,t,1.78),edge(.39,t,1.968)],canopy)
                b.rod(edge(.39,a,1.97),edge(.628,a,1.777),.004,steel,4)
        else:
            b.box(.18,-.02,.89,.024,.04,.38,shade)
            b.box(.196,-.03,.69,.39,.07,.269,shade)
            b.box(.196,-.07,.71,.34,.01,.016,trim)
        coat = b.finish('Commuter %02d'%i,CROWD)
        size = rng.uniform(.93,1.10)
        coat.scale = (side*size,size,size)
        legs = []
        for j in (0,1):
            b = Batch()
            ink_shape([(-5,1),(5,1),(4,-18),(3,-33),(4,-36),(-4,-36),(-3,-20)],shade if j else cloth,0)
            ink_shape([(-3,-35),(3,-35),(5,-37),(9,-38),(9,-39),(-3,-39)],shade,-.01)
            leg = b.finish('Trouser',CROWD)
            leg.parent = coat
            leg.location = ((j-.5)*.116,.05*j,.78)
            legs.append(leg)
        for f in range(1,126,2):
            x = (f-at)*(.112 if near else .127)*side-.35*y
            phase = (f-at)*pi/8
            key(coat,f,location=(x,y,.147-.068*abs(sin(phase))))
            for j,leg in enumerate(legs):
                key(leg,f,rotation_euler=(0,(-1)**j*.47*sin(phase),0))
        for ob in [coat,*legs]:
            for attr in ('hide_render','hide_viewport'):
                key(ob,124,**{attr:False})
                key(ob,125,**{attr:True})


def build():
    s = setup('B_window',372,True)
    old = s.objects['01   Idle / sprite']
    for obj in [old,*old.children_recursive,s.objects['Broken shoe reflections']]:
        obj.animation_data_clear()
        obj.hide_render = obj.hide_viewport = True
    s.objects['Rain rail / foreground'].hide_render = True
    cues = [(1,'idle','3qR',True),(125,'walk','3qR',False),(157,'stop','3qR',False),
            (173,'turn','3qR',False),(229,'purse','3qR',False)]
    pivot,planes = actor(s,cues,1.48,old.parent)
    rows = {a['file']:a for a in json.loads((ART/'walk_v2/motion.json').read_text())}
    frames = compile_sheet(s,json.loads((ART/'acting.json').read_text()),cues)
    pos = -64
    for f in range(1,373):
        if f in frames:
            row = rows.get(frames[f].split('/')[-1])
            x = pos*UNIT if row else 0
            if row:
                pos += row['advance']
            offsets = [-13.5,15.5]
            if row and f<157:
                offsets = [0,0]
                offsets[row['support']] = row['sole']
                offsets[1-row['support']] = -row['sole']
        key(pivot,f,location=(x,0,.141))
        for i,offset in enumerate(offsets,2):
            obj = s.objects['Contact '+str(i)]
            obj.scale.x = .17
            key(obj,f,location=(offset*UNIT,0,.0002*i))
    assert pos==0
    electric()
    pedestrians(s)
    mark(s,[(1,'00:32.43   /   Tokyo'),(125,'00:37.58   /   620'),(157,'Brake'),
            (173,'Look up'),(204,'Fireglo'),(229,'00:41.91   /   Coins'),
            (257,'Wish'),(266,'Price'),(279,'Exhale'),(316,'00:45.54  /  Ochanomizu')])
    for f,dist,pitch,z,yaw in [(1,3.58,3,1.31,-16),(124,10.2,11,1.15,-21)]:
        shoot(s,f,(0,0,z),dist,yaw,pitch,52,.92)
    for f,x,d,z,a in ((125,.07,8.18,1.34,15),(172,.48,6.98,1.35,16),
                      (173,.178,2.62,1.538,14),(203,.198,2.02,1.594,18)):
        shoot(s,f,(x,0,z),d,a,4,54,1.27,focus=(0,0,1.5))
    for f,x,h,d,angle,roll in [(204,.88,1.048,2.60,30,-4),(228,.844,.872,1.36,39,-6),
                              (257,.806,.798,1.18,43,6),(265,.816,.78,1.06,40,2),
                              (266,1.10,.604,1.08,30,1),(278,1.14,.604,.89,37,0)]:
        shoot(s,f,shop(x,.18 if f<266 else -.02,h),d,angle,2,58,2.6,roll)
    for f,x,h,d in ((229,.12,1.115,1.38),(256,.125,1.172,1.02),(279,.126,1.482,2.53),(315,.091,1.548,2.026)):
        shoot(s,f,(x,0,h),d,15,3,54,1.7,focus=(0,0,.141))
    for f,xy,h,d,a,p,r in [
            (316,(-1.95,10.8),4.27,8.9,-13,-12,-8),
            (332,(-.17,9.81),3.83,6.98,6,-10,6),
            (333,shop(.99,-.47,0)[:2],2.814,3.51,24,-6,-7),
            (346,shop(3.04,-.47,0)[:2],2.58,3.64,39,5,3),
            (347,shop(1.46,.23,0)[:2],1.22,2.61,35,5,6),
            (367,shop(3.24,.23,0)[:2],1.03,2.08,45,-2,-4),
            (372,shop(4.15,.13,0)[:2],.87,1.36,51,-6,-9)]:
        shoot(s,f,(*xy,h),d,a,p,42,1.42,r)
    save(s,187)

