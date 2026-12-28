"""CH-008. Payroll, a late desk and a row of identical carbon copies."""
from math import radians,pi,cos,sin
from random import Random
from pathlib import Path
import os
import bpy
from modules.acting_common import (kit, Batch,paint,lit,light,setup,shoot,mark,
                                   actor,save,type_mesh,key)

CITY = '02  /  Through the blinds'
DESK = '03  /  Overtime'
INSERT = '04  /  Three months'
rng = Random(1998)


def skyline():
    b = Batch()
    b.card(0,19,3,60,20,lit('173369',.68))
    lamp = [lit(col,w) for col,w in [('3d87ae',1.9),('5ca6e4',2.5),('f8bc67',3.4),
                                      ('315697',.7),('b1eff5',3),('253f6c',.5)]]
    for i in range(-8,9):
        x,y,z = i*1.48,rng.uniform(7,13),rng.uniform(2.5,6)
        b.box(x,y,1,1.42,1.4,2*z,lit(rng.choice(('141e40','18244c','0e2143')),.62))
        for j in range(19):
            for k in range(4):
                if rng.random()<.7:
                    b.card(x-.49+k*.31,y-.703,z+.73-j*.28,.235,.125,rng.choice(lamp))
        b.box(x,y,z+1.14,.025,.02,.38,paint('181c2f'))
        b.card(x,y-.06,z+1.318,.066,.066,lit('ff0f25',9))
    b.finish('East block / lit floors',CITY)
    b = Batch()
    steel = paint('294264',0,.29,.48)
    sash = paint('617a90',0,.23,.38)
    b.box(0,2.41,.26,14,.24,1.03,steel)
    b.box(0,2.25,.776,14,.35,.072,sash)
    for i in range(-4,5):
        x = i*1.49+.73
        b.box(x,2.34,1.78,.083,.17,2.9,steel)
        b.box(x,2.23,1.78,.02,.06,2.9,sash)
        for u in (-.21,-1.28):
            b.box(x+u,2.12,2.06,.007,.008,1.87,sash)
    for j in range(22):
        z = 2.96-.076*j
        b.box(0,2.15,z,13,.096,.017,sash)
        b.card(0,2.095,z+.004,13,.004,lit('5883ae',1.6))
    b.box(0,2.13,1.33,14,.08,.033,steel)
    b.box(0,1.2,3.03,14,6,.1,paint('536678'))
    for x in (-3.7,-1.65,.55,2.75):
        for y in (1.62,-.4):
            b.box(x,y,2.71,1.63,.34,.12,sash)
            for off in (-.093,.093):
                b.box(x,y+off,2.64,1.52,.052,.044,lit('a9ffff',6.3))
            for off in (-.61,.61):
                b.rod((x+off,y,2.75),(x+off,y,3.01),.009,steel)
    b.finish('Half-closed / fluorescent tubes',CITY)
    b = Batch()
    for i in range(300):
        x,z = rng.uniform(-5,4),rng.uniform(.83,2.95)
        b.rod((x,2.43,z),(x+.006,2.43,z+rng.uniform(.025,.155)),rng.uniform(.001,.005),
              lit('83bcd7',rng.choice((.48,1.35))),4)
    rain = b.finish('Condensation',CITY)
    key(rain,1,location=(0,0,0))
    key(rain,119,location=(0,0,-.36))
    light('Cool fluorescent',(-.43,-.45,2.55),'9befff',53,1.6,(0,-.3,.7),True,.45)
    light('City wash',(0,2,1.51),'4489ff',62,2.6,(0,-.2,1.1),False,.97)
    light('Tobacco desk lamp',(-1.28,-.32,1.29),'ff9e48',18,.24,(-.65,-.49,.77),True)


def office():
    blue = paint('233258',0,.5,.21)
    teal = paint('3d5f6f')
    grey = paint('a19e98')
    dark = paint('10162a',0,.48,.2)
    bone = paint('e0d8bd')
    red = paint('9c2030',0,.26,.18)
    b = Batch()
    b.box(0,1.08,.67,9,.079,1.27,teal)
    b.box(0,1.08,1.32,9,.092,.024,grey)
    b.box(0,1.08,1.266,9,.095,.012,dark)
    for i in range(7):
        b.box(-3+i,1,1,.03,.08,.63,grey)
    for i in range(2):
        x = -1.42+i*2.62
        b.box(x,1.63,1.135,.586,.47,.543,grey)
        b.box(x,1.39,1.155,.49,.02,.376,lit('aafdf7',1.9))
        for j in range(5):
            b.card(x-.06,1.375,1.25-.05*j,.31-j*.02,.012,teal)
    for i in range(15):
        x = -1.92+.077*i
        h = rng.uniform(.34,.44)
        b.box(x,.679,.73+h*.5,.073,.39,h,rng.choice((blue,teal,dark,red)))
        b.card(x,.48,.76+h*.61,.061,.127,bone)
        b.rod((x,.47,.81),(x,.48,.81),.014,grey)
    b.box(0,.32,.941,.554,.09,.71,blue)
    b.box(0,.276,.94,.517,.04,.667,teal)
    b.box(0,.14,.538,.51,.49,.097,dark)
    b.box(0,-.679,.696,4.1,.91,.087,grey)
    b.box(0,-.679,.744,4.09,.903,.015,paint('556977',0,.32,.37))
    b.box(0,-1.143,.68,4.1,.016,.034,blue)
    b.box(0,-.94,.33,3.6,.1,.58,dark)
    b.finish('Low wall / binders / chair',DESK,bevel=.006)
    # Monitor faces the seated woman. Ribbed shell and a green power lamp.
    b = Batch()
    b.box(0,0,.797,.363,.308,.085,teal)
    b.box(0,-.011,1.03,.423,.39,.367,grey)
    b.box(0,-.177,1.06,.364,.21,.268,grey)
    b.box(0,.189,1.03,.442,.065,.385,bone)
    b.card(0,.224,1.054,.366,.272,lit('84feff',2.3))
    for i in range(16):
        b.box(-.141+i*.019,-.284,1.143,.008,.006,.068,dark)
        b.box(-.212,-.154+i*.017,1.138,.005,.009,.088,dark)
    b.card(-.064,-.285,1.006,.154,.072,bone)
    for i in range(3):
        b.card(-.093,-.286,1.023-i*.015,.082,.006,blue)
    b.card(.11,-.286,.977,.022,.009,lit('5affb8',3))
    b.finish('CRT / 14 inch',DESK,(.74,-.66,0),-27,.009)
    b = Batch()
    b.box(.067,-.503,.77,.462,.191,.034,bone)
    for j in range(5):
        for i in range(15):
            b.box(-.125+i*.027,-.581+j*.035,.796,.024,.029,.016,grey if j else teal)
    for i in range(13):
        b.box(-.782+i*.0018,-.487,.757+.009*i,.45,.337,.0086,
              rng.choice((bone,grey,teal)))
    for i in range(6):
        b.box(-.795,-.514,.877+i*.014,.478,.341,.013,blue if i%2 else bone)
    for i in range(8):
        b.box(.054+i*.003,-.91,.758+.005*i,.34,.235,.0045,bone if i%3 else grey)
    b.box(.031,-.953,.8,.233,.024,.01,red)
    b.rod((-.432,-.58,.751),(-.432,-.58,.881),.064,red,28)
    b.rod((-.432,-.58,.881),(-.432,-.58,.882),.057,bone,28)
    b.rod((-.432,-.58,.882),(-.432,-.58,.883),.049,dark,28)
    for i in range(12):
        def pt(a): return (-.496-.049*sin(a),-.58,.817+.04*cos(a))
        b.rod(pt(i*pi/12),pt((i+1)*pi/12),.009,red)
    b.rod((-.984,-.847,.75),(-.984,-.847,.866),.056,blue,14)
    for i in range(10):
        b.rod((-.984,-.847,.806),(-.984+rng.uniform(-.056,.056),-.847+rng.uniform(-.059,.059),
                                    rng.uniform(.911,1.027)),.005,rng.choice((red,bone,teal)))
    b.finish('Reports / coffee / keyboard',DESK,bevel=.0016)
    b = Batch()
    b.rod((-1.25,-.29,.75),(-1.25,-.29,.787),.153,dark)
    b.rod((-1.25,-.29,.787),(-1.48,-.26,1.328),.022,blue)
    b.rod((-1.48,-.26,1.328),(-1.04,-.294,1.443),.023,blue)
    b.rod((-1.04,-.294,1.443),(-1.04,-.294,1.317),.079,red,20,.199)
    b.rod((-1.04,-.294,1.317),(-1.04,-.294,1.305),.19,lit('ffbe66',6),20)
    b.finish('Enamel shade',DESK)


def payroll():
    # Separate insert set. All lettering is converted in Blender, no linked font.
    paper = lit('f2e6cb',1.28)
    ink = lit('1c2c46',.91)
    seal = lit('c63930',.94)
    ruling = lit('6c8791',.7)
    f = Path(os.environ['WINDIR'])/'Fonts'/'YuGothB.ttc'
    jp = bpy.data.fonts.load(str(f))
    b = Batch()
    b.box(9,.045,1,5,.1,3,paint('2a3449'))
    for j in range(3):
        x,y,z = 9+.039*j,-.023*j-.02,1.175-j*.176
        b.box(x,y,z,.75,.013,.316,paper)
        b.card(x,y-.008,z+.057,.693,.002,ruling)
        b.card(x,y-.008,z+.009,.693,.0016,ruling)
        b.card(x-.211,y-.008,z+.087,.002,.094,ruling)
        for i in range(20):
            b.card(x-.36+.038*i,y-.008,z+.143,.027,.002,ruling)
        for i in range(4):
            b.card(x-.19,y-.008,z-.023-.03*i,.216,.002,ruling)
        for i in range(28):
            a = i*pi/14
            b.rod((x+.294+.039*sin(a),y-.009,z+.085+.039*cos(a)),
                  (x+.294+.039*sin(a+pi/14),y-.009,z+.085+.039*cos(a+pi/14)),.002,seal,5)
        for txt,dx,dz,w,m in [(f'1998.0{j+4}',-.284,.089,.109,ink),('給与明細書',-.118,.09,.142,ink),
                              ('基本給',.024,.09,.074,ink),('¥168,400',.157,.09,.153,ink),('済',.294,.085,.044,seal),
                              ('東京営業所',-.279,.032,.113,ink),('社員番号   0 3 2 7',-.105,.032,.134,ruling)]:
            ob = type_mesh(txt,(x+dx,y-.011,z+dz),w,m,INSERT,font=jp)
            mesh = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            txt_mesh = kit.add_object(txt+' / ink',mesh,INSERT)
            txt_mesh.matrix_world = ob.matrix_world.copy()
            bpy.data.objects.remove(ob,do_unlink=True)
    b.finish('April to June / carbon copies',INSERT)


def build():
    s = setup('A_salary',119)
    skyline()
    office()
    payroll()
    root,_ = actor(s,[(1,'read','3qR',False)],1.41,tint=(.81,1,1.23))
    root.location.z = -.205
    mark(s,[(1,'00:27.47  /  Overtime'),(41,'April = May = June'),(71,'Again')])
    for f,x,h,d,yaw,pitch in ((1,.04,1.129,4.61,-6,8),(40,.105,1.098,3.26,-4,7),
                              (71,.204,1.118,2.41,-3,3),(119,.144,1.206,1.97,2,2)):
        shoot(s,f,(x,0,h),d,yaw,pitch,51,1.03,focus=(0,0,-.205))
    for f,z,d in [(41,1.181,1.216),(52,1.067,1.175),(61,.943,1.134),(70,.922,1.097)]:
        shoot(s,f,(9.019+.0012*(f-41),-.047,z+.025),d+.18,9,2,51,3.6,roll=-5)
    save(s,24)

