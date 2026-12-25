"""CH-013 方案 A：Blender 原生 Python API 渲染透明 PNG 帧序列。

运行（顺序执行，避免同时开多个 Blender）：
    blender.exe --background --factory-startup -t 3 \
        --python experiments/ch013/render_native.py -- --run-tag run1

从 test_rig.blend 读取同一测试人偶/Action，逐组设置分辨率和相机，
输出 native/<spec>/<angle>/frame_001.png ... frame_008.png 与 meta.json。
本脚本不安装插件，不读取或写入正式角色、场景资源。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

import bpy


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from create_test_rig import (  # noqa: E402
    ACTION_NAME,
    ANGLES,
    ARMATURE_NAME,
    FPS,
    FRAME_END,
    FRAME_START,
    FRAMES,
    RENDER_SETTINGS,
    RIG_BLEND,
    RIG_PALETTE,
    ROOT,
    SPECS,
    observe_frame,
    set_camera_for_group,
)
from validate_output import read_png_rgba8  # noqa: E402


def frame_filename(frame: int) -> str:
    return f"frame_{frame:03d}.png"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rgba_sha256(path: Path) -> str:
    """Decoded RGBA8 pixel hash: ignores Blender PNG metadata (Date/RenderTime/tEXt)."""
    _width, _height, rgba = read_png_rgba8(path)
    return hashlib.sha256(rgba).hexdigest()


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    parser = argparse.ArgumentParser(description="CH013 native Blender renderer")
    parser.add_argument("--run-tag", default="run1", help="hash log suffix, e.g. run1 / run2")
    return parser.parse_args(argv)


def render_group(
    scene: bpy.types.Scene,
    armature_obj: bpy.types.Object,
    cameras: dict[str, bpy.types.Object],
    spec_name: str,
    angle_name: str,
    group_dir: Path,
) -> dict:
    spec = SPECS[spec_name]
    camera = set_camera_for_group(scene, cameras, spec_name, angle_name)
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.frame_step = 1
    scene.camera = camera
    group_dir.mkdir(parents=True, exist_ok=True)

    observations = []
    frame_seconds: list[float] = []
    frame_files: list[str] = []
    for frame in FRAMES:
        observation = observe_frame(scene, armature_obj, camera, frame)
        observations.append(observation)
        target = group_dir / frame_filename(frame)
        scene.render.filepath = str(target)
        started = time.perf_counter()
        result = bpy.ops.render.render(write_still=True)
        elapsed = time.perf_counter() - started
        frame_seconds.append(round(elapsed, 6))
        if "FINISHED" not in result or not target.is_file():
            raise RuntimeError(f"native render failed: spec={spec_name} angle={angle_name} frame={frame} result={result}")
        frame_files.append(target.name)
        print(f"[CH013][native] {spec_name}/{angle_name} frame {frame} -> {target.name} ({elapsed:.3f}s)")

    action = armature_obj.animation_data.action if armature_obj.animation_data else None
    meta = {
        "scheme": "native",
        "spec": spec_name,
        "angle": angle_name,
        "angle_definition": ANGLES[angle_name],
        "size": list(spec["size"]),
        "anchor": list(spec["anchor"]),
        "pixels_per_meter": spec["pixels_per_meter"],
        "ortho_scale": spec["ortho_scale"],
        "frame_range": [FRAME_START, FRAME_END],
        "frame_count": len(FRAMES),
        "fps": FPS,
        "action": action.name if action else None,
        "action_frame_range": [float(v) for v in action.frame_range] if action else None,
        "camera": camera.name,
        "camera_data": {
            "type": camera.data.type,
            "ortho_scale": camera.data.ortho_scale,
            "dof_enabled": camera.data.dof.use_dof,
            "lens": camera.data.lens,
        },
        "render_settings": dict(RENDER_SETTINGS),
        "rig_palette": dict(RIG_PALETTE),
        "frames": observations,
        "outputs": {"frame_files": frame_files},
        "timing": {
            "tool": "Blender native Python API: bpy.ops.render.render(write_still=True)",
            "clock": "time.perf_counter",
            "per_frame_seconds": frame_seconds,
            "total_seconds": round(sum(frame_seconds), 6),
            "average_seconds": round(sum(frame_seconds) / len(frame_seconds), 6),
            "note": "includes render API call and PNG write; excludes metadata JSON write",
        },
    }
    (group_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def main() -> None:
    args = parse_args()
    if not RIG_BLEND.is_file():
        raise FileNotFoundError(f"missing rig blend: {RIG_BLEND}; run create_test_rig.py first")
    bpy.ops.wm.open_mainfile(filepath=str(RIG_BLEND))
    scene = bpy.context.scene
    armature_obj = bpy.data.objects.get(ARMATURE_NAME)
    if armature_obj is None or armature_obj.type != "ARMATURE":
        raise RuntimeError(f"armature not found: {ARMATURE_NAME}")
    if armature_obj.animation_data is None or armature_obj.animation_data.action is None:
        raise RuntimeError("rig armature has no active Action")
    if armature_obj.animation_data.action.name != ACTION_NAME:
        raise RuntimeError(f"unexpected action: {armature_obj.animation_data.action.name}")
    cameras = {
        angle_name: bpy.data.objects[angle_cfg["camera"]]
        for angle_name, angle_cfg in ANGLES.items()
    }

    native_dir = ROOT / "native"
    if native_dir.name != "native" or native_dir.parent != ROOT:
        raise RuntimeError(f"refusing to clean unexpected native directory: {native_dir}")
    if native_dir.exists():
        shutil.rmtree(native_dir)
    native_dir.mkdir(parents=True, exist_ok=True)

    scene_started = time.perf_counter()
    all_meta: dict[str, dict] = {}
    for spec_name in SPECS:
        for angle_name in ANGLES:
            key = f"{spec_name}/{angle_name}"
            group_dir = native_dir / spec_name / angle_name
            all_meta[key] = render_group(scene, armature_obj, cameras, spec_name, angle_name, group_dir)
    wall_seconds = time.perf_counter() - scene_started
    total_render_seconds = sum(meta["timing"]["total_seconds"] for meta in all_meta.values())

    summary = {
        "scheme": "native",
        "blender_version": bpy.app.version_string,
        "rig_blend": str(RIG_BLEND),
        "run_tag": args.run_tag,
        "groups": {key: meta["timing"] for key, meta in all_meta.items()},
        "total_render_seconds": round(total_render_seconds, 6),
        "wall_seconds_including_metadata": round(wall_seconds, 6),
        "frame_count": len(all_meta) * len(FRAMES),
    }
    (native_dir / "render_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    hashes: dict[str, str] = {}
    pixel_hashes: dict[str, str] = {}
    for spec_name in SPECS:
        for angle_name in ANGLES:
            group_dir = native_dir / spec_name / angle_name
            for frame in FRAMES:
                path = group_dir / frame_filename(frame)
                rel = path.relative_to(ROOT).as_posix()
                hashes[rel] = sha256_file(path)
                pixel_hashes[rel] = rgba_sha256(path)
    logs_dir = ROOT / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    hash_log = logs_dir / f"native_hashes_{args.run_tag}.json"
    hash_log.write_text(
        json.dumps(
            {
                "scheme": "native",
                "run_tag": args.run_tag,
                "file_count": len(hashes),
                "files": hashes,
                "pixels": pixel_hashes,
                "pixels_note": "decoded RGBA8 SHA-256; native PNG raw bytes also contain Blender tEXt Date/RenderTime metadata",
                "total_render_seconds": round(total_render_seconds, 6),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"[CH013][native] DONE files={len(hashes)} render_total={total_render_seconds:.3f}s "
        f"wall={wall_seconds:.3f}s hash_log={hash_log}"
    )


if __name__ == "__main__":
    main()
