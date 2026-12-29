"""Trim a local recording or join the five previously rendered H.264 video sections."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
TEMP=ROOT/'renders/cut01'
SOUND=TEMP/'excerpt.wav'
MOVIE=ROOT/'output/Parallel_01_10_640x360.mp4'
STEMS=ROOT/'previews/acting/v2'
SEGMENTS=[(STEMS/f'Parallel_01_09_{a:04}_{b:04}.mp4',b-a+1)
          for a,b in [(1,406),(407,526),(527,670),(671,1012)]]+[(TEMP/'end.mp4',548)]


def probe(path):
    cmd=['ffprobe','-v','error','-show_streams','-show_data_hash','sha256','-of','json',str(path)]
    return json.loads(subprocess.check_output(cmd))['streams']


def extract(path):
    TEMP.mkdir(parents=True,exist_ok=True)
    filters=('atrim=start=20:end=85,asetpts=PTS-STARTPTS,'
             'afade=t=in:d=0.012,afade=t=out:st=64.6:d=0.4')
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(path),'-map','0:a:0',
                    '-af',filters,'-c:a','pcm_s24le','-map_metadata','-1',str(SOUND)],check=True)
    audio,=probe(SOUND)
    if Fraction(audio['time_base'])*audio['duration_ts']!=65:
        raise ValueError('Need the full source recording through 01:25.')


def verify(movie):
    tracks=probe(movie)
    video,=[v for v in tracks if v['codec_type']=='video']
    audio,=[v for v in tracks if v['codec_type']=='audio']
    assert audio['codec_name']=='aac' and audio['channels']==2
    assert video['codec_name']=='h264' and (video['width'],video['height'])==(640,360)
    assert all(Fraction(v['time_base'])*v['duration_ts']==65 for v in (audio,video))
    pts=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','frame=pts','-of','json',str(movie)])
    times=[q['pts'] for q in json.loads(pts)['frames']]
    step=Fraction(1,24)/Fraction(video['time_base'])
    assert times==[step*i for i in range(1560)], 'Timeline discontinuity'
    subprocess.run(['ffmpeg','-loglevel','error','-xerror','-threads','2','-i',str(movie),
                    '-map','0:v','-map','0:a','-f','null','-'],check=True)
    print('Decoded 1560 frames at 24 fps, 65.000 s on both tracks:',movie)


def join():
    records=[]
    headers=set()
    for path,frames in SEGMENTS:
        v,=probe(path)
        assert v['codec_name']=='h264' and v['r_frame_rate']=='24/1'
        assert int(v['nb_frames'])==frames and v['start_pts']==0,path
        headers.add((v['extradata_hash'],v['time_base'],v['pix_fmt'],v.get('color_space')))
        rel=path.relative_to(ROOT).as_posix()
        records.append("file '../../"+rel+"'")
    assert len(headers)==1,'Clips must use the same Blender preview preset.'
    playlist=TEMP/'picture.ffconcat'
    playlist.write_text('ffconcat version 1.0\n'+'\n'.join(records)+'\n',encoding='utf8')
    MOVIE.parent.mkdir(parents=True,exist_ok=True)
    temp=TEMP/'audio_check.mp4'
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0',
                    '-i',str(playlist),'-i',str(SOUND),'-map','0:v','-map','1:a',
                    '-c:v','copy','-c:a','aac','-b:a','320k','-movflags','+faststart',
                    '-map_metadata','-1',str(temp)],check=True)
    verify(temp)
    temp.replace(MOVIE)
    print(MOVIE)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--extract',type=Path)
    group.add_argument('--join',action='store_true')
    group.add_argument('--check',action='store_true')
    opts=p.parse_args()
    if opts.extract:
        extract(opts.extract)
    elif opts.join:
        join()
    else:
        verify(MOVIE)
