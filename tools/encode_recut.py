"""Run after revise_mv.py crowd and music. Reuse unchanged H.264 and AAC packets."""
import argparse
import json
import subprocess

from encode_mv import MOVIE as BASE, ROOT, probe, verify

CACHE = ROOT / 'renders/cut02'
MOVIE = ROOT / 'output/Parallel_01_10_cut02_640x360.mp4'
CROWD = CACHE / 'crowd.mp4'
MUSIC = CACHE / 'performance.mp4'
# Zero-based ranges, end excluded. The two re-entry points must be keyframes.
SECTIONS = [(BASE, 0, 298), (CROWD, 0, 172), (BASE, 470, 670),
            (MUSIC, 0, 814), (BASE, 1484, 1560)]


def packets(path, stream):
    raw = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', stream, '-show_packets',
        '-show_entries', 'packet=pts,flags,data_hash', '-show_data_hash', 'sha256',
        '-of', 'json', str(path)])
    return json.loads(raw)['packets']


def compare(movie, expected, base=BASE):
    verify(movie)
    for path in [base, movie]:
        sound, = [t for t in probe(path) if t['codec_type'] == 'audio']
        assert sound['start_pts'] == 0 and sound['time_base'] == '1/44100'
    assert packets(base, 'a:0') == packets(movie, 'a:0'), 'AAC or its timing changed'
    assert [p['data_hash'] for p in packets(movie, 'v:0')] == expected, 'Wrong picture order'
    print('All video packets match the source ranges. Audio packets and PTS unchanged.')


def join(check_only, sections=SECTIONS, base=BASE, movie=MOVIE, cache=CACHE):
    sources = {}
    headers = set()
    counts = {path: end for path, start, end in sections if path != base}
    counts[base] = 1560
    for path, count in counts.items():
        v, = [t for t in probe(path) if t['codec_type'] == 'video']
        assert v['codec_name'] == 'h264' and v['has_b_frames'] == 0
        assert v['r_frame_rate'] == '24/1' and v['start_pts'] == 0
        headers.add((v['extradata_hash'], v['time_base'], v['pix_fmt'], v['color_space']))
        sources[path] = packets(path, 'v:0')
        assert len(sources[path]) == count, path
    assert len(headers) == 1, 'Render all clips using the same Blender preview preset.'
    expected = []
    lines = ['ffconcat version 1.0']
    for path, start, end in sections:
        assert 'K' in sources[path][start]['flags'], (path, start)
        expected.extend(p['data_hash'] for p in sources[path][start:end])
        # Seek just before the keyframe to avoid rounding fractional seconds up.
        name = 'base.mp4' if path == base else path.name
        lines.extend([f"file '{name}'", f'inpoint {max(0,start/24-.00001):.6f}',
                      f'outpoint {end/24-.00001:.6f}', f'duration {(end-start)/24:.6f}'])
    if check_only:
        compare(movie, expected, base)
        return
    playlist = cache / 'picture.ffconcat'
    playlist.write_text('\n'.join(lines)+'\n', encoding='utf8')
    ff = ['ffmpeg', '-v', 'error', '-y']
    subprocess.run(ff + ['-i', str(base), '-map', '0:v', '-c:v', 'copy',
                         str(cache/'base.mp4')], check=True)
    temp = cache / 'verified.mp4'
    subprocess.run(ff + ['-f', 'concat', '-auto_convert', '0', '-i', str(playlist),
                         '-i', str(base), '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy',
                         '-map_metadata', '-1', '-movflags', '+faststart', str(temp)], check=True)
    compare(temp, expected, base)
    temp.replace(movie)
    print(movie)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    join(parser.parse_args().check)

