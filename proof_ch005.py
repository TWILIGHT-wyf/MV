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
build_player(s, ROOT / "assets/characters/hero/idle/hero.json",
             [(1,"idle","3qR",True)], parent=old.parent)
s.frame_set(1)
s.render.filepath = "//previews/ch005/street_"
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "ch005_idle.blend"))

# Read back the packed project, including the first and last frame boundary.
import json
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "ch005_idle.blend"))
scene = bpy.context.scene
clip = json.loads((ROOT / "assets/characters/hero/idle/hero.json").read_text())["clips"]["idle_3qR"]
expected = [c["file"] for c in clip for _ in range(c["frames"])]
assert len(expected) == scene.frame_end == 120
planes = [o for o in scene.objects if o.name.startswith("hero_idle_")]
assert len(planes) == len(set(expected))
for frame in [*range(1,121),1,30,29,120,1]:
    scene.frame_set(frame)
    for attr in ("hide_render", "hide_viewport"):
        assert [o.name for o in planes if not getattr(o,attr)] == [expected[frame-1]], frame
print("CH-005 PASS", flush=True)
