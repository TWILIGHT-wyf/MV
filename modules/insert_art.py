"""Pixel masters for the two CH-008 inserts. Integer grid, top left origin."""
from math import cos,sin,tau
from random import Random


class Cel:
    def __init__(self):
        self.ink={}

    def rect(self,c,x,y,w,h):
        for j in range(y,y+h):
            for i in range(x,x+w):
                self.ink[i,j]=c

    def line(self,c,*xy):
        pts=list(zip(xy[::2],xy[1::2]))
        for (x,y),(u,v) in zip(pts,pts[1:]):
            n=max(abs(u-x),abs(v-y),1)
            for k in range(n+1):
                self.ink[round(x+(u-x)*k/n),round(y+(v-y)*k/n)]=c

    def poly(self,c,*xy):
        pts=list(zip(xy[::2],xy[1::2]))
        for y in range(min(xy[1::2]),max(xy[1::2])):
            cuts=sorted(x+(y-b)*(u-x)/(v-b) for (x,b),(u,v) in zip(pts,pts[1:]+pts[:1])
                        if min(b,v)<=y<max(b,v))
            for a,b in zip(cuts[::2],cuts[1::2]):
                self.rect(c,round(a),y,round(b)-round(a)+1,1)
        self.line(c,*xy,*xy[:2])

    def disk(self,c,x,y,r):
        for dy in range(-r,r+1):
            dx=round((r*r-dy*dy)**.5)
            self.rect(c,x-dx,y+dy,dx*2+1,1)

    def rounded(self,c,x,y,w,h,r):
        self.rect(c,x+r,y,w-2*r,h)
        self.rect(c,x,y+r,w,h-2*r)
        for i in (x+r,x+w-r-1):
            for j in (y+r,y+h-r-1):
                self.disk(c,i,j,r)


# Skin in cool shadow, reflected coral, peach and a small warm rim.
OUT,DARK,SHADE,MID,LIGHT,EDGE='321f31','713846','b96155','e99572','ffc299','ffe1b7'


def palm():
    a=Cel()
    p,l=a.poly,a.line
    # Palm-facing three-quarter view. The extended fingers curve behind the edge.
    contour=(-54,56,-40,27,-36,6,-34,-9,-29,-18,-16,-31,-6,-43,3,-47,
             12,-46,15,-42,14,-37,6,-33,1,-27,12,-30,19,-29,22,-24,20,-20,
             11,-17,5,-10,13,-13,20,-11,22,-6,19,-2,10,2,5,9,12,7,17,9,
             18,14,15,18,7,22,1,30,-11,40,-20,48,-31,68)
    for k in (3,2,1,0):
        p(OUT,*(v+(-k if i%2 else 0) for i,v in enumerate(contour)))
    p(DARK,*contour)
    p(MID,-51,55,-38,26,-35,4,-33,-8,-28,-16,-13,-29,-3,-42,4,-46,12,-44,12,-39,
      1,-32,-7,-21,12,-29,19,-27,20,-23,10,-19,0,-8,-7,-4,14,-12,19,-9,19,-5,
      9,0,0,11,-6,15,12,8,16,11,14,16,5,20,-2,29,-17,39,-27,50,-34,63)
    p(SHADE,-34,3,-24,-8,-14,-15,-4,-28,5,-32,-4,-18,-18,-8,-24,3,-30,23,-32,34,-40,45)
    p(LIGHT,-34,-3,-28,-15,-13,-28,-5,-40,2,-43,-5,-33,-10,-24,-23,-13)
    p(LIGHT,-34,11,-26,-1,-20,-7,-14,-9,-18,-3,-26,7,-30,23,-38,33)
    p(LIGHT,-31,35,-22,16,-13,6,-5,9,-6,20,-18,32,-31,43,-40,55)
    for x,y in [(-14,-21),(-17,-6),(-17,10)]:
        l(DARK,x-6,y+4,x,y,x+6,y-7,x+13,y-10)
        l(SHADE,x-5,y+5,x+3,y+1,x+10,y-5)
        l(LIGHT,x-3,y+7,x+6,y+1)
    l(EDGE,-34,-5,-29,-15,-22,-21)
    l(SHADE,-30,27,-24,31,-20,31)
    l(DARK,-22,37,-18,36,-12,32)
    # Shirt and charcoal jacket with turned cuff, reflected blue and buttons.
    p(OUT,-64,57,-48,34,-33,39,-16,50,-12,56,-27,82)
    p('c59580',-60,58,-47,36,-28,44,-14,54,-30,79)
    p('fff1d1',-58,56,-47,37,-32,43,-20,51,-22,57,-44,49)
    l('ae7a6b',-47,40,-30,47,-17,56)
    p('121426',-125,160,-52,42,-32,51,-10,65,-53,177)
    p('353345',-121,160,-52,45,-34,53,-13,66,-55,176)
    p('242335',-85,112,-52,75,-60,90,-25,59,-15,66,-56,158)
    p('50495d',-89,101,-52,46,-42,51,-55,58,-58,65)
    l('748199',-70,76,-51,45,-42,49)
    l('191626',-54,49,-32,59,-15,71)
    for x,y in [(-45,61),(-53,73)]:
        a.disk('131223',x,y,4)
        a.disk('292637',x,y-1,3)
        l('736978',x-2,y-2,x,y-3,x+1,y-3)
    return a


def thumb():
    a=Cel()
    p,l=a.poly,a.line
    p(OUT,-27,21,-23,4,-17,-6,-4,-13,5,-18,15,-21,21,-20,25,-17,26,-11,
      23,-6,16,-2,5,5,0,14,-6,23,-14,30,-23,32)
    p(DARK,-26,21,-21,3,-16,-5,-4,-11,7,-17,16,-20,22,-18,24,-14,24,-10,
      20,-6,4,4,-2,15,-10,24,-19,30,-26,29)
    p(MID,-31,23,-24,8,-17,-3,-10,-8,5,-15,13,-18,20,-18,23,-15,22,-10,
      13,-5,1,2,-6,14,-12,22,-22,29,-35,36)
    p(LIGHT,-30,23,-24,7,-16,-3,-4,-9,9,-16,19,-17,11,-8,-2,-1,-7,6,-12,16,-22,23,-31,32)
    p(SHADE,-21,28,-10,19,-4,9,0,3,8,-2,1,6,-4,17,-12,25,-20,30)
    l(SHADE,1,-11,4,-9,6,-5)
    l('c77868',4,-12,6,-10,7,-7)
    l(EDGE,-19,1,-12,-5,-2,-9)
    p('b75f58',9,-13,14,-17,20,-18,23,-16,23,-12,16,-7,12,-7,9,-10)
    p('f6af97',10,-13,16,-17,21,-17,22,-13,16,-9,12,-8,10,-10)
    p('ffdbbc',12,-13,17,-16,21,-16,21,-14,16,-11,13,-11)
    l('fff1d4',18,-17,21,-17,23,-14)
    return a


def coin(value):
    a=Cel()
    dark,low,base,hi,glint=(
        ('393343','787281','b9bbc5','e8e6da','fffcea') if value==100 else
        ('622b2a','a25237','d9834c','f4b66d','ffe4a1'))
    r=17 if value==100 else 18
    a.disk('21141e',0,2,r+1)
    a.disk(dark,0,1,r)
    a.disk(low,0,0,r)
    a.disk(hi,0,-1,r-1)
    a.disk(low,0,0,r-2)
    a.disk(base,0,0,r-3)
    for k in range(42):
        angle=tau*k/42
        x,y=round((r-4)*cos(angle)),round((r-4)*sin(angle))
        a.rect(glint if x+y<0 else low,x,y,1,1)
    a.line(glint,-r+2,-6,-r+5,-11,-7,-r+3,-2,-r+1)
    a.line(dark,-5,9,4,9)
    a.line(hi,-5,10,4,10)
    # The number is recessed on one edge and catches the light on the other.
    for c,dy in ((hi,1),(dark,0)):
        for i,ch in enumerate(str(value)):
            x=i*7-(10 if value==100 else 7)
            y=-5+dy
            if ch=='1':
                a.rect(c,x+3,y,2,10)
                a.line(c,x+1,y+2,x+3,y)
                a.rect(c,x+1,y+9,6,1)
            else:
                a.rect(c,x+1,y+1,2,8)
                a.rect(c,x+5,y+1,2,8)
                a.rect(c,x+2,y,4,1)
                a.rect(c,x+2,y+9,4,1)
    return a


def leather(kind):
    a=Cel()
    rng=Random(93)
    h=54 if kind=='pocket' else 112
    a.rounded('150f20',0,0,112,h,7)
    a.rounded('61333b',2,2,108,h-5,6)
    a.rounded('341f30',3,4,106,h-8,5)
    a.rounded('241a29',5,6,102,h-12,4)
    if kind=='tray':
        a.rounded('49252f',7,8,98,96,5)
        a.rounded('301825',10,11,92,90,4)
        a.rounded('542935',12,14,88,87,3)
    elif kind=='outer':
        a.rounded('382131',8,9,96,94,3)
        a.rounded('2c1d29',10,11,92,90,2)
        a.rounded('1a1220',-1,46,34,21,6)
        a.rounded('51273a',0,47,31,17,6)
        a.disk('925434',21,55,5)
        a.disk('edb86d',21,54,4)
        a.disk('ad643b',21,54,2)
    elif kind=='cards':
        for i in range(3):
            y=21+i*20
            a.rect('0f0e19',10,y,92,25)
            a.rect('71323b',10,y+4,92,20)
            a.rect('ac5450',11,y+4,90,1)
            a.rect('431f30',11,y+6,90,17)
            a.rect('2d1929',13,y+15,86,7)
        a.rect('341c2b',11,81,90,18)
        a.rect('a95b48',41,87,25,1)
        a.poly('d99c62',49,91,53,88,57,91,53,94)
    else:
        a.rect('814039',5,3,102,4)
        a.rect('ce7e59',6,3,100,1)
        a.rect('0d0d1b',5,7,102,3)
        a.rounded('16111d',48,11,16,17,4)
        a.disk('7a432f',56,19,5)
        a.disk('db985f',56,18,4)
        a.disk('7e442f',56,18,2)
        a.rect('ffe4a1',54,15,3,1)
    for _ in range(h*2):
        x,y=rng.randrange(8,102),rng.randrange(8,h-8)
        if a.ink[x,y] in ('241a29','341c2b','542935'):
            a.rect(rng.choice(('402333','2e1e2e')),x,y,rng.randrange(1,4),1)
    for x in range(9,102,6):
        for y in (6,h-7):
            a.rect('926459',x,y,3,1)
    for y in range(10,h-8,6):
        for x in (6,105):
            a.rect('966059',x,y,1,3)
    return a


def payslip():
    a=Cel()
    r,l=a.rect,a.line
    ink,rule='293348','748493'
    r('a58071',0,0,224,134)
    r('edd9b9',0,0,223,132)
    r('fff0d5',1,1,221,129)
    r('f5e5ca',2,3,220,1)
    # Hand-lettered 绲︿笌鏄庣窗
    x=81
    def stroke(*pts):
        l(ink,*[v+(x if i%2==0 else 9) for i,v in enumerate(pts)])
    stroke(3,0,0,4,3,5)
    stroke(5,2,1,7,5,7,4,5)
    stroke(3,7,3,13)
    stroke(1,9,0,12)
    stroke(5,9,5,11)
    stroke(5,5,9,0,13,5)
    stroke(7,5,11,5)
    stroke(6,13,6,8,12,8,12,13)
    stroke(6,12,12,12)
    x+=16
    stroke(3,0,2,6,11,6,10,13,7,13)
    stroke(3,2,12,2)
    stroke(0,9,13,9)
    x+=16
    stroke(0,11,0,1,4,1,4,10,0,10)
    stroke(0,5,4,5)
    stroke(5,13,7,9,7,0,12,0,12,13,10,13)
    stroke(7,4,12,4)
    stroke(7,8,12,8)
    x+=16
    stroke(3,0,0,4,3,5)
    stroke(5,2,1,7,5,7,4,5)
    stroke(3,7,3,13)
    stroke(1,9,0,12)
    stroke(5,9,5,11)
    stroke(6,13,6,1,12,1,12,13)
    stroke(9,1,9,12)
    stroke(6,6,12,6)
    stroke(6,12,12,12)
    r(rule,76,25,71,1)
    for y in range(8,130,13):
        a.disk('c7b7a8',5,y,2)
        a.disk('837b7c',218,y,2)
    for x in (10,213):
        for y in range(4,129,5):
            r('c8bcb0',x,y,1,2)
    # Neutral redacted fields, no invented names or wages.
    for x,y,w in ((16,12,33),(16,17,21),(16,31,43),(170,12,37),(183,17,24),(159,31,48)):
        r(rule,x,y,w,1)
    r('475670',16,38,192,15)
    for j in range(4):
        y=53+12*j
        r(('dae0db','f4ebd5')[j%2],16,y,192,12)
        r(rule,22,y+5,(25,17,31,22)[j],2)
        for x in (107,152,197):
            r(rule,x-4,y+6,5,1)
    for x in (16,72,117,162,207):
        r(rule,x,38,1,64)
    # Printed headings: 基本給 / 手当 / 控除 / 差引.
    c='f6ecd6'
    def letter(x,*paths):
        for pts in paths:
            l(c,*[v+(x if i%2==0 else 39) for i,v in enumerate(pts)])
    letter(24,(1,2,11,2),(3,0,3,7),(9,0,9,7),(3,4,9,4),(3,6,9,6),
           (0,8,12,8),(4,8,0,11),(8,8,12,11),(6,9,6,13),(4,10,8,10),(2,13,10,13))
    letter(38,(0,4,12,4),(6,0,6,13),(6,4,0,11),(6,4,12,11),(3,10,9,10))
    letter(52,(3,0,0,4,3,5),(5,2,1,7,5,7,4,5),(3,7,3,13),(1,9,0,12),
           (5,9,5,11),(5,5,9,0,13,5),(7,5,11,5),(6,13,6,8,12,8,12,13),(6,12,12,12))
    letter(81,(1,2,10,0),(6,1,6,12,4,12),(1,5,11,5),(0,8,12,8))
    letter(96,(1,1,3,4),(6,0,6,5),(11,1,9,4),(1,5,11,5,11,13),(1,9,11,9),(1,12,11,12))
    letter(126,(2,0,2,12,1,12),(0,4,4,4),(0,9,4,7),(9,0,9,2),
           (5,4,5,2,13,2,13,4),(8,4,5,6),(10,4,12,6,13,6),(6,8,12,8),(9,8,9,12),(5,12,13,12))
    letter(141,(0,13,0,1,4,1,2,5,4,8,3,10,1,10),(4,5,9,0,13,5),
           (6,5,11,5),(5,8,13,8),(9,5,9,13,8,13),(6,10,4,12),(11,10,13,12))
    letter(171,(3,0,4,2),(9,0,8,2),(1,2,11,2),(6,2,6,7),(2,5,10,5),
           (0,7,12,7),(4,7,0,12),(5,9,11,9),(8,9,8,12),(3,12,12,12))
    letter(187,(0,1,6,1,6,4,1,4,0,8,6,8,5,12,3,12),(11,0,11,13))
    for y in range(53,103,12):
        r(rule,16,y,192,1)
    r('a9b3b2',45,108,51,1)
    r(rule,45,112,34,1)
    r(ink,118,108,44,1)
    r(ink,118,117,44,1)
    r(rule,148,113,8,1)
    red='ad4039'
    a.disk(red,178,112,9)
    a.disk('fff0d5',178,112,8)
    for x in (174,178,182):
        r(red,x,107,1,11)
    for y in (108,112,116):
        r(red,173,y,10,1)
    return a
