"""Cut 02. Body arcs, picked accents and hand shifts are keyed separately.
Times are one-based scene frames, measured on the supplied 24 fps edit.
"""
from bisect import bisect_right
from math import sin
from modules import acting_detail as art
from modules.acting_steps import Stance
from experiments.acting_choices.moves import MOVES, sample, point_toes, UNIT

LENGTHS={'Backline':115,'Drive':227,'Midnight':472}

# Authored accents following the recording. The pick crosses the strings on the
# marked frame, the shoulder and the lower body absorb the stroke after it.
ATTACKS={
    'Backline':(1,9,16,23,30,44,51,62,66,73,80,88,102,113),
    'Drive':(1,6,10,16,25,30,34,45,52,58,66,73,87,92,102,114,182,189,197,203,207,213,217),
    'Midnight':(2,12,19,26,33,48,55,59,70,77,86,98,105,113,127,135,141,149,156,
                163,170,185,192,199,207,211,221,228,233,239,243,250,256,264,
                278,285,300,307,314,322,336,343,348,358,365,379,393,415,422,436,451),
}
# Performance blocks end at physical edits. Keys remap chosen poses to the
# attacks; the pick hand gets its own exposure on either side of a fast stroke.
BLOCKS={
 'Backline':[
    ('A',[(1,1),(4,3),(9,5),(16,8),(25,11),(30,13),(38,16),(45,19),(54,21),
          (61,24),(65,26),(69,28),(77,30),(82,32),(89,36),(96,38),(102,41),
          (105,43),(108,46),(110,49),(112,52),(115,55)])],
 'Drive':[
    ('B',[(1,0),(6,4),(10,7),(16,11),(19,14),(25,17),(32,19),(44,20),
          (54,22),(66,25),(73,28),(81,31),(86,34),(89,41),(92,46),(96,50),
          (102,53),(109,55),(116,57)]),
    ('release',[(117,0),(181,0),(182,1),(189,2),(193,3),(203,4),
                (210,5),(217,6),(221,7),(227,8)])],
 'Midnight':[
    ('wide',[(1,0),(6,1),(14,2),(22,3),(29,4),(35,5),(45,6),(49,7),
             (59,8),(72,9),(82,10),(94,11),(99,12),(109,13),(126,14)]),
    ('A',[(127,1),(135,5),(142,8),(151,11),(159,16),(164,19),(169,21),
          (174,24),(179,26),(186,28),(191,32)]),
    ('C',[(192,0),(196,3),(202,6),(209,10),(214,13),(217,16),(221,19),
          (223,22),(224,23),(225,25),(231,28),(235,30),(236,31),(239,34),(241,36),(246,40),
          (251,43),(256,46),(265,49),(269,51),(277,55)]),
    ('answer',[(278,0),(284,1),(294,2),(300,3),(306,4),(312,5),(322,6),
               (331,7),(337,8),(342,9),(351,10),(359,11),(364,12)]),
    ('last',[(365,0),(372,1),(381,2),(389,3),(396,4),(408,5),(415,6),
             (424,7),(433,8),(438,9),(451,10),(458,11),(472,12)])],
}
# Weight, knee separation and guitar angle. No lateral translation on planted
# feet. The last gesture uncoils and resolves into stillness before the rain.
ARCS={
 'release':[(5,10,18,18,4),(10,16,22,9,6),(5,-7,29,2,4),(5,-11,30,-6,5),
            (7,4,17,7,7),(5,1,15,1,4),(10,14,17,3,10),(12,17,20,10,12),(6,2,22,6,6)],
 'wide':[(6,2,22,6,6),(5,-4,19,8,5),(8,9,17,6,8),(5,2,15,7,5),(4,-1,23,3,4),
         (10,16,21,8,10),(6,-4,30,4,5),(6,-15,33,-5,7),(7,-16,35,-10,8),
         (12,21,25,6,13),(10,14,17,10,11),(5,-6,23,7,6),(7,-10,25,-5,7),
         (6,4,22,4,6),(5,0,18,8,5)],
 'answer':[(8,12,18,3,12),(12,18,18,9,13),(5,0,15,7,6),(4,-6,16,4,4),
           (7,5,13,4,8),(5,-3,17,7,7),(6,-9,33,-4,7),(5,-12,37,-8,6),
           (5,-18,39,-10,5),(6,-18,39,-9,6),(8,3,28,-3,8),(14,24,24,6,16),(11,16,21,10,12)],
 'last':[(7,10,21,8,6),(6,5,17,6,5),(9,14,22,10,10),(5,1,20,8,4),
         (5,-8,26,-6,4),(4,-7,24,-8,4),(7,2,19,4,7),(11,15,16,9,12),
         (6,5,20,4,6),(6,6,23,3,7),(5,-9,34,-5,6),(5,-12,34,-8,6),(4,-8,32,-6,5)],
}
FRETS={
 'Backline':[(1,22),(15,22),(22,17),(37,17),(43,22),(62,21),(69,15),(82,16),(91,22),(115,22)],
 'Drive':[(1,22),(14,22),(24,18),(34,18),(44,15),(51,15),(58,22),(69,17),(88,17),
          (95,21),(116,20),(181,20),(192,15),(205,16),(217,23),(227,22)],
 'Midnight':[(1,22),(16,22),(22,16),(36,16),(48,18),(65,17),(72,22),(98,22),
             (106,16),(123,16),(142,22),(151,22),(159,15),(169,15),(175,20),(180,20),
             (185,23),(203,23),(211,18),(223,20),(236,20),(249,15),(256,16),(264,23),
             (278,22),(285,15),(295,15),(301,19),(307,22),(317,22),(325,15),
             (347,15),(358,22),(373,21),(379,18),(406,18),(418,23),(436,21),(451,16),(472,16)]
}


def interpolate(t,keys):
    for (i,x),(j,y) in zip(keys,keys[1:]):
        if t<=j:
            return x+(y-x)*(t-i)/(j-i)
    return keys[-1][1]


def gesture(name,f):
    block,keys=next(pair for pair in BLOCKS[name] if pair[1][-1][0]>=f)
    pos=interpolate(f,keys)
    air=0
    if block in MOVES:
        *values,angle,tilt,_=sample(pos,MOVES[block])
        step=Stance(*values)
        if block=='C':
            t=max(0,min(11,f-225))/24
            air=round(4.905*t*(11/24-t)/UNIT)
    else:
        height,lean,angle,tilt,knee=sample(pos,[(i,*v) for i,v in enumerate(ARCS[block])])
        hip=round(-4+2*sin(f*.111))
        lfoot,rfoot=(-19,4) if block in ('answer','last') else (-14,6)
        step=Stance(hip,height,lean,lfoot,0,rfoot,0,round(lfoot*.61+hip*.55),knee)
    return block,step,angle,tilt,air


def wrist(name,f):
    strokes=ATTACKS[name]
    i=bisect_right(strokes,f)-1
    if i<0:
        return -5
    dt=f-strokes[i]
    span=strokes[i+1]-strokes[i] if i+1<len(strokes) else 24
    if dt==0:
        return 0
    far=8 if span>=9 else 5 if span>=6 else 3
    if dt<=2:
        return far if dt==2 or span<6 else far-2
    if dt>=span-2:
        return -far if dt==span-2 else -4
    if span>=12:
        return art.value(dt,[(2,far),(5,3),(span-5,2),(span-2,-far)])
    return round(far*(1-2*(dt-2)/(span-4)))


def exposures(name):
    # Keep the two-frame pixel cadence except where a transient needs the
    # in-between drawing. The pedal insert hides the player's off-camera reset.
    starts=set(range(1,LENGTHS[name]+1,2))
    for t in ATTACKS[name]:
        starts.update([t-1,t,t+1,t+2])
    starts.update(k[0][0] for _,k in BLOCKS[name])
    if name=='Drive':
        starts.difference_update(range(118,182))
    if name=='Midnight':
        starts.update(range(225,243))
    return sorted(t for t in starts if 1<=t<=LENGTHS[name])


def pose(name,f,head=None):
    block,step,angle,tilt,air=gesture(name,f)
    closed={'Backline':[(44,50),(86,91)],'Drive':[(64,83),(188,199)],
            'Midnight':[(46,63),(98,105),(228,239),(322,346),(393,409),(451,471)]}
    lid=max([2 if a<=f<=b else int(f==a-1 or f==b+1) for a,b in closed[name]])
    pick=wrist(name,f)
    fret=art.value(f,FRETS[name])
    costume='suit' if name=='Backline' else 'encore' if name=='Drive' and f<182 else 'leather'
    bend=round(max(-2,min(2,step.lean/7)))
    g=art.play(bend,int(step.sink>6),angle,pick,fret,tilt,lid,int(abs(step.lean)>8 or air>0),
               (bisect_right(ATTACKS[name],f)//2)%3,tilt>=6,costume,step,head=head)
    if air:
        point_toes(g,step,air)
    return g

def clean_tips(rows):
    """Trim detached subpixel glints from the rotating bob, fail on larger gaps."""
    ink={(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c!='.'}
    stack=[(48,67)]
    if stack[0] not in ink:
        stack=[min(ink,key=lambda p:abs(p[0]-48)+abs(p[1]-67))]
    ink.remove(stack[0])
    while stack:
        x,y=stack.pop()
        for i in (x-1,x,x+1):
            for j in (y-1,y,y+1):
                if (i,j) in ink:
                    ink.remove((i,j))
                    stack.append((i,j))
    if len(ink)>4:
        raise ValueError('Unexpected gap in silhouette')
    for x,y in ink:
        rows[y][x]='.'


def sheet(name,path,mask=None):
    """One packed atlas per take. Each 96x144 cell includes a transparent margin."""
    frames=exposures(name)
    cols=16
    n=(len(frames)+cols-1)//cols
    pixels=[['.']*(96*cols) for _ in range(144*n)]
    if mask:
        shades=[row[:] for row in pixels]
    for j,f in enumerate(frames):
        rows=pose(name,f)
        clean_tips(rows)
        assert all(r[0]==r[-1]=='.' for r in rows) and set(rows[0])==set(rows[-1])=={'.'},(name,f)
        x,y=(j%cols)*96,(j//cols)*144
        for k,row in enumerate(rows):
            pixels[y+k][x:x+96]=row
        if mask:
            for k,row in enumerate(mask(rows)):
                shades[y+k][x:x+96]=row
    art.b.png(path/(name+'.png'),pixels)
    if mask:
        art.b.png(path/'Other.png',shades)
    return frames

