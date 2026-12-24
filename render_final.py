"""Load the saved scene and output PNG frames. See README.md for command lines."""
import argparse
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / 'marunouchi_test.blend'
OUTPUT_DIR = 'renders'
PREVIEW_DIR = 'previews'
BASENAME = 'marunouchi_'
WIDTH, HEIGHT, FPS = 1920, 1080, 24
FIRST, LAST = 1, 120
FINAL_SAMPLES, VOLUME_SAMPLES = 48, 48
SCREEN_REFLECTIONS = True
PNG_DEPTH, PNG_COMPRESSION = '16', 28


def parse_arguments():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='Verify settings without rendering')
    mode.add_argument('--preview', type=int, metavar='FRAME', help='Render one low-cost preview')
    p.add_argument('--start', type=int, default=FIRST)
    p.add_argument('--end', type=int, default=LAST)
    p.add_argument('--overwrite', action='store_true', help='Overwrite existing final frames')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if not FIRST <= args.start <= args.end <= LAST:
        p.error(f'Choose an ordered range inside {FIRST}..{LAST}')
    if args.preview is not None and not FIRST <= args.preview <= LAST:
        p.error(f'Preview must be inside {FIRST}..{LAST}')
    return args


def ensure_eevee(scene):
    for engine in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            scene.render.engine = engine
            return
        except (TypeError, ValueError):
            pass
    raise RuntimeError('This Blender build has no available Eevee render engine.')


def set_if_supported(obj, **settings):
    for name, value in settings.items():
        if hasattr(obj, name):
            setattr(obj, name, value)


def configure_final(sc, args):
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = WIDTH, HEIGHT, 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1.0
    r.fps, r.fps_base = FPS, 1.0
    r.use_border = False
    r.use_overwrite = args.overwrite
    r.use_placeholder = False
    r.use_file_extension = True
    r.use_compositing = True
    r.film_transparent = False
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = PNG_DEPTH
    r.image_settings.compression = PNG_COMPRESSION
    r.filepath = f'//{OUTPUT_DIR}/{BASENAME}'
    sc.frame_start, sc.frame_end, sc.frame_step = args.start, args.end, 1
    ee = sc.eevee
    set_if_supported(ee, taa_render_samples=FINAL_SAMPLES,
                     volumetric_samples=VOLUME_SAMPLES, volumetric_tile_size='4',
                     use_volumetric_shadows=True, volumetric_shadow_samples=8,
                     shadow_resolution_scale=1.0, shadow_ray_count=2, shadow_step_count=6,
                     shadow_pool_size='512', use_raytracing=SCREEN_REFLECTIONS,
                     ray_tracing_method='SCREEN', use_ssr=SCREEN_REFLECTIONS)
    if hasattr(ee, 'ray_tracing_options'):
        set_if_supported(ee.ray_tracing_options, resolution_scale='2',
                         screen_trace_quality=.68, screen_trace_thickness=.12,
                         trace_max_roughness=.52, use_denoise=True)
    # No motion blur or temporal bokeh jitter over the pixel silhouette.
    set_if_supported(r, use_motion_blur=False)


def check_scene(sc):
    r = sc.render
    if not sc.camera or not sc.camera.animation_data:
        raise RuntimeError('Expected the animated camera in marunouchi_test.blend')
    missing = [p for p in bpy.utils.blend_paths(absolute=True, packed=False)
               if p and not Path(p).is_file()]
    if missing:
        raise FileNotFoundError('Missing dependencies: ' + str(missing))
    print(f'{r.engine} | {r.resolution_x}x{r.resolution_y} | {r.fps} fps | '
          f'{r.image_settings.file_format} {r.image_settings.color_depth} bit | '
          f'frames {sc.frame_start}-{sc.frame_end} | samples {sc.eevee.taa_render_samples}')
    print('Output:', r.frame_path(frame=sc.frame_start), '...', r.frame_path(frame=sc.frame_end))
    print('External files missing:',len(missing),flush=True)


def main():
    args = parse_arguments()
    if not PROJECT.is_file():
        raise FileNotFoundError(f'{PROJECT} not found. Run create_scene.py first.')
    bpy.ops.wm.open_mainfile(filepath=str(PROJECT))
    sc = bpy.context.scene
    ensure_eevee(sc)
    if args.preview is not None:
        sc.frame_set(args.preview)
        (ROOT / PREVIEW_DIR).mkdir(exist_ok=True)
        sc.render.filepath = f'//{PREVIEW_DIR}/{BASENAME}{args.preview:04d}.png'
        sc.render.image_settings.file_format = 'PNG'
        sc.render.use_overwrite = True
        result = bpy.ops.render.render(write_still=True)
    else:
        configure_final(sc, args)
        check_scene(sc)
        if args.check:
            print('Check only. No frames rendered.', flush=True)
            return
        (ROOT / OUTPUT_DIR).mkdir(exist_ok=True)
        result = bpy.ops.render.render(animation=True)
    if 'FINISHED' not in result:
        raise RuntimeError(f'Render did not finish: {result}')
    # Do not save here. Keep the portable project on its inexpensive preview settings.


if __name__ == '__main__':
    main()

