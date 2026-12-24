"""Read the C/rain stage and save a separate CX-005 project."""
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import create_scene as kit
from modules.hero_idle import apply

if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'marunouchi_v02_rain.blend'))
    scene = kit.scene = bpy.context.scene
    kit.groups.clear()
    apply(kit,scene)
    scene.render.filepath = '//previews/idle/idle_'
    scene.frame_set(120)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'marunouchi_idle.blend'),compress=True)
