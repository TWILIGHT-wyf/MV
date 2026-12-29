"""B3 tailoring in the cel's local coordinates. All sizes are in native pixels."""
from math import hypot
from assets.characters.hero.b3 import build_cel as b
from assets.characters.hero.acting import build_acting as art

P, L, D, R = b.shape, b.line, b.dot, b.rect


def torso(bend, drop, style='suit', seated=False, *, standing_legs=True):
    """Build from the trousers up. No resting sleeves or old satchel inside the coat."""
    b.grid = art.BLANK()
    if seated:
        for side in (-7, 1):
            P('0',-13,64,9,64,30+side,76,32+side,119,23+side,119,17+side,85,-11,85)
            P('1',-12,66,8,66,29+side,77,31+side,117,24+side,117,18+side,84,-10,83)
            L('3',(3,72),(25+side,76),(28+side,83))
            P('0',22+side,117,32+side,117,40+side,122,40+side,125,22+side,125)
            L('4',(31+side,119),(37+side,122))
    elif standing_legs:
        b.drawing_body=True
        b.left_leg()
        b.right_leg()
        b.drawing_body=False
    legs = b.grid
    b.grid = art.BLANK()
    leather = style=='leather'
    dark, mid, light = ('1','2','4') if leather else ('7','8','9')
    bottom = 57 if leather else 74
    P('0',-16,34,-6,27,5,26,14,32,15,46,12,55,16,bottom,8,bottom,
      4,64,-1,bottom+1,-14,bottom,-12,56)
    P(mid,-15,34,-5,28,1,29,5,57,-1,bottom,-13,bottom-1,-11,56)
    P(dark,-12,43,-7,49,-4,57,-10,54,-10,bottom-3,-13,bottom-2,-11,58)
    P(dark,7,29,13,33,14,44,11,55,15,bottom-1,9,bottom-1,5,59)
    L(light,(10,32),(12,36),(13,42))
    L('s',(13,59),(15,bottom-1))
    if leather:
        P('0',-5,27,7,28,9,46,6,60,-4,60)
        P('j',-4,29,6,30,8,46,5,59,1,58)
        P('k',-2,31,4,36,2,50)
        P('c',-4,25,5,26,6,31,4,35,-3,30)
        L('g',(-1,30),(3,33))
        L('0',(-4,27),(4,30),(6,28))
        L('b',(-2,31),(3,36),(8,32))
        D(3,37,'w')
        R('0',-11,58,12,62)
        R('b',1,58,6,61)
        R('2',2,59,5,60)
        for x in (-9,-6,9,11):
            D(x,60,'5')
        P('0',-5,27,-12,31,-9,35,-11,38,5,56,1,42)
        P('3',-6,29,-10,31,-6,35,-9,38,2,50,-1,41)
        L('v',(-5,28),(-11,31),(-7,35),(-9,37))
        L('b',(-8,38),(-3,44))
        L('4',(7,30),(11,36),(7,42))
        D(-7,37,'o')
        D(9,35,'o')
        L('b',(-10,50),(-6,54))
    else:
        P('0',-6,27,7,27,10,39,9,56,4,60)
        P('n',-4,27,6,28,9,40,8,56,5,58)
        P('o',-1,30,6,31,8,49,4,43)
        P('1',-5,26,-11,33,-8,35,-10,37,3,58,3,52)
        P('9',-6,28,-9,32,-6,35,-8,37,1,52)
        L('a',(-5,28),(-2,39),(1,48))
        P('1',7,28,13,34,11,35,13,37,10,54,9,39)
        P('8',8,29,12,34,10,35,12,37,10,44)
        P('o',-5,27,3,31,0,35)
        P('o',4,31,7,27,9,34)
        knot = 35 if style=='encore' else 31
        if style=='encore':
            P('e',-2,28,5,29,4,34)
            L('h',(-2,28),(3,32))
            L('j',(-2,30),(3,36),(7,30))
            L('b',(-10,39),(-7,40))
            D(-8,40,'t')
        P('i',2,knot,6,knot,5,knot+4,8,57,6,60,4,57,3,knot+4,2,knot+2)
        L('j',(4,knot+2),(6,55))
        L('k',(4,knot),(4,knot+2))
        D(4,knot,'l')
        L('1',(-11,61),(-4,61),(-4,62),(-11,62))
        for y in (55,63):
            D(0,y,'1')
            D(1,y,'5')
    # Sample the source at each destination row. Forward mapping would leave
    # a transparent line across the waist when the shoulders rise by one pixel.
    for y in range(24,84):
        weight = max(0,min(1,(82-y)/33))
        ox,oy = round(weight*bend),round(weight*drop)
        for x,c in enumerate(b.grid[y-oy]):
            if c!='.':
                legs[y][x+ox]=c
    b.grid=legs


def sleeve(shoulder, elbow, wrist, style='suit', far=False):
    """Sweep two tapered segments, then ink the *outer* contour only.

    The round elbow is shared by the top and bottom of the sleeve. Calculating
    the union before drawing folds avoids two diagonal cut ends on bent poses.
    """
    rolled = style=='encore'
    jacket = ('1','2','3','5') if style=='leather' else ('6','7','8','9')
    shade,low,cloth,high = jacket
    mask = {}
    for section,(start,end,r1,r2) in enumerate(((shoulder,elbow,4.8,4.1),
                                                (elbow,wrist,4.1,2.65))):
        x,y=start
        u,v=end
        dx,dy = u-x,v-y
        length=max(1,hypot(dx,dy))
        for j in range(min(y,v)-5,max(y,v)+6):
            for i in range(min(x,u)-5,max(x,u)+6):
                t = ((i-x)*dx+(j-y)*dy)/(length*length)
                if section and t>1.02:
                    continue
                k = max(0,min(1,t))
                radius = r1+(r2-r1)*k
                if section and rolled and k>.42:
                    radius -= .62
                if hypot(i-x-dx*k,j-y-dy*k)>radius:
                    continue
                d = ((i-x)*dy-(j-y)*dx)/length
                if far:
                    d = -d
                # Leave a single uninterrupted edge from shoulder to elbow.
                c = low if d>1.1 else cloth if d>-2.8 else high
                if far:
                    c = shade if d>2 else low if d>-.3 else cloth
                if section:
                    if t<.23 and d>-.6:
                        c=shade
                    if rolled and t>=.32:
                        if t<.48:
                            c='n' if d>0 else 'o'
                        else:
                            c='e' if d>1 else 'f' if d>-.9 else 'g'
                            if .79<t<.92:
                                c='0' if d>0 else '2'
                    elif not rolled and t>.84:
                        c=('1' if d>0 else '4') if style=='leather' else ('m' if d>0 else 'o')
                elif .55<k<.89 and abs(d-((k-.68)*17))<.75:
                    c = shade
                mask[i,j] = c
    for i,j in mask:
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            if (i+dx,j+dy) not in mask:
                if j<shoulder[1]+4 and ((i>shoulder[0]) != far):
                    continue
                D(i+dx,j+dy,'0')
    for (i,j),c in mask.items():
        if (i-1,j) not in mask and j<elbow[1]-2 and not far:
            c='v'
        if (i+1,j) not in mask and j<elbow[1]-3 and far:
            c='r'
        D(i,j,c)

