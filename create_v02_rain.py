"""DS-002 on the saved C camera. Use a separate project for comparison."""
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from modules import rain_ripples

SOURCE = ROOT / 'marunouchi_v02.blend'
OUTPUT = ROOT / 'marunouchi_v02_rain.blend'
COUNT = 192
REGIONS = [
    dict(name='road', x_min=-5.45, x_max=-1.32, y_min=-3.5, y_max=10, z=0),
    dict(name='near pavement', x_min=-1.04, x_max=4.2, y_min=-3.2, y_max=-.4, z=.14),
    dict(name='shop spill', x_min=.56, x_max=2.84, y_min=-.4, y_max=1.62, z=.14),
    dict(name='kerb', x_min=-1.04, x_max=-.52, y_min=-.4, y_max=2.5, z=.14),
    dict(name='back pavement', x_min=-.52, x_max=.56, y_min=.58, y_max=2.5, z=.14),
]


def build():
    if SOURCE.resolve() == OUTPUT.resolve():
        raise ValueError('Choose a different output project.')
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    static = next(o for o in scene.objects if o.name.startswith('Splashes ') and 'pooled highlights' in o.name)
    static.hide_render = static.hide_viewport = True
    collection = bpy.data.collections.new('10   Rain ripples')
    scene.collection.children.link(collection)
    rain_ripples.EMISSION_STRENGTH = 3.2
    result = rain_ripples.create_rain_ripples(
        collection, REGIONS, count=COUNT, radius_range=(.075,.165),
        lifetime_range=(.32,.72), intensity=.83, frame_start=scene.frame_start,
        frame_end=scene.frame_end, fps=scene.render.fps/scene.render.fps_base)
    scene.render.filepath = '//previews/v02_rain/rain_'
    scene.frame_set(scene.frame_end)
    obj = result['objects'][0].evaluated_get(bpy.context.evaluated_depsgraph_get())
    n = len(obj.data.loop_triangles)
    if not 0 < n <= 10000:
        raise RuntimeError(f'Unexpected geometry budget: {n}')
    print('Ripple triangles:', n, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT), compress=True)


if __name__ == '__main__':
    build()
