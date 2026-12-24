"""Build a separate street proof. Never overwrite the optics baseline."""
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from modules.sprite_player import build_player, HEIGHT

bpy.ops.wm.open_mainfile(filepath=str(ROOT / "marunouchi_optics.blend"))
s = bpy.context.scene
old = s.objects["01   Idle / sprite"]
for obj in [old, *old.children_recursive, s.objects["Broken shoe reflections"]]:
    obj.animation_data_clear()
    obj.hide_render = obj.hide_viewport = True
for index, x in ((2,-13.5),(3,15.5)):
    contact = s.objects["Contact " + str(index)]
    contact.location.x = HEIGHT*x/132
    contact.scale.x = .20
build_player(s, ROOT / "assets/characters/hero/b3/hero.json",
             [(1,"stand","3qR",False)], parent=old.parent)
s.frame_set(1)
s.render.filepath = "//previews/ch004/b3_"
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "ch004_player.blend"))
