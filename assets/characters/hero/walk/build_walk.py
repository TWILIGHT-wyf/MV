"""B3 three-quarter right gait. All distances are native sprite pixels."""
import json
import subprocess
from math import cos, sin, pi
import sys
from pathlib import Path

V2 = '--v2' in sys.argv
OUT = Path(__file__).resolve().parent
if V2:
    OUT = OUT.parent/'walk_v2'
    OUT.mkdir(exist_ok=True)
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from assets.characters.hero.b3 import build_cel as a
from assets.characters.hero.idle.build_idle import pose


# Each row is one exposure of two film frames. Swing foot, lift, knee lead,
# downward body displacement and delayed shoulder bag offset.
STEP = [(-16,0,3,1,0),(-19,2,5,2,-1),(-18,5,8,1,-2),
        (-12,7,10,0,-2),(-4,7,11,-1,-1),(5,5,9,-1,0),
        (13,3,6,0,1),(17,1,3,1,1)]
STOP = [(-16,0,1,0),(-17,2,2,-1),(-16,3,2,-2),(-14,2,1,-1),
        (-13,1,0,1),(-13,0,0,2),(-13,0,0,1),(-13,0,0,0)]


def leg(near, foot, lift, bend, drop, turn=0):
    # Draw articulated thigh and shin with a knee fold and a separate loafer.
    hip = -1 if near else 11
    ankle = foot - 3 + turn
    knee = round((hip+ankle)*.5) + bend
    top, joint, cuff = 63+drop, 94+drop-lift//2, 123-lift
    a.shape('0',hip-8,top,hip+9,top,knee+7,joint,ankle+6,cuff,
            ankle-7,cuff,ankle-7,cuff-6,knee-7,joint)
    a.shape('1',hip-7,top+1,hip+7,top+1,knee+6,joint,ankle+5,cuff-2,
            ankle-6,cuff-1,knee-6,joint)
    a.shape('2' if near else '6',hip-6,top+6,hip,top+8,knee-2,joint-3,
            knee+2,joint-6,knee-4,joint+3,ankle-4,cuff-5,knee-6,joint)
    a.line('3',(knee-5,joint+2),(knee-2,joint-1),(knee+2,joint-2))
    a.line('0',(knee+6,joint-2),(knee+3,joint+2),(knee+5,joint+1))
    a.line('3',(ankle-6,cuff-4),(ankle,cuff-7),(ankle+3,cuff-7))
    a.line('2',(ankle-5,cuff-2),(ankle+1,cuff-5))
    if near:
        a.line('v',(knee-7,joint+1),(ankle-7,cuff-7))
    else:
        a.line('r',(knee+7,joint),(ankle+6,cuff-7))
    y = 131-lift
    l,r = foot-9,foot+9
    a.shape('0',ankle-5,cuff-1,ankle+5,cuff-1,ankle+5,y-6,
            r-1,y-3,r,y,l,y,l,y-3,ankle-5,y-6)
    a.shape('2',ankle-4,cuff+1,ankle+4,cuff+1,ankle+4,y-5,
            r-2,y-2,l+1,y-2,ankle-4,y-5)
    a.line('4',(ankle-3,y-5),(ankle+1,y-6),(ankle+4,y-5))
    start = l+3 if turn>3 else r-6
    a.line('5' if near else 'm',(start,y-3),(start+3,y-3))
    a.line('1',(l+3,y-1),(r-1,y-1))


def clamp(value):
    return max(0., min(1., value))


def upper_body(grid, drop, phase, strength):
    # Far foot leads at phase zero. The near elbow travels forward, while
    # the pocket-side shoulder recedes. Pelvis and collar are separate pivots.
    angle = phase*pi/8
    twist = cos(angle)*strength
    roll = sin(angle+.55)*strength
    lag = cos(angle-.85)*strength
    lean = strength * 1.7
    a.grid = [['.']*96 for _ in range(144)]
    a.drawing_body = True
    a.suit()
    a.relax_shoulders()
    jacket = a.grid
    for y in range(26,88):
        high = clamp((80-y)/36)
        for x in range(17,81):
            side = max(-1,min(1,(49-x)/15))
            elbow = clamp((y-34)/15)*clamp((75-y)/12)
            # Local inverse sampling keeps the lapels and sleeve seams filled.
            dx = high*(lean+1.45*twist) + (1.1+1.5*side)*elbow*twist
            dx += clamp((y-64)/12)*(-twist)
            dy = -side*high*1.85*roll+elbow*side*lag
            c = jacket[y-round(dy)][x-round(dx)]
            if c != '.':
                grid[y+drop][x] = c
    a.grid = [['.']*96 for _ in range(144)]
    a.drawing_body = False
    a.head()
    head = pose(a.grid,0,int(strength>.4 and phase%8 in (1,2,3,4)),0,0)
    # Stabilise gaze while the weight settles into each foot.
    hx = round(lean+lag)
    hy = round(drop*.55+strength*.6)
    for y,row in enumerate(head[:42]):
        for x,c in enumerate(row):
            if c != '.':
                grid[y+hy][x+hx] = c
    a.grid = [['.']*96 for _ in range(144)]
    a.drawing_body = True
    a.satchel()
    for y,row in enumerate(a.grid):
        dx = round(2.5*lag+1.1*twist+(y-77)*.09*roll)
        dy = round(drop*.7+1.4*roll)
        for x,c in enumerate(row):
            if c != '.':
                grid[y+dy][x+dx] = c
    return grid


def draw(feet, drop, bag, turn=0, phase=0, strength=1, revision=V2):
    a.grid = [['.']*96 for _ in range(144)]
    a.drawing_body = False
    # B3 head uses a two-pixel local offset. Compensate for it on both legs.
    for near in (False,True):
        x,lift,bend = feet[near]
        leg(near,x-2,lift,bend,drop,turn if near else 0)
    grid = a.grid
    if revision:
        return upper_body(grid,drop,phase,strength)
    for draw_part in (a.suit,a.head,a.satchel):
        a.grid = [['.']*96 for _ in range(144)]
        a.drawing_body = draw_part != a.head
        draw_part()
        if draw_part == a.suit:
            a.relax_shoulders()
        for y,row in enumerate(a.grid):
            for x,c in enumerate(row):
                if c != '.':
                    dx = bag if draw_part == a.satchel else 0
                    grid[y+drop][x+dx] = c
    if bag < 0:
        # Work in head-local rows so the fringe follows the vertical bounce.
        layer = grid[5+drop:45+drop]
        grid[5+drop:45+drop] = pose([[]]*5+layer,0,1,0,0)[5:]
    return grid


def compare(preview, samples):
    # Same stride and foot placement, two different arm and shoulder performances.
    colors = {k:bytes.fromhex(v) for k,v in a.PAL.items()}
    colors['.'] = bytes.fromhex('35465a')
    frames = []
    for i,rows in enumerate(samples[:16]):
        swing,lift,bend,drop,bag = STEP[i%8]
        feet = [(16-4*(i%8),0,1),(swing,lift,bend)]
        if i>=8:
            feet.reverse()
        old = draw(feet,drop,bag,revision=False)
        assert old[96:] == rows[96:]
        frames.append(b''.join(colors[c] for y in range(144)
                               for c in old[y]+['1']*2+rows[y]))
    raw = b''.join(frame*2 for frame in frames)*4
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt',
                    'rgb24','-s','194x144','-framerate','24','-i','-','-vf',
                    'scale=970:720:flags=neighbor','-c:v','libx264','-threads','2',
                    '-crf','12','-pix_fmt','yuv420p','-movflags','+faststart',
                    str(preview/'compare.mp4')],input=raw,check=True)


def main():
    data = json.loads((OUT.parent/'b3/hero.json').read_text())
    data['clips'] = {}
    samples = []
    motion = []
    def add(action, rows, frames, support, x, advance):
        clip = data['clips'].setdefault(action+'_3qR',[])
        name = f'hero_{action}_3qR_{len(clip)+1:03}.png'
        a.png(OUT/name,rows)
        clip.append(dict(file=name,frames=frames))
        motion.append(dict(file=name,support=support,sole=x,advance=advance))
        assert rows[137][48+x]=='0' and all(set(r)=={'.'} for r in rows[138:])
        samples.append(rows)
    for half in range(2):
        for i,(swing,lift,bend,drop,bag) in enumerate(STEP):
            x = 16-4*i
            feet = [(x,0,1),(swing,lift,bend)]
            if half:
                feet.reverse()
            add('walk',draw(feet,drop,bag,phase=half*8+i),2,half,x,4)
    a.grid = [['.']*96 for _ in range(144)]
    a.drawing_body = True
    a.left_leg()
    a.right_leg()
    a.suit()
    a.satchel()
    a.relax_shoulders()
    a.drawing_body = False
    a.head()
    rest = a.grid
    for i,(x,lift,drop,bag) in enumerate(STOP):
        rows = draw([(16,0,1),(x,lift,2)],drop,bag,min(6,i+1),i,(1,.95,.8,.55,.4,.25,.12,0)[i])
        if i >= 5:
            rows[95:] = rest[95:]
        if i == 6:
            for y in range(83,95):
                rows[y][43:] = rest[y][43:]
        if i == 7:
            rows = rest
        add('stop',rows,2,0,16,0)
    # Bake motion separately to share original CH-005 cels without copying them.
    (OUT/'hero.json').write_text(json.dumps(data,indent=2)+'\n')
    (OUT/'motion.json').write_text(json.dumps(motion,indent=2)+'\n')
    idle = json.loads((OUT.parent/'idle/hero.json').read_text())
    clips = data['clips']
    for cels in clips.values():
        for cel in cels:
            cel['file'] = OUT.name+'/'+cel['file']
    clips['brake_3qR'] = [dict(cel,frames=duration) for cel,duration in
                          zip(clips['walk_3qR'],[2]*13+[3,3,4],strict=True)]
    for name,cels in idle['clips'].items():
        clips[name] = [dict(cel,file='idle/'+cel['file']) for cel in cels]
    (OUT.parent/('locomotion_v2.json' if V2 else 'locomotion.json')).write_text(json.dumps(data,indent=2)+'\n')
    preview = ROOT/'previews/ch006'
    if V2:
        preview = preview/'v2'
    preview.mkdir(parents=True,exist_ok=True)
    if V2 and '--compare' in sys.argv:
        compare(preview,samples)
    sheet = []
    for group in [(0,2,4,6,8,10,12,14),(16,17,18,19,20,21,22,23)]:
        sheet.extend([sum((samples[f][y][12:84] for f in group),[]) for y in range(144)])
    a.png(preview/'poses.png',sheet,2,'35465a')


if __name__ == '__main__':
    main()
