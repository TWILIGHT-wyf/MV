#!/usr/bin/env python3
"""只读检查角色像素 PNG 精灵与 hero.json 动画帧表。

仅使用 Python 标准库，不导入 Blender、Pillow、NumPy 或资源生成脚本。
PNG 包围盒采用闭区间 [min_x, min_y, max_x, max_y]。
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import zlib
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

# 重要参数集中在此处。
TIER_SPECS: dict[str, dict[str, Any]] = {
    "normal": {"canvas": (96, 144), "anchor": (48, 138), "base_height": 132},
    "close": {"canvas": (192, 288), "anchor": (96, 276), "base_height": 264},
}
EXPECTED_FPS = 24
MAX_PALETTE_COLORS = 32
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_COLOR_TYPE_RGBA = 6
PNG_BIT_DEPTH = 8
PNG_MAX_FILE_BYTES = 16 * 1024 * 1024
PNG_MAX_DIMENSION = 1024
PNG_MAX_PIXELS = 262_144
FOOT_BASELINE_CLIPS = frozenset({"stand", "idle"})
FOOT_BASELINE_TOLERANCE_PX = 0
MAX_REPORTED_UNKNOWN_COLORS = 12
HEX_COLOR_PATTERN = re.compile(r"[0-9a-fA-F]{6}\Z")
REQUIRED_FIELDS = ("canvas", "anchor", "palette", "fps", "clips")
_MISSING = object()


class _PngError(ValueError):
    """PNG 格式或数据不符合检查规格。"""


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_positive_int(value: Any) -> bool:
    return _is_int(value) and value > 0


def _is_int_pair(value: Any) -> bool:
    return isinstance(value, list) and len(value) == 2 and all(_is_int(v) for v in value)


def _short_repr(value: Any, limit: int = 60) -> str:
    text = repr(value)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _new_summary(manifest_path: Path, tier: str) -> dict[str, Any]:
    spec = TIER_SPECS[tier]
    return {
        "manifest": str(manifest_path),
        "tier": tier,
        "canvas": list(spec["canvas"]),
        "anchor": list(spec["anchor"]),
        "base_height": spec["base_height"],
        "fps": None,
        "clip_count": 0,
        "segment_count": 0,
        "total_frames": 0,
        "duration_seconds": None,
        "unique_pngs": 0,
        "checked_pngs": 0,
    }


def _finish_result(
    summary: dict[str, Any],
    errors: list[str],
    warnings: list[str],
    clips: dict[str, Any],
    images: dict[str, Any],
) -> dict[str, Any]:
    summary["error_count"] = len(errors)
    summary["warning_count"] = len(warnings)
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "summary": summary,
        "clips": clips,
        "images": images,
    }


def _clip_issue(
    target: list[str],
    clip_name: str,
    message: str,
    *,
    index: int | None = None,
    file_name: str | None = None,
    start_frame: int | None = None,
    end_frame: int | None = None,
) -> None:
    if index is None:
        target.append(f"动作 {clip_name}：{message}")
        return
    shown_file = file_name if file_name is not None else "(未提供)"
    if start_frame is not None and end_frame is not None:
        interval = f"实际播放帧 {start_frame}-{end_frame}"
    else:
        interval = "实际播放帧 不可用"
    target.append(
        f"动作 {clip_name} | 帧表索引 [{index}] | 文件 {shown_file} | "
        f"{interval}：{message}"
    )


def _validate_palette(
    value: Any, errors: list[str], manifest_path: Path
) -> set[str] | None:
    """返回 PNG 比对可用色板；色板缺失或类型错误时返回 None。"""
    if value is _MISSING:
        return None
    if not isinstance(value, list):
        errors.append(
            f"清单 {manifest_path}：palette 必须是颜色字符串数组（实际为 {_short_repr(value)}）"
        )
        return None
    if not value:
        errors.append(f"清单 {manifest_path}：palette 不得为空")
    if len(value) > MAX_PALETTE_COLORS:
        errors.append(
            f"清单 {manifest_path}：palette 不得超过 {MAX_PALETTE_COLORS} 色（实际 {len(value)} 项）"
        )
    colors: set[str] = set()
    for palette_index, entry in enumerate(value):
        if not isinstance(entry, str) or HEX_COLOR_PATTERN.fullmatch(entry) is None:
            errors.append(
                f"清单 {manifest_path}：palette[{palette_index}] 不是有效的六位十六进制 RGB："
                f"{_short_repr(entry)}"
            )
            continue
        color = entry.lower()
        if color in colors:
            errors.append(
                f"清单 {manifest_path}：palette[{palette_index}] 颜色重复：{entry}"
            )
            continue
        colors.add(color)
    return colors


def _resolve_png_reference(
    raw_file: str, base_dir: Path, base_real: Path
) -> tuple[dict[str, Any] | None, str | None]:
    """校验相对 PNG 路径并解析到资源目录内；失败时返回中文错误。"""
    if not raw_file.strip():
        return None, "file 不得为空"
    if "\x00" in raw_file:
        return None, "file 包含非法空字符"
    normalized = raw_file.replace("\\", "/")
    windows_path = PureWindowsPath(raw_file)
    posix_path = PurePosixPath(normalized)
    if windows_path.drive or posix_path.is_absolute() or normalized.startswith("/"):
        return None, "file 路径越界：必须为相对资源目录的路径，禁止绝对路径"
    if any(part == ".." for part in posix_path.parts):
        return None, "file 路径越界：禁止使用 '..' 跳出资源目录"
    if normalized.endswith("/") or not posix_path.name:
        return None, "file 必须指向具体的 .png 文件"
    if posix_path.suffix.lower() != ".png":
        return None, "file 必须指向 .png 文件"
    if ":" in normalized:
        return None, "file 含非法冒号"
    candidate = base_dir.joinpath(*posix_path.parts)
    try:
        resolved = candidate.resolve(strict=False)
        if not resolved.is_relative_to(base_real):
            return None, "file 路径越界：解析后位于资源目录之外"
        relative_key = resolved.relative_to(base_real).as_posix()
    except (OSError, RuntimeError, ValueError) as exc:
        return None, f"无法解析 file 路径：{exc}"
    return {"key": relative_key, "path": resolved}, None


def _paeth_predictor(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _parse_png_chunks(data: bytes) -> tuple[int, int, bytes]:
    """校验签名、块结构、CRC 与基本格式，返回宽、高与拼接后的 IDAT。"""
    if len(data) < len(PNG_SIGNATURE):
        raise _PngError("PNG 文件过短，缺少完整签名")
    if data[: len(PNG_SIGNATURE)] != PNG_SIGNATURE:
        raise _PngError("PNG 文件签名无效")

    offset = len(PNG_SIGNATURE)
    ihdr: tuple[int, ...] | None = None
    idat_parts: list[bytes] = []
    seen_iend = False
    seen_idat = False
    idat_closed = False
    allowed_critical = {b"IHDR", b"PLTE", b"IDAT", b"IEND"}

    while offset < len(data):
        if len(data) - offset < 8:
            raise _PngError("PNG 数据截断：块头不完整")
        length, chunk_type = struct.unpack_from(">I4s", data, offset)
        offset += 8
        if length > 0x7FFFFFFF:
            raise _PngError("PNG 块长度非法：超过 2^31-1")
        if length + 4 > len(data) - offset:
            name = chunk_type.decode("ascii", "replace")
            raise _PngError(f"PNG 数据截断：{name} 块不完整")
        if not all(65 <= byte <= 90 or 97 <= byte <= 122 for byte in chunk_type):
            raise _PngError("PNG 块类型非法：必须为四个 ASCII 字母")
        name = chunk_type.decode("ascii")
        chunk_data = data[offset : offset + length]
        offset += length
        stored_crc = struct.unpack_from(">I", data, offset)[0]
        offset += 4
        actual_crc = zlib.crc32(chunk_data, zlib.crc32(chunk_type)) & 0xFFFFFFFF
        if actual_crc != stored_crc:
            raise _PngError(f"PNG {name} 块 CRC 校验失败")

        if ihdr is None and chunk_type != b"IHDR":
            raise _PngError("PNG 第一个块必须为 IHDR")

        if chunk_type == b"IHDR":
            if ihdr is not None:
                raise _PngError("PNG 包含重复的 IHDR 块")
            if length != 13:
                raise _PngError(f"PNG IHDR 长度必须为 13 字节（实际 {length}）")
            ihdr = struct.unpack(">IIBBBBB", chunk_data)
        elif chunk_type == b"IDAT":
            if idat_closed:
                raise _PngError("PNG IDAT 块必须连续排列")
            seen_idat = True
            idat_parts.append(chunk_data)
        elif chunk_type == b"IEND":
            if length != 0:
                raise _PngError(f"PNG IEND 长度必须为 0（实际 {length}）")
            seen_iend = True
            if offset != len(data):
                raise _PngError("PNG IEND 块之后存在多余数据")
            break
        else:
            if seen_idat:
                idat_closed = True
            if chunk_type == b"PLTE":
                if seen_idat:
                    raise _PngError("PNG PLTE 块必须位于 IDAT 之前")
            elif chunk_type not in allowed_critical and not (chunk_type[0] & 0x20):
                raise _PngError(f"PNG 包含未知关键块 {name}")

    if ihdr is None:
        raise _PngError("PNG 缺少 IHDR 块")
    if not seen_iend:
        raise _PngError("PNG 缺少 IEND 块")
    if not seen_idat:
        raise _PngError("PNG 缺少 IDAT 块")
    width, height, bit_depth, color_type, compression, filter_method, interlace = ihdr
    if width == 0 or height == 0:
        raise _PngError("PNG IHDR 宽高必须大于 0")
    if (
        width > PNG_MAX_DIMENSION
        or height > PNG_MAX_DIMENSION
        or width * height > PNG_MAX_PIXELS
    ):
        raise _PngError(
            f"PNG 尺寸超出安全上限：{width}x{height}（单边 <= {PNG_MAX_DIMENSION}，"
            f"总像素 <= {PNG_MAX_PIXELS}）"
        )
    if bit_depth != PNG_BIT_DEPTH or color_type != PNG_COLOR_TYPE_RGBA or interlace != 0:
        raise _PngError(
            "仅支持 RGBA 8 位、非隔行 PNG（实际位深 "
            f"{bit_depth}，颜色类型 {color_type}，隔行 {interlace}）"
        )
    if compression != 0 or filter_method != 0:
        raise _PngError("PNG IHDR 的压缩方法与过滤方法必须均为 0")
    return width, height, b"".join(idat_parts)


def _decode_png(
    data: bytes, expected_size: tuple[int, int], palette_colors: set[str] | None
) -> dict[str, Any]:
    width, height, compressed = _parse_png_chunks(data)
    if (width, height) != expected_size:
        raise _PngError(
            f"PNG 尺寸错误：实际 {width}x{height}，要求 {expected_size[0]}x{expected_size[1]}"
        )

    stride = width * 4
    expected_raw_length = height * (stride + 1)
    decompressor = zlib.decompressobj()
    try:
        raw = decompressor.decompress(compressed, expected_raw_length + 1)
    except zlib.error as exc:
        raise _PngError(f"PNG 压缩数据损坏：{exc}") from exc
    if len(raw) > expected_raw_length or decompressor.unconsumed_tail:
        raise _PngError(
            f"PNG 解压数据超长：超过期望的 {expected_raw_length} 字节"
        )
    if len(raw) != expected_raw_length:
        raise _PngError(
            f"PNG 解压数据长度错误：实际 {len(raw)} 字节，期望 {expected_raw_length} 字节"
        )
    try:
        tail = decompressor.flush()
    except zlib.error as exc:
        raise _PngError(f"PNG 压缩数据损坏：{exc}") from exc
    if tail:
        raise _PngError(
            f"PNG 解压数据超长：超过期望的 {expected_raw_length} 字节"
        )
    if not decompressor.eof:
        raise _PngError("PNG 压缩数据不完整（缺少 zlib 流结束标记或校验值）")
    if decompressor.unused_data:
        raise _PngError("PNG 压缩数据末尾存在多余数据")

    previous_row = bytearray(stride)
    colors: set[str] = set()
    unknown_colors: set[str] = set()
    opaque_pixels = 0
    min_x = width
    min_y = height
    max_x = -1
    max_y = -1

    for y in range(height):
        row_start = y * (stride + 1)
        filter_type = raw[row_start]
        source = raw[row_start + 1 : row_start + 1 + stride]
        row = bytearray(stride)

        if filter_type == 0:
            row[:] = source
        elif filter_type == 1:
            for i in range(stride):
                left = row[i - 4] if i >= 4 else 0
                row[i] = (source[i] + left) & 0xFF
        elif filter_type == 2:
            for i in range(stride):
                row[i] = (source[i] + previous_row[i]) & 0xFF
        elif filter_type == 3:
            for i in range(stride):
                left = row[i - 4] if i >= 4 else 0
                row[i] = (source[i] + ((left + previous_row[i]) >> 1)) & 0xFF
        elif filter_type == 4:
            for i in range(stride):
                left = row[i - 4] if i >= 4 else 0
                up = previous_row[i]
                up_left = previous_row[i - 4] if i >= 4 else 0
                row[i] = (source[i] + _paeth_predictor(left, up, up_left)) & 0xFF
        else:
            raise _PngError(f"PNG 第 {y} 行使用了非法过滤类型 {filter_type}")

        row_has_opaque = False
        for x in range(width):
            offset = x * 4
            alpha = row[offset + 3]
            if alpha == 0:
                continue
            if alpha != 255:
                raise _PngError(
                    f"PNG 像素 ({x}, {y}) 的 Alpha={alpha}，仅允许 0 或 255"
                )
            row_has_opaque = True
            opaque_pixels += 1
            if x < min_x:
                min_x = x
            if x > max_x:
                max_x = x
            color = row[offset : offset + 3].hex()
            colors.add(color)
            if palette_colors is not None and color not in palette_colors:
                unknown_colors.add(color)
        if row_has_opaque:
            if y < min_y:
                min_y = y
            if y > max_y:
                max_y = y
        previous_row = row

    if opaque_pixels == 0:
        raise _PngError("PNG 完全透明：不存在 Alpha=255 的非透明像素")
    if opaque_pixels == width * height:
        raise _PngError("PNG 完全不透明：CH-004 播放器要求同时包含透明与不透明像素")
    if unknown_colors:
        ordered = sorted(unknown_colors)
        shown = ", ".join(ordered[:MAX_REPORTED_UNKNOWN_COLORS])
        if len(ordered) > MAX_REPORTED_UNKNOWN_COLORS:
            shown += " 等"
        raise _PngError(
            f"PNG 使用了声明色板之外的颜色（{len(ordered)} 种）：{shown}"
        )
    return {
        "ok": True,
        "width": width,
        "height": height,
        "color_count": len(colors),
        "opaque_pixels": opaque_pixels,
        "bbox": [min_x, min_y, max_x, max_y],
        "error": None,
    }


def _inspect_png(
    path: Path, expected_size: tuple[int, int], palette_colors: set[str] | None
) -> dict[str, Any]:
    try:
        file_size = path.stat().st_size
    except OSError as exc:
        raise _PngError(f"无法读取 PNG 文件：{exc}") from exc
    if file_size > PNG_MAX_FILE_BYTES:
        raise _PngError(
            f"PNG 文件超过安全上限（{file_size} 字节，上限 {PNG_MAX_FILE_BYTES} 字节）"
        )
    if file_size == 0:
        raise _PngError("PNG 文件为空")
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise _PngError(f"无法读取 PNG 文件：{exc}") from exc
    if len(data) > PNG_MAX_FILE_BYTES:
        raise _PngError(
            f"PNG 文件超过安全上限（{len(data)} 字节，上限 {PNG_MAX_FILE_BYTES} 字节）"
        )
    return _decode_png(data, expected_size, palette_colors)


def _failed_image(error: str) -> dict[str, Any]:
    return {
        "ok": False,
        "width": None,
        "height": None,
        "color_count": None,
        "opaque_pixels": None,
        "bbox": None,
        "error": error,
    }


def _is_baseline_clip(clip_name: str) -> bool:
    action = clip_name.strip().lower().split("_", 1)[0]
    return action in FOOT_BASELINE_CLIPS


def _duration_seconds(frames: int, fps: int | None) -> float | None:
    if fps is None:
        return None
    try:
        return frames / fps
    except OverflowError:
        return None


def check_manifest(manifest_path: Path, tier: str = "normal") -> dict:
    """检查一份 hero.json 及其引用的 PNG，返回 JSON 可序列化的结果字典。

    tier 只接受 "normal" 或 "close"；其他值抛出 ValueError。
    普通资源错误（文件缺失、JSON/PNG 损坏、字段非法等）记录在 errors，
    不会抛出异常。errors 中的条目为中文说明，并在涉及帧表项时带有
    动作名称、文件名、帧表索引（从 0 开始）和实际播放帧区间（从 1 开始）。
    """
    if tier not in TIER_SPECS:
        valid = "、".join(TIER_SPECS)
        raise ValueError(f"未知 tier：{tier!r}；可选值：{valid}")

    path = Path(manifest_path)
    spec = TIER_SPECS[tier]
    summary = _new_summary(path, tier)
    errors: list[str] = []
    warnings: list[str] = []
    clips_output: dict[str, Any] = {}
    images: dict[str, Any] = {}

    if not path.exists():
        errors.append(f"清单 {path}：文件不存在")
        return _finish_result(summary, errors, warnings, clips_output, images)
    if not path.is_file():
        errors.append(f"清单 {path}：不是普通文件")
        return _finish_result(summary, errors, warnings, clips_output, images)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        errors.append(f"清单 {path}：无法按 UTF-8 读取：{exc}")
        return _finish_result(summary, errors, warnings, clips_output, images)

    def reject_json_constant(token: str) -> Any:
        raise ValueError(f"非法 JSON 常量 {token}")

    try:
        manifest = json.loads(text, parse_constant=reject_json_constant)
    except (json.JSONDecodeError, ValueError, RecursionError) as exc:
        errors.append(f"清单 {path}：JSON 格式错误：{exc}")
        return _finish_result(summary, errors, warnings, clips_output, images)
    if not isinstance(manifest, dict):
        errors.append(
            f"清单 {path}：JSON 顶层必须为对象（实际为 {type(manifest).__name__}）"
        )
        return _finish_result(summary, errors, warnings, clips_output, images)

    for field in REQUIRED_FIELDS:
        if field not in manifest:
            errors.append(f"清单 {path}：缺少必填字段 {field}")

    canvas_value = manifest.get("canvas", _MISSING)
    if canvas_value is not _MISSING:
        if not _is_int_pair(canvas_value):
            errors.append(
                f"清单 {path}：canvas 必须是包含两个整数的数组（实际为 {_short_repr(canvas_value)}）"
            )
        else:
            expected_canvas = list(spec["canvas"])
            if canvas_value != expected_canvas:
                errors.append(
                    f"清单 {path}：canvas {canvas_value} 不符合 {tier} 规格，期望 {expected_canvas}"
                )
    anchor_value = manifest.get("anchor", _MISSING)
    anchor_ok = False
    if anchor_value is not _MISSING:
        if not _is_int_pair(anchor_value):
            errors.append(
                f"清单 {path}：anchor 必须是包含两个整数的数组（实际为 {_short_repr(anchor_value)}）"
            )
        else:
            expected_anchor = list(spec["anchor"])
            if anchor_value != expected_anchor:
                errors.append(
                    f"清单 {path}：anchor {anchor_value} 不符合 {tier} 规格，期望 {expected_anchor}"
                )
            else:
                anchor_ok = True

    palette_check_colors = _validate_palette(
        manifest.get("palette", _MISSING), errors, path
    )

    fps_value = manifest.get("fps", _MISSING)
    if fps_value is not _MISSING:
        if not _is_int(fps_value):
            errors.append(
                f"清单 {path}：fps 必须为整数 {EXPECTED_FPS}（实际为 {_short_repr(fps_value)}）"
            )
        elif fps_value != EXPECTED_FPS:
            errors.append(
                f"清单 {path}：fps 必须为 {EXPECTED_FPS}（实际为 {fps_value}）"
            )
    duration_fps = fps_value if _is_positive_int(fps_value) else None
    summary["fps"] = fps_value if _is_positive_int(fps_value) else None

    clips_value = manifest.get("clips", _MISSING)
    total_frames = 0
    segment_count = 0
    unique_png_keys: set[str] = set()

    if clips_value is not _MISSING:
        if not isinstance(clips_value, dict):
            errors.append(
                f"清单 {path}：clips 必须是对象（实际为 {_short_repr(clips_value)}）"
            )
        elif not clips_value:
            errors.append(f"清单 {path}：clips 不得为空，至少需要一个动作")
        else:
            summary["clip_count"] = len(clips_value)
            base_dir = path.parent
            try:
                base_real = base_dir.resolve()
            except (OSError, RuntimeError) as exc:
                errors.append(f"清单 {path}：无法解析资源目录：{exc}")
                return _finish_result(summary, errors, warnings, clips_output, images)

            for clip_name, entries in clips_value.items():
                clip_errors: list[str] = []
                clip_warnings: list[str] = []
                clip_entries: list[dict[str, Any]] = []
                clip_png_keys: set[str] = set()
                running_frames = 0

                if not isinstance(clip_name, str) or not clip_name.strip():
                    _clip_issue(clip_errors, str(clip_name), "动作名称不得为空")

                if not isinstance(entries, list):
                    _clip_issue(
                        clip_errors,
                        clip_name,
                        f"动作帧表必须是数组（实际为 {_short_repr(entries)}）",
                    )
                elif not entries:
                    _clip_issue(
                        clip_errors, clip_name, "动作为空，至少需要一个有效帧表项"
                    )
                else:
                    baseline_clip = _is_baseline_clip(clip_name)
                    for index, item in enumerate(entries):
                        segment_before = len(clip_errors)
                        raw_file: Any = _MISSING
                        frames_value: Any = _MISSING
                        frames_out: int | None = None
                        start_frame: int | None = None
                        end_frame: int | None = None
                        file_label = "(未提供)"

                        if not isinstance(item, dict):
                            _clip_issue(
                                clip_errors,
                                clip_name,
                                f"帧表项必须为对象（实际为 {_short_repr(item)}）",
                                index=index,
                            )
                            clip_entries.append(
                                {
                                    "index": index,
                                    "file": None,
                                    "frames": None,
                                    "start_frame": None,
                                    "end_frame": None,
                                    "ok": False,
                                }
                            )
                            continue

                        raw_file = item.get("file", _MISSING)
                        if isinstance(raw_file, str):
                            file_label = raw_file if raw_file else "''"
                        elif raw_file is not _MISSING:
                            file_label = _short_repr(raw_file)

                        frames_value = item.get("frames", _MISSING)
                        if frames_value is _MISSING:
                            _clip_issue(
                                clip_errors,
                                clip_name,
                                "缺少必填字段 frames",
                                index=index,
                                file_name=file_label,
                            )
                        elif not _is_positive_int(frames_value):
                            _clip_issue(
                                clip_errors,
                                clip_name,
                                "frames 必须为正整数（布尔值不算整数），实际为 "
                                f"{_short_repr(frames_value)}",
                                index=index,
                                file_name=file_label,
                            )
                        else:
                            start_frame = running_frames + 1
                            end_frame = running_frames + frames_value
                            running_frames = end_frame
                            frames_out = frames_value

                        if raw_file is _MISSING:
                            _clip_issue(
                                clip_errors,
                                clip_name,
                                "缺少必填字段 file",
                                index=index,
                                file_name=file_label,
                                start_frame=start_frame,
                                end_frame=end_frame,
                            )
                        elif not isinstance(raw_file, str):
                            _clip_issue(
                                clip_errors,
                                clip_name,
                                "file 必须为相对 PNG 路径字符串（实际为 "
                                f"{_short_repr(raw_file)}）",
                                index=index,
                                file_name=file_label,
                                start_frame=start_frame,
                                end_frame=end_frame,
                            )
                        else:
                            resolved, path_error = _resolve_png_reference(
                                raw_file, base_dir, base_real
                            )
                            if path_error is not None or resolved is None:
                                _clip_issue(
                                    clip_errors,
                                    clip_name,
                                    path_error or "file 路径无效",
                                    index=index,
                                    file_name=file_label,
                                    start_frame=start_frame,
                                    end_frame=end_frame,
                                )
                            else:
                                key = resolved["key"]
                                unique_png_keys.add(key)
                                clip_png_keys.add(key)
                                png_path: Path = resolved["path"]
                                if not png_path.is_file():
                                    _clip_issue(
                                        clip_errors,
                                        clip_name,
                                        f"引用的 PNG 文件缺失（解析路径 {key}）",
                                        index=index,
                                        file_name=file_label,
                                        start_frame=start_frame,
                                        end_frame=end_frame,
                                    )
                                else:
                                    stats = images.get(key)
                                    if stats is None:
                                        try:
                                            stats = _inspect_png(
                                                png_path,
                                                tuple(spec["canvas"]),
                                                palette_check_colors,
                                            )
                                        except _PngError as exc:
                                            stats = _failed_image(str(exc))
                                        images[key] = stats
                                    if not stats["ok"]:
                                        _clip_issue(
                                            clip_errors,
                                            clip_name,
                                            f"PNG 检查失败：{stats['error']}",
                                            index=index,
                                            file_name=file_label,
                                            start_frame=start_frame,
                                            end_frame=end_frame,
                                        )
                                    elif baseline_clip and anchor_ok:
                                        actual_bottom = stats["bbox"][3]
                                        expected_bottom = spec["anchor"][1] - 1
                                        if (
                                            abs(actual_bottom - expected_bottom)
                                            > FOOT_BASELINE_TOLERANCE_PX
                                        ):
                                            _clip_issue(
                                                clip_warnings,
                                                clip_name,
                                                "脚底基准线异常：非透明像素最低行 "
                                                f"y={actual_bottom}（半开底边 {actual_bottom + 1}），"
                                                f"期望最低行 y={expected_bottom}（半开底边 "
                                                f"{spec['anchor'][1]}，与脚底锚点对齐）",
                                                index=index,
                                                file_name=file_label,
                                                start_frame=start_frame,
                                                end_frame=end_frame,
                                            )

                        clip_entries.append(
                            {
                                "index": index,
                                "file": raw_file if isinstance(raw_file, str) else None,
                                "frames": frames_out,
                                "start_frame": start_frame,
                                "end_frame": end_frame,
                                "ok": len(clip_errors) == segment_before,
                            }
                        )

                segment_count += len(clip_entries)
                total_frames += running_frames
                clips_output[clip_name] = {
                    "ok": not clip_errors,
                    "entry_count": len(clip_entries),
                    "total_frames": running_frames,
                    "duration_seconds": (
                        _duration_seconds(running_frames, duration_fps)
                    ),
                    "unique_pngs": len(clip_png_keys),
                    "entries": clip_entries,
                }
                errors.extend(clip_errors)
                warnings.extend(clip_warnings)

    summary["segment_count"] = segment_count
    summary["total_frames"] = total_frames
    summary["duration_seconds"] = (
        _duration_seconds(total_frames, duration_fps)
    )
    summary["unique_pngs"] = len(unique_png_keys)
    summary["checked_pngs"] = len(images)
    return _finish_result(summary, errors, warnings, clips_output, images)


def _format_number(value: float | None) -> str:
    if value is None:
        return "未知"
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return text or "0"


def format_report(result: dict[str, Any]) -> str:
    summary = result["summary"]
    clips = result["clips"]
    images = result["images"]
    lines: list[str] = []
    lines.append(f"角色像素精灵资源检查：{'通过' if result['ok'] else '失败'}")
    lines.append(f"清单：{summary.get('manifest')}")
    canvas = summary.get("canvas")
    anchor = summary.get("anchor")
    if canvas and anchor:
        lines.append(
            f"规格：{summary.get('tier')}（画布 {canvas[0]}x{canvas[1]}，"
            f"锚点 ({anchor[0]},{anchor[1]})，基准站姿高度 {summary.get('base_height')} px）"
        )
    fps = summary.get("fps")
    lines.append(f"帧率：{fps} FPS" if fps is not None else "帧率：不可用")
    lines.append(f"动作数量：{summary.get('clip_count', 0)}")
    lines.append(f"总计：{summary.get('total_frames', 0)} 帧")
    duration_text = _format_number(summary.get("duration_seconds"))
    lines.append(f"时长：{duration_text} 秒" if duration_text != "未知" else "时长：未知")
    lines.append(f"唯一 PNG：{summary.get('unique_pngs', 0)} 张")

    lines.append("动作明细：")
    if not clips:
        lines.append("  （无可用动作）")
    for clip_name, info in clips.items():
        lines.append(
            f"  - {clip_name}：{info['entry_count']} 个帧表项，"
            f"{info['total_frames']} 帧，时长 {_format_number(info['duration_seconds'])} 秒，"
            f"{info['unique_pngs']} 张唯一 PNG，{'通过' if info['ok'] else '失败'}"
        )

    lines.append(f"PNG 文件（已检查 {len(images)} 张）：")
    if not images:
        lines.append("  （无）")
    for relative_key, stats in images.items():
        if stats["ok"]:
            lines.append(
                f"  - {relative_key}：{stats['width']}x{stats['height']}，"
                f"实际颜色 {stats['color_count']} 种，"
                f"非透明包围盒 {stats['bbox']}（闭区间）"
            )
        else:
            lines.append(f"  - {relative_key}：失败，{stats['error']}")

    if result["warnings"]:
        lines.append(f"警告（{len(result['warnings'])}）：")
        for warning in result["warnings"]:
            lines.append(f"  - {warning}")
    if result["errors"]:
        lines.append(f"错误（{len(result['errors'])}）：")
        for error in result["errors"]:
            lines.append(f"  - {error}")
    if result["ok"] and not result["warnings"]:
        lines.append("未发现错误或警告。")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="只读检查角色像素精灵 PNG 与 hero.json 动画帧表。"
    )
    parser.add_argument("manifest_path", type=Path, help="hero.json 路径")
    parser.add_argument(
        "--tier",
        choices=tuple(TIER_SPECS),
        default="normal",
        help="角色规格：normal（默认）或 close",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="仅输出 JSON 检查结果",
    )
    args = parser.parse_args(argv)

    result = check_manifest(args.manifest_path, tier=args.tier)
    if args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_report(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
