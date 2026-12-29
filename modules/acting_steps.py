"""Contact choreography, shared by the B3 trouser drawings and Blender floor shadows."""
from typing import NamedTuple
from assets.characters.hero.b3 import build_cel as b
from assets.characters.hero.acting import build_acting as art


class Stance(NamedTuple):
    hip: int
    sink: int
    lean: int
    left: int
    lift_l: int
    right: int
    lift_r: int
    knee_l: int
    knee_r: int


# In native B3 pixels; feet and knees are displacements from the relaxed pose.
# The cutaway separates the raised shoe from the first post-switch exposure.
POSES = [
    (1,    0,0,  0,   0,0, 0,0,    0, 0),
    (5,    1,2, -4,   0,0, 0,0,    2, 3),
    (9,    1,1, -6,  -6,7, 0,0,   -9, 3),
    (13,  -3,4,  3, -16,3, 0,0,  -14, 4),
    (15,  -5,7, 10, -18,0, 0,0,  -16, 6),
    (19,  -6,11,19, -18,0, 0,0,  -18,10),
    (21,  -6,11,18, -18,0, 0,0,  -18,10),
    (27,  -5,4, -8, -18,0, 0,0,  -11, 4),
    (31,  -4,4, -2, -18,0, 0,0,  -10, 4),
    (43,  -3,6,  4, -18,0, 0,0,  -10, 6),
    (59,  -4,5, -2, -18,0, 0,0,  -11, 5),
    (65,  -3,6,  5, -18,0, 0,0,  -10, 7),
    (79,  -5,4, -7, -18,0, 0,0,  -12, 4),
    (89,  -5,4, -4, -18,0, 0,0,  -12, 4),
    (97,  -3,9,  9, -18,0, 0,0,  -11,10),
    (103, -6,7,  4, -18,0, 0,0,  -15, 5),
    (111,-10,5,  8, -18,0, 2,8,  -16,10),
    (115,-10,6, 12, -18,0, 6,9,  -17,13),
    (191,-10,6, 12, -18,0, 6,9,  -17,13),
    (192, -1,12,16, -18,0, 6,0,  -15,16),
    (196, -2,13,20, -18,0, 6,0,  -15,17),
    (202, -6,6, -4, -18,0, 6,0,  -13, 8),
    (206, -8,5,-15, -18,0, 6,0,  -14, 6),
    (210, -8,5,-14, -18,0, 6,0,  -14, 6),
    (216, -4,9,  7, -18,0, 6,0,  -14,13),
    (220, -2,14,22, -18,0, 6,0,  -15,18),
    (222, -2,14,21, -18,0, 6,0,  -15,18),
    (226, -5,8,  3, -18,0, 6,0,  -14,11),
]


def stance(frame):
    f = min(frame, 226)
    for (start,*p),(end,*q) in zip(POSES,POSES[1:]):
        if f <= end:
            return Stance(*(round(u+(v-u)*(f-start)/(end-start)) for u,v in zip(p,q)))
    raise ValueError(frame)


def trousers(s):
    """Build two independently articulated legs. Never stretch the shoes or cuffs."""
    result = art.BLANK()
    for draw, knee, foot, lift in [(b.left_leg,s.knee_l,s.left,s.lift_l),
                                   (b.right_leg,s.knee_r,s.right,s.lift_r)]:
        b.grid = art.BLANK()
        b.drawing_body = True
        draw()
        b.drawing_body = False
        # Preserve cloth shading along the crease, compress the thigh above
        # the knee and keep the cuff in contact with the top of the shoe.
        joints = [(54+s.sink,54,s.hip), (91+(s.sink-lift)//2,91,knee),
                  (120-lift,120,foot), (132-lift,132,foot)]
        for (y0,v0,x0),(y1,v1,x1) in zip(joints,joints[1:]):
            for y in range(y0,y1):
                t = (y-y0)/(y1-y0)
                source = b.grid[round(v0+(v1-v0)*t)+6]
                shift = round(x0+(x1-x0)*t)
                for x,c in enumerate(source):
                    if c!='.':
                        result[y+6][x+shift]=c
    b.grid = result
    # Waistband behind the cropped jacket even on the deepest lunge.
    x,y=s.hip,s.sink
    b.shape('1',x-11,y+57,x+12,y+56,x+12,y+68,x-10,y+69)
    b.line('3',(x-9,y+61),(x+10,y+61))
    return result
