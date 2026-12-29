"""Build the 65 second picture edit on a copy of the V2 master (Blender 5.3)."""
import argparse
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from modules import acting_finale as end
import direct_acting as v2
import edit_acting as edit

MASTER=end.DEST/'Parallel_01_10.blend'
TRACK=end.CACHE/'excerpt.wav'
PREVIEW=end.CACHE/'end.mp4'
FINAL=1560


def scenes(samples=False):
    end.stage()
    if samples:
        v2.sample(bpy.context.scene,[1,40,48,69,118,135,168,190,208,235,269,293,339,366,403,433,465],
                  end.CACHE/'Midnight',.6)
    end.street()
    if samples:
        v2.sample(bpy.context.scene,[1,48,76],end.CACHE/'Return',.6)


def check():
    bpy.ops.wm.open_mainfile(filepath=str(MASTER))
    s=bpy.context.scene
    assert (s.frame_start,s.frame_end,s.render.fps,s.render.fps_base)==(1,FINAL,24,1)
    strips=s.sequence_editor.strips
    shots=sorted((t.left_handle,t.right_handle,t.scene.name) for t in strips if t.type=='SCENE')
    assert shots==[(1,180,'Tokyo'),(180,299,'Salary'),(299,671,'Window'),
                   (671,786,'Backline'),(786,1013,'Drive'),(1013,1485,'Midnight'),
                   (1485,1561,'Return')],shots
    snd,=[t for t in strips if t.type=='SOUND']
    assert snd.left_handle==1 and snd.right_handle==1561 and snd.sound.packed_file
    cues=edit.read_cues()
    texts=[t for t in strips if t.type=='TEXT']
    assert sorted(t['scene_id'] for t in texts)==list(range(2,11))
    for t in texts:
        stamp,_,words=cues[t['scene_id']]
        assert (t['source'],t.left_handle,t.text)==(stamp,1+edit.index(stamp),words)
        assert t.font.packed_file
    assert not bpy.data.libraries
    for img in bpy.data.images:
        if img.users and img.source=='FILE':
            assert img.packed_file,img.name
    print('Verified',s.name,shots,'9 text cues and 65 seconds of packed audio',flush=True)
    return s


def assemble():
    if not TRACK.is_file():
        raise FileNotFoundError(TRACK)
    s=v2.check_edit()
    s.name='00  Parallel  /  01-10'
    s.render.filepath='//../../../renders/cut01/master/f'
    s.frame_end=FINAL
    seq=s.sequence_editor.strips
    left=1013
    for name in ['Midnight','Return']:
        with bpy.data.libraries.load(str(end.DEST/(name+'.blend')),link=False) as (_,dst):
            dst.scenes=[name]
        strip=seq.new_scene(name,dst.scenes[0],1,left)
        strip.scene_input='CAMERA'
        strip.use_annotations=False
        strip.blend_type='REPLACE'
        left=strip.right_handle
    assert left==1561
    stamp,until,words=edit.read_cues()[10]
    assert 1+edit.index(stamp)==1013 and edit.index(until)==FINAL
    font=next(t.font for t in seq if t.type=='TEXT')
    title=edit.subtitle(seq,font,10,1013,1561,stamp,words)
    title.color=(2.6,2.28,1.9,1)
    s.timeline_markers.new('10   /   '+stamp,frame=1013)
    s.timeline_markers.new('Rain  /  Reprise',frame=1485)
    black=seq.new_effect('Blackout','COLOR',4,1532,length=29)
    black.color=(0,0,0)
    black.blend_type='ALPHA_OVER'
    for f,k in [(1532,0),(1557,1),(1560,1)]:
        edit.key(black,f,blend_alpha=k)
    seq.new_sound('Original / 00:20 - 01:25',str(TRACK),2,1)
    s.frame_set(1130)
    bpy.data.texts['Read me'].clear()
    bpy.data.texts['Read me'].write(
        '完整粗剪 01–10 · 1,560 帧 · 24 FPS · 原曲 00:20–01:25\n'
        '场景菜单选择独立镜头，回到 00 查看剪辑。音轨、字体和透明精灵均已打包。\n'
        '786 舞台，936 效果器，1013 幻象，1485 返回橱窗，1532 淡出。\n')
    bpy.ops.file.pack_all()
    for sound in bpy.data.sounds:
        if sound.packed_file:
            sound.filepath='//../../../renders/cut01/excerpt.wav'
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),compress=True,relative_remap=False)
    check()


def preview(stills=False):
    s=check()
    for shot in bpy.data.scenes:
        shot.render.resolution_x=640
        shot.render.resolution_y=360
        shot.eevee.taa_render_samples=2
    for t in s.sequence_editor.strips:
        if t.type=='TEXT':
            t.font_size*=640/edit.WIDTH
    s.frame_start=1013
    if stills:
        v2.sample(s,[1013,1082,1146,1270,1484,1485,1546,1560],end.CACHE/'review')
    else:
        edit.movie(s,PREVIEW)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('job',choices=['build','check','assemble','stills','preview','stage'])
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.job=='build':
        scenes()
        assemble()
    elif args.job=='stage':
        end.stage()
        assemble()
    elif args.job=='assemble':
        assemble()
    elif args.job=='check':
        check()
    else:
        preview(args.job=='stills')

