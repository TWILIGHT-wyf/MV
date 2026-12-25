#!/usr/bin/env python3
"""CH-013 输出校验器（纯 Python 标准库，不依赖 Blender / Pillow / NumPy）。

用法（在项目任意目录执行均可）：
    python experiments/ch013/validate_output.py --run-tag run3

校验内容：
  * 所有 PNG 的签名、块 CRC、IDAT 解压与五种扫描行过滤；
  * 32 张原生帧 / 32 张插件独立帧 / 4 张插件精灵图集的尺寸、RGBA 8-bit、alpha、色板；
  * 插件图集逐像素等于同组 8 张插件独立帧按列拼接；
  * 原生帧与插件帧逐像素比较（可见像素差异与 RGBA 原始差异分开统计）；
  * 每组 meta.json 的锚点投影误差、相机与渲染设置、插件行参数与 capture_items；
  * 实际 PNG SHA-256 与最新哈希日志一致；重复渲染一致性：插件比较原始 PNG 字节，
    原生比较解码后的 RGBA8 像素哈希（Blender 原生 PNG 会写入 Date/RenderTime 等元数据）；
  * 汇总原生 / 插件 Sheet 模式 / 插件 Images 模式的实测耗时。

退出码：0 = 无硬性错误；1 = 存在错误或缺少必需文件。
本脚本只读 CH-013 输出，不修改任何素材或结果。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import sys
import zlib
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
FRAMES = tuple(range(1, 9))
ANGLES = ("front", "right_front_45")
SPECS = {
    "normal": {"size": (96, 144), "anchor": (48.0, 138.0), "pixels_per_meter": 60.0},
    "close": {"size": (192, 288), "anchor": (96.0, 276.0), "pixels_per_meter": 120.0},
}
EXPECTED_ACTION = "CH013_Swing8_Loop"
EXPECTED_ANCHOR_TOLERANCE_PX = 0.01
EXPECTED_OPAQUE_HEX = (
    "191624", "383449", "47729a", "525264", "706d7b",
    "8fc4cd", "972c38", "a65750", "cc4841", "d88669",
    "e0aa5a", "f9c49a", "ffd484", "fff0d4",
)
EXPECTED_NATIVE_PNG_COUNT = len(SPECS) * len(ANGLES) * len(FRAMES)  # 32
EXPECTED_PLUGIN_PNG_COUNT = EXPECTED_NATIVE_PNG_COUNT + len(SPECS) * len(ANGLES)  # 36
KNOWN_LIMITS = (
    "仅验证 CH-013 实验：Blender 5.3.1 + Windows + 隔离 profile 中的 Sprite Sheet Maker 5.3.1。",
    "测试对象是刻意简化的纯色自发光 3D 人偶，不代表最终女主的模型、骨骼、着色器、动作或可变周期。",
    "覆盖 normal/close × front/right_front_45 × 8 帧；未覆盖 3/4、行走、跳跃、其他动作与实际 120 帧周期。",
    "渲染采用 Eevee、1 TAA sample、无抗锯齿、Standard sRGB、透明 Film、固定正交相机；不代表正式渲染画质。",
    "Sprite Sheet Maker 的像素化（to_pixelate=False）、Strips 模式、循环检测、GUI 交互与自动选择相机未验证。",
    "插件耗时包含其捕获/恢复与 PNG 拼图开销；不包含脚本启动 Blender、写 JSON 与生成对比图的时间，存在正常波动。",
)


def frame_filename(frame: int) -> str:
    return f"frame_{frame:03d}.png"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png_rgba8(path: Path) -> tuple[int, int, bytes]:
    """严格解析 RGBA 8-bit 非隔行 PNG，返回 (width, height, rgba_bytes)。"""
    data = path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("PNG 签名错误")
    pos = len(PNG_SIGNATURE)
    ihdr = None
    idat = bytearray()
    seen_iend = False
    chunk_index = 0
    while pos < len(data):
        if pos + 12 > len(data):
            raise ValueError("PNG 块头被截断")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 12 + length
        if end > len(data):
            raise ValueError(f"PNG 块数据被截断：{ctype!r}")
        payload = data[pos + 8:pos + 8 + length]
        stored_crc = struct.unpack(">I", data[pos + 8 + length:end])[0]
        actual_crc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise ValueError(f"PNG 块 {ctype!r} CRC 错误")
        if chunk_index == 0 and ctype != b"IHDR":
            raise ValueError("第一个 PNG 块不是 IHDR")
        if ctype == b"IHDR":
            if ihdr is not None:
                raise ValueError("存在重复 IHDR")
            if length != 13:
                raise ValueError("IHDR 长度错误")
            ihdr = struct.unpack(">IIBBBBB", payload)
        elif ctype == b"IDAT":
            idat.extend(payload)
        elif ctype == b"IEND":
            if length != 0:
                raise ValueError("IEND 长度不是 0")
            seen_iend = True
            pos = end
            break
        pos = end
        chunk_index += 1
    if pos != len(data):
        raise ValueError("IEND 之后存在多余数据")
    if ihdr is None or not seen_iend or not idat:
        raise ValueError("缺少 IHDR / IDAT / IEND")
    width, height, bit_depth, color_type, compression, filter_method, interlace = ihdr
    if width == 0 or height == 0:
        raise ValueError("PNG 宽高不能为 0")
    if bit_depth != 8 or color_type != 6 or interlace != 0:
        raise ValueError(
            f"仅支持 RGBA 8-bit 非隔行 PNG，实际为 bit_depth={bit_depth}, "
            f"color_type={color_type}, interlace={interlace}"
        )
    if compression != 0 or filter_method != 0:
        raise ValueError("PNG 压缩或过滤方法字段不是 0")
    try:
        raw = zlib.decompress(bytes(idat))
    except zlib.error as exc:
        raise ValueError(f"IDAT 解压失败：{exc}") from exc
    bpp = 4
    stride = width * bpp
    expected = (stride + 1) * height
    if len(raw) != expected:
        raise ValueError(f"解压数据长度错误：{len(raw)}，应为 {expected}")
    out = bytearray()
    previous = bytearray(stride)
    offset = 0
    for _row in range(height):
        filter_type = raw[offset]
        offset += 1
        row = bytearray(raw[offset:offset + stride])
        offset += stride
        if filter_type == 0:
            pass
        elif filter_type == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif filter_type == 2:
            for i in range(stride):
                row[i] = (row[i] + previous[i]) & 0xFF
        elif filter_type == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + previous[i]) >> 1)) & 0xFF
        elif filter_type == 4:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = previous[i]
                upper_left = previous[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(left, up, upper_left)) & 0xFF
        else:
            raise ValueError(f"未知 PNG 扫描行过滤类型：{filter_type}")
        out.extend(row)
        previous = row
    return width, height, bytes(out)


def pixel_stats(width: int, height: int, rgba: bytes) -> dict:
    alpha_values: set[int] = set()
    opaque_hex: set[str] = set()
    transparent = 0
    partial_alpha = 0
    transparent_rgb_nonzero = 0
    left = width
    top = height
    right = -1
    bottom = -1
    stride = width * 4
    for y in range(height):
        row_start = y * stride
        for x in range(width):
            i = row_start + x * 4
            r, g, b, a = rgba[i], rgba[i + 1], rgba[i + 2], rgba[i + 3]
            alpha_values.add(a)
            if a == 0:
                transparent += 1
                if r or g or b:
                    transparent_rgb_nonzero += 1
                continue
            if a != 255:
                partial_alpha += 1
            opaque_hex.add(f"{r:02x}{g:02x}{b:02x}")
            if x < left:
                left = x
            if x > right:
                right = x
            if y < top:
                top = y
            if y > bottom:
                bottom = y
    bbox = None if right < 0 else [left, top, right + 1, bottom + 1]
    bbox_height = None if bbox is None else bbox[3] - bbox[1]
    bbox_width = None if bbox is None else bbox[2] - bbox[0]
    return {
        "width": width,
        "height": height,
        "pixel_count": width * height,
        "transparent_pixels": transparent,
        "opaque_pixels": width * height - transparent,
        "partial_alpha_pixels": partial_alpha,
        "transparent_rgb_nonzero_pixels": transparent_rgb_nonzero,
        "alpha_values": sorted(alpha_values),
        "opaque_colors_hex": sorted(opaque_hex),
        "opaque_color_count": len(opaque_hex),
        "bbox_xyxy_exclusive": bbox,
        "bbox_width": bbox_width,
        "bbox_height": bbox_height,
    }


def compare_rgba(a: bytes, b: bytes) -> tuple[int, int]:
    """返回 (可见差异像素数, RGBA 原始差异像素数)。

    可见差异：alpha 不同，或至少一侧非透明且 RGB 不同。
    完全透明像素下方的 RGB 不同只计入 RGBA 原始差异。
    """
    if len(a) != len(b):
        raise ValueError("比较的两张图长度不同")
    visible = 0
    raw = 0
    for i in range(0, len(a), 4):
        ar, ag, ab, aa = a[i], a[i + 1], a[i + 2], a[i + 3]
        br, bg, bb, ba = b[i], b[i + 1], b[i + 2], b[i + 3]
        if ar == br and ag == bg and ab == bb and aa == ba:
            continue
        raw += 1
        if aa != ba or (aa != 0 and (ar != br or ag != bg or ab != bb)):
            visible += 1
    return visible, raw


def row_interleave_sheet(frame_bytes: list[bytes], width: int, height: int) -> bytes:
    """按单行 8 列把独立帧拼成图集：每行依次取各帧该行的 width*4 字节。"""
    row_stride = width * 4
    out = bytearray()
    for y in range(height):
        for frame in frame_bytes:
            start = y * row_stride
            out.extend(frame[start:start + row_stride])
    return bytes(out)


def _load_json(path: Path, errors: list[str], label: str) -> dict | None:
    if not path.is_file():
        errors.append(f"缺少 {label}：{path.as_posix()}")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{label} 读取失败：{exc}")
        return None
    if not isinstance(data, dict):
        errors.append(f"{label} 顶层不是对象")
        return None
    return data


def _anchor_check(meta: dict | None, spec_cfg: dict, errors: list[str], label: str) -> dict:
    result = {
        "available": False,
        "max_error_px": None,
        "anchor_px_per_frame": [],
        "within_tolerance": False,
    }
    if meta is None:
        return result
    frames = meta.get("frames")
    if not isinstance(frames, list) or len(frames) != len(FRAMES):
        errors.append(f"{label} 的 frames 元数据不是 8 帧")
        return result
    anchor_x, anchor_y = spec_cfg["anchor"]
    max_error = 0.0
    anchors: list[list[float]] = []
    ok = True
    for expected_frame, item in zip(FRAMES, frames):
        if not isinstance(item, dict):
            errors.append(f"{label} 第 {expected_frame} 帧元数据不是对象")
            ok = False
            continue
        if item.get("frame") != expected_frame:
            errors.append(f"{label} 帧序错误：期望 {expected_frame}，实际 {item.get('frame')!r}")
            ok = False
        anchor_px = item.get("anchor_px")
        if not (isinstance(anchor_px, list) and len(anchor_px) == 2
                and all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in anchor_px)):
            errors.append(f"{label} 第 {expected_frame} 帧缺少合法 anchor_px")
            ok = False
            continue
        anchors.append([float(anchor_px[0]), float(anchor_px[1])])
        error = math.hypot(anchor_px[0] - anchor_x, anchor_px[1] - anchor_y)
        max_error = max(max_error, error)
        if error > EXPECTED_ANCHOR_TOLERANCE_PX:
            errors.append(
                f"{label} 第 {expected_frame} 帧锚点误差 {error:.4f}px 超过 {EXPECTED_ANCHOR_TOLERANCE_PX}px"
            )
            ok = False
    if meta.get("action") != EXPECTED_ACTION:
        errors.append(f"{label} 的 Action 不是 {EXPECTED_ACTION}")
        ok = False
    result.update({
        "available": True,
        "max_error_px": round(max_error, 6),
        "anchor_px_per_frame": anchors,
        "within_tolerance": ok,
    })
    return result


def _plugin_settings_check(meta: dict | None, native_meta: dict | None, key: str,
                           angle: str, errors: list[str]) -> dict:
    result = {"checked": False, "row_summary": {}, "capture_object_count": None}
    if meta is None:
        return result
    plugin = meta.get("plugin") if isinstance(meta.get("plugin"), dict) else {}
    row = plugin.get("row_settings") if isinstance(plugin.get("row_settings"), dict) else {}
    expected_values = {
        "enabled": True,
        "to_auto_capture": False,
        "frame_selection_mode": "Custom Range",
        "frame_start": FRAMES[0],
        "frame_end": FRAMES[-1],
        "max_columns": len(FRAMES),
        "image_margin": 0,
        "row_margin": 0,
        "sub_row_margin": 0,
        "label_font_size": 0,
        "label_margin": 0,
        "sprite_consistency": "Row Consistent",
        "sprite_align": "Bottom Center",
        "to_pixelate": False,
        "to_flip_h": False,
        "to_flip_v": False,
    }
    for field, expected in expected_values.items():
        if row.get(field) != expected:
            errors.append(f"{key}: 插件行参数 {field}={row.get(field)!r}，期望 {expected!r}")
    if row.get("label") not in ("", None):
        errors.append(f"{key}: 插件行 label 应为空，实际 {row.get('label')!r}")
    if plugin.get("background_color") != [0.0, 0.0, 0.0, 0.0]:
        errors.append(f"{key}: 插件背景色不是透明 (0,0,0,0)")
    if plugin.get("surrounding_margins") != [0, 0, 0, 0]:
        errors.append(f"{key}: 插件四周外扩 margin 不是 0")
    if plugin.get("pixelation_enabled") is not False:
        errors.append(f"{key}: 插件 meta 未声明 pixelation_enabled=False")
    capture_items = row.get("capture_items")
    if not isinstance(capture_items, list):
        errors.append(f"{key}: 插件行缺少 capture_items 列表")
        capture_items = []
    objects = [item.get("object") for item in capture_items if isinstance(item, dict)]
    action_items = [item for item in capture_items if isinstance(item, dict) and item.get("action")]
    if len(objects) != 18 or len(set(objects)) != 18:
        errors.append(f"{key}: 插件应捕获 17 个网格 + 1 个骨架（18 个唯一对象），实际 {len(objects)}")
    if len(action_items) != 1 or action_items[0].get("action") != EXPECTED_ACTION:
        errors.append(f"{key}: 插件 capture_items 中应恰好有 1 个骨架项绑定 {EXPECTED_ACTION}")
    elif action_items[0].get("object") != "CH013_PuppetRig":
        errors.append(f"{key}: 绑定动作的对象不是 CH013_PuppetRig")
    if meta.get("camera") != f"CH013_Cam_{angle}":
        errors.append(f"{key}: 插件 meta 相机为 {meta.get('camera')!r}，期望 CH013_Cam_{angle}")
    if native_meta is not None:
        if native_meta.get("render_settings") != meta.get("render_settings"):
            errors.append(f"{key}: 插件与原生 meta 的 render_settings 不一致")
        if native_meta.get("camera_data") != meta.get("camera_data"):
            errors.append(f"{key}: 插件与原生 meta 的 camera_data 不一致")
        if native_meta.get("anchor") != meta.get("anchor") or native_meta.get("size") != meta.get("size"):
            errors.append(f"{key}: 插件与原生 meta 的锚点或尺寸不一致")
    result.update({
        "checked": True,
        "row_summary": {field: row.get(field) for field in expected_values},
        "label": row.get("label"),
        "capture_object_count": len(objects),
        "action": action_items[0].get("action") if len(action_items) == 1 else None,
    })
    return result


def _bbox_summary_for_frames(frame_stats: list[dict]) -> dict:
    boxes = [item["bbox_xyxy_exclusive"] for item in frame_stats]
    unique = sorted({json.dumps(box) for box in boxes})
    parsed = [json.loads(item) for item in unique]
    return {
        "per_frame": {str(item["frame"]): item["bbox_xyxy_exclusive"] for item in frame_stats},
        "unique_bboxes": parsed,
        "same_across_frames": len(parsed) == 1,
    }


def _validate_alpha_and_palette(entry: str, stats: dict, errors: list[str]) -> None:
    invalid_alpha = sorted(set(stats["alpha_values"]) - {0, 255})
    if invalid_alpha:
        errors.append(f"{entry} 存在非 0/255 的 alpha 值：{invalid_alpha}")
    if stats["partial_alpha_pixels"]:
        errors.append(f"{entry} 存在半透明像素：{stats['partial_alpha_pixels']}")
    if stats["opaque_pixels"] == 0:
        errors.append(f"{entry} 完全透明")
    unknown = sorted(set(stats["opaque_colors_hex"]) - set(EXPECTED_OPAQUE_HEX))
    if unknown:
        errors.append(f"{entry} 存在测试人偶色板之外的不透明颜色：{unknown}")


def validate_group(root: Path, spec_name: str, angle: str, errors: list[str]) -> dict:
    spec_cfg = SPECS[spec_name]
    width, height = spec_cfg["size"]
    key = f"{spec_name}/{angle}"
    native_dir = root / "native" / spec_name / angle
    plugin_dir = root / "sprite_sheet" / spec_name / angle
    native_meta = _load_json(native_dir / "meta.json", errors, f"{key} 原生 meta.json")
    plugin_meta = _load_json(plugin_dir / "meta.json", errors, f"{key} 插件 meta.json")

    anchor_native = _anchor_check(native_meta, spec_cfg, errors, f"{key} 原生")
    anchor_plugin = _anchor_check(plugin_meta, spec_cfg, errors, f"{key} 插件")
    plugin_settings = _plugin_settings_check(plugin_meta, native_meta, key, angle, errors)

    native_rgba: dict[int, bytes | None] = {}
    plugin_rgba: dict[int, bytes | None] = {}
    frame_records: list[dict] = []
    native_frame_stats: list[dict] = []
    plugin_frame_stats: list[dict] = []

    for frame in FRAMES:
        native_path = native_dir / frame_filename(frame)
        plugin_path = plugin_dir / "frames" / frame_filename(frame)
        native_image = None
        plugin_image = None
        if not native_path.is_file():
            errors.append(f"缺少原生帧：{native_path.as_posix()}")
        else:
            try:
                native_image = read_png_rgba8(native_path)
            except (OSError, ValueError) as exc:
                errors.append(f"原生帧解析失败 {native_path.as_posix()}：{exc}")
        if not plugin_path.is_file():
            errors.append(f"缺少插件帧：{plugin_path.as_posix()}")
        else:
            try:
                plugin_image = read_png_rgba8(plugin_path)
            except (OSError, ValueError) as exc:
                errors.append(f"插件帧解析失败 {plugin_path.as_posix()}：{exc}")
        if native_image is not None and native_image[:2] != (width, height):
            errors.append(f"{key} 原生第 {frame} 帧尺寸 {native_image[:2]}，期望 {(width, height)}")
            native_image = None
        if plugin_image is not None and plugin_image[:2] != (width, height):
            errors.append(f"{key} 插件第 {frame} 帧尺寸 {plugin_image[:2]}，期望 {(width, height)}")
            plugin_image = None
        native_rgba[frame] = None if native_image is None else native_image[2]
        plugin_rgba[frame] = None if plugin_image is None else plugin_image[2]
        record: dict = {"frame": frame}
        if native_image is not None:
            stats = pixel_stats(width, height, native_rgba[frame])
            stats["frame"] = frame
            native_frame_stats.append(stats)
            _validate_alpha_and_palette(f"{key} 原生 f{frame:03d}", stats, errors)
            record["native"] = stats
        if plugin_image is not None:
            stats = pixel_stats(width, height, plugin_rgba[frame])
            stats["frame"] = frame
            plugin_frame_stats.append(stats)
            _validate_alpha_and_palette(f"{key} 插件 f{frame:03d}", stats, errors)
            record["plugin"] = stats
        if native_rgba[frame] is not None and plugin_rgba[frame] is not None:
            visible, raw = compare_rgba(native_rgba[frame], plugin_rgba[frame])
            pixels = width * height
            record["comparison"] = {
                "visible_diff_pixels": visible,
                "visible_diff_percent": round(visible / pixels * 100.0, 6),
                "rgba_diff_pixels": raw,
                "rgba_diff_percent": round(raw / pixels * 100.0, 6),
                "native_bbox": record.get("native", {}).get("bbox_xyxy_exclusive"),
                "plugin_bbox": record.get("plugin", {}).get("bbox_xyxy_exclusive"),
            }
        frame_records.append(record)

    # 插件图集：尺寸、像素统计、与独立帧精确拼接比较、与原生可见比较。
    sheet_path = plugin_dir / "sheet" / "sheet.png"
    sheet_info: dict = {
        "file": sheet_path.relative_to(root).as_posix(),
        "expected_width": width * len(FRAMES),
        "expected_height": height,
        "size_ok": False,
        "equals_plugin_frames_exactly": False,
        "visible_diff_pixels_vs_plugin_frames": None,
        "rgba_diff_pixels_vs_plugin_frames": None,
        "visible_diff_pixels_vs_native_frames": None,
        "pixels_total": width * height * len(FRAMES),
    }
    sheet_rgba = None
    if not sheet_path.is_file():
        errors.append(f"缺少插件精灵图集：{sheet_path.as_posix()}")
    else:
        try:
            sheet_rgba = read_png_rgba8(sheet_path)
        except (OSError, ValueError) as exc:
            errors.append(f"插件精灵图集解析失败 {sheet_path.as_posix()}：{exc}")
    if sheet_rgba is not None:
        sheet_width, sheet_height, sheet_bytes = sheet_rgba
        sheet_info["size_ok"] = (sheet_width, sheet_height) == (width * len(FRAMES), height)
        sheet_info["actual_size"] = [sheet_width, sheet_height]
        if not sheet_info["size_ok"]:
            errors.append(
                f"{key} 插件图集尺寸 {(sheet_width, sheet_height)}，期望 {(width * len(FRAMES), height)}"
            )
        else:
            sheet_stats = pixel_stats(sheet_width, sheet_height, sheet_bytes)
            sheet_info["stats"] = sheet_stats
            _validate_alpha_and_palette(f"{key} 插件图集", sheet_stats, errors)
            if all(plugin_rgba[frame] is not None for frame in FRAMES):
                joined = row_interleave_sheet([plugin_rgba[frame] for frame in FRAMES], width, height)
                visible, raw = compare_rgba(sheet_bytes, joined)
                sheet_info["equals_plugin_frames_exactly"] = raw == 0
                sheet_info["visible_diff_pixels_vs_plugin_frames"] = visible
                sheet_info["rgba_diff_pixels_vs_plugin_frames"] = raw
                if raw != 0:
                    errors.append(
                        f"{key} 插件图集与独立帧拼接不一致：可见差 {visible} px，RGBA 差 {raw} px"
                    )
            if all(native_rgba[frame] is not None for frame in FRAMES):
                joined_native = row_interleave_sheet([native_rgba[frame] for frame in FRAMES], width, height)
                visible, raw = compare_rgba(sheet_bytes, joined_native)
                sheet_info["visible_diff_pixels_vs_native_frames"] = visible
                sheet_info["rgba_diff_pixels_vs_native_frames"] = raw
        if plugin_meta is not None:
            outputs = plugin_meta.get("outputs", {})
            if outputs.get("sheet_size") != [width * len(FRAMES), height]:
                errors.append(f"{key}: 插件 meta 的 sheet_size 与预期不符")
            if outputs.get("frames") != [frame_filename(frame) for frame in FRAMES]:
                errors.append(f"{key}: 插件 meta 的 frames 列表与预期不符")

    comparisons = [record["comparison"] for record in frame_records if "comparison" in record]
    pixels_per_frame = width * height
    total_pixels = pixels_per_frame * len(comparisons)
    total_visible = sum(item["visible_diff_pixels"] for item in comparisons)
    total_rgba = sum(item["rgba_diff_pixels"] for item in comparisons)
    max_visible = max((item["visible_diff_pixels"] for item in comparisons), default=None)
    max_rgba = max((item["rgba_diff_pixels"] for item in comparisons), default=None)
    comparison_summary = {
        "frames_compared": len(comparisons),
        "total_pixels": total_pixels,
        "visible_diff_pixels": total_visible,
        "visible_diff_percent": round(total_visible / total_pixels * 100.0, 6) if total_pixels else None,
        "rgba_diff_pixels": total_rgba,
        "rgba_diff_percent": round(total_rgba / total_pixels * 100.0, 6) if total_pixels else None,
        "max_visible_diff_pixels_single_frame": max_visible,
        "max_visible_diff_percent_single_frame": (
            round(max_visible / pixels_per_frame * 100.0, 6) if max_visible is not None else None
        ),
        "max_rgba_diff_pixels_single_frame": max_rgba,
        "max_rgba_diff_percent_single_frame": (
            round(max_rgba / pixels_per_frame * 100.0, 6) if max_rgba is not None else None
        ),
        "frames_with_visible_diff": sum(1 for item in comparisons if item["visible_diff_pixels"] > 0),
        "bbox_mismatch_frames": sum(1 for item in comparisons if item["native_bbox"] != item["plugin_bbox"]),
    }

    native_bbox = _bbox_summary_for_frames(native_frame_stats) if len(native_frame_stats) == len(FRAMES) else None
    plugin_bbox = _bbox_summary_for_frames(plugin_frame_stats) if len(plugin_frame_stats) == len(FRAMES) else None
    native_colors = sorted({color for stats in native_frame_stats for color in stats["opaque_colors_hex"]})
    plugin_colors = sorted({color for stats in plugin_frame_stats for color in stats["opaque_colors_hex"]})
    return {
        "spec": spec_name,
        "angle": angle,
        "size": [width, height],
        "anchor_expected": list(spec_cfg["anchor"]),
        "frames_expected": list(FRAMES),
        "anchor": {"native": anchor_native, "plugin": anchor_plugin},
        "plugin_settings": plugin_settings,
        "native_colors_hex": native_colors,
        "plugin_colors_hex": plugin_colors,
        "native_bbox": native_bbox,
        "plugin_bbox": plugin_bbox,
        "sheet": sheet_info,
        "comparison": comparison_summary,
        "frames": frame_records,
    }


def _hash_log_validation(
    root: Path,
    prefix: str,
    latest_tag: str,
    expected_count: int,
    actual_files: dict[str, str],
    errors: list[str],
    warnings: list[str],
    actual_pixels: dict[str, str] | None = None,
) -> dict:
    logs = root / "logs"
    latest_path = logs / f"{prefix}_{latest_tag}.json"
    result: dict = {
        "hash_log": latest_path.relative_to(root).as_posix(),
        "expected_png_count": expected_count,
        "actual_png_count": len(actual_files),
        "latest_log_present": latest_path.is_file(),
        "latest_log_matches_actual_files": False,
        "latest_log_matches_actual_pixels": None,
        "hash_basis": None,
        "reference_log": None,
        "reference_tag": None,
        "identical_files_vs_reference": None,
        "changed_files": [],
        "missing_in_latest": [],
        "extra_in_latest": [],
        "latest_files_mismatching_actual": [],
        "raw_identical_files_vs_earliest": None,
        "raw_changed_files_vs_earliest": [],
        "deterministic": None,
    }
    if len(actual_files) != expected_count:
        errors.append(f"{prefix}: 实际 PNG 数量 {len(actual_files)}，期望 {expected_count}")
    latest = _load_json(latest_path, errors, f"{prefix} 最新哈希日志")
    if latest is None:
        return result
    latest_files = latest.get("files")
    if not isinstance(latest_files, dict):
        errors.append(f"{prefix}: 最新哈希日志缺少 files 对象")
        return result
    result["latest_log_file_count"] = latest.get("file_count")
    result["latest_log_run_tag"] = latest.get("run_tag")
    if latest.get("file_count") != expected_count or len(latest_files) != expected_count:
        errors.append(
            f"{prefix}: 最新哈希日志数量 {latest.get('file_count')} / {len(latest_files)}，期望 {expected_count}"
        )
    if latest.get("run_tag") != latest_tag:
        errors.append(f"{prefix}: 最新哈希日志 run_tag={latest.get('run_tag')!r}，期望 {latest_tag!r}")
    mismatch_actual = sorted(
        key for key in set(latest_files) | set(actual_files)
        if latest_files.get(key) != actual_files.get(key)
    )
    result["latest_files_mismatching_actual"] = mismatch_actual
    result["latest_log_matches_actual_files"] = not mismatch_actual
    if mismatch_actual:
        errors.append(f"{prefix}: 最新哈希日志与实际 PNG 不一致：{mismatch_actual[:8]}")
    latest_pixels = latest.get("pixels") if actual_pixels is not None else None
    if actual_pixels is not None:
        if not isinstance(latest_pixels, dict):
            errors.append(f"{prefix}: 最新哈希日志缺少 pixels 对象（解码 RGBA 哈希）")
        else:
            result["latest_log_pixel_count"] = len(latest_pixels)
            if len(latest_pixels) != expected_count:
                errors.append(f"{prefix}: 最新哈希日志 pixels 数量 {len(latest_pixels)}，期望 {expected_count}")
            mismatch_pixels = sorted(
                key for key in set(latest_pixels) | set(actual_pixels)
                if latest_pixels.get(key) != actual_pixels.get(key)
            )
            result["latest_pixels_mismatching_actual"] = mismatch_pixels
            result["latest_log_matches_actual_pixels"] = not mismatch_pixels
            if mismatch_pixels:
                errors.append(f"{prefix}: 最新哈希日志 pixels 与实际 PNG 解码像素不一致：{mismatch_pixels[:8]}")

    # Collect earlier runs for this scheme, oldest first.
    previous: list[tuple[str, dict]] = []
    for path in logs.glob(f"{prefix}_*.json"):
        if path.name == latest_path.name:
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict) and isinstance(payload.get("files"), dict):
            previous.append((path.name, payload))
    previous.sort(key=lambda item: (logs / item[0]).stat().st_mtime)

    if actual_pixels is not None and isinstance(latest_pixels, dict):
        basis = "pixels"
        reference_name = None
        reference_tag_value = None
        reference_files = None
        for name, payload in reversed(previous):
            candidate = payload.get("pixels")
            if isinstance(candidate, dict) and len(candidate) == expected_count:
                reference_name = name
                reference_tag_value = payload.get("run_tag")
                reference_files = candidate
                break
    else:
        basis = "files"
        reference_name = None
        reference_tag_value = None
        reference_files = None
        for name, payload in reversed(previous):
            candidate = payload.get("files")
            if isinstance(candidate, dict) and len(candidate) == expected_count:
                reference_name = name
                reference_tag_value = payload.get("run_tag")
                reference_files = candidate
                break
    result["hash_basis"] = basis
    if reference_files is None:
        if latest_tag == "run1" and not previous:
            warnings.append(f"{prefix}: latest_tag=run1，未做两次重复渲染哈希比较")
        else:
            warnings.append(f"{prefix}: 未找到可比较的上一轮 {basis} 哈希日志")
        return result

    reference_path = logs / reference_name
    result["reference_log"] = reference_path.relative_to(root).as_posix()
    result["reference_tag"] = reference_tag_value
    latest_side = latest_pixels if basis == "pixels" else latest_files
    missing = sorted(set(reference_files) - set(latest_side))
    extra = sorted(set(latest_side) - set(reference_files))
    shared = sorted(set(reference_files) & set(latest_side))
    changed = sorted(key for key in shared if reference_files[key] != latest_side[key])
    identical = len(shared) - len(changed)
    latest_side_ok = basis != "pixels" or result["latest_log_matches_actual_pixels"] is True
    result.update({
        "identical_files_vs_reference": identical,
        "changed_files": changed,
        "missing_in_latest": missing,
        "extra_in_latest": extra,
        "deterministic": not (missing or extra or changed) and latest_side_ok,
    })

    # Raw PNG bytes are reported separately: native Blender PNGs carry tEXt/eXIf metadata.
    earliest_name, earliest_payload = previous[0]
    earliest_files = earliest_payload.get("files") if isinstance(earliest_payload.get("files"), dict) else {}
    raw_shared = sorted(set(earliest_files) & set(latest_files))
    raw_changed = sorted(key for key in raw_shared if earliest_files[key] != latest_files[key])
    result["raw_identical_files_vs_earliest"] = len(raw_shared) - len(raw_changed)
    result["raw_changed_files_vs_earliest"] = raw_changed
    result["earliest_reference_log"] = (logs / earliest_name).relative_to(root).as_posix()

    if changed or missing or extra:
        basis_label = "解码 RGBA 像素哈希" if basis == "pixels" else "原始文件哈希"
        errors.append(
            f"{prefix}: {reference_tag_value} 与 {latest_tag} 的{basis_label}不一致"
            f"（变化 {len(changed)}，缺失 {len(missing)}，新增 {len(extra)}）"
        )
    elif basis == "pixels" and raw_changed:
        warnings.append(
            f"{prefix}: 与 {reference_tag_value} 相比原始 PNG 字节变化 {len(raw_changed)}/{expected_count} 项"
            "（Blender 写入 Date/RenderTime/tEXt 等元数据）；解码 RGBA 像素哈希 100% 一致。"
        )
    return result


def _collect_timing(root: Path, errors: list[str]) -> dict:
    native_summary = _load_json(root / "native" / "render_summary.json", errors, "原生渲染汇总")
    plugin_summary = _load_json(root / "sprite_sheet" / "render_summary.json", errors, "插件渲染汇总")
    result: dict = {
        "native": None,
        "plugin_sheet": None,
        "plugin_images": None,
        "plugin_sheet_plus_images": None,
        "note": (
            "原生每帧 = 一次 render(write_still=True)；插件 Sheet 模式与 Images 模式各自都渲染全部 32 帧并额外拼图/落盘。"
            " 若两种插件产物都要，时间应相加；只比较渲染耗时请分别对比。耗时包含各自开销，不能作严格同条件基准。"
        ),
    }
    native_frames = EXPECTED_NATIVE_PNG_COUNT
    if native_summary is not None and isinstance(native_summary.get("total_render_seconds"), (int, float)):
        total = float(native_summary["total_render_seconds"])
        groups = native_summary.get("groups", {})
        result["native"] = {
            "total_seconds": round(total, 6),
            "frames": native_frames,
            "average_seconds_per_frame": round(total / native_frames, 6),
            "groups": {
                key: {
                    "total_seconds": value.get("total_seconds"),
                    "average_seconds": value.get("average_seconds"),
                    "per_frame_seconds": value.get("per_frame_seconds"),
                }
                for key, value in groups.items() if isinstance(value, dict)
            },
            "run_tag": native_summary.get("run_tag"),
        }
    else:
        errors.append("原生渲染汇总缺少 total_render_seconds")
    if plugin_summary is not None and isinstance(plugin_summary.get("sheet_mode_total_seconds"), (int, float)):
        sheet_total = float(plugin_summary["sheet_mode_total_seconds"])
        images_total = float(plugin_summary.get("images_mode_total_seconds", 0.0))
        result["plugin_sheet"] = {
            "total_seconds": round(sheet_total, 6),
            "frames": native_frames,
            "average_seconds_per_frame": round(sheet_total / native_frames, 6),
            "run_tag": plugin_summary.get("run_tag"),
        }
        result["plugin_images"] = {
            "total_seconds": round(images_total, 6),
            "frames": native_frames,
            "average_seconds_per_frame": round(images_total / native_frames, 6),
            "run_tag": plugin_summary.get("run_tag"),
        }
        result["plugin_sheet_plus_images"] = round(sheet_total + images_total, 6)
        result["plugin_groups"] = plugin_summary.get("groups")
    else:
        errors.append("插件渲染汇总缺少 sheet_mode_total_seconds / images_mode_total_seconds")
    return result


def validate(root: Path, latest_tag: str) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    groups: dict[str, dict] = {}
    for spec_name in SPECS:
        for angle in ANGLES:
            key = f"{spec_name}/{angle}"
            groups[key] = validate_group(root, spec_name, angle, errors)

    temp_leftovers = sorted(
        path.relative_to(root).as_posix()
        for path in (root / "sprite_sheet").rglob("*")
        if path.is_dir() and (path.name.startswith(".plugin_tmp") or path.name == "SpriteSheetMakerTemp")
    ) if (root / "sprite_sheet").is_dir() else []
    if temp_leftovers:
        errors.append(f"插件输出目录残留临时文件夹：{temp_leftovers}")

    # 哈希与实际文件核对。
    native_files: dict[str, str] = {}
    native_pixels: dict[str, str] = {}
    if (root / "native").is_dir():
        for path in sorted((root / "native").glob("*/*/frame_*.png")):
            rel = path.relative_to(root).as_posix()
            native_files[rel] = sha256_file(path)
            try:
                _width, _height, rgba = read_png_rgba8(path)
                native_pixels[rel] = sha256_bytes(rgba)
            except (OSError, ValueError):
                pass  # decode error is already reported by validate_group
    plugin_files = {}
    if (root / "sprite_sheet").is_dir():
        for path in sorted((root / "sprite_sheet").glob("*/*/frames/frame_*.png")):
            plugin_files[path.relative_to(root).as_posix()] = sha256_file(path)
        for path in sorted((root / "sprite_sheet").glob("*/*/sheet/sheet.png")):
            plugin_files[path.relative_to(root).as_posix()] = sha256_file(path)
    determinism = {
        "native": _hash_log_validation(
            root, "native_hashes", latest_tag, EXPECTED_NATIVE_PNG_COUNT,
            native_files, errors, warnings, actual_pixels=native_pixels,
        ),
        "sprite_sheet_maker": _hash_log_validation(
            root, "sprite_sheet_hashes", latest_tag, EXPECTED_PLUGIN_PNG_COUNT,
            plugin_files, errors, warnings,
        ),
    }

    total_pixels = sum(group["comparison"]["total_pixels"] for group in groups.values())
    total_visible = sum(group["comparison"]["visible_diff_pixels"] for group in groups.values())
    total_rgba = sum(group["comparison"]["rgba_diff_pixels"] for group in groups.values())
    compare_groups = [group["comparison"] for group in groups.values()]
    max_visible = max((item["max_visible_diff_pixels_single_frame"] or 0 for item in compare_groups), default=0)
    max_rgba = max((item["max_rgba_diff_pixels_single_frame"] or 0 for item in compare_groups), default=0)
    aggregate = {
        "total_frames_compared_per_mode": sum(item["frames_compared"] for item in compare_groups),
        "total_pixels_compared": total_pixels,
        "visible_diff_pixels": total_visible,
        "visible_diff_percent": round(total_visible / total_pixels * 100.0, 6) if total_pixels else None,
        "rgba_diff_pixels": total_rgba,
        "rgba_diff_percent": round(total_rgba / total_pixels * 100.0, 6) if total_pixels else None,
        "max_visible_diff_pixels_single_frame": max_visible,
        "max_visible_diff_percent_single_frame": None,
        "max_rgba_diff_pixels_single_frame": max_rgba,
        "frames_with_visible_diff": sum(item["frames_with_visible_diff"] for item in compare_groups),
        "bbox_mismatch_frames": sum(item["bbox_mismatch_frames"] for item in compare_groups),
        "all_sheets_equal_plugin_frame_concats": all(group["sheet"]["equals_plugin_frames_exactly"] for group in groups.values()),
    }
    # 单帧最大差异百分比按各自画布像素数计算后取最大，避免 normal/close 混算。
    aggregate["max_visible_diff_percent_single_frame"] = max(
        (item["max_visible_diff_percent_single_frame"] or 0.0 for item in compare_groups), default=0.0
    )
    aggregate["max_rgba_diff_percent_single_frame"] = max(
        (item["max_rgba_diff_percent_single_frame"] or 0.0 for item in compare_groups), default=0.0
    )
    if total_visible:
        warnings.append(
            f"原生与插件存在可见像素差异：{total_visible}/{total_pixels} px（{aggregate['visible_diff_percent']:.6f}%），详见第 4 节"
        )
    if not aggregate["all_sheets_equal_plugin_frame_concats"]:
        errors.append("至少一张插件精灵图集与独立帧拼接不逐像素一致")

    timing = _collect_timing(root, errors)
    report = {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "experiment_root": str(root),
        "latest_run_tag": latest_tag,
        "expected_png_counts": {
            "native_frames": EXPECTED_NATIVE_PNG_COUNT,
            "plugin_frames": EXPECTED_NATIVE_PNG_COUNT,
            "plugin_sheets": len(SPECS) * len(ANGLES),
            "plugin_png_total": EXPECTED_PLUGIN_PNG_COUNT,
        },
        "expected_opaque_palette_hex": list(EXPECTED_OPAQUE_HEX),
        "groups": groups,
        "aggregate": aggregate,
        "determinism": determinism,
        "temp_folders_remaining": temp_leftovers,
        "timing": timing,
        "known_limits": list(KNOWN_LIMITS),
    }
    return report


def _fmt_bbox(bbox: list[int] | None) -> str:
    if bbox is None:
        return "无"
    left, top, right, bottom = bbox
    return f"x[{left},{right}) y[{top},{bottom}) {right - left}×{bottom - top}"


def _fmt_bbox_unique(summary: dict | None) -> str:
    if not summary:
        return "无数据"
    values = summary["unique_bboxes"]
    if len(values) == 1:
        bbox = values[0]
        return (
            f"x={bbox[0]}..{bbox[2]} y={bbox[1]}..{bbox[3]}（宽 {bbox[2] - bbox[0]}，高 {bbox[3] - bbox[1]}）"
        )
    return f"{len(values)} 种（见 JSON per_frame）"


def render_report(report: dict) -> str:
    lines: list[str] = []
    aggregate = report["aggregate"]
    timing = report["timing"]
    lines.append("=" * 92)
    lines.append(" CH-013 角色精灵渲染方案验证报告（native vs Sprite Sheet Maker 5.3.1）")
    lines.append("=" * 92)
    lines.append(f"实验目录 : {report['experiment_root']}")
    lines.append(f"生成时间 : {report['generated_at']}")
    lines.append(f"最新轮次 : {report['latest_run_tag']}（与上一轮同方案日志比较哈希）")
    lines.append("")
    lines.append("一、总体判定")
    lines.append("-" * 92)
    lines.append(f"结果：{'通过（PASS）' if report['ok'] else '未通过（FAIL）'}   错误 {len(report['errors'])} 项，警告 {len(report['warnings'])} 项")
    if report["errors"]:
        for item in report["errors"]:
            lines.append(f"  [错误] {item}")
    if report["warnings"]:
        for item in report["warnings"]:
            lines.append(f"  [警告] {item}")
    if not report["errors"] and not report["warnings"]:
        lines.append("  无错误、无警告。")
    lines.append("")
    lines.append("二、输出清单与逐组尺寸/锚点")
    lines.append("-" * 92)
    exp = report["expected_png_counts"]
    lines.append(
        f"期望：原生帧 {exp['native_frames']}；插件独立帧 {exp['plugin_frames']}；"
        f"插件图集 {exp['plugin_sheets']}；插件 PNG 合计 {exp['plugin_png_total']}。"
    )
    lines.append("规格/角度              画布(px)    原生锚点误差   插件锚点误差   插件图集尺寸       图集=拼接 临时残留")
    for key, group in report["groups"].items():
        width, height = group["size"]
        sheet = group["sheet"]
        sheet_size = (
            f"{sheet.get('actual_size', [0, 0])[0]}×{sheet.get('actual_size', [0, 0])[1]}"
            if "actual_size" in sheet else "缺失/非法"
        )
        na = group["anchor"]["native"]["max_error_px"]
        pa = group["anchor"]["plugin"]["max_error_px"]
        na_text = "无数据" if na is None else f"{na:.6f} px"
        pa_text = "无数据" if pa is None else f"{pa:.6f} px"
        lines.append(
            f"{key:<22} {width:>3}×{height:<3}    {na_text:<12}  {pa_text:<12}  "
            f"{sheet_size:<17}  {'是' if sheet['equals_plugin_frames_exactly'] else '否':<8} "
            f"{'无' if not report['temp_folders_remaining'] else str(len(report['temp_folders_remaining']))}"
        )
    lines.append("")
    lines.append("三、原生帧 / 插件独立帧 / 插件图集：Alpha、颜色数量与透明包围盒")
    lines.append("-" * 92)
    for key, group in report["groups"].items():
        width, height = group["size"]
        sheet = group["sheet"]
        sheet_stats = sheet.get("stats")
        lines.append(f"[{key}]  画布 {width}×{height}，期望锚点 {tuple(group['anchor_expected'])}")
        lines.append(
            f"  颜色（不透明，两套合计）: 原生 {len(group['native_colors_hex'])} 种 / 插件 {len(group['plugin_colors_hex'])} 种"
            f"（测试人偶允许 14 种，含重合色板）"
        )
        lines.append(
            f"  原生帧包围盒 : {_fmt_bbox_unique(group['native_bbox'])}"
            f"；8 帧完全一致={group['native_bbox']['same_across_frames'] if group['native_bbox'] else '无数据'}"
        )
        lines.append(
            f"  插件帧包围盒 : {_fmt_bbox_unique(group['plugin_bbox'])}"
            f"；8 帧完全一致={group['plugin_bbox']['same_across_frames'] if group['plugin_bbox'] else '无数据'}"
        )
        if sheet_stats:
            lines.append(
                f"  插件图集     : alpha={sheet_stats['alpha_values']}，半透明={sheet_stats['partial_alpha_pixels']}，"
                f"不透明颜色={sheet_stats['opaque_color_count']}，透明像素={sheet_stats['transparent_pixels']}/"
                f"{sheet_stats['pixel_count']}，透明像素下非零RGB={sheet_stats['transparent_rgb_nonzero_pixels']}"
            )
        plugin_settings = group["plugin_settings"]
        lines.append(
            f"  插件设置     : capture_items={plugin_settings.get('capture_object_count')}，"
            f"action={plugin_settings.get('action')}，pixelate={plugin_settings.get('row_summary', {}).get('to_pixelate')}，"
            f"row label={plugin_settings.get('label')!r}，max_columns={plugin_settings.get('row_summary', {}).get('max_columns')}"
        )
    lines.append("")
    lines.append("四、原生渲染 vs Sprite Sheet Maker：逐像素差异")
    lines.append("-" * 92)
    lines.append("可见差异 = alpha 不同，或非透明区 RGB 不同；RGBA 原始差异另计（含 alpha=0 下的隐藏 RGB）。")
    lines.append("组                     比较帧数   可见差像素/总像素            可见差%       RGBA差像素    RGBA差%     最大单帧可见差   最大单帧RGBA差")
    for key, group in report["groups"].items():
        item = group["comparison"]
        max_vis = item["max_visible_diff_pixels_single_frame"]
        max_raw = item["max_rgba_diff_pixels_single_frame"]
        max_vis_text = "无" if max_vis is None else f"{max_vis} ({item['max_visible_diff_percent_single_frame']:.6f}%)"
        max_raw_text = "无" if max_raw is None else f"{max_raw} ({item['max_rgba_diff_percent_single_frame']:.6f}%)"
        lines.append(
            f"{key:<22} {item['frames_compared']:>4}      "
            f"{item['visible_diff_pixels']:>7}/{item['total_pixels']:<9}         "
            f"{item['visible_diff_percent']:>9.6f}%   {item['rgba_diff_pixels']:>8}    "
            f"{item['rgba_diff_percent']:>9.6f}%   {max_vis_text:<20} {max_raw_text}"
        )
    lines.append(
        f"合计：可见差异 {aggregate['visible_diff_pixels']}/{aggregate['total_pixels_compared']} px"
        f"（{aggregate['visible_diff_percent'] or 0.0:.6f}%）；"
        f"RGBA 原始差异 {aggregate['rgba_diff_pixels']} px（{aggregate['rgba_diff_percent'] or 0.0:.6f}%）；"
        f"可见差异帧 {aggregate['frames_with_visible_diff']}/{aggregate['total_frames_compared_per_mode']}；"
        f"包围盒不一致帧 {aggregate['bbox_mismatch_frames']}。"
    )
    lines.append("")
    lines.append("五、插件图集与插件独立帧的一致性")
    lines.append("-" * 92)
    for key, group in report["groups"].items():
        item = group["sheet"]
        lines.append(
            f"{key:<22} 图集尺寸={'OK' if item['size_ok'] else 'FAIL'}，"
            f"逐像素等于8帧按列拼接={'是' if item['equals_plugin_frames_exactly'] else '否'}"
            f"（图集对插件帧：可见差 {item['visible_diff_pixels_vs_plugin_frames']}，RGBA差 {item['rgba_diff_pixels_vs_plugin_frames']} px；"
            f"图集对原生帧：可见差 {item['visible_diff_pixels_vs_native_frames']} px）"
        )
    lines.append("")
    lines.append("六、重复渲染一致性（上一轮 vs 最新轮次）")
    lines.append("-" * 92)
    for scheme, item in report["determinism"].items():
        basis_text = "解码 RGBA8 像素哈希" if item["hash_basis"] == "pixels" else "原始 PNG 文件字节哈希"
        lines.append(
            f"{scheme:<20} 判定依据={basis_text}，"
            f"最新日志与实际文件一致={item['latest_log_matches_actual_files']}"
        )
        if item["hash_basis"] == "pixels":
            lines.append(f"    最新日志与实际 PNG 解码像素一致={item.get('latest_log_matches_actual_pixels')}")
        if item.get("reference_log"):
            lines.append(
                f"    参考={item['reference_log']}（{item['reference_tag']}） vs 最新："
                f"相同={item['identical_files_vs_reference']}/{item['expected_png_count']}，"
                f"变化={len(item['changed_files'])}，缺失={len(item['missing_in_latest'])}，"
                f"新增={len(item['extra_in_latest'])}，确定性={item['deterministic']}"
            )
        else:
            lines.append(f"    无上一轮可比较日志；确定性={item['deterministic']}")
        if item["hash_basis"] == "pixels" and item.get("earliest_reference_log"):
            raw_changed = item.get("raw_changed_files_vs_earliest", [])
            lines.append(
                f"    补充（原始 PNG 字节 vs {item['earliest_reference_log']}）："
                f"字节相同={item['raw_identical_files_vs_earliest']}/{item['expected_png_count']}，"
                f"字节变化={len(raw_changed)}；原生 PNG 含 Blender Date/RenderTime/tEXt 元数据，"
                "像素哈希才是判定依据。"
            )
        if item["changed_files"] and item["hash_basis"] != "pixels":
            lines.append(f"    变化文件示例：{item['changed_files'][:5]}")
    lines.append("")
    lines.append("七、性能实测（秒；同一测试机、Blender 后台 -t 3，含各自开销）")
    lines.append("-" * 92)
    lines.append("方案                         总耗时      帧数    平均每帧    备注")
    native = timing.get("native")
    if native:
        lines.append(f"原生 bpy.ops.render.render    {native['total_seconds']:>8.3f}    {native['frames']:>3}     {native['average_seconds_per_frame']:>8.4f}    首次调用含冷启动预热")
    else:
        lines.append("原生 bpy.ops.render.render    无数据（缺少 native/render_summary.json）")
    plugin_sheet = timing.get("plugin_sheet")
    plugin_images = timing.get("plugin_images")
    if plugin_sheet:
        lines.append(f"插件 combine_mode=Sheet       {plugin_sheet['total_seconds']:>8.3f}    {plugin_sheet['frames']:>3}     {plugin_sheet['average_seconds_per_frame']:>8.4f}    捕获+渲染+拼图/保存")
    else:
        lines.append("插件 combine_mode=Sheet       无数据")
    if plugin_images:
        lines.append(f"插件 combine_mode=Images      {plugin_images['total_seconds']:>8.3f}    {plugin_images['frames']:>3}     {plugin_images['average_seconds_per_frame']:>8.4f}    捕获+渲染+独立PNG拼图/保存")
    else:
        lines.append("插件 combine_mode=Images      无数据")
    if timing.get("plugin_sheet_plus_images") is not None:
        lines.append(f"插件两模式相加                {timing['plugin_sheet_plus_images']:>8.3f}    —       —            同时得到图集与独立帧的插件总耗时")
    lines.append("  说明：" + timing["note"])
    lines.append("")
    lines.append("八、已知限制")
    lines.append("-" * 92)
    for index, item in enumerate(report["known_limits"], start=1):
        lines.append(f"  {index}. {item}")
    lines.append("=" * 92)
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="校验 CH-013 原生/插件精灵输出（纯标准库）")
    parser.add_argument("--root", type=Path, default=ROOT, help="实验输出目录，默认脚本所在 experiments/ch013")
    parser.add_argument("--run-tag", default="run3", help="最新重复渲染 run 标签，默认 run3")
    parser.add_argument("--json-out", type=Path, default=None, help="报告 JSON 路径，默认 <root>/logs/validation_report.json")
    parser.add_argument("--no-json", action="store_true", help="只打印，不写 JSON")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    report = validate(root, args.run_tag)
    text = render_report(report)
    print(text)
    if not args.no_json:
        json_path = args.json_out if args.json_out is not None else root / "logs" / "validation_report.json"
        json_path = json_path if json_path.is_absolute() else Path.cwd() / json_path
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nJSON 报告已写入：{json_path}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
