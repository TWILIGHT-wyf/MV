"""CH-005: pose B3 on an integer grid and compile a five-second idle."""
from pathlib import Path
import json
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from assets.characters.hero.b3 import build_cel as art

# Start, inhale, hair lift, tie drift, eyelids (0 open, 1 lowering, 2 shut).
KEYS = [
    (1,0,0,0,0), (10,0,1,0,0), (16,1,1,1,0), (22,1,2,1,0),
    (27,1,2,1,1), (29,1,2,1,2), (32,1,1,1,1), (35,1,1,1,0),
    (42,1,0,1,0), (49,0,0,0,0), (65,0,1,0,0), (70,0,2,1,0),
    (76,0,1,1,0), (82,1,1,0,0), (91,1,0,0,0), (103,0,0,0,0),
    (110,0,1,0,0), (116,0,0,0,0),
]
LENGTH = 120


def pose(base, inhale, wind, tie, lid):
    rows = [r[:] for r in base]
    if lid:
        rows[19][49:54] = 'deeee'
        rows[20][49:54] = '0000i' if lid == 1 else 'eeggg'
        rows[21][49:54] = 'feedi' if lid == 1 else 'i000i'
        rows[20][58:61] = 'eee'
        rows[21][58:61] = '000' if lid == 1 else 'fge'
        rows[22][58:61] = 'ddf' if lid == 1 else 'i00'
    if wind:
        # Two independently timed locks behind the exposed ear.
        for y in range(21,34):
            end = 42 if y < 27 else 43
            shift = 1 + int(wind == 2 and y >= 28)
            rows[y][29:end] = base[y][29+shift:end] + ['0']*shift
        rows[31][34-wind:37-wind] = '000'
        rows[30][33-wind:37-wind] = 'vv00'
        if wind == 2:
            rows[22][32:36] = 'vv00'
            rows[23][31:35] = '...v'
            rows[34][62:66] = 'ss..'
            rows[35][62:66] = '.0s.'
    if tie:
        for y in range(52,67):
            stripe = [x for x in range(51,61) if rows[y][x] in 'ijkl']
            if stripe:
                a,b = min(stripe),max(stripe)
                rows[y][a-1:b+1] = rows[y][a:b+1]+[rows[y][b+1]]
        # A small fold on the free side of the jacket.
        for y in range(75,83):
            rows[y][62:74] = [rows[y][61]] + rows[y][62:73]
    if inhale:
        # Lift head and shoulder together, absorb the change in a jacket fold.
        rows[5:51] = rows[6:52]
    return rows


def main(movie):
    art.drawing_body = True
    art.left_leg()
    art.right_leg()
    art.suit()
    art.satchel()
    art.relax_shoulders()
    art.drawing_body = False
    art.head()
    base = art.grid
    data = json.loads((OUT.parent/'b3/hero.json').read_text())
    clip = []
    poses = {}
    frames = []
    for i, (start,*state) in enumerate(KEYS):
        duration = (KEYS[i+1][0] if i+1<len(KEYS) else LENGTH+1)-start
        rows = pose(base,*state)
        assert rows[83:] == base[83:] and duration > 0
        key = tuple(state)
        if key not in poses:
            name = f'hero_idle_3qR_{len(poses)+1:03}.png'
            poses[key] = name
            art.png(OUT/name,rows)
        clip.append(dict(file=poses[key],frames=duration))
        frames.extend([rows]*duration)
    assert len(frames)==LENGTH and frames[0]==frames[-1]==base
    data['clips'] = {'idle_3qR':clip}
    (OUT/'hero.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    preview = ROOT/'previews/ch005'
    preview.mkdir(parents=True,exist_ok=True)
    strip = [sum((frames[f][y][23:75] for f in (0,26,28,34)),[])
             for y in range(2,46)]
    art.png(preview/'blink.png',strip,5,'35465a')
    if movie:
        colors = {k:bytes.fromhex(v) for k,v in art.PAL.items()}
        colors['.'] = bytes.fromhex('35465a')
        raw = b''.join(colors[c] for frame in frames for row in frame for c in row)
        subprocess.run(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt',
                        'rgb24','-s','96x144','-framerate','24','-i','-','-vf',
                        'scale=576:864:flags=neighbor','-c:v','libx264','-threads','2',
                        '-crf','12','-pix_fmt','yuv420p','-movflags','+faststart',
                        str(preview/'idle.mp4')],input=raw,check=True)
    print(len(poses), 'unique cels,',len(frames),'frames')


if __name__ == '__main__':
    main('--movie' in sys.argv)
