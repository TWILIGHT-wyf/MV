"""B3 acting cels. Hand-drawn clusters in 96 x 144 using the original indexed palette."""
from pathlib import Path
import sys
import json
import math

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from assets.characters.hero.b3 import build_cel as b
from assets.characters.hero.idle.build_idle import pose

W,H = 96,144
BLANK = lambda: [['.']*W for _ in range(H)]
P = b.shape
R = b.rect
L = b.line
D = b.dot


def body():
    b.grid = BLANK()
    b.drawing_body = True
    b.left_leg()
    b.right_leg()
    b.suit()
    b.satchel()
    b.relax_shoulders()
    b.drawing_body = False
    return b.grid


def head():
    b.grid = BLANK()
    b.head()
    return b.grid


BODY,HEAD = body(),head()
BASE = [[h if h!='.' else c for c,h in zip(row,hair)] for row,hair in zip(BODY,HEAD)]


def layer(pic, dx=0, dy=0, angle=0, origin=(0,24)):
    # Sample the original pixel lattice once per pose, around a fixed joint.
    a = math.radians(angle)
    co,si = math.cos(a),math.sin(a)
    x0,y0 = origin[0]+48,origin[1]+6
    for y,row in enumerate(b.grid):
        for x in range(W):
            i = round(co*(x-x0-dx)+si*(y-y0-dy))+x0
            j = round(co*(y-y0-dy)-si*(x-x0-dx))+y0
            if 0<=i<W and 0<=j<H and pic[j][i]!='.':
                row[x] = pic[j][i]


def face(tilt=0, shut=0, wind=0, turn=0, sigh=False, dx=0, dy=0):
    saved = b.grid
    b.grid = pose(HEAD,0,wind,0,shut)
    if sigh:
        L('c',(5,20),(6,19),(8,19))
        D(5,19,'g')
        D(6,20,'f')
        L('d',(0,11),(3,10))
    if turn:
        # A new profile with one visible eye, the bridge and backlit fringe.
        P('0',-6,15,2,5,10,6,13,10,11,16,11,22,6,26,-1,21)
        P('c',-2,13,7,6,10,9,11,14,13,17,11,18,10,23,6,23,0,20)
        P('f',0,14,7,7,10,10,10,14,13,17,10,17,10,22,6,22,1,19)
        P('g',3,14,8,8,9,11,10,15,12,16,9,17,9,21,6,21,3,18)
        P('e',-4,15,-2,14,-1,18,-3,17)
        L('c',(8,19),(10,19))
        L('c',(4,11),(7,10),(9,10))
        L('0',(3,6),(0,13),(-1,14))
        P('0',-7,14,1,5,6,4,4,8,0,11,-4,15)
        P('0',6,4,10,6,10,9,8,11,8,8,5,12,6,8)
        L('2',(-8,12),(-2,8),(1,7))
        L('0',(0,12),(0,18),(2,21))
        L('s',(10,9),(11,14),(13,17))
        L('u',(10,14),(12,16))
        if shut:
            L('i',(4,14),(7,15),(9,14))
        else:
            L('0',(4,12),(5,13),(9,13))
            L('o',(5,14),(6,14))
            L('i',(7,14),(8,14))
            L('e',(5,15),(7,15))
        if turn==1:
            for y in range(9,30):
                b.grid[y][46:64] = b.grid[y][47:65]
    h = b.grid
    b.grid = saved
    layer(h,dx,dy,tilt)


def turn(step):
    b.grid = [r[:] for r in BODY]
    if step:
        # The outside shoulder follows the eyes. The bag remains on her right.
        shift = min(step,3)
        for y in range(35,69):
            n = round(shift*(69-y)/34)
            b.grid[y] = ['.']*n+BODY[y][:W-n]
        face(-[0,1,3,6,10,13,12,11][step],step in (1,2),step%3,
             min(2,step//2),dx=min(3,step),dy=-int(step>3))
    else:
        layer(HEAD)


def arm(a,k,p):
    # Jacket, cuff and the palm side of the near sleeve.
    for (x,y),(u,v),r in ((a,k,6),(k,p,5)):
        length = max(1,math.hypot(v-y,u-x))
        nx,ny = (v-y)/length,(x-u)/length
        def pt(t,side):
            return round(x+(u-x)*t+side*nx),round(y+(v-y)*t+side*ny)
        for col,w in (('0',r+1),('8',r)):
            P(col,*pt(0,-w+1),*pt(.72,-w),*pt(1,-w+1),*pt(1,w),
              *pt(.58,w),*pt(0,w-1))
        P('7',*pt(.02,-r+1),*pt(.85,1),*pt(1,-r+1))
        L('9',pt(.12,r-1),pt(.7,r-1),pt(.78,r-3))
        L('a',pt(.33,r),pt(.63,r))
        L('1',pt(.64,-r+1),pt(.8,-1),pt(.76,0))
    P('o',*pt(.89,-3),*pt(.89,3),*pt(1.06,3),*pt(1.06,-3))
    for t in (.58,.7):
        D(*pt(t,2),'0')


def torso(dx,dy,seated=False):
    b.grid = BLANK()
    for y in range(30,H):
        if y>=82:
            if not seated:
                b.grid[y] = BODY[y][:]
            continue
        # Retain the B3 jacket centre, replace both original arm silhouettes.
        for x in range(35,64):
            b.grid[y][x] = BODY[y][x]
    P('8',-17,34,-7,29,-6,54,-13,65,-17,64)
    P('7',-12,42,-5,50,-10,56,-14,54)
    P('9',-10,31,-5,29,-2,46,-10,38)
    L('1',(-5,30),(-8,34),(-5,36),(-7,37),(3,56))
    L('a',(-5,30),(0,44))
    if seated:
        P('0',-14,69,9,65,34,75,38,120,27,122,20,86,-10,85)
        P('2',-13,71,6,69,32,76,36,118,29,118,25,83,-9,83)
        P('1',-12,75,25,79,31,116,22,86,-8,84)
        L('4',(10,71),(30,76),(33,80))
        P('0',26,118,36,118,44,124,44,126,26,126)
        L('5',(33,120),(40,124))
    for y in range(32,82):
        n = round(dx*min(1,(83-y)/45))
        row = b.grid[y]
        b.grid[y] = (['.']*n+row)[:W] if n>=0 else row[-n:]+['.']*(-n)
    if dy:
        b.grid[29:64] = b.grid[29-dy:64-dy]


def hand(x,y,side=1):
    P('c',x-3,y+3,x-3,y-2,x+1,y-5,x+4,y-2,x+3,y+2,x,y+4)
    P('f',x-2,y+2,x-2,y-2,x+1,y-4,x+3,y-2,x+2,y+1,x,y+3)
    for j in (-2,0,2):
        L('d',(x,y+j),(x+side*3,y+j))
        L('g',(x,y+j-1),(x+side*2,y+j-1))


def read(lift,tilt,blink,flip):
    torso(1,0,True)
    x,y = 20,57-lift
    arm((12,34),(18,56),(x+11,y+3))
    face(tilt,blink,dx=1)
    # Salary envelope and an attached carbon copy folded back by her thumb.
    for i in range(2):
        t = flip*i
        P('m' if not i else 'n',x-12-t,y-9-t,x+11,y-12,x+14,y+4,x-9+t,y+8)
        P('o',x-11-t,y-8-t,x+10,y-11,x+13,y+3,x-8+t,y+7)
    for i in range(3):
        L('m',(x-7,y-4+i*3),(x+8-i*2,y-6+i*3))
    R('k',x+7,y,x+10,y+2)
    L('l',(x+8,y),(x+8,y+1))
    hand(x+12,y-1,-1)
    arm((-14,34),(-18,58),(x-14,y+4))
    hand(x-11,y+2)


def purse(opening,tilt,blink,sigh):
    torso(0,0)
    # Satchel, pick and strap remain on the near shoulder.
    for y in range(68,94):
        for x in range(19,44):
            if BODY[y][x]!='.':
                b.grid[y][x] = BODY[y][x]
    for x,col in [(-16,'0'),(-15,'2'),(-14,'0')]:
        L(col,(x,32),(x-2,67))
    arm((13,33),(21,56),(19,51-opening))
    face(tilt,blink,int(sigh),sigh=sigh)
    x,y = 8,54-opening//3
    P('0',x-10,y,x-8,y-3-opening,x+9,y-4-opening,x+11,y+7,x-9,y+9)
    P('j',x-9,y,x-7,y-2-opening,x+8,y-3-opening,x+10,y+6,x-8,y+8)
    P('i',x-8,y,x-7,y-1-opening,x+8,y-2-opening,x+9,y-1)
    L('t',(x-8,y-2-opening),(x+8,y-3-opening))
    if opening>3:
        P('0',x-8,y-2,x-7,y-opening,x+6,y-1-opening,x+8,y-2)
        for a,d in [(-4,-5),(3,-6)]:
            R('s',x+a-1,y+d,x+a+1,y+d+3)
            R('t',x+a-2,y+d+1,x+a+2,y+d+2)
            L('u',(x+a-1,y+d),(x+a+1,y+d))
            D(x+a-1,y+d+1,'o')
            D(x+a,y+d+2,'r')
    L('l',(x-8,y+1),(x+9,y-1))
    R('t',x-2,y+1,x+2,y+3)
    D(x, y+2,'r')
    hand(18,y-1-opening//2,-1)
    arm((-14,34),(-19,57),(-4,y+5))
    hand(-1,y+4)


def six_string():
    # 72 pixels at 1.73/132 m. The headstock and lower bout fit the normal canvas.
    b.grid = BLANK()
    P('0',-28,62,-27,55,-23,50,-18,48,-10,51,-6,51,-3,49,1,49,3,52,
      3,54,1,53,-1,56,-1,65,-3,67,-1,69,1,69,-2,72,-6,72,-12,70,-20,74,-26,72)
    P('n',-27,62,-26,55,-22,51,-18,49,-10,52,-6,52,-2,50,1,51,-2,54,
      -2,65,-4,67,-1,70,-5,71,-12,69,-20,73,-25,71)
    P('k',-26,62,-25,55,-20,51,-10,53,-6,53,-2,51,-3,55,-3,64,-6,67,-3,70,
      -12,68,-20,72,-24,70)
    P('l',-25,60,-22,54,-13,55,-6,57,-7,65,-20,70,-24,67)
    P('e',-23,60,-18,55,-11,56,-6,62,-12,66,-20,68)
    P('o',-5,57,-3,67,-2,69,-10,66,-18,70,-20,68,-14,64,-14,57)
    for x in (-14,-7):
        R('0',x-1,57,x+1,64)
        L('b',(x,58),(x,63))
    for x,y in [(-18,68),(-15,68),(-16,66),(-13,66)]:
        R('0',x,y,x+1,y+1)
        D(x,y,'5')
    R('4',-19,57,-18,64)
    L('o',(-18,58),(-18,63))
    L('b',(-22,58),(-24,61),(-22,63))
    R('0',-4,58,33,63)
    R('r',-4,59,32,62)
    L('o',(-3,58),(32,58))
    L('m',(-3,63),(32,63))
    for x in (-2,1,4,8,13,19,26,32):
        L('4',(x,59),(x,62))
        if x in (4,13,26):
            L('o',(x-2,59),(x-1,60))
            D(x-1,59,'o')
    P('0',32,58,37,56,44,57,43,60,44,64,37,65,32,63)
    P('k',33,59,39,57,43,58,42,60,43,63,38,64,33,62)
    L('n',(34,61),(40,60))
    for x in (35,38,41):
        R('b',x,55,x+1,56)
        R('m',x,65,x+1,66)
    L('n',(-22,60),(33,60))
    L('5',(-22,62),(32,62))
    return b.grid


GUITAR = six_string()


def play(bend,angle,pick,fret,tilt,shut,wind):
    torso(bend,abs(bend)//2)
    # Switch from bag to guitar strap. Keep both shoes on the floor.
    for y in range(82,94):
        b.grid[y][:36] = ['.']*36
    P('1',-12,74,-3,74,-12,94,-13,91)
    L('3',(-12,77),(-11,81),(-13,90))
    L('v',(-13,80),(-14,89))
    for i,c in enumerate('02104'):
        L(c,(11+bend+i,31),(i-1,50),(i-13,60))
    R('s',3+bend,42,7+bend,44)
    L('0',(4+bend,43),(6+bend,43))
    a = math.radians(angle)
    lift = round(bend*.5)
    def joint(x):
        return (round(-13+(x+13)*math.cos(a)),round(61+lift-(x+13)*math.sin(a)))
    x,y = joint(fret)
    arm((13+bend,35),(18+bend,56),(x-1,y+5))
    face(tilt,shut,wind,dx=bend,dy=abs(bend)//2)
    P('c',x-4,y,x-3,y-5,x,y-5,x+4,y,x+2,y+5,x-3,y+6)
    layer(GUITAR,0,lift,-angle,(-11,61))
    for i in range(4):
        u,v = x-3+i*2,y+int(i<2)-int(i==3)
        v += (fret+i)%2
        L('c',(u-1,v),(u-1,v+4))
        L('f',(u,v-1),(u,v+4))
        L('h',(u,v-1),(u,v+1))
    P('f',x-3,y+4,x+3,y+3,x,y+7,x-3,y+6)
    x,y = joint(-11)
    x += 2-pick//4
    y += pick
    arm((-14+bend,34+abs(bend)//2),(-24+bend,49+pick//2),(x-4,y-2))
    hand(x,y)
    P('o',x+2,y+1,x+5,y+1,x+4,y+3)


def performance():
    # These are acting beats, independent of the recording.
    states = []
    for j in range(32):
        a = j*math.pi/8
        bend = round(3*math.sin(a))
        angle = round(17-8*math.sin(a)+2*math.cos(3*a))
        pick = [-6,-2,5,3,0,-4,2,6][j%8]
        fret = (24,23,15,12,17,14,24,20)[j//4]
        states.append((2,bend,angle,pick,fret,round(bend*4-1),2 if 9<=j%16<=14 else 0,
                       (0,1,2,1)[j%4]))
    return states


def save_clips(clips,output=OUT):
    manifest = json.loads((OUT.parent/'locomotion_v2.json').read_text())
    names = {}
    for action,func,states in clips:
        entries = []
        for duration,*args in states:
            key = (action,*args)
            if key not in names:
                func(*args)
                assert len(b.grid)==144 and all(len(row)==96 for row in b.grid)
                assert all(r[0]==r[-1]=='.' for r in b.grid)
                name = f'hero_{action}_3qR_{1+sum(k[0]==action for k in names):03}.png'
                b.png(output/name,b.grid)
                names[key] = 'acting/'+name
            entries.append(dict(file=names[key],frames=duration))
        manifest['clips'][action+'_3qR'] = entries
    (OUT.parent/'acting.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(len(names),'new cels', {k:sum(i['frames'] for i in v) for k,v in manifest['clips'].items()})


CLIPS = [
    ('turn',turn,[(3,0),(2,1),(2,2),(2,3),(2,4),(3,5),(6,6),(7,7),(8,6),(9,7)]),
    ('read',read,[(6,0,1,0,0),(4,2,2,0,1),(4,5,4,0,1),(4,9,6,0,2),(10,11,8,0,2),
                  (3,11,8,1,2),(9,11,8,0,2),(4,10,9,0,5),(3,9,10,0,7),(3,8,10,0,3),
                  (10,10,8,0,0),(4,9,9,0,3),(3,8,10,0,7),(3,7,10,0,3),(8,10,8,0,0),
                  (5,9,9,0,0),(4,7,10,0,0),(4,4,11,0,0),(6,2,12,1,0),(8,1,13,2,0),(14,0,12,0,0)]),
    ('purse',purse,[(4,0,1,0,0),(4,1,3,0,0),(3,3,6,0,0),(3,6,9,0,0),(3,9,11,0,0),
                    (7,8,12,0,0),(7,9,11,0,0),(7,8,12,0,0),(9,8,12,0,0),(7,7,9,0,0),
                    (5,6,7,0,1),(4,5,6,1,1),(9,4,9,2,1),(5,3,11,1,1),(10,3,12,0,1)])
]

CLIPS.append(('play',play,performance()))
CLIPS.append(('ready',play,[
    (4,1,32,6,16,10,0,0),(3,1,29,6,17,9,0,0),(3,1,26,6,18,7,0,1),
    (3,0,23,5,20,4,0,1),(3,0,21,4,21,3,0,0),(3,0,20,2,23,1,1,0),
    (3,0,19,0,24,0,2,0),(2,0,19,-3,24,-1,1,1),(2,0,19,-5,24,-1,0,0)]))

if __name__ == '__main__':
    save_clips(CLIPS)

