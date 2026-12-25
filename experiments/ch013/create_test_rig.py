"""CH-013 技术验证用低多边形人偶、8 帧摆动循环与固定正交相机。

运行：
    blender.exe --background --factory-startup --python experiments/ch013/create_test_rig.py

本脚本只创建 experiments/ch013/test_rig.blend，不读取或修改正式角色资源。
角色朝向 -Y；right_front_45 表示相机绕 Z 轴 -45°，即从角色自身右前方观察。
"""

from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view


ROOT = Path(__file__).resolve().parent
RIG_BLEND = ROOT / "test_rig.blend"

ACTION_NAME = "CH013_Swing8_Loop"
COLLECTION_NAME = "CH013_TestRig"
ARMATURE_NAME = "CH013_PuppetRig"
FRAME_START = 1
FRAME_END = 8
FRAMES = tuple(range(FRAME_START, FRAME_END + 1))
FPS = 24
RENDER_THREADS = 3

# 两档共用同一世界取景：高 2.4 m、中心 z=1.1 m；每米像素数分别为 60 / 120。
# 这使 normal 站高 132 px、close 为 264 px，并让世界原点投影到规格锚点。
CAMERA_ORTHO_SCALE = 2.4
CAMERA_TARGET_Z = 1.1
CAMERA_DISTANCE = 9.0
SPECS = {
    "normal": {
        "size": (96, 144),
        "anchor": (48.0, 138.0),
        "pixels_per_meter": 60.0,
        "ortho_scale": CAMERA_ORTHO_SCALE,
    },
    "close": {
        "size": (192, 288),
        "anchor": (96.0, 276.0),
        "pixels_per_meter": 120.0,
        "ortho_scale": CAMERA_ORTHO_SCALE,
    },
}
ANGLES = {
    "front": {"azimuth_deg": 0.0, "camera": "CH013_Cam_front"},
    "right_front_45": {"azimuth_deg": -45.0, "camera": "CH013_Cam_right_front_45"},
}

RENDER_SETTINGS = {
    "engine": "BLENDER_EEVEE",
    "eevee_taa_render_samples": 1,
    "filter_size": 0.01,
    "film_transparent": True,
    "motion_blur": False,
    "dof": False,
    "compositing": False,
    "sequencer": False,
    "view_transform": "Standard",
    "look": "None",
    "exposure": 0.0,
    "gamma": 1.0,
    "fps": FPS,
    "image_format": "PNG",
    "color_mode": "RGBA",
    "color_depth": "8",
    "dither_intensity": 0.0,
    "threads": RENDER_THREADS,
}

# 使用现有 B3 色板中的 14 个颜色（boots 与 eyes 同色）；仅用于测试人偶，不修改正式资源。
RIG_PALETTE = {
    "skin": "f9c49a",
    "nose": "d88669",
    "torso": "cc4841",
    "pelvis": "383449",
    "arm_l": "47729a",
    "arm_r": "8fc4cd",
    "forearm_l": "ffd484",
    "forearm_r": "e0aa5a",
    "thigh_l": "525264",
    "thigh_r": "706d7b",
    "calf_l": "972c38",
    "calf_r": "a65750",
    "boots": "191624",
    "eyes": "191624",
    "chest_mark": "fff0d4",
}


def srgb_hex_to_linear(hex_color: str) -> tuple[float, float, float]:
    """把 sRGB 十六进制颜色转为场景线性 RGB（Standard 输出后回到原色值）。"""
    values = []
    for offset in (0, 2, 4):
        channel = int(hex_color[offset:offset + 2], 16) / 255.0
        linear = channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        values.append(linear)
    return tuple(values)


def make_emission_material(name: str, hex_color: str) -> bpy.types.Material:
    """无灯光依赖的纯色 Emission 材质：避免明暗渐变，保持明确色块。"""
    rgb = srgb_hex_to_linear(hex_color)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1.0)
    mat["ch013_hex"] = hex_color
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (240.0, 0.0)
    emission = nodes.new("ShaderNodeEmission")
    emission.location = (0.0, 0.0)
    emission.inputs["Color"].default_value = (*rgb, 1.0)
    emission.inputs["Strength"].default_value = 1.0
    mat.node_tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return mat


def make_materials() -> dict[str, bpy.types.Material]:
    return {
        key: make_emission_material(f"CH013_Mat_{key}", hex_color)
        for key, hex_color in RIG_PALETTE.items()
    }


def add_mesh_object(
    name: str,
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    material: bpy.types.Material,
    bone_name: str,
    armature_obj: bpy.types.Object,
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """建立世界坐标顶点网格，绑定到单根骨骼，并挂接 Armature 修改器。"""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.validate(verbose=False)
    mesh.update(calc_edges=True)
    mesh.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth = False

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = armature_obj
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_world = Matrix.Identity(4)

    group = obj.vertex_groups.new(name=bone_name)
    group.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
    modifier = obj.modifiers.new("CH013_Armature", "ARMATURE")
    modifier.object = armature_obj
    modifier.use_vertex_groups = True
    modifier.use_bone_envelopes = False
    return obj


def box_geometry(
    center: tuple[float, float, float],
    size: tuple[float, float, float],
) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]:
    cx, cy, cz = center
    hx, hy, hz = (value / 2.0 for value in size)
    vertices = [
        (cx - hx, cy - hy, cz - hz),
        (cx + hx, cy - hy, cz - hz),
        (cx + hx, cy + hy, cz - hz),
        (cx - hx, cy + hy, cz - hz),
        (cx - hx, cy - hy, cz + hz),
        (cx + hx, cy - hy, cz + hz),
        (cx + hx, cy + hy, cz + hz),
        (cx - hx, cy + hy, cz + hz),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
        (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    return vertices, faces


def tapered_box_geometry(
    z_bottom: float,
    z_top: float,
    half_x_bottom: float,
    half_y_bottom: float,
    half_x_top: float,
    half_y_top: float,
) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]:
    """以世界 Z 轴为中心的收腰四棱柱，用来塑造躯干轮廓。"""
    vertices = [
        (-half_x_bottom, -half_y_bottom, z_bottom),
        (half_x_bottom, -half_y_bottom, z_bottom),
        (half_x_bottom, half_y_bottom, z_bottom),
        (-half_x_bottom, half_y_bottom, z_bottom),
        (-half_x_top, -half_y_top, z_top),
        (half_x_top, -half_y_top, z_top),
        (half_x_top, half_y_top, z_top),
        (-half_x_top, half_y_top, z_top),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
        (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    return vertices, faces


def segment_prism_geometry(
    start: tuple[float, float, float],
    end: tuple[float, float, float],
    radius_start: float,
    radius_end: float,
    sides: int = 6,
) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]:
    """沿肢体骨段生成低面数六棱柱（带端盖），所有顶点位于世界坐标。"""
    p0, p1 = Vector(start), Vector(end)
    axis = (p1 - p0).normalized()
    reference = Vector((0.0, 1.0, 0.0)) if abs(axis.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = axis.cross(reference).normalized()
    v = axis.cross(u).normalized()
    vertices: list[tuple[float, float, float]] = []
    for center, radius in ((p0, radius_start), (p1, radius_end)):
        for side in range(sides):
            angle = math.tau * side / sides
            point = center + radius * (math.cos(angle) * u + math.sin(angle) * v)
            vertices.append(tuple(point))
    faces: list[tuple[int, ...]] = []
    for side in range(sides):
        nxt = (side + 1) % sides
        faces.append((side, nxt, sides + nxt, sides + side))
    faces.append(tuple(reversed(range(sides))))
    faces.append(tuple(range(sides, sides * 2)))
    return vertices, faces


def ico_sphere_geometry(
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    subdivisions: int = 2,
) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    for vert in bm.verts:
        vert.co = Vector((vert.co.x * rx + cx, vert.co.y * ry + cy, vert.co.z * rz + cz))
    bm.verts.index_update()
    vertices = [tuple(vert.co) for vert in bm.verts]
    faces = [tuple(vert.index for vert in face.verts) for face in bm.faces]
    bm.free()
    return vertices, faces


def create_armature(
    collection: bpy.types.Collection,
) -> tuple[bpy.types.Object, dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]]]:
    """建立 12 根骨骼的简化骨架（root、hips、chest、head 与四肢）。"""
    arm_data = bpy.data.armatures.new("CH013_PuppetArmature")
    arm_obj = bpy.data.objects.new(ARMATURE_NAME, arm_data)
    collection.objects.link(arm_obj)
    arm_obj.show_in_front = True
    arm_data.display_type = "OCTAHEDRAL"

    # (name, parent, head, tail, connected, deform)
    bone_rows = [
        ("root", None, (0.0, 0.0, 0.0), (0.0, 0.0, 0.20), False, False),
        ("hips", "root", (0.0, 0.0, 1.04), (0.0, 0.0, 1.26), False, True),
        ("chest", "hips", (0.0, 0.0, 1.22), (0.0, 0.0, 1.80), False, True),
        ("head", "chest", (0.0, 0.0, 1.76), (0.0, 0.0, 2.20), False, True),
        ("upper_arm.L", "chest", (0.42, 0.0, 1.71), (0.54, 0.0, 1.38), False, True),
        ("forearm.L", "upper_arm.L", (0.54, 0.0, 1.38), (0.59, 0.0, 1.02), True, True),
        ("upper_arm.R", "chest", (-0.42, 0.0, 1.71), (-0.54, 0.0, 1.38), False, True),
        ("forearm.R", "upper_arm.R", (-0.54, 0.0, 1.38), (-0.59, 0.0, 1.02), True, True),
        ("thigh.L", "hips", (0.17, 0.0, 1.04), (0.17, 0.0, 0.58), False, True),
        ("calf.L", "thigh.L", (0.17, 0.0, 0.58), (0.17, 0.0, 0.12), True, True),
        ("thigh.R", "hips", (-0.17, 0.0, 1.04), (-0.17, 0.0, 0.58), False, True),
        ("calf.R", "thigh.R", (-0.17, 0.0, 0.58), (-0.17, 0.0, 0.12), True, True),
    ]

    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    edit_bones = arm_data.edit_bones
    for name, _parent, head, tail, _connected, deform in bone_rows:
        bone = edit_bones.new(name)
        bone.head = head
        bone.tail = tail
        bone.roll = 0.0
        bone.use_deform = deform
    for name, parent_name, _head, _tail, connected, _deform in bone_rows:
        if parent_name:
            edit_bones[name].parent = edit_bones[parent_name]
            edit_bones[name].use_connect = connected
    bpy.ops.object.mode_set(mode="OBJECT")
    bone_positions = {
        name: (tuple(head), tuple(tail))
        for name, _parent, head, tail, _connected, _deform in bone_rows
    }
    return arm_obj, bone_positions


def create_puppet(
    armature_obj: bpy.types.Object,
    materials: dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """建立 17 个低多边形部件（含双眼、鼻尖、胸前标记与双脚），全部单骨刚性绑定。"""
    pieces: list[bpy.types.Object] = []

    def add_geo(name: str, geometry, material_key: str, bone_name: str) -> None:
        vertices, faces = geometry
        obj = add_mesh_object(
            name, vertices, faces, materials[material_key], bone_name, armature_obj, collection
        )
        pieces.append(obj)

    # 头部、鼻尖、双眼：提供清楚的正/侧方向线索。
    add_geo("CH013_Head", ico_sphere_geometry((0.0, 0.0, 1.96), (0.25, 0.24, 0.24)), "skin", "head")
    add_geo("CH013_Nose", box_geometry((0.0, -0.265, 1.94), (0.08, 0.10, 0.09)), "nose", "head")
    add_geo("CH013_Eye_L", box_geometry((0.085, -0.233, 2.005), (0.048, 0.028, 0.055)), "eyes", "head")
    add_geo("CH013_Eye_R", box_geometry((-0.085, -0.233, 2.005), (0.048, 0.028, 0.055)), "eyes", "head")

    # 躯干（收腰四棱柱）、胸前标记、骨盆。
    add_geo(
        "CH013_Torso",
        tapered_box_geometry(1.23, 1.80, 0.25, 0.15, 0.36, 0.18),
        "torso", "chest",
    )
    add_geo("CH013_ChestMark", box_geometry((0.0, -0.186, 1.60), (0.24, 0.022, 0.16)), "chest_mark", "chest")
    add_geo("CH013_Pelvis", box_geometry((0.0, 0.0, 1.10), (0.52, 0.34, 0.24)), "pelvis", "hips")

    # 左右臂（A 字静止姿态），颜色不对称以便识别角度与左右。
    shoulder_l, elbow_l, wrist_l = (0.42, 0.0, 1.71), (0.54, 0.0, 1.38), (0.59, 0.0, 1.02)
    shoulder_r, elbow_r, wrist_r = (-0.42, 0.0, 1.71), (-0.54, 0.0, 1.38), (-0.59, 0.0, 1.02)
    add_geo("CH013_UpperArm_L", segment_prism_geometry(shoulder_l, elbow_l, 0.085, 0.078), "arm_l", "upper_arm.L")
    add_geo("CH013_Forearm_L", segment_prism_geometry(elbow_l, wrist_l, 0.076, 0.065), "forearm_l", "forearm.L")
    add_geo("CH013_UpperArm_R", segment_prism_geometry(shoulder_r, elbow_r, 0.085, 0.078), "arm_r", "upper_arm.R")
    add_geo("CH013_Forearm_R", segment_prism_geometry(elbow_r, wrist_r, 0.076, 0.065), "forearm_r", "forearm.R")

    # 左右腿和脚：脚底严格位于 z=0，用于验证脚底基准线与锚点。
    hip_l, knee_l, ankle_l = (0.17, 0.0, 1.04), (0.17, 0.0, 0.58), (0.17, 0.0, 0.12)
    hip_r, knee_r, ankle_r = (-0.17, 0.0, 1.04), (-0.17, 0.0, 0.58), (-0.17, 0.0, 0.12)
    add_geo("CH013_Thigh_L", segment_prism_geometry(hip_l, knee_l, 0.105, 0.09), "thigh_l", "thigh.L")
    add_geo("CH013_Calf_L", segment_prism_geometry(knee_l, ankle_l, 0.085, 0.065), "calf_l", "calf.L")
    add_geo("CH013_Foot_L", box_geometry((0.17, -0.07, 0.06), (0.20, 0.34, 0.12)), "boots", "calf.L")
    add_geo("CH013_Thigh_R", segment_prism_geometry(hip_r, knee_r, 0.105, 0.09), "thigh_r", "thigh.R")
    add_geo("CH013_Calf_R", segment_prism_geometry(knee_r, ankle_r, 0.085, 0.065), "calf_r", "calf.R")
    add_geo("CH013_Foot_R", box_geometry((-0.17, -0.07, 0.06), (0.20, 0.34, 0.12)), "boots", "calf.R")
    return pieces


def _iter_action_fcurves(action):
    legacy = getattr(action, "fcurves", None)
    if legacy is not None:
        yield from legacy
        return
    for layer in action.layers:
        for strip in layer.strips:
            for slot in action.slots:
                bag = strip.channelbag(slot)
                if bag is not None:
                    yield from bag.fcurves


def create_swing_action(armature_obj: bpy.types.Object) -> bpy.types.Action:
    """8 帧原地摆动循环：手臂交替摆动、躯干扭转、头部反向回摆；根与双脚固定。

    四肢自然下垂，局部 X 正向旋转使手向角色后方（+Y）摆。胸、头骨的局部 Y
    近乎世界 Z；因此绕局部 Y 为轴向扭转，绕局部 Z 为左右侧摆。
    """
    for pose_bone in armature_obj.pose.bones:
        pose_bone.rotation_mode = "XYZ"
        pose_bone.rotation_euler = (0.0, 0.0, 0.0)
        pose_bone.location = (0.0, 0.0, 0.0)
        pose_bone.scale = (1.0, 1.0, 1.0)

    action = bpy.data.actions.new(ACTION_NAME)
    armature_obj.animation_data_create()
    armature_obj.animation_data.action = action

    def rad(degrees: float) -> float:
        return math.radians(degrees)

    for frame in FRAMES:
        phase = math.tau * (frame - FRAME_START) / len(FRAMES)
        swing = math.sin(phase)
        double = math.cos(2.0 * phase)
        sway = math.sin(phase + 0.55)
        poses = {
            "root": (0.0, 0.0, 0.0),
            # 骨盆不摆动：保证双脚全程贴地，用于严格验证脚底基准线与固定锚点。
            "hips": (0.0, 0.0, 0.0),
            "chest": (rad(1.5) * double, rad(8.0) * swing, rad(3.5) * sway),
            "head": (rad(1.0) * double, -rad(5.0) * swing, -rad(2.5) * sway),
            "upper_arm.L": (rad(34.0) * swing, 0.0, rad(3.0) * sway),
            "upper_arm.R": (-rad(34.0) * swing, 0.0, rad(3.0) * sway),
            "forearm.L": (-rad(24.0) - rad(13.0) * math.sin(phase + 0.45), 0.0, 0.0),
            "forearm.R": (-rad(24.0) + rad(13.0) * math.sin(phase + 0.45), 0.0, 0.0),
            "thigh.L": (0.0, 0.0, 0.0),
            "calf.L": (0.0, 0.0, 0.0),
            "thigh.R": (0.0, 0.0, 0.0),
            "calf.R": (0.0, 0.0, 0.0),
        }
        for bone_name, rotation in poses.items():
            pose_bone = armature_obj.pose.bones[bone_name]
            pose_bone.rotation_euler = rotation
            pose_bone.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone_name)
        for fixed_bone in ("root", "hips"):
            armature_obj.pose.bones[fixed_bone].keyframe_insert(
                data_path="location", frame=frame, group=fixed_bone
            )
    for fcurve in _iter_action_fcurves(action):
        for point in fcurve.keyframe_points:
            point.interpolation = "LINEAR"
    action.use_fake_user = True
    return action


def configure_render_settings(scene: bpy.types.Scene, spec_name: str = "normal") -> None:
    """统一设置低抗锯齿、透明背景、Standard 色彩管理和低线程预览参数。"""
    spec = SPECS[spec_name]
    width, height = spec["size"]
    settings = RENDER_SETTINGS
    scene.render.engine = settings["engine"]
    scene.eevee.taa_render_samples = settings["eevee_taa_render_samples"]
    if hasattr(scene.eevee, "taa_samples"):
        scene.eevee.taa_samples = 1
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = False
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False
    scene.render.filter_size = settings["filter_size"]
    scene.render.film_transparent = settings["film_transparent"]
    scene.render.use_motion_blur = settings["motion_blur"]
    scene.render.use_compositing = settings["compositing"]
    scene.render.use_sequencer = settings["sequencer"]
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = 1.0
    scene.render.fps = settings["fps"]
    scene.render.fps_base = 1.0
    scene.render.threads_mode = "FIXED"
    scene.render.threads = settings["threads"]
    scene.render.image_settings.file_format = settings["image_format"]
    scene.render.image_settings.color_mode = settings["color_mode"]
    scene.render.image_settings.color_depth = settings["color_depth"]
    scene.render.image_settings.compression = 15
    scene.render.use_file_extension = True
    scene.render.dither_intensity = 0.0
    scene.view_settings.view_transform = settings["view_transform"]
    scene.view_settings.look = settings["look"]
    scene.view_settings.exposure = settings["exposure"]
    scene.view_settings.gamma = settings["gamma"]
    scene.view_settings.use_curve_mapping = False
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END


def create_cameras(collection: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """建立固定水平正视 / 右前 45° 的正交相机；两者共用相同世界取景。"""
    cameras: dict[str, bpy.types.Object] = {}
    target = Vector((0.0, 0.0, CAMERA_TARGET_Z))
    for angle_name, angle_cfg in ANGLES.items():
        azimuth = math.radians(angle_cfg["azimuth_deg"])
        # 方位角 0° 时相机位于 -Y；-45° 时位于 -X/-Y，即角色自身右前方。
        offset = Vector((math.sin(azimuth), -math.cos(azimuth), 0.0)) * CAMERA_DISTANCE
        location = target + offset
        cam_data = bpy.data.cameras.new(f"CH013_CamData_{angle_name}")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = CAMERA_ORTHO_SCALE
        cam_data.clip_start = 0.1
        cam_data.clip_end = 100.0
        cam_data.dof.use_dof = False
        cam_obj = bpy.data.objects.new(angle_cfg["camera"], cam_data)
        collection.objects.link(cam_obj)
        cam_obj.location = location
        cam_obj.rotation_mode = "QUATERNION"
        cam_obj.rotation_quaternion = (target - location).to_track_quat("-Z", "Y")
        cam_obj["ch013_azimuth_deg"] = angle_cfg["azimuth_deg"]
        cam_obj["ch013_ortho_scale"] = CAMERA_ORTHO_SCALE
        cam_obj["ch013_view_direction"] = "character right-front" if angle_cfg["azimuth_deg"] < 0 else "front"
        cameras[angle_name] = cam_obj
    return cameras


def set_camera_for_group(
    scene: bpy.types.Scene,
    cameras: dict[str, bpy.types.Object],
    spec_name: str,
    angle_name: str,
) -> bpy.types.Object:
    """切换分辨率、相机和帧区间，使该组取景严格符合对应精灵规格。"""
    configure_render_settings(scene, spec_name)
    camera = cameras[angle_name]
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = SPECS[spec_name]["size"]
    camera.data.dof.use_dof = False
    return camera


def observe_frame(
    scene: bpy.types.Scene,
    armature_obj: bpy.types.Object,
    camera: bpy.types.Object,
    frame: int,
) -> dict:
    """记录骨架根节点、根骨世界位置和世界原点在相机中的实际像素锚点。"""
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    width, height = scene.render.resolution_x, scene.render.resolution_y
    projected = world_to_camera_view(scene, camera, Vector((0.0, 0.0, 0.0)))
    # world_to_camera_view 的 y 向上；精灵锚点坐标系以图像左上角为原点。
    anchor_xy = [round(projected.x * width, 6), round((1.0 - projected.y) * height, 6)]
    root_pose = armature_obj.pose.bones["root"]
    root_head_world = armature_obj.matrix_world @ root_pose.head
    root_tail_world = armature_obj.matrix_world @ root_pose.tail
    armature_world = armature_obj.matrix_world
    action = armature_obj.animation_data.action if armature_obj.animation_data else None
    return {
        "frame": frame,
        "action_frame": round(scene.frame_current, 6),
        "action": action.name if action else None,
        "action_frame_range": [float(value) for value in action.frame_range] if action else None,
        "resolution": [width, height],
        "anchor_px": anchor_xy,
        "armature_world_location": [round(value, 6) for value in armature_world.translation],
        "armature_world_matrix": [[round(value, 6) for value in row] for row in armature_world],
        "root_bone_world_head": [round(value, 6) for value in root_head_world],
        "root_bone_world_tail": [round(value, 6) for value in root_tail_world],
        "camera": camera.name,
        "camera_world_location": [round(value, 6) for value in camera.matrix_world.translation],
        "camera_matrix_world": [[round(value, 6) for value in row] for row in camera.matrix_world],
        "projection_y_axis": "world origin projected into top-left pixel coordinates",
    }


def build_test_rig() -> Path:
    """从空场景创建测试工程并保存 test_rig.blend。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "CH013_TestRig"

    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)

    world = bpy.data.worlds.new("CH013_World")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background is not None:
        background.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        background.inputs["Strength"].default_value = 0.0
    scene.world = world

    cameras = create_cameras(collection)
    armature_obj, _bone_positions = create_armature(collection)
    materials = make_materials()
    pieces = create_puppet(armature_obj, materials, collection)
    action = create_swing_action(armature_obj)

    configure_render_settings(scene, "normal")
    scene.camera = cameras["front"]
    scene.frame_set(FRAME_START)
    bpy.context.view_layer.objects.active = armature_obj
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    armature_obj.select_set(True)
    bpy.context.view_layer.update()

    scene["ch013_purpose"] = "DS-012 / CH-013 3D-to-2D pipeline feasibility test rig"
    scene["ch013_action"] = action.name
    scene["ch013_frames"] = "1-8 at 24 fps"
    scene["ch013_angles"] = "front (azimuth 0 deg); right_front_45 (azimuth -45 deg, character's right-front)"
    scene["ch013_specs"] = "normal 96x144 anchor (48,138); close 192x288 anchor (96,276)"
    scene["ch013_meshes"] = len(pieces)

    RIG_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(RIG_BLEND))
    print(f"[CH013] saved rig: {RIG_BLEND}")
    print(f"[CH013] armature bones: {[bone.name for bone in armature_obj.data.bones]}")
    print(f"[CH013] mesh pieces: {len(pieces)}; action: {action.name}; range: {tuple(action.frame_range)}")
    print(f"[CH013] specs: {SPECS}")
    print(f"[CH013] palette: {RIG_PALETTE}")
    return RIG_BLEND


if __name__ == "__main__":
    build_test_rig()
