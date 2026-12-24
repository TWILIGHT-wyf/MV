"""DS-004 / CH-010: 角色像素精灵资源检查工具测试（仅使用标准库）。"""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = ROOT / "tools" / "check_character_assets.py"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import check_character_assets as checker  # noqa: E402


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
SPECS = {
    "normal": {"canvas": (96, 144), "anchor": (48, 138)},
    "close": {"canvas": (192, 288), "anchor": (96, 276)},
}
PALETTE = ["ff0000", "00ff00", "0000ff", "ffffff"]
RED = (255, 0, 0, 255)
GREEN = (0, 255, 0, 255)
BLUE = (0, 0, 255, 255)
WHITE = (255, 255, 255, 255)
IDLE_DURATIONS = [9, 6, 6, 5, 2, 3, 3, 7, 7, 16, 5, 6, 6, 9, 12, 7, 6, 5]
IDLE_REFERENCES = [0, 1, 2, 3, 4, 5, 6, 2, 7, 0, 1, 8, 9, 10, 11, 0, 1, 0]


def paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def make_rows(
    width: int, height: int, pixels: list[tuple[int, int, int, int, int, int]]
) -> list[bytes]:
    """pixels 为 (x, y, r, g, b, a)，其余像素为全零 RGBA。"""
    grid = [bytearray(width * 4) for _ in range(height)]
    for x, y, r, g, b, a in pixels:
        offset = x * 4
        grid[y][offset : offset + 4] = bytes((r, g, b, a))
    return [bytes(row) for row in grid]


def point_rows(
    tier: str = "normal",
    *,
    baseline: bool = True,
    extra: list[tuple[int, int, int, int, int, int]] | None = None,
) -> list[bytes]:
    width, height = SPECS[tier]["canvas"]
    ax, ay = SPECS[tier]["anchor"]
    bottom = ay - 1 if baseline else ay - 3
    pixels = [(ax, bottom, 255, 0, 0, 255)]
    pixels.extend(extra or [])
    return make_rows(width, height, pixels)


def filtered_scanlines(rows: list[bytes], filter_types: int | list[int]) -> bytes:
    width = len(rows[0]) // 4
    height = len(rows)
    stride = width * 4
    types = (
        [filter_types] * height
        if isinstance(filter_types, int)
        else list(filter_types)
    )
    if len(types) != height:
        raise ValueError("filter_types length must match rows")
    previous = bytes(stride)
    output = bytearray()
    for y, row in enumerate(rows):
        filter_type = types[y]
        encoded = bytearray(stride)
        for i in range(stride):
            left = row[i - 4] if i >= 4 else 0
            up = previous[i]
            up_left = previous[i - 4] if i >= 4 else 0
            if filter_type == 0:
                predictor = 0
            elif filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = up
            elif filter_type == 3:
                predictor = (left + up) // 2
            elif filter_type == 4:
                predictor = paeth(left, up, up_left)
            else:
                raise ValueError("unsupported test filter type")
            encoded[i] = (row[i] - predictor) & 0xFF
        output.append(filter_type)
        output.extend(encoded)
        previous = row
    return bytes(output)


def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(data, zlib.crc32(chunk_type)) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def make_png_bytes(
    rows: list[bytes],
    filter_types: int | list[int] = 0,
    *,
    ihdr: bytes | None = None,
    idat_data: bytes | None = None,
    extra_before_idat: list[tuple[bytes, bytes]] | None = None,
    extra_after_idat: list[tuple[bytes, bytes]] | None = None,
    omit_idat: bool = False,
    omit_iend: bool = False,
    trailing: bytes = b"",
) -> bytes:
    width = len(rows[0]) // 4
    height = len(rows)
    if ihdr is None:
        ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    if idat_data is None:
        idat_data = zlib.compress(filtered_scanlines(rows, filter_types), 9)
    chunks = [png_chunk(b"IHDR", ihdr)]
    for chunk_type, data in extra_before_idat or []:
        chunks.append(png_chunk(chunk_type, data))
    if not omit_idat:
        chunks.append(png_chunk(b"IDAT", idat_data))
    for chunk_type, data in extra_after_idat or []:
        chunks.append(png_chunk(chunk_type, data))
    if not omit_iend:
        chunks.append(png_chunk(b"IEND", b""))
    return PNG_SIGNATURE + b"".join(chunks) + trailing


class FixtureCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="check_character_assets_")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "assets"
        self.root.mkdir()

    def write_png(self, name: str, rows: list[bytes], filter_types: int | list[int] = 0) -> str:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(make_png_bytes(rows, filter_types))
        return name

    def write_manifest(self, data: dict, name: str = "hero.json") -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def make_data(
        self,
        clips: object,
        *,
        tier: str = "normal",
        palette: list | None = None,
        fps: int = 24,
        **overrides: object,
    ) -> dict:
        data = {
            "canvas": list(SPECS[tier]["canvas"]),
            "anchor": list(SPECS[tier]["anchor"]),
            "palette": list(PALETTE) if palette is None else palette,
            "fps": fps,
            "clips": clips,
        }
        data.update(overrides)
        return data

    def create_idle_like(self) -> Path:
        names: list[str] = []
        for i in range(12):
            rows = point_rows(
                "normal",
                extra=[(30 + i, 50 + i * 2, 0, 255, 0, 255)],
            )
            names.append(self.write_png(f"hero_idle_{i + 1:03}.png", rows, i % 5))
        entries = [
            {"file": names[reference], "frames": duration}
            for reference, duration in zip(IDLE_REFERENCES, IDLE_DURATIONS)
        ]
        return self.write_manifest(self.make_data({"idle_3qR": entries}))


class ManifestAndAnimationTests(FixtureCase):
    def test_valid_normal_sprite_passes(self) -> None:
        name = self.write_png("hero_stand_3qR_001.png", point_rows())
        path = self.write_manifest(
            self.make_data({"stand_3qR": [{"file": name, "frames": 1}]})
        )
        result = checker.check_manifest(path)
        self.assertTrue(result["ok"])
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [])
        summary = result["summary"]
        self.assertEqual(summary["fps"], 24)
        self.assertEqual(summary["clip_count"], 1)
        self.assertEqual(summary["total_frames"], 1)
        self.assertAlmostEqual(summary["duration_seconds"], 1 / 24)
        self.assertEqual(summary["unique_pngs"], 1)
        self.assertEqual(summary["checked_pngs"], 1)
        self.assertEqual(result["clips"]["stand_3qR"]["entries"][0]["start_frame"], 1)
        self.assertEqual(result["clips"]["stand_3qR"]["entries"][0]["end_frame"], 1)
        stats = result["images"][name]
        self.assertTrue(stats["ok"])
        self.assertEqual((stats["width"], stats["height"]), (96, 144))
        self.assertEqual(stats["color_count"], 1)
        self.assertEqual(stats["bbox"], [48, 137, 48, 137])
        json.dumps(result, ensure_ascii=False)

    def test_idle_like_totals_and_legal_repeated_references(self) -> None:
        path = self.create_idle_like()
        result = checker.check_manifest(path)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [])
        summary = result["summary"]
        self.assertEqual(summary["fps"], 24)
        self.assertEqual(summary["total_frames"], 120)
        self.assertEqual(summary["duration_seconds"], 5.0)
        self.assertEqual(summary["unique_pngs"], 12)
        self.assertEqual(summary["checked_pngs"], 12)
        self.assertEqual(summary["clip_count"], 1)
        clip = result["clips"]["idle_3qR"]
        self.assertTrue(clip["ok"])
        self.assertEqual(clip["entry_count"], 18)
        self.assertEqual(clip["total_frames"], 120)
        self.assertEqual(clip["duration_seconds"], 5.0)
        self.assertEqual(clip["unique_pngs"], 12)
        references = [entry["file"] for entry in clip["entries"]]
        self.assertGreater(len(references), len(set(references)))
        expected_start = 1
        for entry, duration in zip(clip["entries"], IDLE_DURATIONS):
            self.assertEqual(entry["start_frame"], expected_start)
            self.assertEqual(entry["end_frame"], expected_start + duration - 1)
            self.assertEqual(entry["frames"], duration)
            self.assertTrue(entry["ok"])
            expected_start += duration
        self.assertEqual(expected_start, 121)

    def test_fps_must_be_24(self) -> None:
        name = self.write_png("hero.png", point_rows())
        clips = {"stand_3qR": [{"file": name, "frames": 1}]}
        for fps in (30, 25, 0, -24):
            with self.subTest(fps=fps):
                path = self.write_manifest(self.make_data(clips, fps=fps), f"fps_{fps}.json")
                result = checker.check_manifest(path)
                self.assertFalse(result["ok"])
                self.assertTrue(any("fps 必须为 24" in item for item in result["errors"]))

    def test_anchor_and_canvas_mismatch(self) -> None:
        name = self.write_png("hero.png", point_rows())
        clips = {"stand_3qR": [{"file": name, "frames": 1}]}
        anchor_path = self.write_manifest(
            self.make_data(clips, anchor=[47, 138]), "anchor.json"
        )
        result = checker.check_manifest(anchor_path)
        self.assertFalse(result["ok"])
        self.assertTrue(any("anchor" in item and "不符合" in item for item in result["errors"]))
        self.assertEqual(result["warnings"], [])

        canvas_path = self.write_manifest(
            self.make_data(clips, canvas=[95, 144]), "canvas.json"
        )
        result = checker.check_manifest(canvas_path)
        self.assertFalse(result["ok"])
        self.assertTrue(any("canvas" in item and "不符合" in item for item in result["errors"]))

    def test_close_tier_accepts_close_and_rejects_wrong_tier(self) -> None:
        name = self.write_png("hero_close.png", point_rows("close"))
        close_path = self.write_manifest(
            self.make_data(
                {"idle_3qR": [{"file": name, "frames": 24}]}, tier="close"
            )
        )
        result = checker.check_manifest(close_path, tier="close")
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["summary"]["tier"], "close")
        self.assertEqual(result["summary"]["fps"], 24)
        self.assertEqual(result["summary"]["duration_seconds"], 1.0)
        self.assertEqual(result["images"][name]["bbox"], [96, 275, 96, 275])
        self.assertEqual(result["images"][name]["width"], 192)

        wrong_tier = checker.check_manifest(close_path, tier="normal")
        self.assertFalse(wrong_tier["ok"])
        text = "\n".join(wrong_tier["errors"])
        self.assertIn("canvas", text)
        self.assertIn("anchor", text)
        self.assertIn("PNG 尺寸错误", text)

        normal_path = self.write_manifest(
            self.make_data({"idle_3qR": [{"file": name, "frames": 24}]}), "normal.json"
        )
        self.assertFalse(checker.check_manifest(normal_path, tier="close")["ok"])
        with self.assertRaises(ValueError):
            checker.check_manifest(close_path, tier="ultra")

    def test_frames_must_be_positive_integer_excluding_bool(self) -> None:
        name = self.write_png("hero.png", point_rows())
        for invalid in (0, -1, 2.5, "2", True, False, None, [], {}):
            with self.subTest(invalid=invalid):
                entries = [
                    {"file": name, "frames": 9},
                    {"file": name, "frames": invalid},
                    {"file": name, "frames": 5},
                ]
                path = self.write_manifest(
                    self.make_data({"idle_3qR": entries}),
                    f"frames_{type(invalid).__name__}_{repr(invalid)}.json".replace("/", "_"),
                )
                result = checker.check_manifest(path)
                self.assertFalse(result["ok"])
                matching = [item for item in result["errors"] if "帧表索引 [1]" in item]
                self.assertTrue(matching, result["errors"])
                message = matching[0]
                self.assertIn("idle_3qR", message)
                self.assertIn(name, message)
                self.assertIn("实际播放帧 不可用", message)
                self.assertIn("frames 必须为正整数", message)
                self.assertIn(repr(invalid), message)
                entries_out = result["clips"]["idle_3qR"]["entries"]
                self.assertFalse(entries_out[1]["ok"])
                self.assertIsNone(entries_out[1]["frames"])
                self.assertIsNone(entries_out[1]["start_frame"])
                self.assertEqual(entries_out[2]["start_frame"], 10)
                self.assertEqual(entries_out[2]["end_frame"], 14)

        missing_frames = self.write_manifest(
            self.make_data({"idle_3qR": [{"file": name}]}), "frames_missing.json"
        )
        result = checker.check_manifest(missing_frames)
        self.assertTrue(
            any("缺少必填字段 frames" in item and "帧表索引 [0]" in item for item in result["errors"])
        )

    def test_clips_structure_errors(self) -> None:
        name = self.write_png("hero.png", point_rows())
        cases = [
            ({}, "clips 不得为空"),
            ({"idle_3qR": []}, "动作为空"),
            ({"idle_3qR": {"file": name, "frames": 1}}, "动作帧表必须是数组"),
            ({"idle_3qR": ["not-an-object"]}, "帧表项必须为对象"),
            ({"": [{"file": name, "frames": 1}]}, "动作名称不得为空"),
        ]
        for index, (clips, expected) in enumerate(cases):
            with self.subTest(expected=expected):
                path = self.write_manifest(self.make_data(clips), f"clips_{index}.json")
                result = checker.check_manifest(path)
                self.assertFalse(result["ok"])
                self.assertTrue(any(expected in item for item in result["errors"]), result["errors"])
        path = self.write_manifest(
            self.make_data({"idle_3qR": ["not-an-object"]}), "bad_entry.json"
        )
        result = checker.check_manifest(path)
        entry = result["clips"]["idle_3qR"]["entries"][0]
        self.assertFalse(entry["ok"])
        self.assertIsNone(entry["file"])
        self.assertTrue(any("帧表索引 [0]" in item for item in result["errors"]))

    def test_baseline_warnings_only_for_stand_and_idle(self) -> None:
        for tier in ("normal", "close"):
            with self.subTest(tier=tier):
                suffix = tier
                floating = self.write_png(
                    f"floating_{suffix}.png", point_rows(tier, baseline=False)
                )
                clips = {
                    "stand_3qR": [{"file": floating, "frames": 2}],
                    "idle_3qR": [{"file": floating, "frames": 3}],
                    "walk_3qR": [{"file": floating, "frames": 4}],
                    "sit_left": [{"file": floating, "frames": 1}],
                }
                path = self.write_manifest(
                    self.make_data(clips, tier=tier), f"baseline_{suffix}.json"
                )
                result = checker.check_manifest(path, tier=tier)
                self.assertTrue(result["ok"], result["errors"])
                self.assertEqual(result["errors"], [])
                self.assertEqual(len(result["warnings"]), 2, result["warnings"])
                stand_warning = next(item for item in result["warnings"] if "stand_3qR" in item)
                idle_warning = next(item for item in result["warnings"] if "idle_3qR" in item)
                self.assertIn(floating, stand_warning)
                self.assertIn("帧表索引 [0]", stand_warning)
                self.assertIn("实际播放帧 1-2", stand_warning)
                self.assertIn("脚底基准线", stand_warning)
                self.assertIn("实际播放帧 1-3", idle_warning)
                self.assertFalse(any("walk" in item or "sit" in item for item in result["warnings"]))
                self.assertTrue(result["clips"]["stand_3qR"]["ok"])
                self.assertTrue(result["clips"]["idle_3qR"]["ok"])

    def test_error_context_reports_clip_file_index_and_playback_interval(self) -> None:
        good = self.write_png("good.png", point_rows())
        self.write_png("bad.png", make_rows(96, 144, []))
        entries = [
            {"file": good, "frames": 9},
            {"file": "bad.png", "frames": 6},
            {"file": good, "frames": 5},
        ]
        path = self.write_manifest(self.make_data({"idle_3qR": entries}))
        result = checker.check_manifest(path)
        self.assertFalse(result["ok"])
        self.assertEqual(len(result["errors"]), 1, result["errors"])
        message = result["errors"][0]
        self.assertIn("动作 idle_3qR", message)
        self.assertIn("文件 bad.png", message)
        self.assertIn("帧表索引 [1]", message)
        self.assertIn("实际播放帧 10-15", message)
        self.assertIn("完全透明", message)
        clip = result["clips"]["idle_3qR"]
        self.assertFalse(clip["ok"])
        self.assertEqual(clip["total_frames"], 20)
        self.assertEqual(clip["entries"][0]["ok"], True)
        self.assertEqual(clip["entries"][1]["ok"], False)
        self.assertEqual(clip["entries"][2]["start_frame"], 16)
        self.assertEqual(clip["entries"][2]["end_frame"], 20)
        self.assertEqual(result["summary"]["total_frames"], 20)
        self.assertEqual(result["summary"]["unique_pngs"], 2)
        self.assertEqual(result["summary"]["checked_pngs"], 2)
        self.assertFalse(result["images"]["bad.png"]["ok"])
        self.assertTrue(result["images"]["good.png"]["ok"])

    def test_same_bad_png_is_reported_at_each_reference(self) -> None:
        self.write_png("bad.png", make_rows(96, 144, []))
        entries = [{"file": "bad.png", "frames": 2}, {"file": "bad.png", "frames": 3}]
        path = self.write_manifest(self.make_data({"idle_3qR": entries}))
        result = checker.check_manifest(path)
        self.assertEqual(len(result["errors"]), 2, result["errors"])
        self.assertTrue(any("帧表索引 [0]" in item and "实际播放帧 1-2" in item for item in result["errors"]))
        self.assertTrue(any("帧表索引 [1]" in item and "实际播放帧 3-5" in item for item in result["errors"]))
        self.assertEqual(result["summary"]["checked_pngs"], 1)
        self.assertEqual(result["summary"]["unique_pngs"], 1)


class JsonAndPathTests(FixtureCase):
    def test_missing_manifest_and_bad_json(self) -> None:
        missing = checker.check_manifest(self.root / "missing.json")
        self.assertFalse(missing["ok"])
        self.assertTrue(any("文件不存在" in item for item in missing["errors"]))
        self.assertEqual(missing["clips"], {})
        json.dumps(missing, ensure_ascii=False)

        bad = self.root / "bad.json"
        bad.write_text("{ not valid json", encoding="utf-8")
        result = checker.check_manifest(bad)
        self.assertFalse(result["ok"])
        self.assertTrue(any("JSON 格式错误" in item for item in result["errors"]))

        array = self.root / "array.json"
        array.write_text("[]", encoding="utf-8")
        result = checker.check_manifest(array)
        self.assertFalse(result["ok"])
        self.assertTrue(any("顶层必须为对象" in item for item in result["errors"]))

        nan = self.root / "nan.json"
        nan.write_text('{"fps": NaN}', encoding="utf-8")
        result = checker.check_manifest(nan)
        self.assertFalse(result["ok"])
        self.assertTrue(any("非法 JSON 常量 NaN" in item for item in result["errors"]))

        binary = self.root / "binary.json"
        binary.write_bytes(b"\xff\xfe\xfa")
        result = checker.check_manifest(binary)
        self.assertFalse(result["ok"])
        self.assertTrue(any("无法按 UTF-8 读取" in item for item in result["errors"]))

    def test_required_fields(self) -> None:
        name = self.write_png("hero.png", point_rows())
        base = self.make_data({"stand_3qR": [{"file": name, "frames": 1}]})
        for field in checker.REQUIRED_FIELDS:
            with self.subTest(field=field):
                data = dict(base)
                del data[field]
                path = self.write_manifest(data, f"missing_{field}.json")
                result = checker.check_manifest(path)
                self.assertFalse(result["ok"])
                self.assertTrue(
                    any(f"缺少必填字段 {field}" in item for item in result["errors"]),
                    result["errors"],
                )

    def test_wrong_field_types(self) -> None:
        name = self.write_png("hero.png", point_rows())
        clips = {"stand_3qR": [{"file": name, "frames": 1}]}
        cases = [
            ("canvas", "96x144", "canvas 必须是"),
            ("canvas", [96, True, 144], "canvas 必须是"),
            ("canvas", [96, True], "canvas 必须是"),
            ("anchor", [48.0, 138], "anchor 必须是"),
            ("anchor", "48,138", "anchor 必须是"),
            ("fps", "24", "fps 必须为整数 24"),
            ("fps", True, "fps 必须为整数 24"),
            ("fps", 24.0, "fps 必须为整数 24"),
            ("clips", [], "clips 必须是对象"),
            ("clips", "idle", "clips 必须是对象"),
            ("palette", "ff0000", "palette 必须是"),
        ]
        for index, (field, value, expected) in enumerate(cases):
            with self.subTest(field=field, value=value):
                data = self.make_data(clips)
                data[field] = value
                path = self.write_manifest(data, f"type_{index}.json")
                result = checker.check_manifest(path)
                self.assertFalse(result["ok"])
                self.assertTrue(any(expected in item for item in result["errors"]), result["errors"])

    def test_palette_errors(self) -> None:
        name = self.write_png("hero.png", point_rows())
        clips = {"stand_3qR": [{"file": name, "frames": 1}]}
        too_many = [f"{index:06x}" for index in range(33)]
        cases = [
            ("#ff0000", "不是有效"),
            ("fff", "不是有效"),
            ("gggggg", "不是有效"),
            (255, "不是有效"),
            (None, "不是有效"),
        ]
        for index, (entry, expected) in enumerate(cases):
            with self.subTest(entry=entry):
                path = self.write_manifest(
                    self.make_data(clips, palette=[entry]), f"palette_{index}.json"
                )
                result = checker.check_manifest(path)
                self.assertFalse(result["ok"])
                self.assertTrue(any(expected in item for item in result["errors"]), result["errors"])

        for index, (palette, expected) in enumerate(
            [
                (["ff0000", "FF0000"], "颜色重复"),
                ([], "palette 不得为空"),
                (too_many, "不得超过 32 色"),
            ]
        ):
            with self.subTest(expected=expected):
                path = self.write_manifest(
                    self.make_data(clips, palette=palette), f"palette_group_{index}.json"
                )
                result = checker.check_manifest(path)
                self.assertFalse(result["ok"])
                self.assertTrue(any(expected in item for item in result["errors"]), result["errors"])

        allowed_32 = [f"{index:06x}" for index in range(32)]
        last_color_rows = make_rows(96, 144, [(48, 137, 0, 0, 31, 255)])
        last_name = self.write_png("last_color.png", last_color_rows)
        path = self.write_manifest(
            self.make_data(
                {"stand_3qR": [{"file": last_name, "frames": 1}]},
                palette=allowed_32,
            ),
            "palette_32_ok.json",
        )
        result = checker.check_manifest(path)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["images"][last_name]["color_count"], 1)

    def test_file_field_validation_and_path_escape(self) -> None:
        outside_path = self.root.parent / "outside.png"
        outside_path.write_bytes(make_png_bytes(point_rows(), 0))
        cases = [
            ("../outside.png", "越界"),
            ("sub/../../outside.png", "越界"),
            (str(outside_path.resolve()), "越界"),
            (r"C:\heroes\hero.png", "越界"),
            ("hero.txt", ".png"),
            ("", "不得为空"),
            (123, "必须为相对 PNG 路径字符串"),
            ("missing.png", "文件缺失"),
        ]
        for index, (file_value, expected) in enumerate(cases):
            with self.subTest(file_value=file_value):
                entries = [{"file": file_value, "frames": 4}]
                path = self.write_manifest(
                    self.make_data({"idle_3qR": entries}), f"file_{index}.json"
                )
                result = checker.check_manifest(path)
                self.assertFalse(result["ok"])
                matching = [item for item in result["errors"] if expected in item]
                self.assertTrue(matching, result["errors"])
                self.assertTrue(any("动作 idle_3qR" in item and "帧表索引 [0]" in item and "实际播放帧 1-4" in item for item in matching))
                self.assertFalse(result["clips"]["idle_3qR"]["entries"][0]["ok"])

        path = self.write_manifest(
            self.make_data({"idle_3qR": [{"frames": 4}]}), "file_missing_field.json"
        )
        result = checker.check_manifest(path)
        self.assertTrue(any("缺少必填字段 file" in item for item in result["errors"]))
        self.assertIn("实际播放帧 1-4", "\n".join(result["errors"]))

    def test_nested_relative_png_paths_are_accepted(self) -> None:
        nested_rows = point_rows()
        nested = self.root / "sub" / "nested.png"
        nested.parent.mkdir()
        nested.write_bytes(make_png_bytes(nested_rows, 0))
        for index, file_value in enumerate(("sub/nested.png", r"sub\nested.png")):
            with self.subTest(file_value=file_value):
                path = self.write_manifest(
                    self.make_data(
                        {"stand_3qR": [{"file": file_value, "frames": 1}]}
                    ),
                    f"nested_{index}.json",
                )
                result = checker.check_manifest(path)
                self.assertTrue(result["ok"], result["errors"])
                self.assertEqual(result["summary"]["unique_pngs"], 1)
                self.assertIn("sub/nested.png", result["images"])


class PngTests(FixtureCase):
    def check_single_png(self, png_bytes: bytes, *, clip_name: str = "idle_3qR") -> dict:
        path = self.root / "hero.png"
        path.write_bytes(png_bytes)
        manifest = self.write_manifest(
            self.make_data({clip_name: [{"file": "hero.png", "frames": 1}]})
        )
        return checker.check_manifest(manifest)

    def test_all_five_png_filters_decode_same_pixels(self) -> None:
        pixels = [
            (10, 20, *RED),
            (11, 20, *GREEN),
            (12, 20, *RED),
            (10, 21, *BLUE),
            (11, 21, *WHITE),
            (12, 21, *GREEN),
            (40, 90, *RED),
            (41, 90, *BLUE),
            (95, 143, *GREEN),
        ]
        rows = make_rows(96, 144, pixels)
        encoded_streams = {
            filter_type: filtered_scanlines(rows, filter_type)
            for filter_type in range(5)
        }
        self.assertEqual(len(set(encoded_streams.values())), 5)
        mixed_filters = (list(range(5)) * 29)[:144]
        filter_choices: list[int | list[int]] = [0, 1, 2, 3, 4, mixed_filters]
        for index, filter_choice in enumerate(filter_choices):
            with self.subTest(filter=filter_choice if isinstance(filter_choice, int) else "mixed"):
                path = self.write_png(f"filter_{index}.png", rows, filter_choice)
                manifest = self.write_manifest(
                    self.make_data(
                        {"walk_3qR": [{"file": path, "frames": 1}]}
                    ),
                    f"filter_{index}.json",
                )
                result = checker.check_manifest(manifest)
                self.assertTrue(result["ok"], result["errors"])
                self.assertEqual(result["warnings"], [])
                stats = result["images"][path]
                self.assertEqual(stats["color_count"], 4)
                self.assertEqual(stats["opaque_pixels"], 9)
                self.assertEqual(stats["bbox"], [10, 20, 95, 143])

    def test_actual_color_count_and_opaque_bbox(self) -> None:
        rows = make_rows(
            96,
            144,
            [
                (10, 20, *RED),
                (12, 25, *GREEN),
                (30, 18, *RED),
                (95, 143, *BLUE),
                (60, 70, 9, 9, 9, 0),
            ],
        )
        name = self.write_png("walk.png", rows)
        path = self.write_manifest(
            self.make_data({"walk_3qR": [{"file": name, "frames": 2}]}, palette=PALETTE)
        )
        result = checker.check_manifest(path)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["warnings"], [])
        stats = result["images"][name]
        self.assertEqual(stats["color_count"], 3)
        self.assertEqual(stats["opaque_pixels"], 4)
        self.assertEqual(stats["bbox"], [10, 18, 95, 143])

    def test_png_crc_is_checked(self) -> None:
        payload = bytearray(make_png_bytes(point_rows(), 0))
        idat_position = payload.index(b"IDAT")
        payload[idat_position + 6] ^= 0x01
        result = self.check_single_png(bytes(payload))
        self.assertFalse(result["ok"])
        self.assertTrue(any("CRC 校验失败" in item for item in result["errors"]), result["errors"])

    def test_damaged_png_files_are_reported_safely(self) -> None:
        rows = point_rows()
        valid = make_png_bytes(rows, 0)
        raw = filtered_scanlines(rows, 0)
        cases = {
            "empty": (b"", "为空"),
            "bad signature": (b"this is not a PNG file", "签名无效"),
            "bad zlib": (make_png_bytes(rows, 0, idat_data=b"not a zlib stream"), "压缩数据损坏"),
            "truncated": (valid[:-5], "截断"),
            "missing IDAT": (make_png_bytes(rows, 0, omit_idat=True), "缺少 IDAT"),
            "missing IEND": (make_png_bytes(rows, 0, omit_iend=True), "缺少 IEND"),
            "trailing bytes": (valid + b"junk", "多余数据"),
            "unknown critical chunk": (
                make_png_bytes(rows, 0, extra_before_idat=[(b"ABCD", b"x")]),
                "未知关键块",
            ),
            "non consecutive IDAT": (
                make_png_bytes(
                    rows,
                    0,
                    extra_after_idat=[(b"tEXt", b"k\x00v"), (b"IDAT", zlib.compress(raw))],
                ),
                "IDAT 块必须连续",
            ),
            "oversized file": (b"\x00" * (checker.PNG_MAX_FILE_BYTES + 1), "安全上限"),
        }
        for label, (payload, expected) in cases.items():
            with self.subTest(case=label):
                result = self.check_single_png(payload)
                self.assertFalse(result["ok"])
                self.assertTrue(any(expected in item for item in result["errors"]), result["errors"])
                self.assertTrue(result["errors"][0].startswith("动作 idle_3qR | 帧表索引 [0]"))

    def test_png_unsupported_color_modes_are_rejected(self) -> None:
        rows = point_rows()
        raw = filtered_scanlines(rows, 0)
        width, height = 96, 144
        cases = {
            "rgb color type": (
                struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0),
                "仅支持 RGBA 8 位",
            ),
            "16 bit": (
                struct.pack(">IIBBBBB", width, height, 16, 6, 0, 0, 0),
                "仅支持 RGBA 8 位",
            ),
            "interlaced": (
                struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 1),
                "仅支持 RGBA 8 位",
            ),
            "bad compression method": (
                struct.pack(">IIBBBBB", width, height, 8, 6, 1, 0, 0),
                "压缩方法与过滤方法",
            ),
            "too many pixels": (
                struct.pack(">IIBBBBB", 1024, 1024, 8, 6, 0, 0, 0),
                "安全上限",
            ),
        }
        for label, (ihdr, expected) in cases.items():
            with self.subTest(case=label):
                payload = make_png_bytes(
                    rows, 0, ihdr=ihdr, idat_data=zlib.compress(raw)
                )
                result = self.check_single_png(payload)
                self.assertFalse(result["ok"])
                self.assertTrue(any(expected in item for item in result["errors"]), result["errors"])

    def test_png_width_height_must_match_tier(self) -> None:
        rows = make_rows(95, 144, [(48, 137, 255, 0, 0, 255)])
        payload = make_png_bytes(rows, 0)
        result = self.check_single_png(payload)
        self.assertFalse(result["ok"])
        message = result["errors"][0]
        self.assertIn("PNG 尺寸错误：实际 95x144，要求 96x144", message)
        self.assertIn("文件 hero.png", message)
        self.assertIn("帧表索引 [0]", message)
        self.assertIn("实际播放帧 1-1", message)
        self.assertFalse(result["clips"]["idle_3qR"]["ok"])
        self.assertEqual(result["summary"]["total_frames"], 1)

    def test_fully_opaque_canvas_is_incompatible_with_player(self) -> None:
        rows = [bytes(RED) * 96] * 144
        result = self.check_single_png(make_png_bytes(rows, 0))
        self.assertFalse(result["ok"])
        self.assertTrue(any("完全不透明" in error for error in result["errors"]))

    def test_png_alpha_must_be_binary_and_not_fully_transparent(self) -> None:
        base_pixel = (48, 137, 255, 0, 0, 255)
        for alpha in (1, 128, 254):
            with self.subTest(alpha=alpha):
                rows = make_rows(96, 144, [base_pixel, (10, 10, 255, 0, 0, alpha)])
                result = self.check_single_png(make_png_bytes(rows, 0))
                self.assertFalse(result["ok"])
                self.assertTrue(
                    any(f"Alpha={alpha}" in item and "仅允许 0 或 255" in item for item in result["errors"]),
                    result["errors"],
                )
        transparent = self.check_single_png(make_png_bytes(make_rows(96, 144, []), 0))
        self.assertFalse(transparent["ok"])
        self.assertTrue(any("完全透明" in item for item in transparent["errors"]))

        ignored_rgb = make_rows(96, 144, [base_pixel, (20, 20, 1, 2, 3, 0)])
        name = self.write_png("ignored_rgb.png", ignored_rgb)
        manifest = self.write_manifest(
            self.make_data({"stand_3qR": [{"file": name, "frames": 1}]})
        )
        result = checker.check_manifest(manifest)
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["images"][name]["color_count"], 1)
        self.assertEqual(result["images"][name]["bbox"], [48, 137, 48, 137])

    def test_out_of_palette_color_and_case_insensitive_palette(self) -> None:
        rows = make_rows(96, 144, [(48, 137, 1, 2, 3, 255)])
        result = self.check_single_png(make_png_bytes(rows, 0))
        self.assertFalse(result["ok"])
        self.assertTrue(any("声明色板之外" in item and "010203" in item for item in result["errors"]))

        case_name = self.write_png("upper.png", point_rows())
        manifest = self.write_manifest(
            self.make_data(
                {"stand_3qR": [{"file": case_name, "frames": 1}]},
                palette=[color.upper() for color in PALETTE],
            ),
            "upper.json",
        )
        upper = checker.check_manifest(manifest)
        self.assertTrue(upper["ok"], upper["errors"])
        self.assertEqual(upper["summary"]["unique_pngs"], 1)

    def test_png_invalid_filter_and_decompressed_payload_limits(self) -> None:
        rows = point_rows()
        raw = bytearray(filtered_scanlines(rows, 0))

        bad_filter_raw = bytearray(raw)
        bad_filter_raw[0] = 5
        result = self.check_single_png(
            make_png_bytes(rows, 0, idat_data=zlib.compress(bytes(bad_filter_raw)))
        )
        self.assertTrue(any("非法过滤类型 5" in item for item in result["errors"]), result["errors"])

        too_long = zlib.compress(raw + b"\x00")
        result = self.check_single_png(make_png_bytes(rows, 0, idat_data=too_long))
        self.assertTrue(any("解压数据超长" in item for item in result["errors"]), result["errors"])

        too_short = zlib.compress(raw[:-4])
        result = self.check_single_png(make_png_bytes(rows, 0, idat_data=too_short))
        self.assertTrue(any("解压数据长度错误" in item for item in result["errors"]), result["errors"])

        with_trailing = zlib.compress(bytes(raw)) + b"extra"
        result = self.check_single_png(make_png_bytes(rows, 0, idat_data=with_trailing))
        self.assertTrue(any("末尾存在多余数据" in item for item in result["errors"]), result["errors"])

        truncated_trailer = zlib.compress(bytes(raw))[:-4]
        result = self.check_single_png(
            make_png_bytes(rows, 0, idat_data=truncated_trailer)
        )
        self.assertTrue(any("压缩数据不完整" in item for item in result["errors"]), result["errors"])


class CliTests(FixtureCase):
    def run_cli(self, *arguments: object) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, "-B", str(TOOL_PATH), *(str(argument) for argument in arguments)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=environment,
            check=False,
        )

    def test_cli_text_and_json_for_valid_manifest(self) -> None:
        manifest = self.create_idle_like()
        text_result = self.run_cli(manifest)
        self.assertEqual(text_result.returncode, 0, text_result.stderr)
        self.assertIn("通过", text_result.stdout)
        self.assertIn("帧率：24 FPS", text_result.stdout)
        self.assertIn("总计：120 帧", text_result.stdout)
        self.assertIn("时长：5 秒", text_result.stdout)
        self.assertIn("唯一 PNG：12 张", text_result.stdout)
        self.assertNotIn("Traceback", text_result.stderr)

        json_result = self.run_cli(manifest, "--json")
        self.assertEqual(json_result.returncode, 0, json_result.stderr)
        payload = json.loads(json_result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["summary"]["total_frames"], 120)
        self.assertEqual(payload["summary"]["duration_seconds"], 5.0)
        self.assertEqual(payload["summary"]["unique_pngs"], 12)
        self.assertFalse(payload["errors"])

    def test_cli_exit_codes_for_bad_assets_and_tiers(self) -> None:
        close_name = self.write_png("close.png", point_rows("close"))
        close_manifest = self.write_manifest(
            self.make_data({"idle_3qR": [{"file": close_name, "frames": 24}]}, tier="close")
        )
        close_result = self.run_cli(close_manifest, "--tier", "close")
        self.assertEqual(close_result.returncode, 0, close_result.stdout + close_result.stderr)
        self.assertIn("规格：close", close_result.stdout)

        wrong_tier = self.run_cli(close_manifest, "--tier", "normal")
        self.assertEqual(wrong_tier.returncode, 1)
        self.assertIn("失败", wrong_tier.stdout)

        wrong_json = self.run_cli(close_manifest, "--tier", "normal", "--json")
        self.assertEqual(wrong_json.returncode, 1)
        payload = json.loads(wrong_json.stdout)
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["errors"])

        missing = self.run_cli(self.root / "does_not_exist.json")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("文件不存在", missing.stdout)

        missing_json = self.run_cli(self.root / "does_not_exist.json", "--json")
        self.assertEqual(missing_json.returncode, 1)
        self.assertFalse(json.loads(missing_json.stdout)["ok"])

    def test_cli_argument_errors_exit_2(self) -> None:
        manifest = self.create_idle_like()
        cases = [
            (),
            (manifest, "--tier", "huge"),
            (manifest, "--unknown-option"),
            ("--json",),
        ]
        for arguments in cases:
            with self.subTest(arguments=arguments):
                result = self.run_cli(*arguments)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("usage", result.stderr.lower())
        help_result = self.run_cli("--help")
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("--tier", help_result.stdout)


class ProjectAssetIntegrationTests(unittest.TestCase):
    B3_MANIFEST = ROOT / "assets" / "characters" / "hero" / "b3" / "hero.json"
    IDLE_MANIFEST = ROOT / "assets" / "characters" / "hero" / "idle" / "hero.json"

    @unittest.skipUnless(
        B3_MANIFEST.is_file() and IDLE_MANIFEST.is_file(),
        "项目角色资源未就绪",
    )
    def test_existing_b3_and_idle_assets_pass(self) -> None:
        b3 = checker.check_manifest(self.B3_MANIFEST)
        self.assertTrue(b3["ok"], b3["errors"])
        self.assertEqual(b3["warnings"], [])
        self.assertEqual(b3["summary"]["fps"], 24)
        self.assertEqual(b3["summary"]["clip_count"], 1)
        self.assertEqual(b3["summary"]["unique_pngs"], 1)

        idle = checker.check_manifest(self.IDLE_MANIFEST)
        self.assertTrue(idle["ok"], idle["errors"])
        self.assertEqual(idle["warnings"], [])
        summary = idle["summary"]
        self.assertEqual(summary["fps"], 24)
        self.assertEqual(summary["clip_count"], 1)
        self.assertEqual(summary["total_frames"], 120)
        self.assertEqual(summary["duration_seconds"], 5.0)
        self.assertEqual(summary["unique_pngs"], 12)
        self.assertEqual(summary["checked_pngs"], 12)
        self.assertEqual(idle["clips"]["idle_3qR"]["entry_count"], 18)


if __name__ == "__main__":
    unittest.main()
