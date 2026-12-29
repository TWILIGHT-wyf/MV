"""Three silent choreography studies. One exposure = two frames at 24 fps."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from modules import acting_detail as cel
from modules.acting_steps import Stance

COUNT=58
UNIT=1.73/132
# Exposure, pelvis x/y, spine, L/R shoe offsets and clearance, knee travel,
# guitar angle relative to torso, head counter-rotation, fretting hand position.
MOVES={
    'A': [ # Walk the weight from hip to hip. A short, late toe tap.
        (0,  0,0,0,   0,0,0,0, 0,0, 19,-1,23),
        (3, -4,3,6,   0,0,0,0, -2,4, 16,6,22),
        (5, -5,2,3,   0,0,-4,4, -3,2, 19,9,21),
        (8, -4,0,-3,  0,0,-8,0, -3,-5, 21,4,20),
        (11, 1,4,-5,  0,0,-8,0, 3,0, 19,7,17),
        (13, 1,4,-5,  0,0,-8,0, 3,0, 19,8,17),
        (16,-2,1,3,   0,0,-8,0, 1,-4, 17,5,18),
        (19,-5,4,9,   0,0,-8,4,-1,3, 15,4,23),
        (21,-4,1,5,   0,0,-8,0,-2,-4, 16,8,22),
        (24, 1,3,-5,  0,0,-8,0, 4,1, 20,5,18),
        (26, 1,3,-5,  0,0,-8,0, 4,1, 20,5,18),
        (28,-5,4,10,  0,0,-8,3,-1,2, 14,5,17),
        (30,-5,4,10,  0,0,-8,2,-1,1, 14,4,17),
        (32,-5,1,6,   0,0,-8,0,-3,-5, 16,1,17),
        (36, 1,2,-5,  0,0,-8,0, 3,1, 21,-2,21),
        (38, 1,2,-5,  0,0,-8,0, 3,1, 21,-2,21),
        (41,-3,4,8,   0,0,-8,4,-1,3, 16,2,20),
        (43,-4,1,6,   0,0,-8,0,-1,-3, 17,4,17),
        (46, 1,3,-4,  0,0,-8,0, 3,1, 20,7,16),
        (49, 1,3,-4,  0,0,-8,0, 3,1, 20,8,16),
        (52,-5,4,7,   0,0,-6,5,-2,4, 17,7,22),
        (55,-4,3,4,   0,0, 1,0,-2,3, 19,9,23),
        (57,-6,3,7,   0,0, 1,1,-2,4, 15,9,22),
    ],
    'B': [ # Step out; the guitar leads the chest, and the head follows last.
        (0,  0,0,0,   0,0,0,0, 0,0, 19,-1,23),
        (4,  0,4,7,   0,0,0,0,-2,5, 17,5,20),
        (7, -1,2,3,  -6,6,0,0,-8,3, 18,9,21),
        (11,-4,6,9, -14,0,0,0,-12,6, 22,7,21),
        (14,-4,9,16,-14,0,0,0,-13,10,22,8,20),
        (17,-4,9,15,-14,0,0,0,-13,10,25,9,19),
        (20,-4,8,7, -14,0,0,0,-11,9, 30,10,16),
        (23,-4,6,-3,-14,0,0,0,-10,7, 36,7,15),
        (26,-4,5,-15,-14,0,0,0,-9,6, 38,0,16),
        (28,-4,6,-21,-14,0,0,0,-10,8,39,-6,16),
        (31,-4,6,-21,-14,0,0,0,-10,8,38,-11,16),
        (34,-4,6,-19,-14,0,0,0,-10,8,37,-11,16),
        (38,-4,7,-14,-14,0,0,0,-11,8,32,-7,18),
        (41,-4,7,-11,-14,0,0,0,-11,9,32,-2,19),
        (44,-5,5,-5,-14,0,0,0,-11,5,28,3,19),
        (48,-6,9,11,-14,0,0,0,-13,9,20,-1,23),
        (50,-6,10,14,-14,0,0,0,-13,10,18,7,23),
        (53,-6,6,7, -14,0,0,0,-13,5,21,10,21),
        (57,-8,5,3, -14,0,0,3,-12,7,19,9,20),
    ],
    'C': [ # Coil, take off, bend the trailing leg, absorb the landing.
        (0,   0,0,0,  0,0,0,0, 0,0, 19,-1,23),
        (3,  -2,5,9,  0,0,0,0,-2,5, 17,5,23),
        (6,  -3,4,-6, 0,0,0,0,-2,6, 21,7,22),
        (8,  -3,4,4, -3,4,0,0,-5,7, 20,6,19),
        (10, -4,8,15,-5,0,0,0,-7,10,20,7,18),
        (13, -4,3,-4,-5,0,0,0,-6,3, 23,7,18),
        (16, -4,4,-6,-5,0,0,0,-7,3, 24,3,20),
        (19, -4,8,11,-5,0,0,0,-7,10,19,2,21),
        (22, -5,16,24,-5,0,0,0,-8,17,21,6,21),
        (23, -5,16,24,-5,0,0,0,-8,17,21,9,21),
        (25, -2,1,6,-5,0,0,0,-5,2, 25,4,21),
        (26, -2,1,0,-8,8,1,1,-10,3,24,3,21),
        (28, -3,3,-9,-10,23,7,5,-22,10,22,-3,20),
        (29, -3,3,-7,-11,22,7,5,-22,10,21,-5,20),
        (31, -5,7,12,-19,6,4,0,-18,8,20,-2,21),
        (32, -5,11,20,-19,0,4,0,-16,14,20,3,21),
        (34, -6,17,28,-19,0,4,0,-18,19,22,9,22),
        (36, -6,16,26,-19,0,4,0,-18,18,21,13,22),
        (40, -7,6,-5,-19,0,4,0,-13,7,25,8,19),
        (43, -7,5,-11,-19,0,4,0,-13,6,26,-4,18),
        (46, -5,7,2,-19,0,4,0,-13,7,21,-5,17),
        (49, -5,13,20,-19,0,4,0,-15,15,19,7,20),
        (51, -5,12,18,-19,0,4,0,-15,14,20,10,20),
        (55, -7,6,3,-19,0,4,0,-14,7,22,5,22),
        (57, -9,6,7,-19,0,4,4,-16,10,18,6,22),
    ]
}


def sample(i,keys):
    for (a,*p),(b,*q) in zip(keys,keys[1:]):
        if i<=b:
            t=(i-a)/(b-a)
            return [round(u+(v-u)*t) for u,v in zip(p,q)]
    raise ValueError(i)


def point_toes(pic, step, height):
    """The ankles extend while the knees tuck. Leave each cuff on its shin."""
    from math import radians,cos,sin
    for side,offset,lift in ((-1,step.left,step.lift_l),(1,step.right,step.lift_r)):
        x0=48+offset+side*11
        y0=129-lift
        a=radians((height/20)*side*32)
        c,s=cos(a),sin(a)
        old=[r[:] for r in pic]
        for y in range(y0-4,min(144,y0+17)):
            for x in range(x0-15,x0+16):
                if y>=y0:
                    pic[y][x]='.'
                u=round(c*(x-x0)+s*(y-y0))+x0
                v=round(c*(y-y0)-s*(x-x0))+y0
                if 0<=u<96 and y0-2<=v<144 and old[v][u]!='.':
                    pic[y][x]=old[v][u]


def draw(style,i):
    *params,angle,tilt,fret=sample(i,MOVES[style])
    step=Stance(*params)
    # Same initial pose and rolled sleeves. Only the performance varies.
    air=0
    if style=='A':
        pick=(-6,-2,5,4,4,-3,2,-1,-4,1,5,3,3)[i%13]
        eyes=cel.blink(i,11,34)
        down=i<23 or i>41
    elif style=='B':
        pick=cel.value(i,[(0,-6),(2,4),(5,-5),(10,5),(13,-6),(15,6),(19,-4),
                          (22,3),(25,-8),(28,7),(30,4),(37,3),(41,-4),(44,1),
                          (46,-7),(49,7),(51,5),(54,-3),(56,3),(57,1)])
        eyes=2 if 22<=i<=39 else int(i in (21,40))
        down=i<16 or i>=50
    else:
        # The vertical component is ballistic over 0.46 s. Foot offsets are
        # relative to the airborne pelvis and compress independently on landing.
        t=max(0,min(5.5,i-25))/12
        air=round(4.905*t*(5.5/12-t)/UNIT)
        pick=cel.value(i,[(0,-6),(3,6),(5,-7),(7,4),(9,-5),(11,6),(15,-6),
                          (18,4),(20,-4),(22,6),(25,-6),(27,5),(28,2),(30,-7),
                          (32,8),(34,9),(38,-4),(40,6),(44,-5),(46,-7),
                          (49,7),(51,4),(54,-4),(57,3)])
        eyes=2 if 26<=i<=35 else int(i in (25,36))
        down=i in range(18,25) or i>=50
    bend=0 if not i else max(-2,min(2,step.lean//6))
    wind=int(abs(step.lean)>8 or air>0)
    pic=cel.play(bend,int(step.sink>6),angle,pick,fret,tilt,eyes,wind,
                 (i//5)%3,down and i>0,'encore',step)
    if air:
        point_toes(pic,step,air)
    # Retain a continuous copper outline on the fast-moving locks of hair.
    if style=='C':
        for x,y in {34: [(72,61)], 50: [(69,52)], 52: [(71,43)]}.get(i,()):
            pic[y][x]='0'
    return pic,step,air
