"""Run in Blender background mode with --factory-startup."""
from pathlib import Path
import json
import sys
import tempfile
import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from modules.sprite_player import build_player
from assets.characters.hero.b3.build_cel import png


def verify():
    scene = bpy.context.scene
    expected = "aabbbaacdddd"
    for frame in [12,3,1,8,7,9,2,6,4,10,5,11,1]:
        scene.frame_set(frame)
        for tier in ("normal", "close"):
            objects = [o for o in scene.objects if o.get("tier") == tier]
            for attr in ("hide_render","hide_viewport"):
                assert [o["cel"] for o in objects if not getattr(o,attr)] == [expected[frame-1]], frame
            for obj in objects:
                tex = next(n for n in obj.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE")
                assert tex.image.packed_file and tex.interpolation == "Closest"
                assert abs(obj.data.vertices[0].co.y + 6*1.73/132) < 1e-6


with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    scene = bpy.context.scene
    scene.frame_end = 12
    scene.render.fps = 24
    for tier, k in (("normal",1),("close",2)):
        for key, color in zip("abcd","glvw"):
            rows = [list("."*96) for _ in range(144)]
            rows[137][48] = color
            png(folder/(key+".png"),rows,k)
        data = dict(canvas=[96*k,144*k],anchor=[48*k,138*k],fps=24,
                    clips={"step_R":[dict(file="a.png",frames=2),dict(file="b.png",frames=3)],
                           "step_L":[dict(file="c.png",frames=1)],
                           "stop_L":[dict(file="d.png",frames=1)]})
        path = folder/"hero.json"
        path.write_text(json.dumps(data))
        _, planes = build_player(scene,path,[(1,"step","R",True),(8,"step","L",True),
                                             (9,"stop","L",False)],tier)
        for name, obj in planes.items():
            obj["tier"], obj["cel"] = tier, name[0]
    verify()
    saved = str(folder/"check.blend")
    bpy.ops.wm.save_as_mainfile(filepath=saved)
    for file in folder.glob("*.png"):
        file.unlink()
    bpy.ops.wm.open_mainfile(filepath=saved)
    verify()
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"ch004_player.blend"))
    hero = bpy.context.scene.objects["hero_stand_3qR_001.png"]
    assert not hero.hide_render and hero.parent.constraints[0].target == bpy.context.scene.camera
    print("CH-004 PASS")
