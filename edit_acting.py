"""Blender 5.3 VSE. Save live scenes. Optionally encode from the verified PNG caches."""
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
MASTER = SHOTS/'Parallel.blend'
MOVIE = PREVIEW/'Parallel.mp4'
CUTS = [('A_salary',[2]),('B_window',[3,4,5]),('C_drive',[8,9])]
POSTERS = [27,49,185,305,345,395,453,586,639]


def read_cues():
    raw = (ROOT/'AGENTS.md').read_text(encoding='utf8')
    lines = re.findall(r'^\| (\d\d) [^|]+\| ([0-9:.]+)–([0-9:.]+) \| 「([^」]+)」',raw,re.M)
    return {int(i):(start,end,words) for i,start,end,words in lines}


def index(stamp):
    m,s = stamp.split(':')
    return round((int(m)*60+Decimal(s)-20)*FPS)


def settings(scene):
    scene.render.fps = FPS
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT_PX
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.use_sequencer = True
    scene.render.use_compositing = False
    scene.view_settings.view_transform = 'Standard'
    scene.render.filepath = '//../../renders/acting/edit/f'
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
    s.name = '00  Parallel  /  B3'
    settings(s)
    clock = read_cues()
    assert sorted(clock)==list(range(2,11))
    text = bpy.data.texts.new('Source  /  lyric in-points')
    text.write(''.join(f'[{stamp}] {words}\n' for stamp,_,words in clock.values()))
    text2 = bpy.data.texts.new('Read me')
    text2.write('角色动作样片 · 24 FPS · 960×540 · 无声\n'
                '依原曲 00:27.47–00:45.54 和 00:52.71–01:02.16 两组画面剪接。\n'
                '第 435 帧从钱包跳切至演奏。歌词仅按起点试排，显示长度不代表演唱时长。\n'
                '在上方场景菜单切换 A、B、C，回到 00 查看剪辑。F12 查看完整灯光。\n')
    seq = s.sequence_editor_create().strips
    font = bpy.data.fonts.load(str(Path(os.environ['WINDIR'])/'Fonts'/'NotoSerifSC-VF.ttf'))
    cursor = 1
    for name,ids in CUTS:
        left = cursor
        for i in ids:
            stamp,until,words = clock[i]
            n = index(until)-index(stamp)
            s.timeline_markers.new(f'{i:02}   /   {stamp}',frame=cursor)
            subtitle(seq,font,i,cursor,cursor+n,stamp,words)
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
    assert s.frame_end==661
    s.frame_set(27)
    return s


def save_edit():
    s = create(True)
    # Live camera strips and original editable TEXT. No baked proxy or Python at playback.
    area = max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
    area.type = 'SEQUENCE_EDITOR'
    area.spaces.active.view_type = 'SEQUENCER_PREVIEW'
    s.render.sequencer_gl_preview = 'RENDERED'
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(MASTER))
    s = bpy.context.scene
    assert len(bpy.data.scenes)==4
    strips = s.sequence_editor.strips
    assert [(t.left_handle,t.right_handle) for t in sorted(
        [t for t in strips if t.type=='SCENE'],key=lambda t:t.left_handle)]==[(1,120),(120,435),(435,662)]
    clock = read_cues()
    for t in strips:
        if t.type=='TEXT':
            assert (t['source'],t.text)==clock[t['scene_id']][::2]
    print('Reopened',s.name,len(strips),'strips',s.frame_end,'frames',flush=True)


def encode():
    s = create(False)
    PREVIEW.mkdir(exist_ok=True,parents=True)
    if '--frames' in sys.argv:
        for i in POSTERS:
            s.frame_set(i)
            s.render.filepath = str(PREVIEW/f'parallel_{i:04d}.png')
            bpy.ops.render.render(write_still=True)
    if '--movie' in sys.argv:
        s.render.image_settings.media_type = 'VIDEO'
        s.render.image_settings.color_mode = 'RGB'
        codec = s.render.ffmpeg
        codec.format = 'MPEG4'
        codec.codec = 'H264'
        codec.constant_rate_factor = 'PERC_LOSSLESS'
        codec.ffmpeg_preset = 'GOOD'
        codec.audio_codec = 'NONE'
        s.render.filepath = str(MOVIE)
        assert bpy.ops.render.render(animation=True)=={'FINISHED'}
        assert MOVIE.is_file()


if __name__=='__main__':
    if '--frames' in sys.argv or '--movie' in sys.argv:
        encode()
    else:
        save_edit()

