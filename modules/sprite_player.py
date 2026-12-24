"""CH-004. Compile a 24 fps cue sheet to native Blender visibility keys."""
import json
from pathlib import Path
import bpy

HEIGHT = 1.73
TIERS = {"normal": 1, "close": 2}


def compile_sheet(scene, manifest, cues):
    """Cues are (absolute first frame, action, facing, loop). Hold last cel otherwise."""
    if manifest["fps"] != 24 or scene.render.fps != 24 or scene.render.fps_base != 1:
        raise ValueError("24 fps required")
    cursor = scene.frame_start
    end = scene.frame_end + 1
    sheet = {}
    if not cues or cues[0][0] != cursor:
        raise ValueError("Start at scene.frame_start")
    for i, (start, action, facing, loop) in enumerate(cues):
        stop = cues[i+1][0] if i+1 < len(cues) else end
        if type(start) != int or not start < stop <= end or type(loop) != bool:
            raise ValueError("Invalid cue at %s" % start)
        clip = manifest["clips"][action + "_" + facing]
        if not clip or any(type(c["frames"]) != int or c["frames"] <= 0 for c in clip):
            raise ValueError("Invalid clip duration")
        while cursor < stop:
            for cel in clip:
                if cursor >= stop:
                    break
                sheet[cursor] = cel["file"]
                cursor += cel["frames"]
            if not loop:
                break
        cursor = stop
    return sheet


def make_plane(scene, parent, image, anchor, scale):
    w, h = image.size
    ax, ay = anchor
    unit = HEIGHT / (132 * scale)
    mesh = bpy.data.meshes.new(image.name)
    uv = [(0,0),(1,0),(1,1),(0,1)]
    mesh.from_pydata([((u*w-ax)*unit,(v*h+ay-h)*unit,0) for u,v in uv], [], [(0,1,2,3)])
    layer = mesh.uv_layers.new()
    for loop, pair in zip(layer.data, uv):
        loop.uv = pair
    obj = bpy.data.objects.new(image.name, mesh)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.visible_shadow = False
    mat = bpy.data.materials.new(image.name)
    mesh.materials.append(mat)
    mat.surface_render_method = 'DITHERED'
    tree = mat.node_tree
    tree.nodes.clear()
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.interpolation = 'Closest'
    tex.extension = 'CLIP'
    emit = tree.nodes.new('ShaderNodeEmission')
    emit.inputs[1].default_value = 1.03
    mix = tree.nodes.new('ShaderNodeMixShader')
    link = tree.links.new
    link(tex.outputs['Color'], emit.inputs[0])
    link(tex.outputs['Alpha'], mix.inputs[0])
    link(tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    link(emit.outputs[0], mix.inputs[2])
    link(mix.outputs[0], tree.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return obj


def build_player(scene, manifest_path, cues, tier="normal", parent=None):
    path = Path(manifest_path).resolve()
    data = json.loads(path.read_text(encoding="utf8"))
    scale = TIERS[tier]
    w, h = data["canvas"]
    ax, ay = data["anchor"]
    if (w,h,ax,ay) != (96*scale,144*scale,48*scale,138*scale):
        raise ValueError("Canvas or foot anchor incompatible with " + tier)
    sheet = compile_sheet(scene, data, cues)
    images = {}
    for name in dict.fromkeys(sheet.values()):
        file = (path.parent / name).resolve()
        if not file.is_relative_to(path.parent) or file.suffix.lower() != ".png":
            raise ValueError(name)
        image = bpy.data.images.load(str(file))
        if tuple(image.size) != (w,h) or image.depth != 32 or set(image.pixels[:][3::4]) != {0.,1.}:
            raise ValueError("Expected binary RGBA sprite: " + name)
        image.pack()
        images[name] = image
    if parent is None:
        if not scene.camera:
            raise ValueError("Camera required")
        parent = bpy.data.objects.new("Hero / feet", None)
        scene.collection.objects.link(parent)
        parent.constraints.new("COPY_ROTATION").target = scene.camera
    planes = {name: make_plane(scene, parent, img, (ax,ay), scale)
              for name, img in images.items()}
    previous = None
    for frame, current in sheet.items():
        if current == previous:
            continue
        changed = planes if previous is None else (previous, current)
        for name in changed:
            obj = planes[name]
            for attr in ("hide_render", "hide_viewport"):
                setattr(obj, attr, name != current)
                obj.keyframe_insert(data_path=attr, frame=frame)
        previous = current
    scene.frame_set(scene.frame_current)
    return parent, planes
