"""Original backing players. Draw at 80 px/m from sole-centred integer joints.
Two 8x2 packed atlases. The lead, camera and scene visibility belong to the edit.
"""
from math import sin, cos, pi, sqrt
from pathlib import Path
import struct
import zlib

CACHE = Path(__file__).resolve().parents[1] / 'renders/cut03/players'
W = 160
COLORS = dict(zip('0123456789abcdefgijklmn', '''
0c0e1e 14152b 24213a 32324e 424469 636080 6d88a6 88becb b6d4dc ffcb87
442134 7f2d49 bf4e62 f38678 f9ae89 854757 b87265
192d48 245072 38829c 654041 ae6a42 e0975a
'''.split(), strict=True))


class Cel:
    def __init__(self):
        self.rows = [bytearray(W * b'.') for _ in range(W)]

    def dot(self, c, x, y):
        self.rows[W-1-y][x+W//2] = ord(c)

    def line(self, c, *points, width=1):
        r = width // 2
        for (x,y),(a,b) in zip(points, points[1:]):
            n = max(1, abs(a-x), abs(b-y))
            for t in range(n+1):
                u,v = round(x+t*(a-x)/n),round(y+t*(b-y)/n)
                if r:
                    self.disc(c,u,v,r,r)
                else:
                    self.dot(c,u,v)

    def span(self, c, x, y, r):
        assert 0 <= y < W and -80 <= x-r <= x+r < 80
        self.rows[W-1-y][x+80-r:x+81+r] = c.encode()*(r*2+1)

    def disc(self,c,x,y,w,h):
        for dy in range(-h,h+1):
            self.span(c,x,y,round(w*sqrt(1-(dy/h)**2)))

    def shape(self,c,*points):
        for y in range(min(p[1] for p in points), max(p[1] for p in points)+1):
            xx=sorted(round(x+(y-v)*(a-x)/(b-v)) for (x,v),(a,b) in
                      zip(points,points[1:]+points[:1]) if min(v,b)<=y<max(v,b))
            for l,r in zip(xx[::2],xx[1::2]):
                self.rows[W-1-y][l+80:r+81] = c.encode()*(r-l+1)
        self.line(c,*points,points[0])

    def edge(self):
        for y,row in enumerate(self.rows):
            for x,c in enumerate(row):
                if c==46 and any(0<=a<W and 0<=b<W and self.rows[b][a] not in (46,48)
                                for a,b in ((x-1,y),(x+1,y),(x,y-1),(x,y+1))):
                    row[x]=48
        return self.rows


def portrait(g,x,y,facing,drummer):
    # Faces turn towards the downstage centre. Different haircuts identify
    # the two figures when the backlight leaves just their silhouettes.
    def p(a,b):
        return x+facing*a,y+b
    def draw(func,c,*pts):
        func(c,*(p(*pt) for pt in pts))
    g.disc('1',x,y+2,13,13)
    draw(g.shape,'f',(-6,-21),(-5,-6),(6,-6),(4,-16),(0,-20))
    draw(g.shape,'g',(-6,4),(9,6),(11,0),(13,-2),(11,-3),(10,-8),
         (5,-11),(1,-11),(-5,-7),(-8,-4))
    draw(g.shape,'e',(5,4),(9,5),(10,1),(9,-2),(11,-3),(9,-8),(6,-9),(6,-4),(3,-4))
    draw(g.line,'0',(3,0),(8,0),(10,-1))
    draw(g.line,'a',(7,-6),(10,-6))
    draw(g.line,'9',(10,1),(12,-2))
    g.disc('f',*p(-5,-3),2,3)
    draw(g.line,'9',(-6,-6),(-6,-8))
    if drummer:
        draw(g.shape,'2',(-12,5),(-15,11),(-8,10),(-7,15),(-4,13),(2,17),
             (8,14),(12,8),(15,4),(6,5),(1,2),(-5,0),(-11,-3))
        draw(g.line,'5',(-10,8),(-7,10),(-7,12),(1,14),(3,13))
        draw(g.line,'7',(-13,8),(-15,11),(-8,10),(-7,15),(-4,13),(2,17))
        draw(g.shape,'b',(-18,-9),(-12,3),(10,6),(11,3),(-12,-1),(-14,-6))
        draw(g.line,'d',(-15,0),(-11,3),(10,6))
    else:
        draw(g.shape,'1',(-9,10),(-16,5),(-13,4),(-16,-2),(-13,-1),(-16,-11),
             (-11,-8),(-12,-15),(-7,-12),(-4,-16),(-3,-4),(2,-6),(1,2),
             (5,-2),(5,5),(11,1),(10,5),(15,2),(11,9),(2,15),(-4,15))
        draw(g.shape,'3',(-13,6),(-9,11),(-2,14),(4,12),(-3,11),(-9,5),(-6,5),(-11,1))
        draw(g.line,'7',(-15,-8),(-13,2),(-16,5),(-9,10),(-4,15),(3,15))
        draw(g.line,'d',(4,14),(9,10),(12,5))
        draw(g.line,'5',(-8,6),(-1,10),(4,9),(7,6))
        draw(g.line,'2',(-9,6),(-11,-2),(-10,-5),(-11,-11))


def bass(i):
    g=Cel()
    a=i*pi/8
    lean=round(5*sin(a))
    bob=round(1.5*cos(2*a))
    x,y=-4+lean,121+bob
    # Rolled boots, two locked feet, knees absorbing the pulse.
    for sign in (-1,1):
        knee=(sign*15-4+lean,36+bob)
        heel=(sign*22-4,8)
        hip=(sign*8-4,66)
        g.line('1',hip,knee,heel,width=13)
        g.line('2' if sign<0 else '3',hip,knee,heel,width=9)
        g.line('4',(hip[0]-3,63),(knee[0]-3,knee[1]),(heel[0]-2,13),width=3)
        g.line('1',(knee[0]-6,knee[1]-2),(knee[0]+3,knee[1]+2))
        u,v=heel
        g.shape('1',(u-6,13),(u+5,13),(u+7,6),(u+13,3),(u+13,0),(u-7,0))
        g.line('4',(u-5,10),(u+4,11),(u+6,6),(u+11,3))
        g.line('6',(u-6,1),(u+12,1))
    g.shape('2',(x-19,98),(x-6,y-13),(x+16,104),(x+19,93),(11,71),
            (14,57),(-11,59),(-26,51),(-20,78))
    g.shape('4',(x-10,104),(x-5,108),(x+6,104),(x+12,96),(x+7,78))
    g.shape('1',(x-8,108),(x-15,96),(x+4,80),(x-7,101))
    g.line('5',(x-14,97),(x-8,94),(x-10,90),(x+4,80))
    g.line('a',(x+12,102),(-15,65),width=5)
    g.line('c',(x+14,102),(-13,65))
    portrait(g,x+2,y,1,False)
    left=37+round(7*sin(a+.22))
    elev=.26-.14*sin(a)
    def neck(u,v=0):
        return round(x+u*cos(elev)-v*sin(elev)),round(68+bob+v*cos(elev)+u*sin(elev))
    g.line('3',(x+13,98),(x+21,75),neck(left,-4),width=9)
    g.line('d',(x+17,99),(x+23,79),neck(left,-4))
    def body(c,*pts):
        g.shape(c,*(neck(*p) for p in pts))
    body('1',(-31,4),(-27,13),(-18,15),(-9,11),(1,16),(15,14),(7,9),(6,4),
         (10,-8),(4,-11),(-9,-9),(-18,-15),(-28,-13),(-32,-5))
    body('j',(-30,4),(-25,12),(-17,13),(-9,9),(4,14),(12,14),(5,8),(6,-6),
         (2,-9),(-11,-7),(-21,-13),(-28,-10),(-30,-6))
    body('k',(-25,11),(-16,13),(-10,9),(5,14),(11,14),(-3,8),(-8,5))
    body('6',(-13,4),(4,6),(6,-6),(-1,-8),(-8,-4))
    g.line('7',neck(-30,5),neck(-24,12),neck(-18,13))
    g.line('1',neck(0),neck(60),width=7)
    g.line('l',neck(0),neck(60),width=5)
    for t in range(5,61,5):
        g.line('5',neck(t,-2),neck(t,2))
    body('m',(58,-2),(58,4),(68,7),(74,6),(72,1),(65,0))
    for j in range(4):
        g.disc('8',*neck(60+3*j,6+j//2),1,1)
    for t in (-23,-14,-6):
        g.line('1',neck(t,-5),neck(t,5),width=3)
    for off in (-1,1):
        g.line('6',neck(-23,off),neck(60,off))
    for t in (-17,-10,-5):
        g.disc('9',*neck(t,-9),1,1)
    g.disc('g',*neck(left,-2),4,4)
    for t in (-3,0,2):
        g.line('e',neck(left+t,-2),neck(left+t,2))
    pick=neck(-12,round(3*cos(a*4)))
    elbow=(x-23,82+bob)
    g.line('1',(x-15,99),elbow,pick,width=13)
    g.line('3',(x-15,99),elbow,pick,width=9)
    g.line('4',(x-17,98),(x-25,84),(x-18,77),width=3)
    g.line('7',(x-10,106),(x-19,101),(x-28,85),(x-28,81),(x-24,77))
    g.disc('g',*pick,4,4)
    g.line('e',(pick[0]-2,pick[1]+4),(pick[0]+3,pick[1]+1),(pick[0]+4,pick[1]-3))
    return g.edge()

def drums(i):
    g=Cel()
    a=pi*i/8
    x,y=round(4*sin(a)),101-round(3*cos(4*a))
    # Stool and legs are visible in the gaps between the toms.
    g.line('4',(0,6),(0,51),width=3)
    g.disc('1',0,51,17,4)
    for sign in (-1,1):
        g.line('2',(0,55),(sign*23,49),(sign*25,9),width=13)
        g.line('4',(sign*9,59),(sign*24,55),(sign*30,18))
    g.shape('4',(x-18,y-20),(x-5,y-13),(x+15,y-18),(x+21,y-28),
            (13,46),(-15,46))
    g.shape('2',(x-10,y-14),(x+8,y-16),(x+1,y-32))
    g.line('7',(x-18,y-19),(x-11,y-16),(x-6,y-21),(x-5,y-31))
    g.line('d',(x+5,y-17),(x+14,y-17),(x+21,y-27))
    portrait(g,x,y,-1,True)
    # The strong hand strikes the snare while the other hand lifts for the crash.
    for sign in (-1,1):
        height=(1+sign*cos(a*2))/2
        hand=(x+sign*round(27+height*4),round(75+height*33))
        elbow=(x+sign*round(33+height*3),y-41+round(height*19))
        tip=(hand[0]+sign*round(30-41*height),hand[1]+round(46*height)-7)
        g.line('f',(x+sign*16,y-24),elbow,hand,width=9)
        g.line('g',(x+sign*16,y-22),(elbow[0],elbow[1]+2),hand,width=5)
        g.line('d',(elbow[0]+sign*4,elbow[1]),(hand[0]+sign*4,hand[1]))
        cuff=(x+sign*25,y-30+round(height*7))
        g.line('4',(x+sign*15,y-24),cuff,width=13)
        g.line('2',(x+sign*17,y-28),(cuff[0],cuff[1]-3),width=5)
        g.line('6',(cuff[0]+sign*3,cuff[1]+5),(cuff[0]+sign*4,cuff[1]-3))
        g.line('8' if sign<0 else '9',hand,tip,width=3)
        g.disc('f',*hand,4,4)
        g.disc('e',hand[0]+sign,hand[1]+2,3,2)
    # Chrome tripods, bronze cymbals, overlapping wine-red drums.
    for u,v,r in [(-56,85,21),(53,92,22),(-64,65,14),(64,64,14)]:
        g.line('3',(u,6),(u,v+5),width=3)
        g.line('7',(u-1,18),(u-1,v+3))
        g.line('5',(u-12,1),(u,14),(u+11,1))
        g.line('5',(u,20),(u+4,1))
        tilt=round(3*sin(4*a)) if v>68 else 0
        g.shape('l',(u-r,v+tilt),(u-4,v+3),(u,v+6),(u+4,v+3),(u+r,v-tilt),(u+1,v-2))
        g.line('n',(u-r,v+tilt),(u-3,v+3),(u+3,v+3),(u+r,v-tilt),width=3)
        g.line('9',(u-r,v+tilt+1),(u-4,v+4),(u+1,v+5))
        g.line('6',(u,v+5),(u,v+8),width=3)
    for u,v,r,h in [(-40,46,15,23),(39,49,15,27),(-17,65,14,16),(15,66,14,16)]:
        for e in (-1,1):
            g.line('6',(u+e*r,v),(u+e*(r+4),4))
        for k in range(h):
            g.span('a',u,v-k,r)
            g.span('b',u-4,v-k,r-6)
        g.disc('6',u,v-h,r,2)
        for dx in (-r+2,-6,5,r-2):
            g.line('5',(u+dx,v),(u+dx,v-h))
            g.line('8',(u+dx,v-3),(u+dx,v-6))
        g.disc('7',u,v,r+1,4)
        g.disc('3',u,v+1,r-1,2)
        g.line('8',(u-r,v+2),(u-5,v+4),(u+4,v+4))
    for r,c in ((27,'1'),(26,'5'),(25,'2'),(23,'1')):
        g.disc(c,0,27,r,r)
    for j in range(12):
        t=j*pi/6
        g.disc('8' if j>5 else '6',round(26*cos(t)),27+round(26*sin(t)),1,1)
    g.disc('0',13,17,5,5)
    g.shape('6',(-10,29),(-2,32),(0,40),(2,32),(10,29),(2,27),(0,20),(-2,27))
    g.line('8',(-5,46),(0,47),(5,46))
    return g.edge()


def atlas(fn):
    cels=[fn(i) for i in range(16)]
    return save_sheet(CACHE/(fn.__name__+'.png'),cels,COLORS)


def save_sheet(path,cels,colors):
    assert len(cels)%8==0
    pal={ord(k):bytes.fromhex(v+'ff') for k,v in colors.items()}
    pal[46]=bytes(4)
    raw=bytearray()
    for j in range(0,len(cels),8):
        for line in zip(*cels[j:j+8]):
            raw.append(0)
            raw.extend(b''.join(pal[p] for row in line for p in row))
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    header=struct.pack('>2I5B',8*W,len(cels)//8*W,8,6,0,0,0)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+
                     chunk(b'IDAT',zlib.compress(raw,6))+chunk(b'IEND',b''))
    return path


def build(s):
    import bpy
    from modules.acting_common import key
    from modules.acting_direction import stepped
    from modules.acting_phrases import ATTACKS
    from modules.sprite_player import make_plane

    CACHE.mkdir(parents=True,exist_ok=True)
    group=bpy.data.collections.new('10 / Rhythm section')
    s.collection.children.link(group)
    for fn,label,pos in [(bass,'Bass / midnight blue',(-2.05,1.32,.20)),
                         (drums,'Drums / garnet',(2.04,1.65,.32))]:
        path=atlas(fn)
        image=bpy.data.images.load(str(path),check_existing=False)
        image.pack()
        image.filepath='//../../../renders/cut03/players/'+path.name
        ob=make_plane(s,None,image,(0,0),1)
        s.collection.objects.unlink(ob)
        group.objects.link(ob)
        ob.name=label
        ob.rotation_euler.x=pi/2
        ob.location=pos
        for vert,xy in zip(ob.data.vertices,[(-1,0),(1,0),(1,2),(-1,2)]):
            vert.co=(*xy,0)
        ob.data.update()
        nt=ob.active_material.node_tree
        tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
        emit=next(n for n in nt.nodes if n.type=='EMISSION')
        emit.inputs[1].default_value=1.13
        uv=nt.nodes.new('ShaderNodeTexCoord')
        transform=nt.nodes.new('ShaderNodeVectorMath')
        transform.operation='MULTIPLY_ADD'
        transform.inputs[1].default_value=(1/8,1/2,1)
        nt.links.new(uv.outputs['UV'],transform.inputs[0])
        nt.links.new(transform.outputs[0],tex.inputs['Vector'])
        # Every attack advances by a quarter cycle. The bass anticipates
        # the accents slightly while the drumstick lands on the frame.
        hits=[t for t in ATTACKS['Midnight'] if t>=48]+[473]
        for j,(a,b) in enumerate(zip(hits,hits[1:])):
            for k in range(4):
                t=max(48,a+round(k*(b-a)/4)-(1 if fn==bass else 0))
                index=(4*j+k)%16
                key(transform.inputs[2],t,default_value=(index%8/8,.5-index//8*.5,0))
        stepped(nt)
    return group

