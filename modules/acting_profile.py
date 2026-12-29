"""Window close-up, drawn directly at 192 x 288. Coordinates in double-sized B3 pixels."""
from math import cos, sin, radians
from assets.characters.hero.b3 import build_cel as b
from assets.characters.hero.acting import build_acting as art


class Ink:
    def __init__(self, rows, x=0, y=0):
        self.rows=rows
        self.x,self.y=x+96,y+12

    def dot(self,c,x,y):
        self.rows[y+self.y][x+self.x]=c

    def line(self,c,*path):
        for (x,y),(u,v) in zip(path,path[1:]):
            n=max(1,abs(u-x),abs(v-y))
            for i in range(n+1):
                self.dot(c,x+round(i*(u-x)/n),y+round(i*(v-y)/n))

    def fill(self,c,*path):
        for y in range(min(p[1] for p in path),max(p[1] for p in path)):
            cuts=sorted(round(x+(y-v)*(u-x)/(w-v)) for (x,v),(u,w) in zip(path,path[1:]+path[:1])
                        if min(v,w)<=y<max(v,w))
            for x,u in zip(cuts[::2],cuts[1::2]):
                self.rows[y+self.y][x+self.x:u+self.x+1]=[c]*(u-x+1)
        self.line(c,*path,path[0])


def portrait(rows,t,tilt,lid,glance,wind,dx):
    """The far eyelid disappears behind the bridge; the near eye tracks the window."""
    face=[['.']*192 for _ in range(96)]
    ink=Ink(face)
    p,l,d=ink.fill,ink.line,ink.dot
    n=round(6*t)
    ear=-9+round(9*t)
    # Back of the bob, underlayers and a loose lock moving after the head.
    p('0',(-26,25),(-19,10),(-6,2),(7,0),(17,3),(26,13),(30,23),(27,39),
      (25,47),(26,53),(30,57),(24,56),(26,61),(18,57),(20,62),(6,55),(-8,58),
      (-16,64),(-15,57),(-21,60),(-19,55),(-27,57),(-22,50),(-29,52),(-25,43),(-30,38))
    p('2',(-27,36),(-22,19),(-13,15),(-21,35),(-24,45),(-26,46))
    p('1',(-21,34),(-8,19),(-11,37),(-8,52),(-13,57),(-13,47),(-21,54),(-17,43))
    l('3',(-18,32),(-23,40),(-22,44))
    l('v',(-24,45),(-27-wind,50),(-33-wind,51))
    l('2',(-18,43),(-20,50),(-24,55),(-29-wind,56))
    l('2',(-23,55),(-26,56),(-28,56))
    l('0',(-18,54),(-21-wind,61),(-25-wind,62))
    l('v',(-18,55),(-20-wind,60),(-23-wind,61))
    l('1',(-11,51),(-10,59),(-15,65))
    # Jaw, nose and a short bottom lip. The rear edge slides around the visible ear.
    nose=23+round(5*t)
    chin=15+n
    eye=6+round(10*t)
    p('0',(ear-3,29),(10,7),(23,16),(24+n//2,27),(nose+1,33),(nose-3,35),
      (nose-2,38),(nose-3,39),(nose-3,43),(chin+1,47),(chin-4,47),(ear-3,40))
    p('c',(ear-2,31),(10,9),(22,16),(23+n//2,27),(nose,33),(nose-4,35),
      (nose-3,38),(nose-4,40),(nose-4,43),(chin,46),(chin-4,46),(ear,39))
    p('f',(ear,30),(10,11),(21,17),(22+n//2,27),(nose-1,33),
      (nose-5,34),(nose-4,39),(nose-5,43),(chin,45),(chin-4,45),(ear,37))
    p('g',(ear+6,29),(14,12),(21,20),(22+n//2,28),(nose-2,32),(nose-5,34),
      (nose-5,38),(nose-6,43),(chin-2,44),(ear+6,36))
    p('e',(ear-3,29),(ear+1,28),(ear+3,36),(ear,35),(ear-3,32))
    l('d',(ear-2,31),(ear,30),(ear+1,33))
    d('u',ear,35)
    if t<.63:
        far=18+round(t*7)
        l('c',(far-1,22),(far+2,22))
        l('0',(far-1,26+lid),(far+3,26+lid))
        if lid==0:
            l('o',(far,27),(far+2,27))
            l('i',(far+1,27),(far+2,27))
            l('i',(far+1,28),(far+2,28))
        l('d',(far-2,31),(far,33),(far-2,33))
    # Tired upper lid, iris tucked under it, one small catchlight.
    w=5-round(t)
    l('c',(eye-w,20),(eye+1,21),(eye+w,21))
    l('e',(eye-w,24),(eye+w,24))
    if lid==2:
        l('i',(eye-w-1,27),(eye-2,29),(eye+3,28))
        l('0',(eye-w,28),(eye+1,29))
    else:
        y=25+lid
        p('o',(eye-w+1,y+1),(eye+w,y+1),(eye+w-1,29),(eye-w+3,29))
        l('0',(eye-w-2,y-1),(eye-w,y+1),(eye+w,y+1))
        l('0',(eye-w,y),(eye+w,y))
        iris=eye+1+glance
        l('i',(iris-1,y+1),(iris+1,y+1))
        l('i',(iris-1,y+2),(iris+1,y+2))
        if not lid:
            d('0',iris,y+2)
            d('n',iris+1,y+1)
        l('d',(eye-2,30),(eye+2,30))
        d('e',eye-3,29)
    l('c',(chin-4+round(3*t),38),(chin+1+n//2,38))
    l('d',(chin-2+round(3*t),39),(chin+n//2,39))
    l('h',(chin-2+round(3*t),40),(chin+n//2,40))
    if t>.6:
        l('s',(nose-3,29),(nose,33))
        d('u',nose,32)
        l('i',(nose-4,34),(nose-2,34))
        d('e',nose-4,37)
    # Forelock sweeps away from the cheek. The side view leaves a single eye.
    fringe=round(8*t)
    p('0',(-25,27),(-18,10),(-10,5),(4,0),(15,2),(25,9),(30,18),
      (30,25),(26,16),(23,13),(24,21),(17+fringe,15),(16+fringe,22),
      (11+fringe,29),(14+fringe,16),(10+fringe,20),(4+fringe,23),(10+fringe,13),
      (1+fringe,21),(ear+6,31),(ear+5,26),(ear-4,32),(ear-6,44),(-15,37),
      (-20,43),(-18,34),(-28,38))
    p('1',(-26,29),(-18,12),(-9,6),(4,2),(14,3),(4,7),(-2,13),
      (-9,15),(-6,11),(-18,20),(-19,26),(-26,35))
    p('2',(-22,19),(-16,11),(-9,6),(-5,6),(-9,10),(-1,6),(3,6),
      (-11,15),(-13,14),(-21,22))
    l('3',(-19,14),(-12,9),(-14,12),(-6,8))
    l('2',(-19,27),(-13,21),(-5,17),(-8,21),(-3,18))
    l('2',(7,6),(13,9),(16+fringe,17))
    l('0',(ear+3,26),(ear+4,35),(ear+7,41))
    l('1',(ear+4,31),(ear+6,37),(ear+8,40))
    l('0',(ear-3,35),(ear+1,47),(ear+5,51))
    l('v',(-5,4),(-16,10),(-23,19),(-28,30),(-31,33),(-35,33))
    l('w',(-16,10),(-21,16),(-24,22))
    l('v',(-28,29),(-29,36),(-27,41))
    l('s',(12,2),(18,4),(25,11),(30,21),(30,26))
    l('u',(22,8),(25,12),(28,18))
    l('0',(28,18),(33,26),(32,31))
    l('s',(30,21),(34,26),(33,31))
    if t>.6:
        # Remove hair behind the profile, exposing the lip and the chin.
        for y in range(35,63):
            limit= (nose-2 if y<40 else nose-3 if y<44 else
                    chin+1 if y<47 else 13 if y<=54 else 14)
            face[y+12][97+limit:] = ['.']*(95-limit)
    # Reveal the neck below the jaw. The collar is in the underlying chest layer.
    for j in range(40,67):
        edge = min(15, ear+4+round(1.8*(j-40))) if j<47 else 34
        left = -6+round(4*t)-max(0,j-55)
        for i in range(left,edge):
            if face[12+j][96+i]=='0' and (j>=47 or i<ear+(j-40)*2-2):
                face[12+j][96+i]='.'
    co,si=cos(radians(tilt)),sin(radians(tilt))
    for j in range(3,86):
        for i in range(51,146):
            x,y=i-96-dx,j-60
            u,v=round(96+x*co+y*si),round(60+y*co-x*si)
            if 0<=v<len(face) and face[v][u]!='.':
                rows[j][i]=face[v][u]


def turning(f):
    """Eyes, cheek, shoulder, hips and canvas bag arrive on different exposures."""
    def ease(lo,hi):
        k=max(0,min(1,(f-lo)/(hi-lo)))
        return k*k*(3-2*k)
    face=ease(175,189)
    chest=ease(177,195)
    hip=ease(181,199)
    lag=ease(185,201)
    lift=round(2*ease(181,191)-ease(193,201))
    chin=round(4*face)
    # Keep the original B3 stance and rotate the upper seams over the right hip.
    b.grid=art.BLANK()
    b.drawing_body=True
    b.left_leg()
    b.right_leg()
    b.drawing_body=False
    rows=[[v for c in row for v in (c,c)] for row in b.grid for _ in (0,1)]
    ink=Ink(rows)
    p,l,d=ink.fill,ink.line,ink.dot
    shoulder=-22+round(21*chest)
    far=35-round(12*chest)
    lapel=7+round(13*chest)
    hem=38-round(7*hip)
    rear=-21+round(4*hip)
    # Rear elbow and pocket hand disappear behind the turning chest.
    outer=49-round(26*chest)
    if chest<.89:
        p('0',(15,61),(far,67),(outer,110),(outer-2,119),(30,138),(21,129))
        p('7',(20,65),(far-2,69),(outer-2,109),(outer-4,118),(30,135),(24,125))
        l('9',(far-4,71),(outer-7,97),(outer-5,109))
        l('s',(far,70),(outer,110),(outer-2,116))
        p('n',(outer-10,115),(outer-6,119),(32,131),(28,127))
    p('0',(-27,73),(-10,54),(9,52),(far,67),(far+1,97),(far-3,113),
      (hem,149),(28,152),(20,135),(11,154),(rear,151),(-18,119))
    p('8',(-25,74),(-8,56),(8,54),(far-3,70),(far-6,105),(17,126),
      (9,151),(rear+2,149),(-16,117))
    p('7',(-20,90),(-10,109),(3,117),(-12,119),(-10,144),(rear+3,148))
    p('7',(lapel+5,61),(far-1,69),(far-1,98),(far-5,115),(hem-2,148),
      (28,149),(18,120))
    l('9',(far-3,74),(far-5,94),(far-2,99))
    l('r',(far-3,112),(hem,148))
    p('c',(-7,33),(11,44),(lapel-1,60),(lapel-3,65),(-8,54))
    p('e',(-6,41),(8,46),(lapel-2,61),(-5,55))
    p('g',(-6,46),(8,50),(lapel-4,60),(-6,53))
    p('0',(-8,53),(lapel,58),(lapel+6,97),(lapel+3,114),(lapel-5,99))
    p('o',(-6,53),(lapel-1,59),(lapel+4,97),(lapel+1,109),(lapel-6,96))
    l('m',(-7,53),(lapel-3,66),(lapel-2,72))
    p('n',(-7,52),(lapel-1,60),(lapel-4,68))
    p('o',(-7,52),(lapel-1,60),(lapel-4,65))
    p('1',(-11,54),(-15,65),(-11,71),(-16,74),(lapel,114),(lapel-5,91))
    p('9',(-10,56),(-12,64),(-7,70),(-11,74),(lapel-5,102))
    l('a',(-9,56),(-5,71),(lapel-6,91))
    p('i',(lapel-3,61),(lapel+2,60),(lapel+4,66),(lapel+9,109),
      (lapel+6,115),(lapel+3,110),(lapel,69),(lapel-4,65))
    l('k',(lapel,64),(lapel+1,68),(lapel+6,106))
    d('l',lapel,63)
    # Follow the near shoulder with a closed hand on the same strap.
    x=-12+round(33*chest)
    y=82-lift+round(2*lag)
    elbow=-37+round(27*chest)
    bag=-31+round(18*lag)
    l('0',(shoulder-4,63),(bag-12,139))
    l('2',(shoulder-3,64),(bag-11,138))
    p('0',(shoulder-6,62),(shoulder+5,59),(x-1,85),(bag+8,142),
      (bag+2,140),(x-7,85))
    l('4',(shoulder,63),(x-4,83),(bag+4,137))
    # Draw a single bent sleeve with the upper seam tucked inside the lapel.
    p('0',(shoulder-10,69),(shoulder-6,64),(shoulder+2,61),(shoulder+9,68),
      (shoulder+10,88),(x-5,y+6),(x+2,y+14),(elbow+9,121),(elbow,124),
      (elbow-8,118),(elbow-9,108),(elbow-5,99))
    p('8',(shoulder-8,70),(shoulder,63),(shoulder+7,69),(shoulder+7,89),
      (x-6,y+8),(x,y+13),(elbow+7,119),(elbow,121),(elbow-6,116),(elbow-7,108))
    p('7',(shoulder-1,71),(shoulder+6,78),(shoulder+4,89),
      (elbow+1,108),(elbow-5,108),(shoulder-3,88))
    l('9',(shoulder-6,71),(shoulder-4,68),(shoulder+1,66),(shoulder+6,71))
    l('v',(shoulder-7,67),(shoulder-10,71),(elbow-6,101),(elbow-9,108))
    l('w',(elbow-7,102),(elbow-9,109))
    l('a',(elbow-5,109),(elbow+2,103),(x-9,y+9))
    l('1',(elbow,113),(elbow+5,104),(x-8,y+8))
    for i in range(2):
        ink.fill('1',(x-12-3*i,y+19+4*i),(x-10-3*i,y+18+4*i),
                 (x-9-3*i,y+20+4*i),(x-11-3*i,y+21+4*i))
    p('n',(x-11,y+8),(x-6,y+3),(x+3,y+11),(x,y+15))
    p('c',(x-9,y+5),(x-5,y-6),(x+1,y-10),(x+8,y-7),(x+8,y+2),
      (x+3,y+6),(x-1,y+11))
    p('g',(x-7,y+5),(x-4,y-5),(x+1,y-8),(x+6,y-6),(x+6,y+1),(x-1,y+8))
    for h in (-6,-2,2):
        l('d',(x+1,y+h),(x+7,y+h+1))
        l('h',(x+2,y+h-1),(x+6,y+h))
    # The shoulder clears before the bag. Keep both buckles and the pick.
    b.grid=art.BLANK()
    b.drawing_body=True
    b.satchel()
    b.drawing_body=False
    for j,row in enumerate(b.grid):
        for i,col in enumerate(row):
            if col!='.':
                u=i*2+round(13*lag)
                v=j*2+round(2*lag)
                rows[v][u:u+2]=[col]*2
                rows[v+1][u:u+2]=[col]*2
    portrait(rows,face,round(-5*ease(181,195)+ease(196,201)),
             {177:1,179:2,181:1}.get(f,0),int(f>=175),
             round(3*(ease(181,191)-ease(191,203))),chin)
    return rows

