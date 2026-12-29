"""Blender 5.3 VSE. Build 02–09, preview --bridge, or encode verified PNG caches."""
from decimal import Decimal
from pathlib import Path
import bpy
import sys
import os
import re
import struct
from zlib import crc32

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from modules.acting_common import WIDTH,HEIGHT_PX,SHOTS,PREVIEW,CACHE,key

FPS = 24
MASTER = SHOTS/'Parallel_02_09.blend'
PREVIEW = PREVIEW/'continuous'
MOVIE = PREVIEW/'Parallel_02_09.mp4'
CUTS = [('A_salary',[2]),('B_window',[3,4,5,6]),('B_side',[7]),('C_drive',[8,9])]
POSTERS = [27,49,185,305,345,395,451,472,491,492,520,551,572,606,607,625,758,811]


def read_cues():
    raw = (ROOT/'AGENTS.md').read_text(encoding='utf8')
    lines = re.findall(r'^\| (\d\d) [^|]+\| ([0-9:.]+)–([0-9:.]+) \| 「([^」]+)」',raw,re.M)
    return {int(i):(start,end,words) for i,start,end,words in lines}


def index(stamp):
    m,s = stamp.split(':')
    return round((int(m)*60+Decimal(s)-20)*FPS)


def settings(scene, live):
    scene.render.fps = FPS
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT_PX
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.use_sequencer = True
    scene.render.use_compositing = False
    # Live cameras supply linear light. Cached PNGs already include the shot grade.
    scene.view_settings.view_transform = 'AgX' if live else 'Standard'
    if live:
        scene.view_settings.look = 'AgX - Medium High Contrast'
        scene.view_settings.exposure = .04
    scene.render.filepath = '//../../renders/acting/continuous/f'
    scene.frame_start = 1


def subtitle(seq,font,i,start,stop,stamp,words):
    # The outgoing lyric is a short typographic cue. Its display time isn't
    # a measurement of the end of a sung phrase.
    end = min(start+86,stop-3)
    t = seq.new_effect(f'{stamp}    {words}', 'TEXT',3,start,length=end-start)
    t.font = font
    t.font_size = 27
    t.text = words
    t.color = (1,.958,.856,1)
    t.use_bold = True
    t.use_shadow = True
    t.shadow_color = (.002,.001,.009,.98)
    t.shadow_offset = .082
    t.shadow_blur = .19
    t.use_outline = True
    t.outline_width = .046
    t.outline_color = (.008,.003,.021,.84)
    t['source'] = stamp
    t['scene_id'] = i
    for f,opacity,h in [(start,.32,.073),(start+6,1,.088),(end-8,1,.088),(end-1,0,.094)]:
        key(t,f,blend_alpha=opacity,location=(.5,h))
    return t


def create(live):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.name = '00  Parallel  /  02-09'
    settings(s,live)
    clock = read_cues()
    assert sorted(clock)==list(range(2,11))
    text = bpy.data.texts.new('Source  /  lyric in-points')
    text.write(''.join(f'[{stamp}] {words}\n' for stamp,_,words in clock.values()))
    text2 = bpy.data.texts.new('Read me')
    text2.write('角色动作样片 · 24 FPS · 960×540 · 无声\n'
                '原曲 00:27.47–01:02.16，连续 833 帧。歌词仅按起点试排。\n'
                '435 御茶之水，492 排练室入口，607 演奏，723 效果器。\n'
                '场景菜单可切换四段源镜头，回到 00 查看剪辑。F12 查看完整灯光。\n')
    seq = s.sequence_editor_create().strips
    font_path = Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/'NotoSerifSC-VF.ttf'
    font = bpy.data.fonts.load(os.environ.get('ACTING_FONT',str(font_path)))
    cursor = 1
    for name,ids in CUTS:
        left = cursor
        for i in ids:
            stamp,until,words = clock[i]
            n = index(until)-index(stamp)
            s.timeline_markers.new(f'{i:02}   /   {stamp}',frame=cursor)
            title = subtitle(seq,font,i,cursor,cursor+n,stamp,words)
            if live:
                title.color = (2.6,2.28,1.9,1)
            cursor += n
        if live:
            with bpy.data.libraries.load(str(SHOTS/(name+'.blend')),link=False) as (src,dst):
                assert name in src.scenes
                dst.scenes = [name]
            shot = dst.scenes[0]
            assert shot.frame_start==1 and shot.frame_end==cursor-left
            strip = seq.new_scene(name,shot,1,left)
            strip.scene_input = 'CAMERA'
            strip.use_annotations = False
        else:
            folder = CACHE/name
            files = [folder/f'f{i:04d}.png' for i in range(1,cursor-left+1)]
            for path in files:
                data = path.read_bytes()
                assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[-8:-4]==b'IEND',path
                assert struct.unpack_from('>2I',data,16)==(WIDTH,HEIGHT_PX)
                pos = 8
                while pos<len(data):
                    size, = struct.unpack_from('>I',data,pos)
                    assert crc32(data[pos+4:pos+8+size]) == struct.unpack_from('>I',data,pos+8+size)[0],path
                    pos += 12+size
            strip = seq.new_image(name,str(files[0]),1,left)
            for path in files[1:]:
                strip.elements.append(path.name)
            strip.duration = len(files)
        assert strip.left_handle==left and strip.right_handle==cursor,(name,strip.right_handle,cursor)
        strip.blend_type = 'REPLACE'
        for f,a in ((left,1 if left!=1 else .37),(left+6,1),
                    (cursor-11,1),(cursor-1,0 if ids[-1]==9 else 1)):
            key(strip,f,blend_alpha=a)
    s.frame_end = cursor-1
    assert s.frame_end==833
    s.frame_set(520)
    return s


def save_edit():
    s = create(True)
    # Live camera strips and original editable TEXT. No baked proxy or Python at playback.
    area = max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
    area.type = 'SEQUENCE_EDITOR'
    area.spaces.active.view_type = 'SEQUENCER_PREVIEW'
    s.render.sequencer_gl_preview = 'RENDERED'
    bpy.ops.file.pack_all()
    for font in bpy.data.fonts:
        if font.packed_file:
            font.filepath = '//../../assets/fonts/'+Path(font.filepath).name
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(MASTER))
    s = bpy.context.scene
    assert len(bpy.data.scenes)==5
    strips = s.sequence_editor.strips
    assert [(t.left_handle,t.right_handle) for t in sorted(
        [t for t in strips if t.type=='SCENE'],key=lambda t:t.left_handle)]==[
            (1,120),(120,492),(492,607),(607,834)]
    clock = read_cues()
    assert sorted(t['scene_id'] for t in strips if t.type=='TEXT')==list(range(2,10))
    for t in strips:
        if t.type=='TEXT':
            assert (t['source'],t.text)==clock[t['scene_id']][::2]
            assert t.left_handle==1+index(t['source'])-index(clock[2][0])
            assert t.font.packed_file
    print('Reopened',s.name,len(strips),'strips',s.frame_end,'frames',flush=True)


def movie(s, path):
    s.render.image_settings.media_type = 'VIDEO'
    s.render.image_settings.color_mode = 'RGB'
    codec = s.render.ffmpeg
    codec.format = 'MPEG4'
    codec.codec = 'H264'
    codec.constant_rate_factor = 'PERC_LOSSLESS'
    codec.ffmpeg_preset = 'GOOD'
    codec.audio_codec = 'NONE'
    s.render.filepath = str(path)
    assert bpy.ops.render.render(animation=True)=={'FINISHED'}
    assert path.is_file()


def bridge():
    # Only adjust the preview session. Leave the editable scenes at 960x540.
    bpy.ops.wm.open_mainfile(filepath=str(MASTER))
    s = bpy.context.scene
    assert s.frame_end == 833
    for shot in bpy.data.scenes:
        shot.render.resolution_x = 640
        shot.render.resolution_y = 360
        shot.eevee.taa_render_samples = 2
    for t in s.sequence_editor.strips:
        if t.type == 'TEXT':
            t.font_size *= 640 / WIDTH
    s.frame_start, s.frame_end = 427, 618
    PREVIEW.mkdir(exist_ok=True,parents=True)
    movie(s, PREVIEW/'bridge.mp4')


def encode():
    s = create(False)
    PREVIEW.mkdir(exist_ok=True,parents=True)
    if '--frames' in sys.argv:
        for i in POSTERS:
            s.frame_set(i)
            s.render.filepath = str(PREVIEW/f'parallel_{i:04d}.png')
            bpy.ops.render.render(write_still=True)
    if '--movie' in sys.argv:
        movie(s, MOVIE)


if __name__=='__main__':
    if '--bridge' in sys.argv:
        bridge()
    elif '--frames' in sys.argv or '--movie' in sys.argv:
        encode()
    else:
        save_edit()

