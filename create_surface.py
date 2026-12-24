"""Build CX-007 material swatches on the saved CX-006 shot."""
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from modules.pixel_surface import apply

if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'marunouchi_light.blend'))
    scene = bpy.context.scene
    apply(scene)
    scene.render.filepath = '//previews/surface/surface_'
    scene.frame_set(120)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'marunouchi_surface.blend'), compress=True)
