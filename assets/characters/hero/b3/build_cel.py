"""CH-003: B3 relaxed stance, integer pixel coordinates, no raster source required."""
from pathlib import Path
import json
import struct
import zlib

OUT = Path(__file__).resolve().parent
W,H = 96,144
ANCHOR = (48,138)
NAME = 'hero_stand_3qR_001'
PAL = dict(zip("0123456789abcdefghijklmnoqrstuvw", """
100e1a 191624 262235 383449 51495b 766979
1c202e 30303f 414151 525264 706d7b 9992a0
713e46 a65750 d88669 f3ac82 f9c49a ffe0af
352036 671e30 972c38 cc4841
a68171 d6b992 f4dfb8 fff0d4
603838 a76a43 e0aa5a ffd484 47729a 8fc4cd
""".split(),strict=True))
drawing_body=False
grid=[['.']*W for _ in range(H)]


# Local coordinates: hair at 0, soles at 131.
def dot(x,y,c):
    if drawing_body:
        # Move the tailoring seams inward and retain the original sole anchors.
        f = 0.81 if y < 58 else min(.91,.81+(y-58)*.005)
        if y>=78:
            f = .91+.09*min(1,(y-78)/46)
        # Shift hips over the planted leg. Keep soles level.
        shift = min(5, max(0,(y-32)/7), max(0,(121-y)/8))
        x=round(x*f+shift)
    else:
        x+=2
    grid[y+6][x+48]=c


def line(c,*points):
    for (x,y),(u,v) in zip(points,points[1:]):
        n=max(abs(u-x),abs(v-y),1)
        for i in range(n+1):
            dot(round(x+(u-x)*i/n),round(y+(v-y)*i/n),c)


def shape(c,*pts):
    pts=list(zip(pts[::2],pts[1::2]))
    for y in range(min(p[1] for p in pts),max(p[1] for p in pts)):
        cuts=sorted(x+(y-b)*(a-x)/(d-b) for (x,b),(a,d) in zip(pts,pts[1:]+pts[:1])
                    if min(b,d)<=y<max(b,d))
        for l,r in zip(cuts[::2],cuts[1::2]):
            for x in range(round(l),round(r)+1):
                dot(x,y,c)
    line(c,*pts,pts[0])


def rect(c,x,y,u,v):
    shape(c,x,y,u,y,u,v,x,v)


def left_leg():
    shape('0',-12,61,4,62,2,87,-5,115,-5,124,-18,124,-17,105,-14,88)
    shape('1',-11,65,2,67,0,89,-6,116,-6,122,-17,122,-16,106,-13,88)
    shape('2',-10,73,-3,72,-9,92,-7,91,-13,106,-15,117,-13,92)
    shape('3',-11,79,-9,78,-13,97,-14,97)
    shape('0',2,76,-2,89,-9,100,-5,96,-8,106,-5,102,0,90)
    line('3',(-17,119),(-11,115),(-9,115))
    line('2',(-16,121),(-10,118),(-7,118))
    line('v',(-16,104),(-17,115))
    shape('0',-16,123,-6,123,-5,131,-22,131,-21,128,-17,126)
    shape('2',-15,124,-7,124,-7,129,-20,129,-16,127)
    line('4',(-15,125),(-11,125),(-9,126))
    line('5',(-18,128),(-14,128))
    line('v',(-17,126),(-20,128))
    line('1',(-20,130),(-9,130))


def right_leg():
    shape('0',-4,60,15,58,17,78,16,94,18,117,16,124,4,124,3,102,2,90,-3,77)
    shape('1',2,65,14,62,16,81,15,94,17,120,5,122,4,98)
    shape('2',6,68,11,68,8,93,11,105,9,103,10,116,6,120,5,96)
    shape('3',7,81,9,75,7,94,6,96)
    shape('0',1,70,5,75,4,84,5,92,0,79)
    line('3',(5,119),(11,116),(14,116))
    line('0',(6,122),(13,118),(16,117))
    line('r',(16,94),(17,115))
    shape('0',6,123,15,122,18,126,24,128,25,131,5,131)
    shape('2',7,124,15,124,18,127,22,128,23,129,7,129)
    line('4',(11,125),(15,125),(17,127))
    line('m',(17,128),(21,128))
    line('1',(13,130),(23,130))


def suit():
    # Right edge of the silhouette: bent elbow, hand in pocket.
    shape('0',8,27,17,30,21,33,23,46,27,55,26,60,17,70,11,68)
    shape('7',13,29,20,33,22,46,26,55,25,59,18,68,14,65)
    shape('9',16,31,20,34,21,44,19,40,19,49,16,43)
    shape('8',22,48,25,55,20,53,16,55,20,51)
    shape('1',17,46,21,50,18,51,15,55)
    shape('9',18,56,22,55,25,57,24,59,21,57)
    shape('1',16,56,22,59,23,62,18,66)
    shape('n',17,59,20,60,21,63,18,66)
    shape('d',16,61,19,64,16,68,14,68)
    line('t',(18,31),(21,34),(22,43))
    line('s',(24,49),(26,55),(26,58))
    # Jacket and shirt.
    shape('0',-17,32,-5,26,6,25,16,31,17,53,15,60,19,75,11,76,6,66,1,76,-17,76,-15,57)
    shape('8',-16,33,-6,27,4,27,3,65,0,75,-15,75,-14,49)
    shape('7',-13,42,-6,58,-2,56,-8,65,-6,72,-14,73)
    shape('9',-10,36,-4,43,0,55,-4,53,-3,59,-10,49)
    shape('7',9,28,15,32,16,54,13,61,17,74,12,75,8,62)
    shape('9',12,39,15,45,15,54,12,57)
    shape('8',14,63,17,72,13,72,11,66)
    line('a',(12,31),(16,35),(15,41))
    line('s',(16,66),(18,73))
    shape('0',-5,27,7,25,11,37,10,59,4,58)
    shape('n',-4,28,7,26,10,39,9,57,4,56)
    shape('o',1,31,7,31,8,48,3,43)
    shape('m',8,42,10,49,7,54,6,50)
    line('0',(3,58),(10,59))
    rect('r',7,58,9,59)
    # Dark lapel and cream collar.
    shape('1',-5,26,-10,32,-7,35,-9,36,3,59,3,51)
    shape('9',-5,27,-9,32,-5,35,-8,37,2,53)
    line('a',(-5,28),(-2,39),(1,48))
    shape('1',8,27,14,33,12,35,14,37,10,55,10,39)
    shape('8',9,28,13,33,11,35,13,37,11,45)
    shape('m',-4,26,4,30,1,35)
    shape('o',-4,26,3,30,1,33)
    shape('o',5,29,7,26,9,33)
    shape('i',3,30,6,30,6,34,9,56,7,60,5,57,4,35,2,32)
    shape('j',4,31,6,31,5,34,8,55,7,58,6,55)
    line('k',(6,41),(7,48))
    dot(4,31,'l')
    dot(6,42,'l')
    line('0',(-13,61),(-5,61),(-5,63),(-12,63))
    for y in (55,63):
        rect('0',0,y,1,y+1)
        dot(0,y,'5')
    # Far strap behind forearm, near strap on lapel.
    line('0',(-15,34),(-22,46),(-29,66))
    line('1',(-14,35),(-21,46),(-28,66))
    line('0',(-13,30),(-9,42),(-15,68))
    line('0',(-11,30),(-7,42),(-13,68))
    line('2',(-12,30),(-8,42),(-14,68))
    line('4',(-9,50),(-11,60))
    line('0',(-12,28),(-10,36))
    line('2',(-11,28),(-9,35))
    line('0',(-10,28),(-8,35))
    # Sleeve, cuff and hand grasping the strap.
    shape('0',-13,30,-20,33,-22,45,-28,53,-27,59,-22,62,-17,61,-9,48,-14,42)
    shape('8',-14,31,-19,34,-21,46,-27,54,-26,58,-21,61,-18,60,-10,48,-14,44)
    shape('9',-19,34,-16,33,-18,44,-17,42,-21,49,-25,52,-20,45)
    shape('7',-24,57,-19,54,-13,47,-17,56,-21,60)
    shape('6',-14,35,-14,44,-20,50,-16,43)
    line('v',(-13,30),(-19,33),(-21,39))
    line('w',(-22,46),(-27,53))
    line('v',(-27,56),(-26,59),(-23,60))
    line('a',(-26,54),(-20,51),(-16,47))
    for x,y in [(-16,52),(-18,55)]:
        rect('0',x,y,x+1,y+1)
    shape('n',-16,44,-13,41,-8,46,-11,49)
    shape('c',-14,43,-12,37,-8,35,-5,36,-5,42,-9,44,-11,47)
    shape('f',-13,42,-11,37,-7,36,-6,40,-9,43,-11,45)
    for y in (37,39,41):
        line('d',(-9,y),(-6,y))
        line('g',(-8,y-1),(-6,y-1))


def satchel():
    shape('0',-31,66,-15,64,-10,69,-10,83,-14,86,-31,86,-33,83)
    shape('1',-30,67,-15,65,-12,70,-12,83,-15,85,-30,84,-32,82)
    shape('2',-30,67,-16,66,-18,75,-31,76)
    line('4',(-30,67),(-17,66))
    line('v',(-30,66),(-32,72),(-32,80))
    line('0',(-16,69),(-17,80),(-16,84))
    for x in (-28,-21):
        rect('0',x,74,x+2,81)
        rect('s',x,75,x+2,77)
        rect('1',x+1,76,x+1,76)
        dot(x,75,'t')
    rect('s',-15,64,-12,66)
    rect('0',-14,65,-13,65)
    line('r',(-13,70),(-13,74))
    dot(-14,72,'t')
    shape('m',-15,75,-12,75,-11,76,-13,80,-15,77)
    shape('o',-15,75,-12,75,-12,77,-13,79,-14,78)



def relax_shoulders():
    # Let the free shoulder hang lower, fading the tilt above the pockets.
    for x in range(-24,25):
        drop=round(2+x/12)
        for y in range(60,24,-1):
            offset=round(drop*min(1,(60-y)/23))
            grid[y+6][48+x]=grid[y+6-offset][48+x]


def head():
    # Wind-blown bob, with a broken silhouette around the nape.
    shape('0',-13,16,-12,9,-8,4,-3,1,1,0,7,1,11,4,14,10,13,14,15,18,13,17,12,23,10,26,12,29,8,27,9,30,6,29,-5,29,-9,31,-8,28,-13,29,-11,26,-15,27,-12,23,-14,19,-16,18)
    shape('1',-12,15,-10,7,-4,3,5,2,-4,10,-10,14,-13,20)
    shape('2',-12,12,-8,6,-5,5,-3,3,2,2,-3,6,-1,6,-7,9,-6,7)
    line('3',(-10,8),(-6,5),(-6,6),(-2,4))
    line('2',(-12,16),(-7,12),(-4,11),(-1,8))
    shape('2',-12,24,-10,19,-10,23,-13,26)
    line('2',(-8,21),(-8,25),(-11,28))
    line('1',(-6,19),(-6,25),(-4,27))
    line('v',(-3,1),(-10,6),(-13,11),(-13,14),(-16,17),(-18,17))
    line('w',(-10,6),(-12,10))
    line('v',(-15,18),(-15,21),(-14,22))
    line('v',(-12,22),(-14,25),(-17,25))
    line('v',(-10,26),(-12,29),(-14,29))
    line('0',(-10,29),(-11,32),(-10,33))
    line('s',(6,1),(11,4),(14,10),(14,14))
    line('t',(11,5),(13,9))
    line('s',(13,14),(16,17),(15,20))
    line('r',(12,19),(11,23),(13,25))
    line('s',(10,25),(11,28),(14,29))
    # Neck and shadow beneath the chin.
    shape('c',-5,17,5,23,3,31,-5,26)
    shape('e',-4,20,2,25,2,30,-4,26)
    shape('g',-4,23,0,26,2,30,-4,26)
    line('0',(-6,22),(-5,25),(-3,26))
    line('0',(-6,25),(-5,27),(-3,28))
    # Long cheek line, short flat chin, warm light across the bridge.
    shape('c',-5,14,6,5,11,10,10,18,7,23,5,23,-2,20,-5,17)
    shape('f',-4,14,6,6,10,10,10,18,7,22,5,22,-2,19)
    shape('g',0,14,6,8,9,11,9,18,7,22,5,22,1,19)
    shape('e',-7,15,-5,14,-4,18,-6,17)
    dot(-6,16,'c')
    line('c',(0,10),(4,11))
    line('c',(8,12),(10,12))
    line('e',(0,12),(4,13))
    line('0',(-1,12),(0,13),(4,13))
    line('o',(0,14),(1,14))
    line('i',(2,14),(3,14))
    line('e',(1,15),(3,15))
    line('0',(8,14),(10,14))
    dot(8,15,'n')
    dot(9,15,'i')
    dot(10,15,'i')
    dot(8,16,'d')
    dot(8,17,'c')
    dot(7,17,'e')
    line('c',(5,19),(7,19))
    dot(6,20,'d')
    dot(7,20,'e')
    # Forelock falls between the eyes. Leave the ear exposed.
    shape('0',-8,14,-4,7,6,4,1,10,-3,15,-3,12,-6,15)
    shape('0',5,4,8,5,7,11,5,15,6,10)
    line('0',(5,7),(3,10))
    line('0',(7,10),(6,13),(4,15))
    line('2',(-8,12),(-4,10),(-1,7))
    line('3',(-4,6),(-1,4),(1,4))
    line('1',(-11,17),(-7,13),(-4,12))
    line('0',(-2,13),(-2,17),(0,19))
    line('0',(-4,16),(-3,22),(-4,24))
    line('2',(5,4),(6,8),(6,10))
    line('2',(9,5),(11,9),(11,13))
    line('0',(8,6),(9,11))
    line('0',(11,10),(12,15),(11,19))
    line('2',(10,21),(9,24),(10,27))
    line('0',(8,26),(9,30),(11,31))


def png(path,rows,scale=1,bg=None):
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    colors={k:bytes.fromhex(v+'ff') for k,v in PAL.items()}
    colors['.']=bytes.fromhex(bg+'ff' if bg else '00000000')
    raw=b''.join((b'\0'+b''.join(colors[c]*scale for c in r))*scale for r in rows)
    ihdr=struct.pack('>2I5B',len(rows[0])*scale,len(rows)*scale,8,6,0,0,0)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',ihdr)+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b''))


if __name__=='__main__':
    drawing_body=True
    left_leg()
    right_leg()
    suit()
    satchel()
    relax_shoulders()
    drawing_body=False
    head()
    assert min(y for y,r in enumerate(grid) if set(r)-{'.'})==6
    assert max(y for y,r in enumerate(grid) if set(r)-{'.'})==137
    assert all(any(c!='.' for c in grid[137][x:x+15]) for x in (30,53))
    png(OUT/(NAME+'.png'),grid)
    png(OUT/'stand_6x.png',grid,6,'35465a')
    png(OUT/'palette.png',[[c for c in list(PAL)[i:i+8]] for i in range(0,32,8)],32)
    data={'canvas':[W,H],'anchor':ANCHOR,'palette':list(PAL.values()),'fps':24,
          'clips':{'stand_3qR':[{'file':NAME+'.png','frames':1}]}}
    (OUT/'hero.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    print('used colors',len(set(''.join(map(''.join,grid)))-{'.'}))
