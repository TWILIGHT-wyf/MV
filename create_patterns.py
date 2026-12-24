"""Build DS-003 patterns on the saved CX-006 shot."""
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from modules.pixel_surface import apply
from modules.pixel_patterns import generate_pattern

if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'marunouchi_light.blend'))
    scene = bpy.context.scene
    apply(scene, pattern=generate_pattern, metal=True)
    scene.render.filepath = '//previews/patterns/patterns_'
    scene.frame_set(120)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'marunouchi_patterns.blend'), compress=True)
