"""DS-011：CH-008 支付单与钱包静态像素图案测试（仅标准库）。"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERO_MANIFEST = ROOT / "assets" / "characters" / "hero" / "b3" / "hero.json"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from modules import desk_prop_pixels as desk_prop_pixels  # noqa: E402


EXPECTED_PALETTE = (
    "100e1a", "191624", "262235", "383449", "51495b", "766979", "1c202e", "30303f",
    "414151", "525264", "706d7b", "9992a0", "713e46", "a65750", "d88669", "f3ac82",
    "f9c49a", "ffe0af", "352036", "671e30", "972c38", "cc4841", "a68171", "d6b992",
    "f4dfb8", "fff0d4", "603838", "a76a43", "e0aa5a", "ffd484", "47729a", "8fc4cd",
)
PATTERN_SIZES = {
    "payslip": (64, 40),
    "wallet_outer": (32, 32),
    "wallet_inner": (32, 32),
    "pocket_front": (32, 32),
    "coin": (8, 8),
}
TRANSPARENT = -1
PAPER = 25
EDGE = 12
EDGE_DARK = 19
STITCH = 5
CARD_RIM = 14
CARD_FACE = 13
CARD_OPENING = 19
CARD_INNER = 1
BINDING = 22
BINDING_HIGHLIGHT = 23
BINDING_SHADOW = 26
CORNERS = ((0, 0), (31, 0), (0, 31), (31, 31))


class PaletteTests(unittest.TestCase):
    def test_palette_matches_spec_and_order(self) -> None:
        result = desk_prop_pixels.palette()
        self.assertIsInstance(result, tuple)
        self.assertEqual(result, EXPECTED_PALETTE)
        self.assertEqual(len(result), 32)
        self.assertEqual(len(set(result)), 32)
        for color in result:
            self.assertEqual(len(color), 6)
            self.assertEqual(color, color.lower())
            int(color, 16)

    def test_palette_matches_b3_manifest_order(self) -> None:
        manifest = json.loads(HERO_MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["palette"]), 32)
        self.assertEqual(desk_prop_pixels.palette(), tuple(manifest["palette"]))

    def test_palette_is_repeatable_and_immutable(self) -> None:
        first = desk_prop_pixels.palette()
        second = desk_prop_pixels.palette()
        self.assertEqual(first, second)
        with self.assertRaises(TypeError):
            first[0] = "000000"  # type: ignore[index]


class PatternContractTests(unittest.TestCase):
    def test_all_patterns_have_expected_dimensions_and_tuple_types(self) -> None:
        for name, (width, height) in PATTERN_SIZES.items():
            with self.subTest(name=name):
                grid = desk_prop_pixels.pixels(name)
                self.assertIsInstance(grid, tuple)
                self.assertEqual(len(grid), height)
                for row in grid:
                    self.assertIsInstance(row, tuple)
                    self.assertEqual(len(row), width)

    def test_all_indices_are_plain_ints_within_range(self) -> None:
        for name in PATTERN_SIZES:
            with self.subTest(name=name):
                for row in desk_prop_pixels.pixels(name):
                    for value in row:
                        self.assertIs(type(value), int)  # 排除 bool
                        self.assertGreaterEqual(value, TRANSPARENT)
                        self.assertLess(value, len(EXPECTED_PALETTE))

    def test_repeated_calls_are_equal_and_grids_are_immutable(self) -> None:
        for name in PATTERN_SIZES:
            with self.subTest(name=name):
                first = desk_prop_pixels.pixels(name)
                second = desk_prop_pixels.pixels(name)
                self.assertEqual(first, second)
                with self.assertRaises(TypeError):
                    first[0][0] = 0  # type: ignore[index]
                self.assertEqual(desk_prop_pixels.pixels(name), second)

    def test_unknown_name_raises_value_error(self) -> None:
        for name in ("", "unknown", "payslip ", "wallet", "coin2"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    desk_prop_pixels.pixels(name)
        with self.assertRaises(ValueError):
            desk_prop_pixels.pixels(None)  # type: ignore[arg-type]


class PayslipTests(unittest.TestCase):
    def setUp(self) -> None:
        self.grid = desk_prop_pixels.pixels("payslip")

    def test_paper_is_full_and_opaque(self) -> None:
        self.assertEqual(len(self.grid), 40)
        self.assertTrue(all(len(row) == 64 for row in self.grid))
        values = {value for row in self.grid for value in row}
        self.assertNotIn(TRANSPARENT, values)
        self.assertIn(PAPER, values)

    def test_bottom_holding_areas_are_pure_paper(self) -> None:
        for y in range(34, 40):
            with self.subTest(row=y):
                self.assertEqual(self.grid[y][:8], (PAPER,) * 8)
                self.assertEqual(self.grid[y][56:], (PAPER,) * 8)

    def test_short_title_line(self) -> None:
        title = 8
        for y in (5, 6):
            with self.subTest(row=y):
                self.assertEqual(self.grid[y][5:21], (title,) * 16)
                self.assertNotEqual(self.grid[y][4], title)
                self.assertNotEqual(self.grid[y][21], title)

    def test_blue_gray_table_has_three_amount_columns(self) -> None:
        rule_columns = [
            x for x in range(64)
            if all(self.grid[y][x] == 8 for y in range(11, 28))
        ]
        self.assertEqual(rule_columns, [4, 27, 37, 47, 59])
        for y in (11, 15, 19, 23):
            with self.subTest(rule=y):
                self.assertEqual(self.grid[y][4:60], (8,) * 56)
        for y in (16, 20, 24):
            for x in (5, 28, 38, 48):
                with self.subTest(y=y, x=x):
                    self.assertIn(self.grid[y][x], {10, 11})
        table_colors = {
            self.grid[y][x] for y in range(12, 27) for x in range(5, 59)
        }
        self.assertTrue(table_colors <= {7, 8, 9, 10, 11})
        self.assertTrue({9, 10, 11} <= table_colors)

    def test_dark_red_seal_sits_low_on_the_right(self) -> None:
        seal = [self.grid[y][x] for y in range(27, 34) for x in range(50, 57)]
        self.assertIn(EDGE_DARK, seal)
        self.assertIn(20, seal)
        self.assertTrue(set(seal) <= {12, 19, 20})
        for y in range(40):
            for x in range(64):
                if self.grid[y][x] == 20:
                    self.assertTrue(50 <= x <= 56 and 27 <= y <= 33)
        self.assertEqual(self.grid[27][50], EDGE_DARK)
        self.assertEqual(self.grid[30][53], 12)


class WalletTests(unittest.TestCase):
    def setUp(self) -> None:
        self.outer = desk_prop_pixels.pixels("wallet_outer")
        self.inner = desk_prop_pixels.pixels("wallet_inner")

    def test_wallet_silhouettes_match_pixel_for_pixel(self) -> None:
        outer_mask = tuple(tuple(v == TRANSPARENT for v in row) for row in self.outer)
        inner_mask = tuple(tuple(v == TRANSPARENT for v in row) for row in self.inner)
        self.assertEqual(outer_mask, inner_mask)
        transparent = {
            (x, y) for y in range(32) for x in range(32)
            if outer_mask[y][x]
        }
        self.assertEqual(transparent, set(CORNERS))

    def test_outer_dark_leather_has_edge_paint_and_dashed_stitches(self) -> None:
        for i in range(1, 31):
            self.assertEqual(self.outer[0][i], EDGE)
            self.assertEqual(self.outer[i][0], EDGE)
            self.assertEqual(self.outer[31][i], EDGE_DARK)
            self.assertEqual(self.outer[i][31], EDGE_DARK)
        self.assertEqual(self.outer[16][16], 18)
        stitch_positions = {
            (x, y) for y in range(32) for x in range(32)
            if self.outer[y][x] == STITCH
        }
        self.assertGreaterEqual(len(stitch_positions), 24)
        for x, y in stitch_positions:
            self.assertTrue(x in (3, 28) or y in (3, 28))
            self.assertTrue(3 <= x <= 28 and 3 <= y <= 28)
        # 2 针亮、2 针暗的虚线节奏。
        self.assertEqual(self.outer[3][3], STITCH)
        self.assertEqual(self.outer[3][4], STITCH)
        self.assertNotEqual(self.outer[3][5], STITCH)
        self.assertNotEqual(self.outer[3][6], STITCH)
        self.assertEqual(self.outer[3][7], STITCH)

    def test_inner_left_two_columns_are_plain_fold_edge(self) -> None:
        for y in range(1, 31):
            with self.subTest(row=y):
                self.assertEqual(self.inner[y][0], EDGE_DARK)
                self.assertEqual(self.inner[y][1], EDGE)
                self.assertEqual(self.inner[y][2], EDGE_DARK)
        for y in (0, 31):
            self.assertEqual(self.inner[y][1:31], (EDGE_DARK,) * 30)
        # 卡槽高光与皮面从第 4 列开始，不跨到左侧两列折边。
        card_columns = {
            x for y in range(32) for x in range(32)
            if self.inner[y][x] in (CARD_RIM, CARD_FACE)
        }
        self.assertGreaterEqual(min(card_columns), 4)

    def test_inner_has_three_stacked_card_slots(self) -> None:
        rim_rows = [
            y for y in range(32)
            if sum(1 for v in self.inner[y][4:30] if v == CARD_RIM) >= 20
        ]
        self.assertEqual(rim_rows, [13, 19, 25])
        for y in rim_rows:
            with self.subTest(rim=y):
                self.assertGreaterEqual(self.inner[y - 2][4:30].count(CARD_OPENING), 24)
                self.assertGreaterEqual(self.inner[y - 1][4:30].count(CARD_INNER), 24)
                self.assertGreaterEqual(self.inner[y + 1][4:30].count(CARD_FACE), 22)
        # 卡槽开口与卡位交替叠放，越靠下越覆盖上一层的下缘。
        self.assertGreater(self.inner[23][10], 0)
        self.assertEqual(self.inner[23][10], CARD_OPENING)
        self.assertEqual(self.inner[30][10], EDGE)
        self.assertEqual(self.inner[29][10], CARD_FACE)


class PocketFrontTests(unittest.TestCase):
    def setUp(self) -> None:
        self.grid = desk_prop_pixels.pixels("pocket_front")

    def test_first_fourteen_rows_are_transparent(self) -> None:
        for y in range(14):
            with self.subTest(row=y):
                self.assertEqual(self.grid[y], (TRANSPARENT,) * 32)

    def test_panel_and_bottom_corner_mask(self) -> None:
        for y in range(14, 31):
            with self.subTest(row=y):
                self.assertEqual(len(self.grid[y]), 32)
                self.assertTrue(all(v >= 0 for v in self.grid[y]))
        self.assertEqual(self.grid[31][0], TRANSPARENT)
        self.assertEqual(self.grid[31][31], TRANSPARENT)
        self.assertTrue(all(v >= 0 for v in self.grid[31][1:31]))
        transparent_count = sum(
            v == TRANSPARENT for row in self.grid for v in row
        )
        self.assertEqual(transparent_count, 14 * 32 + 2)

    def test_opening_binding_layer_sits_above_dark_leather(self) -> None:
        self.assertEqual(set(self.grid[14]), {BINDING, BINDING_HIGHLIGHT})
        self.assertEqual(self.grid[14].count(BINDING_HIGHLIGHT), 30)
        self.assertEqual(set(self.grid[15]), {BINDING, STITCH})
        self.assertEqual(self.grid[15].count(STITCH), 8)
        self.assertEqual(self.grid[16], (BINDING_SHADOW,) * 32)
        # 第 17 行起是深色皮面及明线，不再出现包边的暖色高光。
        body_colors = {1, 2, STITCH, 18, EDGE_DARK}
        for y in range(17, 31):
            with self.subTest(row=y):
                self.assertTrue(set(self.grid[y]) <= body_colors)
        self.assertEqual(self.grid[31], (TRANSPARENT,) + (EDGE_DARK,) * 30 + (TRANSPARENT,))
        self.assertEqual(self.grid[17][10], 1)       # 包边下沿投影
        self.assertEqual(self.grid[22][16], 18)      # 深色皮革主体
        self.assertEqual(self.grid[30][16], 1)       # 底部压暗
        self.assertEqual(self.grid[19][3], STITCH)   # 侧面明线

    def test_pocket_contains_no_coin(self) -> None:
        colors = {v for row in self.grid for v in row}
        self.assertFalse({26, 27, 28, 29} & colors - {BINDING_SHADOW})
        self.assertFalse({27, 28, 29} & colors)


class CoinTests(unittest.TestCase):
    def setUp(self) -> None:
        self.grid = desk_prop_pixels.pixels("coin")

    def test_round_pixel_mask_and_four_transparent_corners(self) -> None:
        self.assertEqual(len(self.grid), 8)
        for x, y in ((0, 0), (7, 0), (0, 7), (7, 7)):
            self.assertEqual(self.grid[y][x], TRANSPARENT)
        opaque_per_row = [sum(v >= 0 for v in row) for row in self.grid]
        self.assertEqual(opaque_per_row, [4, 6, 8, 8, 8, 8, 6, 4])
        opaque = tuple(tuple(v >= 0 for v in row) for row in self.grid)
        for y in range(8):
            self.assertEqual(opaque[y], opaque[y][::-1])
            self.assertEqual(opaque[y], opaque[7 - y])

    def test_warm_copper_tones_highlight_and_dark_edge(self) -> None:
        colors = {v for row in self.grid for v in row}
        self.assertEqual(colors, {TRANSPARENT, 26, 27, 28, 29})
        for x, y in ((3, 3), (4, 3), (3, 4), (4, 4)):
            self.assertNotEqual(self.grid[y][x], TRANSPARENT)
        top_left = {self.grid[y][x] for y in range(4) for x in range(4)}
        bottom_right = {self.grid[y][x] for y in range(4, 8) for x in range(4, 8)}
        self.assertIn(29, top_left)       # 左上高光
        self.assertNotIn(29, bottom_right)
        self.assertIn(26, bottom_right)   # 右下暗边
        self.assertNotIn(26, top_left)


if __name__ == "__main__":
    unittest.main()
