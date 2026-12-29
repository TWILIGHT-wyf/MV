"""Blender 5.3.1. Build the new director's pass without touching the approved sets."""
import argparse
import os
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from modules import acting_direction as direction, acting_detail as detail
from modules.acting_common import PREVIEW, WIDTH
import edit_acting as edit

OUT = PREVIEW / 'v2'
MASTER = direction.V2 / 'Parallel_01_09.blend'
STARTS = dict(Tokyo=1, Salary=180, Window=299, Backline=671, Drive=786)


def check_edit():
    bpy.ops.wm.open_mainfile(filepath=str(MASTER))
    s = bpy.context.scene
    strips = s.sequence_editor.strips
    clock = edit.read_cues()
    assert len(bpy.data.scenes)==6 and (s.frame_start,s.frame_end,s.render.fps)==(1,1012,24)
    assert sorted(t['scene_id'] for t in strips if t.type=='TEXT')==list(range(2,10))
    assert sorted(t.scene.name for t in strips if t.type=='SCENE')==sorted(STARTS)
    for t in strips:
        if t.type=='TEXT':
            assert (t['source'], t.text)==clock[t['scene_id']][::2]
            assert t.left_handle==1+edit.index(t['source']) and t.font.packed_file
        elif t.type=='SCENE':
            name=t.scene.name
            assert t.scene.camera and t.scene_input=='CAMERA' and t.scene.library is None
            assert t.left_handle==STARTS[name] and t.right_handle==STARTS[name]+detail.LENGTHS[name]
        else:
            raise ValueError(t.type)
    for image in bpy.data.images:
        if image.source=='FILE' and image.users:
            assert image.packed_file, image.name
    print('Checked master:',s.name,len(strips),'strips',s.frame_end,'frames',flush=True)
    return s


def assemble():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='00  Parallel  /  01-09'
    edit.settings(s,live=True)
    s.render.filepath='//../../../renders/direction/continuous/f'
    seq=s.sequence_editor_create().strips
    cursor=1
    for name,length in detail.LENGTHS.items():
        assert STARTS[name]==cursor
        with bpy.data.libraries.load(str(direction.V2/(name+'.blend')),link=False) as (src,dst):
            assert name in src.scenes
            dst.scenes=[name]
        shot=dst.scenes[0]
        assert shot.frame_start==1 and shot.frame_end==length
        strip=seq.new_scene(name,shot,1,cursor)
        strip.scene_input='CAMERA'
        strip.blend_type='REPLACE'
        strip.use_annotations=False
        cursor+=length
    s.frame_end=cursor-1
    font_path=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/'NotoSerifSC-VF.ttf'
    font=bpy.data.fonts.load(os.environ.get('ACTING_FONT',str(font_path)))
    clock=edit.read_cues()
    assert s.frame_end==edit.index(clock[10][0])
    s.timeline_markers.new('01   /   00:20',frame=1)
    for i in range(2,10):
        stamp,until,words=clock[i]
        assert clock[i+1][0]==until
        start,stop=1+edit.index(stamp),1+edit.index(until)
        s.timeline_markers.new(f'{i:02}   /   {stamp}',frame=start)
        title=edit.subtitle(seq,font,i,start,stop,stamp,words)
        title.color=(2.6,2.28,1.9,1)
    bpy.data.texts.new('Read me').write(
        'B3 V2 · 01–09 · 24 FPS · 960×540 · 无声动作预览 · 原曲 00:20–01:02.16\n'
        '场景菜单切换五个可编辑的镜头组，回到 00 查看剪辑。F12 查看完整灯光。\n'
        '471 橱窗转身，671 排练室，786 演奏，936 踩下开关，977 幻想换装。字幕仅按原曲起点试排。\n')
    s.frame_set(804)
    area=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
    area.type='SEQUENCE_EDITOR'
    area.spaces.active.view_type='SEQUENCER_PREVIEW'
    s.render.sequencer_gl_preview='RENDERED'
    bpy.ops.file.pack_all()
    for font in bpy.data.fonts:
        if font.packed_file:
            font.filepath='//../../../assets/fonts/'+Path(font.filepath).name
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),compress=True,relative_remap=False)
    check_edit()


def preview(span):
    s=check_edit()
    for shot in bpy.data.scenes:
        shot.render.resolution_x=640
        shot.render.resolution_y=360
        shot.eevee.taa_render_samples=2
    for t in s.sequence_editor.strips:
        if t.type=='TEXT':
            t.font_size*=640/WIDTH
    name=MASTER.stem
    if span:
        left,right=span
        if not 1<=left<=right<=s.frame_end:
            raise ValueError(span)
        s.frame_start,s.frame_end=span
        name+=f'_{left:04}_{right:04}'
    OUT.mkdir(exist_ok=True,parents=True)
    edit.movie(s, OUT/(name+'.mp4'))


def wardrobe(frame=9):
    """Three costume tests on the same exposure. Don't write changes back to Drive."""
    bpy.ops.wm.open_mainfile(filepath=str(direction.V2/'Drive.blend'))
    s = bpy.context.scene
    s.frame_set(frame)
    ob, = [o for o in s.objects if o.get('B3') and not o.hide_render]
    node = next(n for n in ob.active_material.node_tree.nodes if n.type=='TEX_IMAGE')
    for style in ('suit','encore','leather'):
        path = detail.OUTPUT / (style+'.png')
        detail.b.drawing_body=False
        detail.b.png(path, detail.drive(frame, style))
        node.image = bpy.data.images.load(str(path))
        sample(s, [frame], ROOT/'renders/direction'/style)


def sample(scene,frames,folder,scale=1.0):
    scene.render.resolution_percentage = round(100*scale)
    for f in frames:
        assert scene.frame_start<=f<=scene.frame_end
        scene.frame_set(f)
        scene.render.filepath = str(folder/f'{f:04}.png')
        if bpy.ops.render.render(write_still=True) != {'FINISHED'}:
            raise RuntimeError(f'Frame {f} failed')


def main():
    p = argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--sets',nargs='+',choices=list(direction.SETTINGS))
    mode.add_argument('--assemble',action='store_true')
    mode.add_argument('--preview',action='store_true')
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--wardrobe',action='store_true')
    p.add_argument('--span',nargs=2,type=int)
    p.add_argument('--reuse-cels',action='store_true')
    p.add_argument('--frames',nargs='+',type=int)
    p.add_argument('--half',action='store_true')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if args.span and not args.preview:
        p.error('--span needs --preview')
    if args.frames and not args.sets:
        p.error('select a set with --sets before sampling frames')
    if args.check:
        return check_edit()
    if args.assemble:
        return assemble()
    if args.preview:
        return preview(args.span)
    if args.wardrobe:
        wardrobe()
        return
    if not args.reuse_cels:
        detail.build()
    for name in args.sets or direction.SETTINGS:
        direction.build(name)
        if args.frames:
            sample(bpy.context.scene, args.frames, ROOT/'renders/acting'/name, .5 if args.half else 1)
    if not args.sets:
        assemble()


if __name__=='__main__':
    main()
