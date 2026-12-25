"""CH-007 second take. Authored on the B3 grid, projected toward screen right."""
from assets.characters.hero.b3 import build_cel as a

TURN = [(157,.12),(160,.28),(163,.47),(166,.66),(169,.83),(172,.95),(175,1)]


def blank():
    a.grid=[['.']*96 for _ in range(144)]
    a.drawing_body=False


def face(stage):
    blank()
    a.head()
    l,p,d=a.line,a.shape,a.dot
    if stage==0:
        l('o',(0,14),(2,14))
        l('i',(3,14),(4,14))
        return a.grid
    # Preserve the B3 crown and backlit locks. Expose the profile against air.
    for y in range(6,29):
        for x in range(-6,18):
            d(x,y,'0' if x<=(11 if y<13 else 6 if y<20 else 4) else '.')
    p('c',-4,15,5,19,3,30,-4,26)
    p('e',-3,18,2,22,2,29,-3,26)
    p('f',-3,21,1,24,1,28,-3,25)
    p('0',-8,15,-5,13,-4,20,-2,25,-5,23,-4,28,-7,25)
    l('2',(-7,17),(-6,22),(-4,24))
    l('0',(-3,18),(-2,22),(-1,23))
    # Soft jaw, small nose and a shadow just under the lip.
    p('c',-2,14,7,6,10,12,10,18,8,23,5,23,0,20)
    p('f',-1,13,7,6,10,10,10,15,12,16,10,17,9,21,8,22,5,22,0,19)
    p('g',2,12,8,8,10,14,11,16,9,17,9,20,8,22,6,22,2,19)
    d(12,16,'.')
    d(11,16,'f')
    d(10,15,'g')
    d(10,18,'f')
    d(10,19,'e')
    d(9,21,'g')
    d(10,17,'e')
    d(9,19,'c')
    d(8,19,'d')
    d(9,20,'f')
    l('c',(4,10),(9,10))
    l('e',(4,12),(9,12))
    l('0',(3,12),(4,13),(9,13))
    l('o',(5,14),(6,14))
    l('i',(7,14),(8,14))
    l('e',(5,15),(8,15))
    d(8,15,'d')
    if stage==1:
        l('0',(10,13),(11,13))
        d(10,14,'i')
        d(12,16,'.')
        l('0',(1,12),(4,13))
        l('o',(3,14),(4,14))
        l('i',(5,14),(6,14))
        d(7,14,'g')
        d(8,14,'f')
    p('e',-5,15,-3,14,-1,17,-2,18,-5,16)
    l('c',(-4,16),(-3,15))
    p('0',-8,12,-3,6,8,4,5,9,1,13,0,16,-1,14,-2,12,-5,15)
    l('0',(0,12),(0,16),(1,18))
    l('0',(2,11),(2,15))
    l('0',(6,6),(4,11))
    l('0',(8,5),(9,9),(8,11))
    l('0',(10,7),(11,11),(11,12))
    l('2',(8,5),(10,7))
    l('0',(10,6),(12,9),(12,12),(11,13))
    l('s',(11,5),(13,9),(13,11))
    l('2',(-9,12),(-5,9),(-1,8),(3,5))
    l('3',(-6,8),(-2,6))
    l('1',(-6,15),(-3,12),(0,11))
    l('0',(-6,22),(-5,26),(-2,28))
    for y in range(29,34):
        for x in range(5,17):
            d(x,y,'.')
    a.grid[6:32] = [['.']*96] + a.grid[6:31]
    return a.grid


def torso(t, refined=False):
    blank()
    # x is relative to the collar. The far sleeve disappears behind the chest.
    def mix(x,y):
        return round(x+(y-x)*t)
    def p(c,*pts):
        a.shape(c,*[v-2 if i%2==0 else v for i,v in enumerate(pts)])
    def l(c,*pts):
        a.line(c,*[(x-2,y) for x,y in pts])
    far=mix(23,9)
    back=mix(-12,-10)
    front=mix(16,14)
    tie=mix(4,9)
    if t<.83:
        p('0',9,31,far-4,35,far,57,far-2,64,13,71,9,62)
        p('7',11,33,far-5,36,far-1,57,far-3,62,14,68)
        l('s',(far-4,37),(far-2,49),(far,56))
        l('9',(far-7,56),(far-3,55),(far-1,58))
        p('m',far-6,60,far-3,62,far-5,65,far-8,63)
    p('0',back,36,-5,27,5,27,front-2,36,front,47,front-1,59,front+2,76,back-1,76,back+1,59)
    p('8',back+1,36,-4,28,5,28,front-3,37,front-1,47,front-2,59,front,75,back,75,back+2,59)
    p('7',back+1,62,front-3,51,front-4,59,back+3,68,back,73)
    p('1',front-2,47,front,55,front+1,75,front-2,75)
    p('7',front-3,63,front,60,front+1,75,front-2,75)
    l('s',(front-2,37),(front,46),(front,60),(front+2,74))
    l('0',(-6,64),(4,64),(4,66),(-5,66))
    p('1',-5,27,tie+1,28,front-2,40,front-1,62,tie-1,57,-4,36)
    p('n',-4,27,5,27,tie+2,34,front-2,53,tie,55)
    p('o',-4,27,4,27,tie,31,tie-2,35)
    p('9',-5,28,-9,34,-4,36,-6,38,tie,55,tie-3,36)
    l('a',(-5,28),(tie-4,36),(tie,52))
    tip=mix(10,front-1)
    p('i',tie-2,32,tie+1,32,tie+1,37,tip+1,58,tip,61,tip-2,58,tie-1,36)
    l('k',(tie,33),(tie,37),(tip,54))
    for y in (61,69):
        l('0',(tip-3,y),(tip-2,y))
    if refined:
        # The opening between the two jacket tails closes behind the near arm.
        slit=mix(7,15)
        gap=round(5*(1-t))
        if gap:
            p('0',slit,63,slit+gap,76,slit-gap,76)
            p('.',slit,66,slit+gap-1,76,slit-gap+1,76)
            l('1',(slit,61),(slit-gap,75))
        if t<.65:
            edge=front-1
            p('7',tie+2,33,edge,37,edge,55,tip+1,59)
            l('9',(tie+2,34),(edge,37),(edge-2,39),(edge,41))
            l('1',(tip+1,55),(edge,42))
        if far>front:
            # The cuff, then knuckles, slip out of sight behind the hip.
            p('1',front-1,56,far-2,58,far,61,front,68)
            p('n',front,59,far-2,60,far-1,62,front,63)
            p('d',front,62,far-2,64,front,67)
            l('9',(front,53),(far-3,53),(far-1,55))
        l('7',(back+2,73),(back+7,68),(back+5,73))
    # Sleeve and hand travel across the lapel, the strap follows the shoulder.
    sh=mix(-11,-3)
    elbow=mix(-18,-6)
    hand=mix(-7,10)
    clasp=mix(-9,5)
    l('0',(sh,31),(sh-6,38),(clasp-15,68))
    l('2',(sh+1,31),(sh-5,38),(clasp-14,68))
    l('v',(sh-6,38),(clasp-16,67))
    p('0',sh-6,36,sh,30,sh+6,35,sh+7,48,elbow+5,60,elbow-3,63,elbow-5,56)
    p('8',sh-5,36,sh,31,sh+5,35,sh+6,48,elbow+3,59,elbow-3,60,elbow-4,56)
    p('7',sh-5,48,sh+3,39,sh,45,elbow-3,54)
    l('9',(sh-4,38),(sh-1,34),(sh+3,35))
    l('v',(sh-6,37),(sh-4,33),(sh,31))
    for delta,c in [(-1,'0'),(0,'3'),(1,'0')]:
        l(c,(sh+delta,30),(hand+delta,40),(clasp+delta,67))
    p('0',elbow-5,55,hand-5,44,hand+2,48,elbow+5,61,elbow,64,elbow-4,62)
    p('8',elbow-4,55,hand-5,45,hand+1,48,elbow+4,60,elbow,62,elbow-3,61)
    p('7',elbow-2,59,hand-6,50,elbow+4,60,elbow,62)
    l('9',(elbow-3,55),(hand-6,47))
    l('v',(elbow-5,55),(elbow-4,60),(elbow-2,62))
    for k in range(2):
        l('0',(hand-4-2*k,50+2*k),(hand-3-2*k,51+2*k))
    p('n',hand-6,44,hand-4,42,hand+2,46,hand+1,49)
    p('c',hand-5,43,hand-3,38,hand+1,36,hand+4,38,hand+4,44,hand+1,47)
    p('f',hand-4,43,hand-2,39,hand+1,37,hand+3,39,hand+3,43,hand,45)
    for y in (39,41,43):
        l('d',(hand+1,y),(hand+3,y))
    if refined:
        l('g',(hand-3,41),(hand,38),(hand+1,38))
        l('e',(hand-3,43),(hand,45))
        l('d',(hand-2,42),(hand,40))
        l('3',(elbow-2,59),(elbow+1,55))
        l('a',(elbow-3,55),(elbow-1,53))
    return a.grid


# The gaze moves first, then a short blink covers the change of perspective.
HEAD_TIMES = (150,154,156,158,160,163,168,181)
TURN_FINE = [(156,.05),(158,.11),(160,.19),(162,.29),(164,.41),
             (166,.53),(168,.65),(170,.76),(172,.85),(174,.93),(177,1)]


def acting_face(index):
    if index<3:
        face(0)
        if index:
            # Turn the cheek toward the window before losing the far eye.
            for y in range(16,29):
                row=a.grid[y]
                row[48:62]=row[47:61]
            a.line('0',(-2,12),(0,17),(1,18))
            a.line('f',(9,17),(11,16))
            if index==2:
                a.line('f',(1,13),(5,13))
                a.line('i',(1,14),(5,14))
                a.line('e',(9,14),(11,14))
                a.line('i',(9,15),(11,15))
        return a.grid
    face(1 if index<=4 else 2)
    # face() drops its profile by one row relative to the original landmarks.
    def line(c,x,y,u,v):
        a.line(c,(x,y+1),(u,v+1))
    def dot(x,y,c):
        a.dot(x,y+1,c)
    line('0',-4,12,-3,16)
    line('0',-3,17,-2,20)
    line('1',-5,14,-6,19)
    line('2',-8,17,-9,21)
    line('e',3,16,6,16)
    dot(8,19,'c')
    dot(9,20,'e')
    dot(9,21,'f')
    if index==3:
        line('f',2,13,9,13)
        line('i',2,14,7,14)
        line('g',8,14,9,14)
        line('i',10,14,11,14)
    elif index==4:
        line('f',2,13,3,13)
        line('0',3,13,8,13)
        line('o',4,14,5,14)
        line('i',6,14,7,14)
    else:
        # Reveal a sliver of sclera below the near iris as she looks up.
        line('e',5,15,8,15)
        line('o',5,14,7,14)
        line('i',8,14,9,14)
        if index>=6:
            line('0',4,13,9,13)
            dot(8,14,'4')
            dot(9,14,'0')
            dot(7,15,'n')
            dot(10,15,'h')
            dot(9,12,'g')
        if index==7:
            line('1',-9,21,-10,24)
            line('2',-9,23,-12,26)
            line('0',-7,25,-9,29)
    return a.grid
