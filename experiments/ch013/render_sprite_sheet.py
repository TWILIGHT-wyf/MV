"""CH-013 方案 B：在隔离用户资源环境中调用 Sprite Sheet Maker 5.3.1。

必须使用已安装官方插件的隔离 profile（不修改全局 Blender 配置）：
    set BLENDER_USER_RESOURCES=%TEMP%/marunouchi_ch013/profile
    blender.exe --background -t 3 --python experiments/ch013/render_sprite_sheet.py -- --run-tag run1

每组用同一 test_rig.blend、同一 Action、同一自定义正交相机渲染两次：
  1. Combine Mode = Sheet  -> 拼接精灵图（单行 8 列）
  2. Combine Mode = Images -> 插件自己的独立 PNG 序列
随后标准化复制到 sprite_sheet/<spec>/<angle>/sheet/sheet.png 与 frames/frame_001..008.png，
再生成 comparison/ 对比图与循环 MP4（使用隔离环境中插件自带的 Pillow 12.1.1）。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import shutil
import subprocess
import sys
import tempfile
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


PLUGIN_MODULE = "bl_ext.user_default.sprite_sheet_maker"
PLUGIN_VERSION = "5.3.1"
PLUGIN_SOURCE_URL = "https://extensions.blender.org/add-ons/sprite-sheet-maker/"


def frame_filename(frame: int) -> str:
    return f"frame_{frame:03d}.png"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    parser = argparse.ArgumentParser(description="CH013 Sprite Sheet Maker renderer")
    parser.add_argument("--run-tag", default="run1", help="hash log suffix, e.g. run1 / run2")
    parser.add_argument("--skip-comparison", action="store_true", help="skip comparison/* generation")
    return parser.parse_args(argv)


def build_plugin_row(scene, props, armature_obj, meshes, camera, rows_reset):
    """配置插件一个只含 8 帧的 row；捕获全部网格以阻止插件隐藏人偶部件。"""
    if not rows_reset:
        while len(scene.animation_rows) > 0:
            scene.animation_rows.remove(len(scene.animation_rows) - 1)
    row = scene.animation_rows.add()
    scene.row_index = len(scene.animation_rows) - 1
    row.enabled = True
    row.label = ""
    row.to_auto_capture = False
    row.custom_camera = camera
    row.frame_selection_mode = "Custom Range"
    row.frame_start = FRAME_START
    row.frame_end = FRAME_END
    row.to_pixelate = False
    row.to_flip_h = False
    row.to_flip_v = False
    row.max_columns = len(FRAMES)
    row.label_font_size = 0
    row.label_margin = 0
    row.label_show_frame_count = False
    row.label_show_row_size = False
    row.image_margin = 0
    row.row_margin = 0
    row.sub_row_margin = 0
    row.sprite_consistency = "Row Consistent"
    row.sprite_align = "Bottom Center"
    # 先放入非骨架对象，最后放入骨架和 Action；随后清空自动生成的 label。
    for obj in [*meshes, armature_obj]:
        item = row.capture_items.add()
        item.object = obj
        if obj == armature_obj:
            item.action = armature_obj.animation_data.action
            item.slot = ""
    row.label = ""
    return row


def configure_plugin_scene(scene, props, armature_obj, meshes, camera):
    """设置插件输出属性与一个 8 帧 row，返回 row。"""
    while len(scene.animation_rows) > 0:
        scene.animation_rows.remove(len(scene.animation_rows) - 1)
    props.background_color = (0.0, 0.0, 0.0, 0.0)
    props.surrounding_margin_top = 0
    props.surrounding_margin_right = 0
    props.surrounding_margin_bottom = 0
    props.surrounding_margin_left = 0
    props.delete_temp_folder = True
    row = build_plugin_row(scene, props, armature_obj, meshes, camera, rows_reset=True)
    if row.label:
        row.label = ""
    return row


def plugin_row_snapshot(row) -> dict:
    return {
        "enabled": row.enabled,
        "label": row.label,
        "to_auto_capture": row.to_auto_capture,
        "custom_camera": row.custom_camera.name if row.custom_camera else None,
        "frame_selection_mode": row.frame_selection_mode,
        "frame_start": row.frame_start,
        "frame_end": row.frame_end,
        "max_columns": row.max_columns,
        "image_margin": row.image_margin,
        "row_margin": row.row_margin,
        "sub_row_margin": row.sub_row_margin,
        "label_font_size": row.label_font_size,
        "label_margin": row.label_margin,
        "sprite_consistency": row.sprite_consistency,
        "sprite_align": row.sprite_align,
        "to_pixelate": row.to_pixelate,
        "to_flip_h": row.to_flip_h,
        "to_flip_v": row.to_flip_v,
        "capture_items": [
            {
                "object": item.object.name if item.object else None,
                "action": item.action.name if item.action else None,
                "slot": item.slot,
            }
            for item in row.capture_items
        ],
    }


def run_plugin_once(scene, props, mode: str, raw_parent: Path) -> tuple[Path, float]:
    """调用插件的 create_sheet 操作渲染 8 帧，返回原始输出路径与耗时。"""
    if raw_parent.exists():
        shutil.rmtree(raw_parent)
    raw_parent.mkdir(parents=True, exist_ok=True)
    props.output_folder = str(raw_parent)
    props.combine_mode = mode
    props.temp_folder = ""
    started = time.perf_counter()
    result = bpy.ops.spritesheetmaker.create_sheet()
    elapsed = time.perf_counter() - started
    print(f"[CH013][plugin] op returned {result} mode={mode} elapsed={elapsed:.3f}s raw_parent={raw_parent}")
    if "FINISHED" not in result:
        raise RuntimeError(f"plugin operator did not finish: {result} mode={mode}")
    temp_dir = raw_parent / "SpriteSheetMakerTemp"
    if temp_dir.exists():
        raise RuntimeError(f"plugin temp folder remained (possibly failed run): {temp_dir}")
    if mode == "Sheet":
        candidates = sorted(raw_parent.glob("sprite_sheet*.png"))
        if len(candidates) != 1:
            raise RuntimeError(f"expected one plugin sheet, found {candidates} in {raw_parent}")
        return candidates[0], elapsed
    if mode == "Images":
        root_folder = raw_parent / "SpriteSheetMaker"
        if not root_folder.is_dir():
            raise RuntimeError(f"plugin Images output folder missing: {root_folder}")
        row_folders = sorted(path for path in root_folder.iterdir() if path.is_dir())
        if len(row_folders) != 1:
            raise RuntimeError(f"expected one plugin row folder, found {row_folders}")
        return row_folders[0], elapsed
    raise ValueError(f"unsupported mode: {mode}")


def render_group(
    scene,
    armature_obj,
    meshes,
    cameras,
    spec_name: str,
    angle_name: str,
    group_dir: Path,
) -> dict:
    from PIL import Image

    spec = SPECS[spec_name]
    width, height = spec["size"]
    expected_sheet_size = (width * len(FRAMES), height)
    props = scene.sprite_sheet_maker_props
    camera = set_camera_for_group(scene, cameras, spec_name, angle_name)
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.frame_step = 1
    scene.camera = camera
    group_dir.mkdir(parents=True, exist_ok=True)
    raw_sheet_parent = group_dir / ".plugin_tmp_sheet"
    raw_images_parent = group_dir / ".plugin_tmp_images"

    row = configure_plugin_scene(scene, props, armature_obj, meshes, camera)
    row_snapshot = plugin_row_snapshot(row)

    # 第一次：Sprite Sheet；第二次：独立 PNG 序列。两次使用完全相同的行配置。
    raw_sheet, sheet_seconds = run_plugin_once(scene, props, "Sheet", raw_sheet_parent)
    with Image.open(raw_sheet) as image:
        if image.size != expected_sheet_size:
            raise RuntimeError(
                f"plugin sheet size mismatch for {spec_name}/{angle_name}: "
                f"{image.size} != {expected_sheet_size}"
            )
    sheet_dir = group_dir / "sheet"
    sheet_dir.mkdir(parents=True, exist_ok=True)
    final_sheet = sheet_dir / "sheet.png"
    shutil.copyfile(raw_sheet, final_sheet)
    print(f"[CH013][plugin] {spec_name}/{angle_name} sheet -> {final_sheet.relative_to(ROOT)} size={expected_sheet_size}")

    raw_images, images_seconds = run_plugin_once(scene, props, "Images", raw_images_parent)
    raw_frame_paths = sorted(
        [path for path in raw_images.iterdir() if path.suffix.lower() == ".png"],
        key=lambda path: int(path.stem.split()[0]),
    )
    if len(raw_frame_paths) != len(FRAMES):
        raise RuntimeError(
            f"plugin Images run expected {len(FRAMES)} frames, found {len(raw_frame_paths)} in {raw_images}"
        )
    frames_dir = group_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    frame_files: list[str] = []
    for index, frame in enumerate(FRAMES):
        source = raw_frame_paths[index]
        with Image.open(source) as image:
            if image.size != (width, height):
                raise RuntimeError(
                    f"plugin frame size mismatch for {spec_name}/{angle_name} frame {frame}: "
                    f"{image.size} != {(width, height)}"
                )
        target = frames_dir / frame_filename(frame)
        shutil.copyfile(source, target)
        frame_files.append(target.name)
        print(
            f"[CH013][plugin] {spec_name}/{angle_name} frame {frame} <- {source.name} "
            f"({images_seconds:.3f}s op total)"
        )

    # 插件结束时应已恢复场景；再次设置确保观测帧与实际渲染一致，并读取实际锚点投影。
    shutil.rmtree(raw_sheet_parent)
    shutil.rmtree(raw_images_parent)
    if armature_obj.animation_data is None or armature_obj.animation_data.action is None:
        raise RuntimeError("plugin did not restore the armature Action")
    if armature_obj.animation_data.action.name != ACTION_NAME:
        raise RuntimeError(f"armature Action changed after plugin run: {armature_obj.animation_data.action.name}")
    camera = set_camera_for_group(scene, cameras, spec_name, angle_name)
    observations = [observe_frame(scene, armature_obj, camera, frame) for frame in FRAMES]
    action = armature_obj.animation_data.action
    meta = {
        "scheme": "sprite_sheet_maker",
        "plugin": {
            "name": "Sprite Sheet Maker",
            "module": PLUGIN_MODULE,
            "version": PLUGIN_VERSION,
            "source_url": PLUGIN_SOURCE_URL,
            "pixelation_enabled": False,
            "combine_modes_actually_run": ["Sheet", "Images"],
            "row_settings": row_snapshot,
            "background_color": [0.0, 0.0, 0.0, 0.0],
            "surrounding_margins": [0, 0, 0, 0],
            "delete_temp_folder": True,
            "slot_field": "empty -> plugin selects first suitable slot",
        },
        "spec": spec_name,
        "angle": angle_name,
        "angle_definition": ANGLES[angle_name],
        "size": [width, height],
        "anchor": list(spec["anchor"]),
        "pixels_per_meter": spec["pixels_per_meter"],
        "ortho_scale": spec["ortho_scale"],
        "frame_range": [FRAME_START, FRAME_END],
        "frame_count": len(FRAMES),
        "fps": FPS,
        "action": action.name,
        "action_frame_range": [float(value) for value in action.frame_range],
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
        "outputs": {
            "sheet": "sheet/sheet.png",
            "sheet_size": list(expected_sheet_size),
            "frames": frame_files,
        },
        "timing": {
            "tool": "Sprite Sheet Maker: bpy.ops.spritesheetmaker.create_sheet (background)",
            "clock": "time.perf_counter around plugin operator",
            "sheet_mode_seconds": round(sheet_seconds, 6),
            "images_mode_seconds": round(images_seconds, 6),
            "note": (
                "each run renders the same 8 frames; Sheet run also assembles the sheet, "
                "Images run also assembles standalone PNGs; excludes script/comparison time"
            ),
        },
    }
    (group_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return meta


# ---------------------------------------------------------------------------
# comparison/ 生成：只在插件隔离环境内使用其自带 Pillow；不进入 stdlib 校验器。
# ---------------------------------------------------------------------------

BG = (17, 19, 28, 255)
CELL_BG_A = (52, 55, 68, 255)
CELL_BG_B = (68, 72, 88, 255)
TEXT = (243, 238, 224, 255)
MUTED = (170, 176, 192, 255)
ACCENT = (255, 212, 132, 255)
BORDER = (116, 124, 148, 255)


def _pil():
    from PIL import Image, ImageDraw, ImageFont

    return Image, ImageDraw, ImageFont


_FONT_CACHE: dict[int, object] = {}


def _font(size: int):
    _, _, ImageFont = _pil()
    if size not in _FONT_CACHE:
        font = None
        for candidate in ("C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/arial.ttf"):
            if Path(candidate).is_file():
                try:
                    font = ImageFont.truetype(candidate, size)
                    break
                except OSError:
                    continue
        if font is None:
            font = ImageFont.load_default(size=size)
        _FONT_CACHE[size] = font
    return _FONT_CACHE[size]


def _checker(size: tuple[int, int], tile: int = 12):
    Image, ImageDraw, _ = _pil()
    width, height = size
    image = Image.new("RGBA", size, CELL_BG_A)
    draw = ImageDraw.Draw(image)
    for y in range(0, height, tile):
        for x in range(0, width, tile):
            if ((x // tile) + (y // tile)) % 2 == 0:
                draw.rectangle((x, y, min(x + tile - 1, width - 1), min(y + tile - 1, height - 1)), fill=CELL_BG_B)
    return image


def _sprite_cell(path: Path, scale: int, tile: int = 8):
    Image, _, _ = _pil()
    with Image.open(path) as source:
        resampling = Image.Resampling.NEAREST
        enlarged = source.convert("RGBA").resize((source.width * scale, source.height * scale), resampling)
    cell = _checker(enlarged.size, tile=max(4, tile))
    cell.alpha_composite(enlarged)
    return cell


def _paste_cell(canvas, path: Path, x: int, y: int, scale: int) -> tuple[int, int]:
    Image, ImageDraw, _ = _pil()
    cell = _sprite_cell(path, scale)
    canvas.alpha_composite(cell, (x, y))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((x - 1, y - 1, x + cell.width, y + cell.height), outline=BORDER, width=1)
    return cell.size


def _native_group(root: Path, spec: str, angle: str) -> Path:
    return root / "native" / spec / angle


def _plugin_group(root: Path, spec: str, angle: str) -> Path:
    return root / "sprite_sheet" / spec / angle


def _draw_centered(draw, x: int, y: int, width: int, text: str, font, fill) -> None:
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    draw.text((x + (width - (right - left)) // 2 - left, y - top), text, font=font, fill=fill)


def build_overview(root: Path, out_path: Path) -> None:
    Image, ImageDraw, _ = _pil()
    scale = 2
    margin, gutter, gap, col_header, row_gap = 24, 238, 10, 36, 18
    slot_width = SPECS["close"]["size"][0] * scale  # 384
    title_h = 94
    groups = [
        ("normal", "front"),
        ("normal", "right_front_45"),
        ("close", "front"),
        ("close", "right_front_45"),
    ]
    rows = []
    for spec, angle in groups:
        spec_cfg = SPECS[spec]
        cell_w, cell_h = spec_cfg["size"][0] * scale, spec_cfg["size"][1] * scale
        rows.append((spec, angle, cell_w, cell_h))
    width = margin * 2 + gutter + slot_width * 4 + gap * 3
    height = title_h + col_header + sum(cell_h + row_gap for _, _, _, cell_h in rows) + margin
    canvas = Image.new("RGBA", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, 16), "CH013  |  NATIVE vs SPRITE SHEET MAKER 5.3.1", font=_font(28), fill=TEXT)
    draw.text(
        (margin, 56),
        "Same test rig + same 8-frame Action + same fixed ortho cameras + same Eevee settings  |  nearest-neighbour 2x overview",
        font=_font(16), fill=MUTED,
    )
    draw.line((margin, title_h - 6, width - margin, title_h - 6), fill=BORDER, width=1)
    column_labels = ("NATIVE  f001", "PLUGIN  f001", "NATIVE  f005", "PLUGIN  f005")
    for index, label in enumerate(column_labels):
        x = margin + gutter + index * (slot_width + gap)
        draw.text((x + 6, title_h - 4), label, font=_font(17), fill=ACCENT)

    y = title_h + col_header
    for spec, angle, cell_w, cell_h in rows:
        spec_cfg = SPECS[spec]
        draw.rounded_rectangle((margin, y, margin + gutter - 14, y + cell_h), radius=8, fill=(25, 28, 41, 255), outline=BORDER)
        gx = margin + 12
        lines = [
            (spec.upper(), _font(24), ACCENT),
            (angle, _font(18), TEXT),
            (f"canvas {spec_cfg['size'][0]} x {spec_cfg['size'][1]}", _font(15), MUTED),
            (f"anchor ({int(spec_cfg['anchor'][0])}, {int(spec_cfg['anchor'][1])})", _font(15), MUTED),
            ("frames 001 / 005", _font(15), MUTED),
            ("8 frames @ 24 fps", _font(15), MUTED),
        ]
        ly = y + 16
        for text, font, fill in lines:
            draw.text((gx, ly), text, font=font, fill=fill)
            ly += 27 if font.size >= 18 else 23
        entries = [
            (_native_group(root, spec, angle) / frame_filename(1)),
            (_plugin_group(root, spec, angle) / "frames" / frame_filename(1)),
            (_native_group(root, spec, angle) / frame_filename(5)),
            (_plugin_group(root, spec, angle) / "frames" / frame_filename(5)),
        ]
        for index, path in enumerate(entries):
            if not path.is_file():
                raise FileNotFoundError(f"comparison source missing: {path}")
            x = margin + gutter + index * (slot_width + gap) + (slot_width - cell_w) // 2
            _paste_cell(canvas, path, x, y, scale)
        y += cell_h + row_gap

    canvas.convert("RGB").save(out_path, format="PNG", optimize=True)


def build_detail_4x(root: Path, out_path: Path) -> None:
    Image, ImageDraw, _ = _pil()
    scale, margin, gap, title_h, caption_h = 4, 22, 14, 92, 42
    spec, frame = "normal", 3
    cell_w = SPECS[spec]["size"][0] * scale
    cell_h = SPECS[spec]["size"][1] * scale
    panels = [
        ("front", "native", "NATIVE  |  FRONT"),
        ("front", "plugin", "SPRITE SHEET MAKER  |  FRONT"),
        ("right_front_45", "native", "NATIVE  |  RIGHT-FRONT 45"),
        ("right_front_45", "plugin", "SPRITE SHEET MAKER  |  RIGHT-FRONT 45"),
    ]
    width = margin * 2 + len(panels) * cell_w + (len(panels) - 1) * gap
    height = title_h + cell_h + caption_h + margin
    canvas = Image.new("RGBA", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, 16), "CH013  |  4x NEAREST-NEIGHBOUR PIXEL DETAIL  |  normal  |  frame 003", font=_font(26), fill=TEXT)
    draw.text(
        (margin, 54),
        "No smoothing, no resampling filter: every source pixel becomes a 4x4 block. Checkerboard is only a transparency backdrop.",
        font=_font(15), fill=MUTED,
    )
    for index, (angle, scheme, caption) in enumerate(panels):
        x = margin + index * (cell_w + gap)
        if scheme == "native":
            path = _native_group(root, spec, angle) / frame_filename(frame)
        else:
            path = _plugin_group(root, spec, angle) / "frames" / frame_filename(frame)
        if not path.is_file():
            raise FileNotFoundError(f"comparison source missing: {path}")
        _paste_cell(canvas, path, x, title_h - 12, scale)
        y_caption = title_h - 12 + cell_h + 12
        _draw_centered(draw, x, y_caption, cell_w, caption, _font(17), ACCENT)
    canvas.convert("RGB").save(out_path, format="PNG", optimize=True)


def build_sequence(root: Path, out_path: Path, spec: str, angle: str) -> None:
    Image, ImageDraw, _ = _pil()
    scale, margin, gap, gutter, title_h, col_h, row_gap, bottom_pad = 2, 22, 8, 152, 84, 28, 12, 20
    width_px, height_px = SPECS[spec]["size"]
    cell_w, cell_h = width_px * scale, height_px * scale
    row_count = 2
    width = margin * 2 + gutter + len(FRAMES) * cell_w + (len(FRAMES) - 1) * gap
    height = title_h + col_h + row_count * cell_h + row_gap + bottom_pad + margin + 8
    canvas = Image.new("RGBA", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, 15), f"CH013  |  ACTION SEQUENCE  |  {spec}  |  {angle}  |  8 frames @ 24 fps", font=_font(25), fill=TEXT)
    draw.text(
        (margin, 51),
        f"canvas {width_px} x {height_px}  |  anchor {SPECS[spec]['anchor']}  |  nearest-neighbour 2x  |  frame 001 -> 008",
        font=_font(15), fill=MUTED,
    )
    x0 = margin + gutter
    for index, frame in enumerate(FRAMES):
        cx = x0 + index * (cell_w + gap)
        _draw_centered(draw, cx, title_h, cell_w, f"f{frame:03d}", _font(17), ACCENT)
    y0 = title_h + col_h
    for row_index, scheme in enumerate(("native", "plugin")):
        y = y0 + row_index * (cell_h + row_gap)
        panel_height = cell_h
        draw.rounded_rectangle((margin, y, margin + gutter - 14, y + panel_height), radius=8, fill=(25, 28, 41, 255), outline=BORDER)
        heading = "NATIVE" if scheme == "native" else "PLUGIN\nSSM 5.3.1"
        gx = margin + 12
        gy = y + panel_height // 2 - (46 if scheme == "plugin" else 24)
        for line in heading.split("\n"):
            draw.text((gx, gy), line, font=_font(20), fill=TEXT if scheme == "native" else ACCENT)
            gy += 28
        draw.text((gx, gy + 6), "Eevee 1 spp" if scheme == "native" else "Images mode", font=_font(14), fill=MUTED)
        for index, frame in enumerate(FRAMES):
            if scheme == "native":
                path = _native_group(root, spec, angle) / frame_filename(frame)
            else:
                path = _plugin_group(root, spec, angle) / "frames" / frame_filename(frame)
            if not path.is_file():
                raise FileNotFoundError(f"comparison source missing: {path}")
            _paste_cell(canvas, path, x0 + index * (cell_w + gap), y, scale)
    canvas.convert("RGB").save(out_path, format="PNG", optimize=True)


def build_loop_mp4(root: Path, out_path: Path) -> bool:
    Image, ImageDraw, _ = _pil()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("[CH013][comparison] ffmpeg not found; skipping optional loop MP4")
        return False
    spec, angle, scale = "normal", "right_front_45", 3
    width_px, height_px = SPECS[spec]["size"]
    cell_w, cell_h = width_px * scale, height_px * scale
    margin, gap, header, footer = 18, 12, 40, 28
    width = margin * 2 + cell_w * 2 + gap
    height = header + cell_h + footer
    cycles = 4
    with tempfile.TemporaryDirectory(prefix="ch013_loop_") as temp_name:
        temp_dir = Path(temp_name)
        frame_index = 0
        for _cycle in range(cycles):
            for frame in FRAMES:
                canvas = Image.new("RGBA", (width, height), BG)
                draw = ImageDraw.Draw(canvas)
                _draw_centered(
                    draw, 0, 8, width,
                    f"CH013  |  normal  |  right_front_45  |  frame {frame:03d} / 008  |  24 fps loop x{cycles}",
                    _font(18), TEXT,
                )
                native_path = _native_group(root, spec, angle) / frame_filename(frame)
                plugin_path = _plugin_group(root, spec, angle) / "frames" / frame_filename(frame)
                for index, (path, label) in enumerate(
                    ((native_path, "NATIVE"), (plugin_path, "SPRITE SHEET MAKER 5.3.1"))
                ):
                    x = margin + index * (cell_w + gap)
                    _paste_cell(canvas, path, x, header, scale)
                    _draw_centered(draw, x, header + cell_h + 4, cell_w, label, _font(16), ACCENT)
                canvas.convert("RGB").save(temp_dir / f"preview_{frame_index:04d}.png")
                frame_index += 1
        command = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", str(FPS), "-i", str(temp_dir / "preview_%04d.png"),
            "-frames:v", str(frame_index),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart",
            "-an", str(out_path),
        ]
        completed = subprocess.run(command, capture_output=True, text=True)
        if completed.returncode != 0:
            raise RuntimeError(f"ffmpeg loop preview failed ({completed.returncode}): {completed.stderr.strip()}")
    print(f"[CH013][comparison] loop MP4 -> {out_path} ({frame_index} frames = {cycles} cycles)")
    return True


def build_comparison_images(root: Path) -> None:
    comparison_dir = root / "comparison"
    if comparison_dir.name != "comparison" or comparison_dir.parent != root:
        raise RuntimeError(f"refusing to clean unexpected comparison directory: {comparison_dir}")
    if comparison_dir.exists():
        shutil.rmtree(comparison_dir)
    comparison_dir.mkdir(parents=True, exist_ok=True)
    build_overview(root, comparison_dir / "overview_native_vs_plugin.png")
    build_detail_4x(root, comparison_dir / "detail_4x_nearest_normal_frame003.png")
    for spec in SPECS:
        for angle in ANGLES:
            build_sequence(root, comparison_dir / f"sequence_{spec}_{angle}.png", spec, angle)
    build_loop_mp4(root, comparison_dir / "loop_preview_normal_right_front_45_native_vs_plugin.mp4")
    print(f"[CH013][comparison] generated images in {comparison_dir}")


def main() -> None:
    args = parse_args()
    if PLUGIN_MODULE not in list(bpy.context.preferences.addons.keys()):
        raise RuntimeError(
            "Sprite Sheet Maker is not enabled in this Blender profile. "
            "Run with BLENDER_USER_RESOURCES pointing to the isolated test profile."
        )
    plugin_module = importlib.import_module(PLUGIN_MODULE)
    installed_version = str(getattr(plugin_module, "ADDON_VERSION_STR", PLUGIN_VERSION))
    if installed_version != PLUGIN_VERSION:
        print(f"[CH013][plugin] note: module reports version {installed_version}, expected {PLUGIN_VERSION}")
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
    meshes = sorted(
        [obj for obj in scene.objects if obj.type == "MESH" and obj.parent == armature_obj],
        key=lambda obj: obj.name,
    )
    if len(meshes) != 17:
        raise RuntimeError(f"expected 17 rig meshes, found {len(meshes)}")
    cameras = {
        angle_name: bpy.data.objects[angle_cfg["camera"]]
        for angle_name, angle_cfg in ANGLES.items()
    }
    if not hasattr(scene, "sprite_sheet_maker_props") or not hasattr(scene, "animation_rows"):
        raise RuntimeError("plugin scene properties are missing")

    sprite_dir = ROOT / "sprite_sheet"
    if sprite_dir.name != "sprite_sheet" or sprite_dir.parent != ROOT:
        raise RuntimeError(f"refusing to clean unexpected sprite_sheet directory: {sprite_dir}")
    if sprite_dir.exists():
        shutil.rmtree(sprite_dir)
    sprite_dir.mkdir(parents=True, exist_ok=True)

    wall_started = time.perf_counter()
    all_meta: dict[str, dict] = {}
    for spec_name in SPECS:
        for angle_name in ANGLES:
            key = f"{spec_name}/{angle_name}"
            group_dir = sprite_dir / spec_name / angle_name
            all_meta[key] = render_group(
                scene, armature_obj, meshes, cameras, spec_name, angle_name, group_dir
            )
    wall_seconds = time.perf_counter() - wall_started
    sheet_total = sum(meta["timing"]["sheet_mode_seconds"] for meta in all_meta.values())
    images_total = sum(meta["timing"]["images_mode_seconds"] for meta in all_meta.values())
    summary = {
        "scheme": "sprite_sheet_maker",
        "blender_version": bpy.app.version_string,
        "plugin": {
            "name": "Sprite Sheet Maker",
            "version": PLUGIN_VERSION,
            "installed_version_string": installed_version,
            "module": PLUGIN_MODULE,
            "source_url": PLUGIN_SOURCE_URL,
        },
        "rig_blend": str(RIG_BLEND),
        "run_tag": args.run_tag,
        "groups": {key: meta["timing"] for key, meta in all_meta.items()},
        "sheet_mode_total_seconds": round(sheet_total, 6),
        "images_mode_total_seconds": round(images_total, 6),
        "wall_seconds_including_metadata": round(wall_seconds, 6),
        "frame_count_per_mode": len(all_meta) * len(FRAMES),
        "sheet_count": len(all_meta),
        "individual_frame_count": len(all_meta) * len(FRAMES),
    }
    (sprite_dir / "render_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    png_paths = sorted(sprite_dir.rglob("*.png"))
    hashes = {path.relative_to(ROOT).as_posix(): sha256_file(path) for path in png_paths}
    logs_dir = ROOT / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    hash_log = logs_dir / f"sprite_sheet_hashes_{args.run_tag}.json"
    hash_log.write_text(
        json.dumps(
            {
                "scheme": "sprite_sheet_maker",
                "run_tag": args.run_tag,
                "file_count": len(hashes),
                "files": hashes,
                "sheet_mode_total_seconds": round(sheet_total, 6),
                "images_mode_total_seconds": round(images_total, 6),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"[CH013][plugin] DONE png_files={len(hashes)} sheet_total={sheet_total:.3f}s "
        f"images_total={images_total:.3f}s wall={wall_seconds:.3f}s hash_log={hash_log}"
    )
    if not args.skip_comparison:
        build_comparison_images(ROOT)


if __name__ == "__main__":
    main()
