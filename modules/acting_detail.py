"""B3 performance pass. All drawings use the original palette and feet anchor.

Only derived cels are written to the render cache. The master keeps a packed
copy of every exposure. Times are local to the five editable camera scenes.
"""
from hashlib import sha1
import json
from math import cos, pi, radians, sin
from pathlib import Path

from assets.characters.hero.acting import build_acting as a
from assets.characters.hero.b3 import build_cel as b
from assets.characters.hero.idle.build_idle import pose
from assets.characters.hero.walk import build_walk as gait
from modules.acting_tailoring import sleeve, torso
from modules.acting_profile import turning
from modules.acting_steps import stance, trousers

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'renders/direction/hero'
ART = ROOT / 'assets/characters/hero'
D, L, P, R = b.dot, b.line, b.shape, b.rect
LENGTHS = dict(Tokyo=179, Salary=119, Window=372, Backline=115, Drive=227)
# Movement in the horizontal camera basis. Each normal exposure lasts 2 frames.
STEP_SIDE, STEP_DEPTH = 8, 36
STEPS = 10


def value(frame, keys):
    """Piecewise linear interpolation, quantised once at the sprite joint."""
    for (start, p), (end, q) in zip(keys, keys[1:]):
        if frame <= end:
            return round(p + (q - p) * max(0, (frame - start) / (end - start)))
    return keys[-1][1]


def blink(f, *starts):
    for start in starts:
        if 0 <= f-start < 5:
            return (1, 2, 2, 2, 1)[f-start]
    return 0


def expression(tilt=0, lid=0, wind=0, dx=0, dy=0, look=0, sigh=False):
    """Keep the B3 jaw and hair. Eyes move first, head pivots just under the ear."""
    saved = b.grid
    b.grid = pose(a.HEAD, 0, wind, 0, lid)
    if look and not lid:
        if look < 0:  # lower the lids and pupils to the page
            L('e', (-1,12),(3,13))
            L('0', (-1,13),(0,14),(4,14))
            L('i', (1,15),(2,15))
            L('e', (8,14),(10,14))
            L('0', (8,15),(10,15))
            D(9,16,'i')
        else:
            L('o', (0,14),(2,14))
            L('i', (3,14),(4,14))
            D(9,15,'n')
            D(10,15,'i')
            L('c', (0,10),(3,10))
    if sigh:
        L('g',(5,19),(7,19))
        L('c',(4,20),(5,19),(7,19))
        D(6,20,'e')
    face = b.grid
    b.grid = saved
    a.layer(face, dx, dy, tilt, (1,25))


def stand(shift=0, tilt=0, lift=0, lid=0, wind=0, look=0, turn=0, sigh=False):
    """Turn shoulder and lapel as a unit. The feet, bag and hips stay planted."""
    body = pose(a.BODY, 0, 0, int(wind > 0), 0)
    b.grid = [row[:] for row in body]
    for y in range(28, 83):
        t = min(1, (83-y)/41)
        for x in range(16, 81):
            dx = round(t * (shift + turn * (x-47)/70))
            dy = round(t * (lift + turn * (x-48)/48))
            b.grid[y][x] = body[y+dy][x-dx]
    # Backlit hair and under-chin shadow overlap the collar even at maximum lift.
    expression(tilt, lid, wind, shift, -lift, look, sigh)
    return b.grid


def stride(i, deep=False, lid=0, wind=0):
    """Swing heel, passing knee and roll-through. Shorten strides in the depth shot."""
    phase = i % 16
    foot, j = divmod(phase, 8)
    swing, lift, bend, drop, _ = gait.STEP[j]
    if deep:
        # Legs stay on separate tracks when coming toward the camera.
        centers = (10, -10)
        feet = [(0,0,0)] * 2
        feet[foot] = (centers[foot]+4-j, 0, 1)
        feet[1-foot] = (centers[1-foot]+round(swing/4), round(lift*.73), round(bend*.47))
        drop = min(1, drop)
    else:
        feet = [(16-4*j,0,1), (swing,lift,bend)]
        if foot:
            feet.reverse()
    b.grid = a.BLANK()
    b.drawing_body = False
    for near in (False, True):
        u, h, k = feet[near]
        gait.leg(near, u-2, h, k, drop, 3 if deep and near else 0)
    legs = b.grid
    # Draw the shoulders separately from the head to let the eyes stabilise.
    angle = phase*pi/8
    twist, roll = cos(angle), sin(angle+.55)
    lag = cos(angle-.85)
    b.grid = a.BLANK()
    b.drawing_body = True
    b.suit()
    b.relax_shoulders()
    coat = b.grid
    for y in range(30,87):
        high = gait.clamp((80-y)/36)
        for x in range(17,81):
            side = max(-1, min(1, (49-x)/15))
            elbow = gait.clamp((y-34)/15)*gait.clamp((75-y)/12)
            dx = high*(1.3+1.45*twist) + (1+1.55*side)*elbow*twist
            dx -= gait.clamp((y-64)/12)*twist
            dy = -side*high*1.7*roll+elbow*side*lag
            col = coat[y-round(dy)][x-round(dx)]
            if col != '.':
                legs[y+drop][x] = col
    b.grid = a.BLANK()
    b.satchel()
    for y,row in enumerate(b.grid):
        dx = round(2.3*lag+twist+(y-77)*.09*roll)
        dy = round(drop*.68+roll)
        for x,col in enumerate(row):
            if col != '.':
                legs[y+dy][x+dx] = col
    b.grid = legs
    b.drawing_body = False
    expression(2 if deep else 0, lid, wind, round(1.3+lag), round(drop*.58+.55))
    return b.grid


def stop(i, deep=False):
    u, lift, drop, bag = gait.STOP[min(i,7)]
    strength = (1,.95,.8,.55,.4,.25,.12,0)[min(i,7)]
    if i >= 7:
        return stand()
    feet = [(14 if deep else 16,0,1), (u+int(deep and i<3)*2,lift,2)]
    rows = gait.draw(feet, drop, bag, min(6,i+1), i, strength, True)
    b.drawing_body = False
    if i >= 4:
        start = (119,108,91)[i-4]
        rows[start:] = a.BASE[start:]
    return rows


def tokyo(f):
    i = (f-1)//2
    if i < STEPS*8:
        return stride(i, True, blink(f, 33, 115), (0,1,1,2,2,1,1,0)[(i//2)%8])
    if f < 173:
        return stop(i-STEPS*8, True)
    return stand(0, value(f,[(173,0),(179,5)]), 0, blink(f,175), 1, -1)


def grip(x, y, direction=1):
    """Tapered fingers wrapped around an edge, separated from a longer thumb."""
    def xy(dx, dy):
        return x+direction*dx, y+dy
    P('c', *xy(-4,2), *xy(-3,-2), *xy(0,-5), *xy(2,-4), *xy(3,0), *xy(1,4), *xy(-2,4))
    P('f', *xy(-3,2), *xy(-2,-2), *xy(0,-4), *xy(2,-3), *xy(1,3), *xy(-1,3))
    for j,length in enumerate((3,3,2)):
        h = j*2-2
        L('d',xy(0,h+1),xy(length,h+1))
        L('g',xy(0,h),xy(length,h))
    L('h',xy(-2,-1),xy(0,-4),xy(1,-4))
    D(*xy(1,3),'e')


def salary(f):
    # Count the repeats, then let the page drop before the eyes come back up.
    lift = value(f,[(1,1),(9,2),(21,10),(29,11),(38,10),(50,8),(65,10),
                    (72,10),(81,9),(87,6),(97,0),(109,-2),(119,-2)])
    tilt = value(f,[(1,2),(10,3),(23,7),(40,8),(71,7),(86,10),(97,12),
                    (103,11),(113,2),(119,1)])
    slack = value(f,[(1,0),(23,1),(76,1),(96,-1)])
    turn = value(f,[(1,0),(28,0),(36,5),(44,0),(55,5),(65,0),(73,2),(81,0)])
    torso(1, -slack, seated=True)
    x, y = 19, 56-lift
    sleeve((12,35-slack),(18,54-slack),(x+11,y+2),far=True)
    expression(tilt, blink(f,29,89,104), 0, 1, -slack, -1 if f<106 else 0, 92<=f<104)
    # Loose corner of the top sheet under the thumb.
    P('m',x-13,y-8,x+10,y-12,x+15,y+5,x-9,y+9)
    P('n',x-12,y-7,x+10,y-11,x+14,y+4,x-9,y+8)
    P('o',x-12-turn,y-8-turn,x+10,y-11,x+13,y+3,x-9,y+7)
    for i in range(3):
        L('m',(x-8,y-4+i*3),(x+8-i*2,y-6+i*3))
    R('k',x+7,y,x+10,y+2)
    L('l',(x+8,y),(x+8,y+1))
    grip(x+12,y-1,-1)
    sleeve((-13,35-slack),(-17,56-slack),(x-13,y+3))
    grip(x-11,y+2)
    return b.grid


def coin(x, y, silver, glint):
    # A perforated silver coin and a solid copper one. Recess the bottom rim.
    colors = ('0','4','a','b','w','o') if silver else ('0','q','r','s','t','u')
    rows = ('..14441..','.1554431.','153333321','143212321','143101321',
            '123212321','123333421','.1223321.','..11111..')
    for j,row in enumerate(rows):
        for i,v in enumerate(row):
            if v=='.':
                continue
            k = int(v)
            if not silver and 3<=i<=5 and 3<=j<=5:
                k = 2 if i==3 or j==5 else 4
            D(x+i-4, y+j-4, colors[k])
    if glint:
        L('o',(x-3,y-2),(x-2,y-3),(x,y-3))


def wallet(f):
    opening = value(f,[(229,0),(233,1),(241,11),(245,13),(250,12),
                       (281,12),(286,10),(291,3),(295,0)])
    lift = value(f,[(229,0),(241,3),(246,4),(255,3),(280,3),(290,1),(305,-4)])
    tilt = value(f,[(229,4),(245,10),(260,10),(279,7),(289,12),(297,13),
                    (302,11),(311,2),(315,0)])
    slack = value(f,[(229,0),(244,1),(280,1),(295,-1)])
    torso(0,-slack)
    for y in range(68,94):
        for x in range(19,44):
            if a.BODY[y][x]!='.':
                b.grid[y][x] = a.BODY[y][x]
    for x,col in [(-16,'0'),(-15,'2'),(-14,'0')]:
        L(col,(x,32),(x-2,67))
    x, y = 8, 55-lift
    sleeve((12,35-slack),(21,54),(x+13,y-opening//2),far=True)
    expression(tilt,blink(f,287,303),int(f>292),0,-slack,
               -1 if f<304 else 1,286<=f<306)
    # Hinged clasp. The hand and the lip close over the coins together.
    h = y-3-opening
    P('0',x-13,y,x-12,h+1,x+10,h-1,x+13,y+6,x+11,y+9,x-12,y+10)
    P('i',x-12,y,x-11,h+2,x+9,h,x+12,y+6,x-10,y+9)
    P('0',x-11,y,x-10,h+3,x+8,h+1,x+10,y)
    L('s',(x-12,h+1),(x+10,h-1),(x+11,h+1))
    L('u',(x-11,h+1),(x-4,h))
    R('t',x,h-2,x+2,h)
    if opening>=4:
        before = [r[:] for r in b.grid]
        coin(x-5,y-6+int(f<243),True,242<=f<=246)
        coin(x+4-int(f>=247),y-5,False,247<=f<=251)
        b.grid[:h+8] = before[:h+8]
    P('0',x-13,y,x-10,y-3,x+11,y-4,x+13,y-1,x+12,y+8,x-11,y+10)
    P('j',x-12,y,x-10,y-2,x+10,y-3,x+12,y-1,x+11,y+7,x-10,y+9)
    P('i',x-11,y+4,x+10,y+1,x+11,y+7,x-10,y+9)
    L('l',(x-10,y-2),(x+10,y-3))
    for i in range(6):
        D(x-8+3*i,y+7-int(i>=3),'k')
    R('q',x-3,y-2,x+3,y+2)
    R('t',x-2,y-2,x+2,y+1)
    L('u',(x-2,y-2),(x+1,y-2))
    R('q',x-1,y-1,x+1,y)
    grip(x+12,y-1-opening//2,-1)
    sleeve((-13,35-slack),(-17,57),(-6,y+4))
    grip(x-12,y+3)
    return b.grid


def window(f):
    if f < 125:
        return stand(shift=value(f,[(1,0),(88,0),(110,1),(124,2)]),
                     tilt=value(f,[(1,1),(50,2),(90,2),(111,0),(124,1)]),
                     lift=int(17<=f<=47 or 87<=f<113),
                     lid=blink(f,33,101),wind=(0,1,2,1,1,0)[(f//7)%6],
                     look=int(f>=102),turn=int(f>112))
    if f<157:
        return stride((f-125)//2,wind=int(f<143))
    if f<173:
        return stop((f-157)//2)
    if f<229:
        return turning(min(203,f))
    return wallet(min(f,315))


def pick_hand(x,y,pick):
    """Thumb and index pinch a pale plectrum. The other fingers curl back."""
    P('c',x-5,y-3,x-2,y-5,x+1,y-4,x+4,y-2,x+3,y+2,x,y+4,x-4,y+2)
    P('f',x-4,y-3,x-2,y-4,x+1,y-3,x+2,y,x,y+3,x-3,y+2)
    L('d',(x-2,y+1),(x+1,y+2))
    L('g',(x-1,y),(x+1,y+1))
    L('e',(x-1,y-1),(x+3,y))
    L('h',(x-2,y-3),(x+3,y-1))
    L('g',(x-1,y-2),(x+2,y-1))
    P('o',x+2,y,x+5,y,x+4,y+(2 if pick<=0 else -1))


def trim_flyaways(rows):
    """Remove only detached one- or two-pixel tips after the two head rotations."""
    def neighbours(u,v):
        return [(i,j) for i in range(max(0,u-1),min(len(rows[0]),u+2))
                for j in range(max(0,v-1),min(len(rows),v+2))
                if (i,j)!=(u,v) and rows[j][i]!='.']

    for y in range(1,51):
        for x in range(1,95):
            if rows[y][x] not in 'vrws':
                continue
            adjacent=neighbours(x,y)
            if not adjacent:
                rows[y][x]='.'
            elif len(adjacent)==1:
                i,j=adjacent[0]
                if rows[j][i] in 'vrws' and len(neighbours(i,j))==1:
                    rows[y][x]=rows[j][i]='.'


def play(bend,drop,angle,pick,fret,tilt,lid,wind,spread=0,down=False,style='encore',step=None,head=None):
    """One rigid guitar pivot for the bridge, pick, palm and all four fingertips."""
    torso(bend,drop,style,standing_legs=step is None)
    for i,c in enumerate('02104'):
        L(c,(11+bend+i,31+drop),(i-1,50+drop),(i-13,60+drop))
    R('s',3+bend,42+drop,7+bend,44+drop)
    L('0',(4+bend,43+drop),(6+bend,43+drop))
    co, si = cos(radians(angle)), sin(radians(angle))
    # b.dot adds 2 px in local coordinates. Rotate the image about (-11,61)
    # in canvas coordinates, i.e. (-13,61) in the line drawing functions.
    def joint(u,v=0):
        return round(-13+(u+13)*co+v*si), round(61+drop-(u+13)*si+v*co)
    x,y = joint(fret)
    sleeve((11+bend,35+drop),(17+bend+(fret-18)//2,55+drop),(x,y+5),style,True)
    (head or expression)(tilt,lid,wind,bend,drop,-1 if down else 0)
    P('c',x-4,y,x-3,y-5,x,y-5,x+4,y,x+2,y+5,x-3,y+6)
    a.layer(a.GUITAR,0,drop,-angle,(-11,61))
    # Stepped fingertips lie along the fretboard, not vertically across the outline.
    P('c',x-4,y+1,x+3,y,x+4,y+4,x,y+7,x-3,y+6)
    P('f',x-3,y+2,x+2,y+1,x+3,y+4,x,y+6,x-3,y+5)
    for i,up in enumerate(((1,0,-1,-2), (2,0,1,-2), (0,-1,0,-1))[spread]):
        u,v = joint(fret-3+i*2)
        L('c',(u-1,v+up),(u-1,y+3))
        L('f',(u,v+up),(u,y+3))
        L('h',(u,v+up),(u,v+up+1))
    x,y = joint(-11,pick)
    sleeve((-13+bend,35+drop),(-22+bend,51+drop+pick//4),(x-3,y-1),style)
    pick_hand(x,y,pick)
    if step is not None:
        upper = b.grid
        trousers(step)
        a.layer(upper,step.hip,step.sink,step.lean,(2,61))
        trim_flyaways(b.grid)
    return b.grid


def prelude(f):
    if f < 33:
        return stride((f-1)//2, lid=blink(f,17))
    if f < 45:
        return stop((f-33)//2)
    if f < 86:
        return stand(1,5,0,0,0,-1)
    # Exhale, settle the strap, then lift the wrist on the last three exposures.
    j = (f-86)//2
    angle = value(j,[(0,32),(4,24),(9,18),(12,18),(14,19)])
    return play(value(j,[(0,2),(9,0)]), int(j<5), angle,
                value(j,[(0,5),(7,4),(11,1),(14,-6)]),
                value(j,[(0,14),(4,18),(9,22),(14,23)]),
                value(j,[(0,10),(5,7),(8,6),(13,0),(14,-1)]),
                blink(f,102),0,down=f<102,style='suit')


def drive(f,style=None):
    # Choreography only. The poses neither transcribe nor assume recorded notes.
    j = min(57,(f-1)//2) if f<192 else 58+(f-192)//2
    step = stance(1+j*2 if j<58 else 192+2*(j-58))
    if style is None:
        style = 'leather' if f>=192 else 'encore'
    angle = value(j,[(0,19),(4,24),(9,21),(13,25),(17,15),(24,16),(30,20),
                     (39,21),(46,17),(52,16),(57,15),(58,26),(60,24),
                     (65,32),(67,31),(72,24),(75,27)])
    bend = value(j,[(0,0),(3,2),(10,1),(16,-1),(25,0),(31,2),
                    (38,-2),(46,-1),(53,1),(57,3),(58,-2),(65,2),(72,0),(76,-1)])
    tilt = value(j,[(0,-1),(4,6),(8,5),(13,2),(22,4),(29,6),(33,3),(36,-5),
                    (39,-7),(44,-4),(48,-1),(53,4),(57,12),(58,-6),(65,4),(69,3),(76,-4)])
    drop = value(j,[(0,0),(3,2),(8,0),(16,1),(24,0),(30,1),(36,-1),
                    (43,0),(51,1),(57,2),(58,-1),(63,2),(69,0),(76,-1)])
    fret = value(j,[(0,23),(9,23),(12,17),(19,17),(22,14),(25,14),
                    (29,23),(36,23),(40,21),(45,21),(49,16),(53,16),
                    (57,18),(58,23),(62,23),(66,19),(70,19),(74,16)])
    pick = (-6,-2,4,5,2,-3,-4,2,4,1,-3,-1,4,3,0,-4)[j%16]
    if j>=54 and j<58:
        pick = (-2,-4,-5,-6)[j-54]
    if j in (6,7,8,9,10):
        pick=(-7,-5,0,6,7)[j-6]
    if j>=58:
        pick=(5,7,6,2,-4,-6,-3,4,5,1,-3,-7,-5,2,7,7,2,-4)[j-58]
        tilt=value(j,[(58,4),(61,10),(65,-9),(67,-8),(70,0),(73,12),(75,3)])
    lid = 2 if 35<=j<=41 or 58<=j<62 else (1 if j in (34,42,62) else 0)
    return play(bend,drop,angle,pick,fret,tilt,lid,int(j%8 in (1,2,3) or step.lean>10),
                int(j//4)%3 if j else 0, 23<=j<31 or 51<=j<=57, style, step)


def build(output=OUTPUT):
    output.mkdir(exist_ok=True,parents=True)
    manifest = json.loads((ART/'b3/hero.json').read_text(encoding='utf8'))
    manifest['clips'] = {}
    close = dict(manifest,canvas=[192,288],anchor=[96,276],clips={})
    cache = {}
    for name, draw in zip(LENGTHS, (tokyo,salary,window,prelude,drive),strict=True):
        clip = []
        end = LENGTHS[name]+1
        # Cut on an actual exposure, including the first frame after an insert.
        cuts = {'Backline':(86,), 'Drive':(192,)}.get(name,())
        starts = sorted({1,*cuts,end})
        for start,stop in zip(starts,starts[1:]):
            for f in range(start,stop,2):
                b.drawing_body=False
                rows = draw(f)
                # Keep normal cels on the original grid outside of the close-up.
                if name=='Window' and len(rows)==144:
                    rows=[[c for p in r for c in (p,p)] for r in rows for _ in (0,1)]
                scale=2 if name=='Window' else 1
                assert len(rows)==144*scale and all(len(row)==96*scale and row[0]==row[-1]=='.' for row in rows)
                digest = sha1(''.join(''.join(row) for row in rows).encode()).digest()
                if digest not in cache:
                    file = f'{name.lower()}_{f:03}.png'
                    b.png(output/file, rows)
                    cache[digest] = file
                file = cache[digest]
                if not clip or clip[-1]['file']!=file:
                    clip.append(dict(file=file,frames=0))
                clip[-1]['frames'] += min(2,stop-f)
        target=close if name=='Window' else manifest
        target['clips'][name+'_3qR'] = clip
    (output/'close.json').write_text(json.dumps(close,indent=2)+'\n',encoding='utf8')
    path = output/'hero.json'
    path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
    print('Packed cel source:',len(cache),'drawings',flush=True)
    return path

