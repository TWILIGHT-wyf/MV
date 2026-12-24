"""Build the C shot from the saved V0.1 set. No render unless requested separately."""
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'marunouchi_test.blend'
OUTPUT = ROOT / 'marunouchi_v02.blend'
sys.path.insert(0, str(ROOT))
import create_scene as kit
from modules.camera_rig import apply_camera
from modules.foreground import add_foreground


def build():
    if SOURCE.resolve() == OUTPUT.resolve():
        raise ValueError('The versioned output must be separate from the original.')
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    scene.name = 'Marunouchi / V0.2 C'
    kit.scene = scene
    kit.groups.clear()
    kit.materials.clear()
    apply_camera(scene)
    add_foreground(kit)
    scene.render.filepath = '//previews/v02/c_'
    scene.frame_set(scene.frame_end)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT), compress=True)


if __name__ == '__main__':
    build()
