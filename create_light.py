"""Build a separate CX-006 stage from the saved idle setup."""
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import create_scene as kit
from modules.lighting import apply

if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'marunouchi_idle.blend'))
    scene = kit.scene = bpy.context.scene
    kit.groups.clear()
    apply(scene,kit)
    scene.render.filepath = '//previews/lighting/light_'
    scene.frame_set(120)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'marunouchi_light.blend'),compress=True)
