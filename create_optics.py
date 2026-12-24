"""Create a separate CX-008 project without touching the saved material study."""
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from modules.optics import apply

if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'marunouchi_patterns.blend'))
    scene = bpy.context.scene
    apply(scene)
    scene.render.filepath = '//previews/optics/optics_'
    scene.frame_set(120)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'marunouchi_optics.blend'), compress=True)
