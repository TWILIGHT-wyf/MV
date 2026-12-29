"""Run with regular Python after render.py. No inputs outside the project except fonts."""
from pathlib import Path
import os
import subprocess
from moves import COUNT, ROOT

HERE=Path(__file__).resolve().parent
CACHE=ROOT/'renders/acting_choices'
FONT=Path(os.environ.get('ACTING_FONT', 'C:/Windows/Fonts/msyhbd.ttc'))
LABELS=[('A','侧摆轻扫','82D5EB'),('B','仰身挑琴','FFCB86'),('C','跃起重扫','FF798C')]


def layout():
    face=FONT.resolve().as_posix().replace(':',r'\:')
    filters=['[0:v][1:v][2:v]hstack=inputs=3','pad=1152:524:0:60:color=0x0f0e1b']
    for index,(code,label,tint) in enumerate(LABELS):
        x=384*index
        if index:
            filters.append(f'drawbox=x={x-2}:y=0:w=4:h=ih:color=0x0f0e1b:t=fill')
        filters.extend([
            f'drawbox=x={x+123}:y=16:w=28:h=28:color=0x{tint}:t=fill',
            f"drawtext=fontfile='{face}':text={code}:fontsize=18:fontcolor=0x11111E:x={x+137}-tw/2:y=30-th/2",
            f"drawtext=fontfile='{face}':text={label}:fontsize=22:fontcolor=0xFFF2DF:x={x+164}:y=30-th/2",
        ])
    return ','.join(filters)


def run(still=None):
    cmd=['ffmpeg','-y','-v','error','-filter_complex_threads','2']
    for name,_,_ in LABELS:
        directory=CACHE/name
        if still is not None:
            cmd+=['-i',str(directory/f'{still:03}.png')]
        else:
            for i in range(COUNT):
                if not (directory/f'{i:03}.png').is_file():
                    raise FileNotFoundError((name,i))
            cmd+=['-framerate','12','-i',str(directory/'%03d.png')]
    cmd+=['-filter_complex',layout(),'-an']
    if still is not None:
        cmd+=['-frames:v','1',str(HERE/'choices.png')]
    else:
        cmd+=['-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p','-threads','3',
              '-r','24','-frames:v',str(COUNT*2),'-movflags','+faststart',str(HERE/'choices.mp4')]
    subprocess.run(cmd,check=True)


if __name__=='__main__':
    run(28)
    run()
