"""Cut 03. Re-tailor B3 for the shop window and return on the close canvas.

Ink coordinates are in 192 x 288 cels, relative to the crown. Reuse the
original legs, fringe and bag so the close and street shots share anchors.
"""
from math import cos, radians, sin

from modules import acting_detail as detail
from modules.acting_profile import Ink, portrait

b = detail.b


def face_layer(rows, t, tilt, lid, glance, wind, dx):
    head = [['.'] * 192 for _ in range(96)]
    portrait(head, t, 0, lid, glance, wind, 0)
    ink = Ink(head)
    p, l, d = ink.fill, ink.line, ink.dot
    ear = -9 + round(9*t)
    nose = 23 + round(4*t)
    chin = 14 + round(5*t)
    # The nose leads the silhouette. Each successive plane of the lip, chin
    # and jaw recedes, including the raised head on the last exposure.
    if t > .42:
        for y in range(30, 48):
            edge = 27 if y < 34 else 23 if y < 40 else 16
            head[12+y][96+edge:96+32] = ['.']*(32-edge)
        for y in range(47, 65):
            head[12+y][96:96+33] = ['.']*33
        bridge = nose-4
        p('c', (bridge-4,28),(bridge,26),(nose,32),(nose,33),
          (nose-4,34),(nose-4,36),(nose-5,36),(nose-9,33))
        p('g', (bridge-4,28),(bridge-1,27),(nose-1,32),
          (nose-3,33),(nose-6,36),(nose-9,32))
        l('s', (bridge,26),(nose-1,31),(nose,32))
        l('h', (bridge-1,27),(nose-2,31))
        l('c', (nose-2,33),(nose-4,33))
        d('e', nose-5, 33)
    if t>.42:
        for j in range(30,35):
            edge = (nose-1,nose,nose,nose-1,nose-3)[j-30]
            head[12+j][97+edge:128]=['.']*(31-edge)
    # Preserve hair on the far cheek until it passes behind the near eye.
    lip = 19 + round(5*t)
    # Retire the old jaw colour before laying the new diagonal.
    for j in range(33,48):
        for i in range(ear+2,30):
            if head[j+12][96+i] in 'cdefghi' and (j>=35 or i<=lip-4):
                head[j+12][96+i] = '.' if t>.42 else '0'
    p('c',(ear+1,32),(lip-4,32),(lip-1,34),(lip-1,36),(lip,37),
      (lip-1,38),(lip-1,39),(lip-2,40),(chin+3,42),(chin,45),
      (chin-3,45),(ear+6,40),(ear+1,36))
    p('f',(ear+1,32),(lip-5,32),(lip-2,34),(lip-2,37),(lip-3,39),
      (chin+2,42),(chin,44),(chin-3,44),(ear+6,39),(ear+2,36))
    p('g',(ear+6,32),(lip-3,32),(lip-2,35),(lip-2,38),(chin+1,41),
      (chin-1,43),(chin-4,42),(ear+7,37))
    l('c',(lip-5,37),(lip-2,37),(lip-1,37))
    l('e',(lip-4,38),(lip-2,38))
    d('h',lip-3,39)
    if t>.42:
        # Separate the chin from the neck even when both are in warm light.
        for y in range(40,48):
            for x in range(ear, chin+5):
                if head[y+12][x+96] == '0':
                    head[y+12][x+96] = '.'
        l('i',(ear+2,37),(ear+6,40),(chin-4,45),(chin,45))
        l('h',(chin+2,40),(chin+1,42),(chin,43))
        l('e',(ear-1,30),(ear+2,31),(ear+1,34))
        d('t',ear,35)
        # A tapered side lock clears the mouth as the cheek turns.
        l('0',(ear+3,25),(ear+4,33),(ear+7,40))
        l('1',(ear+4,30),(ear+6,37),(ear+8,39))
    else:
        l('e',(lip-2,31),(lip,33),(lip-2,33))
        d('c',lip-1,33)
        # Warm shadow under the chin, no squared-off far bob.
        p('0',(lip+2,32),(lip+9,27),(lip+8,40),(lip+10,50),
          (lip+4,46),(lip+1,50),(lip+2,42))
        l('2',(lip+6,32),(lip+4,41),(lip+6,46))
        l('r',(lip+9,36),(lip+9,43),(lip+11,46))
    if t>.42:
        # Close one-pixel gaps where the bridge meets the cheek.
        for j in range(30,39):
            line=head[12+j]
            for i in range(96+ear+4,96+lip-1):
                if line[i]=='.':
                    line[i]='g'
    if t>.65:
        # Let the fringe clear the iris as her gaze settles on the strings.
        eye=6+round(10*t)
        l('0',(eye-6,24),(eye-3,25),(eye+3,25))
        l('i',(eye,26),(eye+2,26))
        l('i',(eye,27),(eye+2,27))
        d('n',eye+1,26)
        l('d',(eye-3,30),(eye,30))
        d('f',eye-4,31)
        d('f',eye-6,31)
        for j in range(40,45):
            strip=head[j+12]
            for i in range(96+ear+3,96+chin):
                if strip[i]=='.' and strip[i-1]=='i' and strip[i+1]=='i':
                    strip[i]='i'
    co,si = cos(radians(tilt)),sin(radians(tilt))
    for j in range(3,86):
        for i in range(51,146):
            x,y = i-96-dx,j-60-round(2*t)
            u,v = round(96+x*co+y*si),round(60+y*co-x*si)
            if 0 <= v < len(head) and head[v][u] != '.':
                rows[j][i] = head[v][u]


def collar(ink, t, x, y, bottom):
    """Both sides of the shirt turn around the tie knot. Hide the far lapel
    progressively behind the near arm as the sternum becomes edge-on.
    """
    p,l,d = ink.fill,ink.line,ink.dot
    left = x - 14 - round(5*t)
    right = x + 8 - round(5*t)
    point = x + 5 - round(3*t)
    p('1',(left-1,y-5),(right,y-6),(right+5,y+11),
      (point+6,bottom-8),(point,bottom+2),(left+5,y+17))
    p('n',(left,y-4),(right-1,y-4),(right+3,y+12),
      (point+5,bottom-9),(point,bottom),(left+6,y+17))
    p('o',(x-7,y+2),(right,y+5),(point+3,bottom-11),
      (point-1,bottom-5),(x-6,y+14))
    p('e',(left+1,y-9),(x+1,y-6),(x+2,y-2),(x,y),(left+1,y-5))
    p('g',(left+1,y-9),(x-3,y-4),(x,y-1),(left+1,y-5))
    p('m',(left,y-5),(x,y+1),(x-6,y+13))
    p('o',(left-1,y-6),(left,y-10),(x-1,y-2),(x-5,y+10))
    l('n',(left,y-5),(x-6,y+7))
    p('m',(x+1,y-1),(right-1,y-5),(right+2,y+10))
    p('o',(x+2,y-2),(right-1,y-5),(right+1,y+7))
    # Two separate pieces: a small triangular knot and the narrow blade
    # tucked between the lapels. Dimple immediately below the knot.
    p('i',(x-2,y+5),(x+2,y+5),(point+3,bottom-6),
      (point,bottom),(point-4,bottom-6))
    p('j',(x-1,y+6),(x+1,y+6),(point+1,bottom-6),
      (point,bottom-2),(point-2,bottom-5))
    l('k',(x+1,y+10),(point,bottom-10))
    p('i',(x-4,y-1),(x+3,y-1),(x+4,y+1),(x+2,y+6),(x-2,y+6),(x-4,y+2))
    p('j',(x-3,y),(x+2,y),(x+2,y+2),(x+1,y+4),(x-1,y+4))
    l('k',(x-2,y),(x+1,y))
    d('l',x-2,y+1)


def turn(f):
    def ease(a,z):
        k=max(0,min(1,(f-a)/(z-a)))
        return k*k*(3-2*k)
    face = ease(175,189)
    chest = ease(177,195)
    hip = ease(181,199)
    lag = ease(185,201)
    lift = round(2*ease(181,191)-ease(193,201))
    # Retain the standing pelvis and the planted shoes from the original cel.
    b.grid = detail.a.BLANK()
    b.drawing_body = True
    b.left_leg()
    b.right_leg()
    b.drawing_body = False
    rows = double(b.grid)
    ink = Ink(rows)
    p,l,d = ink.fill,ink.line,ink.dot
    near = -23+round(23*chest)
    back = -33+round(16*chest)
    far = 33-round(4*chest)
    hem = 39-round(7*hip)
    # Pocket arm recedes behind the coat. Keep its edge continuous with
    # the shoulder and eliminate the old rectangular patch on the back.
    outer = 48-round(24*chest)
    if outer>far-2:
        p('0',(16,62),(far,66),(outer,106),(outer-2,118),(31,137),(20,128))
        p('7',(18,64),(far-2,68),(outer-2,107),(outer-4,117),(30,133),(22,125))
        l('8',(far-3,72),(outer-7,98),(outer-6,106),(outer-10,104))
        l('1',(outer-3,114),(outer-11,112),(outer-14,117))
        l('s',(far,69),(outer,106),(outer-1,113))
        p('n',(outer-11,115),(outer-6,119),(32,131),(28,127))
    p('0',(-8,52),(10,51),(far-3,63),(far+2,80),(far+2,94),(far-2,114),
      (hem,149),(28,152),(20,135),(11,154),(-19,152),(-17,118),
      (back,95),(back,78),(back+4,68),(back+12,61))
    p('7',(-9,54),(10,53),(far-4,64),(far,82),(far,93),(far-4,113),
      (hem-2,147),(29,149),(18,124),(9,151),(-17,150),(-15,118),
      (back+2,93),(back+2,79),(back+6,68))
    p('8',(back+3,76),(-7,54),(4,59),(9,110),(-5,136),(5,149),
      (-17,148),(-15,117),(back+4,91))
    l('9',(back+3,77),(back+7,68),(-7,56))
    l('v',(back,87),(back,78),(back+4,68),(back+11,62))
    l('r',(far+1,80),(far+1,94),(far-2,110))
    l('s',(far,120),(hem,148))
    knot = 8+round(12*chest)
    p('c',(-7,34),(9,37),(10+round(2*face),48),(knot,62),(-8,55))
    p('e',(-6,38),(8,41),(9+round(2*face),49),(knot-1,61),(-7,54))
    p('g',(-6,43),(6,48),(knot-4,60),(-6,52))
    p('c',(-5,40),(9+round(2*face),42),(knot+2,58),(knot+1,62))
    p('e',(-5,42),(7+round(2*face),46),(knot,60),(-5,52))
    p('g',(-6,46),(0,50),(knot-3,60),(-6,53))
    if face>.45:
        p('e',(-4,43),(10,49),(knot-2,58),(0,54),(-5,51))
        p('f',(-5,46),(4,51),(knot-5,58),(-4,53))
    collar(ink,chest,knot,62,114)
    # Both notched lapels hug the shirt; the far one shrinks with perspective.
    if chest<.68:
        edge = 26+round(2*chest)
        p('1',(knot+7,56),(edge,65),(edge-3,69),(edge+2,71),
          (knot+10,111),(knot+10,79))
        p('8',(knot+8,59),(edge-2,65),(edge-6,69),(edge,72),(knot+11,93))
        l('9',(knot+8,59),(edge-2,65))
    v=-12+round(8*chest)
    p('1',(v+4,54),(v-7,65),(v,70),(v-5,74),(knot+3,116),(knot,103))
    p('9',(v+4,56),(v-4,65),(v+4,70),(v-2,75),(knot-1,103))
    l('a',(v+4,56),(v+10,75),(knot-5,92))
    l('6',(v,71),(v+5,70))
    for h in (112,126):
        d('0',knot-5,h)
        d('4',knot-4,h+1)
    # Close slivers of sky at the far lapel on the turning exposures.
    for j in range(58,85):
        line=rows[12+j]
        end=max(i for i,c in enumerate(line) if c!='.')
        for i in range(96,end):
            if line[i]=='.':
                line[i]='1'
    arm(ink,near,chest,lag,lift)
    b.grid=detail.a.BLANK()
    b.drawing_body=True
    b.satchel()
    b.drawing_body=False
    for j,row in enumerate(b.grid):
        for i,c in enumerate(row):
            if c!='.':
                x,y=i*2+round(13*lag),j*2+round(2*lag)
                rows[y][x:x+2]=[c,c]
                rows[y+1][x:x+2]=[c,c]
    face_layer(rows,face,round(-3*ease(181,195)+ease(196,201)),
               {177:1,179:2,181:1}.get(f,0),int(f>=175),
               round(3*(ease(181,191)-ease(191,203))),round(4*face))
    return rows


def arm(ink, near, chest, lag, lift):
    p,l,d=ink.fill,ink.line,ink.dot
    x=-12+round(31*chest)
    y=82-lift+round(2*lag)
    elbow=-37+round(28*chest)
    bag=-31+round(18*lag)
    # The satchel sits behind the upper arm. Its top strap comes forward
    # over the shoulder, covering the coat seam before entering the fist.
    l('0',(near-4,63),(bag-12,139))
    l('2',(near-3,64),(bag-11,138))
    p('0',(near-6,62),(near+5,59),(x-1,85),(bag+8,142),
      (bag+2,140),(x-7,85))
    l('4',(near,63),(x-4,83),(bag+4,137))
    p('0',(near-11,74),(near-9,67),(near-4,63),(near+3,64),(near+9,71),
      (near+9,86),(x-6,y+6),(x+2,y+14),(elbow+8,121),(elbow,124),
      (elbow-8,118),(elbow-9,108),(elbow-5,99))
    p('8',(near-9,73),(near-7,68),(near-3,65),(near+2,66),(near+7,71),
      (near+7,89),(x-6,y+8),(x,y+13),(elbow+7,119),(elbow,121),
      (elbow-6,116),(elbow-7,108))
    p('7',(near-1,71),(near+6,78),(near+4,89),
      (elbow+1,108),(elbow-5,108),(near-3,88))
    l('9',(near-8,73),(near-6,69),(near-2,66),(near+3,67),(near+6,71))
    l('v',(near-8,67),(near-10,72),(elbow-6,101),(elbow-9,108))
    l('w',(elbow-7,102),(elbow-9,109))
    l('a',(elbow-5,109),(elbow+2,103),(x-9,y+9))
    l('1',(elbow,113),(elbow+5,104),(x-8,y+8))
    for i in range(2):
        p('1',(x-12-3*i,y+19+4*i),(x-10-3*i,y+18+4*i),
          (x-9-3*i,y+20+4*i),(x-11-3*i,y+21+4*i))
    p('n',(x-11,y+8),(x-6,y+3),(x+3,y+11),(x,y+15))
    p('c',(x-9,y+5),(x-5,y-6),(x+1,y-10),(x+8,y-7),(x+8,y+2),
      (x+3,y+6),(x-1,y+11))
    p('f',(x-7,y+5),(x-4,y-5),(x+1,y-8),(x+6,y-6),(x+6,y+1),(x-1,y+8))
    l('g',(x-6,y+3),(x-3,y-5),(x+1,y-7))
    for h in (-6,-2,2):
        l('d',(x+1,y+h),(x+7,y+h+1))
        l('g',(x+2,y+h-1),(x+6,y+h))
        d('h',x+5,y+h-1)


def double(grid):
    return [[v for c in row for v in (c,c)] for row in grid for _ in (0,1)]


def front(rows, f):
    # Place the knot at the moving anchor of the old shirt front.
    at_wallet=f>=229
    dark='ijk'
    y,x=next((y,x) for y in range(26,37) for x in range(0,12)
             if rows[6+y][48+x] in dark)
    result=double(rows)
    cx=x*2+4
    cy=y*2
    ink=Ink(result)
    # Remove the previous tie blade and shirt projecting beyond its hem.
    for j in range(cy,124):
        for i in range(-4,25):
            if result[12+j][96+i] in 'ijklmnor' and i>=cx-8:
                result[12+j][96+i]='7' if i>cx+8 else '1'
    collar(ink,0,cx,cy,116)
    l=ink.line
    l('1',(cx+8,cy-3),(cx+14,cy+4),(cx+11,cy+8),(cx+15,cy+11),(cx+10,109))
    l('9',(cx+9,cy-1),(cx+13,cy+4),(cx+10,cy+8),(cx+14,cy+12))
    l('1',(cx-13,cy-1),(cx-9,cy+15),(cx+1,108))
    l('a',(cx-14,cy-1),(cx-10,cy+15),(cx-3,98))
    if at_wallet:
        # Preserve the lip of the wallet over all costume layers.
        for j,row in enumerate(rows):
            if j<39:
                continue
            for i in range(43,65):
                if row[i] in 'us' and 45<=i<=57:
                    result[(j-1)*2:]=double(rows[j-1:])
                    return result
    return result


def refine(shot, local_frame):
    """Rebuild the selected cel in isolation, keeping the global canvas intact."""
    saved=b.grid,b.drawing_body
    b.drawing_body=False
    try:
        if shot=='Tokyo':
            return detail.tokyo(local_frame)
        if shot=='Return':
            return turn(191)
        if shot!='Window':
            raise ValueError(shot)
        f=min(local_frame-(local_frame-1)%2,315)
        if f==171:
            # Same held design as the first street frame in close.json.
            f=1
        if 173<=f<229:
            return turn(min(203,f))
        rows=detail.window(f)
        if f<125 or f>=229:
            return front(rows,f)
        return double(rows)
    finally:
        b.grid,b.drawing_body=saved
