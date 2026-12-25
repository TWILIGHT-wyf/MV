"""DS-011：CH-008 工资单与钱包的静态索引像素图案。

纯标准库实现，导入与调用均只读；-1 为透明，其余值为 B3 调色板索引。
图案是并排排布的原始数据，不代表实际世界尺寸。
"""

from __future__ import annotations

TRANSPARENT = -1
Grid = list[list[int]]
Pattern = tuple[tuple[int, ...], ...]

# 与 assets/characters/hero/b3/hero.json 的 palette 保持一致，顺序不可变。
PALETTE: tuple[str, ...] = (
    "100e1a", "191624", "262235", "383449", "51495b", "766979", "1c202e", "30303f",
    "414151", "525264", "706d7b", "9992a0", "713e46", "a65750", "d88669", "f3ac82",
    "f9c49a", "ffe0af", "352036", "671e30", "972c38", "cc4841", "a68171", "d6b992",
    "f4dfb8", "fff0d4", "603838", "a76a43", "e0aa5a", "ffd484", "47729a", "8fc4cd",
)

_CORNERS: tuple[tuple[int, int], ...] = ((0, 0), (31, 0), (0, 31), (31, 31))


def palette() -> tuple[str, ...]:
    """按 B3 顺序返回 32 个六位小写 RGB 字符串。"""
    return PALETTE


def pixels(name: str) -> tuple[tuple[int, ...], ...]:
    """按名称返回不可变的二维索引网格，未知名称抛出 ValueError。"""
    if not isinstance(name, str) or name not in _PATTERNS:
        raise ValueError(f"未知的桌面道具图案：{name!r}")
    return _PATTERNS[name]


def _blank(width: int, height: int, fill: int = TRANSPARENT) -> Grid:
    return [[fill] * width for _ in range(height)]


def _rect(g: Grid, x: int, y: int, width: int, height: int, color: int) -> None:
    """填充半开矩形 [x, x + width) × [y, y + height)。"""
    for row in g[y:y + height]:
        row[x:x + width] = [color] * width


def _dashed_h(g: Grid, x0: int, x1: int, y: int, color: int, on: int = 2, off: int = 2) -> None:
    period = on + off
    for x in range(x0, x1 + 1):
        if (x - x0) % period < on:
            g[y][x] = color


def _dashed_v(g: Grid, x: int, y0: int, y1: int, color: int, on: int = 2, off: int = 2) -> None:
    period = on + off
    for y in range(y0, y1 + 1):
        if (y - y0) % period < on:
            g[y][x] = color


def _freeze(g: Grid) -> Pattern:
    return tuple(tuple(int(value) for value in row) for row in g)


def _build_payslip() -> Pattern:
    """64×40 横向工资单；底部两角保留纯纸色握持区。"""
    g = _blank(64, 40, 25)  # 奶油白纸面
    # 轻微纸纤维，避开底部左右 8×6 的握持留白。
    for x, y in ((24, 2), (45, 3), (27, 8), (36, 7), (2, 13), (61, 16),
                 (2, 29), (61, 31), (11, 33), (24, 33), (38, 33)):
        g[y][x] = 24
    # 纸边压线；底边中段略暗，握持区仍为纯 25。
    _rect(g, 0, 0, 64, 1, 24)
    _rect(g, 0, 1, 1, 33, 24)
    _rect(g, 63, 1, 1, 33, 24)
    _rect(g, 8, 39, 48, 1, 24)

    # 左上标题短线。
    _rect(g, 5, 5, 16, 2, 8)

    # 低饱和蓝灰表格：表头、三行斑马纹和三列金额栏。
    _rect(g, 5, 12, 54, 3, 9)
    for y, fill in ((16, 11), (20, 10), (24, 11)):
        _rect(g, 5, y, 54, 3, fill)
    for x in (4, 27, 37, 47, 59):  # 外框与列分隔线；后三格为金额栏
        _rect(g, x, 11, 1, 17, 8)
    for y in (11, 15, 19, 23, 27):
        _rect(g, 4, y, 56, 1, 8)

    # 表头与单元格中的抽象短线，不表示真实姓名或金额。
    for x, width in ((9, 10), (30, 5), (40, 5), (50, 6)):
        _rect(g, x, 13, width, 1, 11)
    rows = (
        (17, 8, ((9, 12), (31, 5), (42, 4), (52, 6))),
        (21, 7, ((9, 10), (32, 4), (41, 5), (51, 5))),
        (25, 8, ((9, 11), (30, 6), (42, 4), (53, 4))),
    )
    for y, ink, bars in rows:
        for x, width in bars:
            _rect(g, x, y, width, 1, ink)

    # 左下角页脚短线与右下角暗红小印章（同心方印纹，不含文字）。
    _rect(g, 5, 30, 10, 1, 11)
    _rect(g, 5, 32, 16, 1, 24)
    _rect(g, 50, 27, 7, 7, 19)
    _rect(g, 51, 28, 5, 5, 12)
    _rect(g, 52, 29, 3, 3, 20)
    g[30][53] = 12
    return _freeze(g)


def _build_wallet_outer() -> Pattern:
    """32×32 单侧深色皮面：暗红边油、暖灰缝线、四角去一像素。"""
    g = _blank(32, 32, 1)
    _rect(g, 2, 2, 28, 28, 18)
    # 稀疏皮纹，保持无品牌朴素外观。
    for x, y in ((8, 7), (9, 7), (20, 10), (21, 10), (12, 13), (13, 13),
                 (22, 20), (23, 20), (9, 23), (10, 23), (17, 26), (18, 26),
                 (24, 6), (11, 18), (7, 14), (25, 16)):
        g[y][x] = 2
    # 内缩 3 px 的细窄暖灰虚线缝边。
    _dashed_h(g, 3, 28, 3, 5)
    _dashed_h(g, 3, 28, 28, 5)
    _dashed_v(g, 3, 3, 28, 5)
    _dashed_v(g, 28, 3, 28, 5)
    # 暗红边油：左上受光稍亮，右下压暗。
    for i in range(1, 31):
        g[0][i] = 12
        g[i][0] = 12
        g[31][i] = 19
        g[i][31] = 19
    for x, y in _CORNERS:
        g[y][x] = TRANSPARENT
    return _freeze(g)


def _card_slot(g: Grid, x: int, y: int, width: int, height: int) -> None:
    """叠放式卡槽：双行深色开口、暖色包边高光、红棕卡位皮面。"""
    _rect(g, x, y, width, 1, 19)                  # 开口阴影
    _rect(g, x, y + 1, width, 1, 1)               # 槽内暗部
    _rect(g, x, y + 2, width, 1, 13)
    _rect(g, x + 1, y + 2, width - 2, 1, 14)      # 翻边高光
    _rect(g, x, y + 3, width, height - 3, 13)
    _rect(g, x, y + 3, 1, height - 4, 26)         # 左侧压暗
    _rect(g, x + width - 1, y + 3, 1, height - 4, 12)
    _rect(g, x, y + height - 1, width, 1, 12)     # 槽底下缘


def _build_wallet_inner() -> Pattern:
    """32×32 单侧内衬：左侧两列为折边，三只错层卡槽不跨折边。"""
    g = _blank(32, 32, 19)  # 外圈边油
    _rect(g, 1, 1, 30, 30, 12)
    # 折边：第 0 列暗红边油，第 1 列皮革折面；第 2 列是折痕暗槽。
    for y in range(1, 31):
        g[y][0] = 19
        g[y][1] = 12
        g[y][2] = 19

    # 上部衬里：深红棕底，顶缘内阴影与稀疏皮纹。
    _rect(g, 3, 1, 28, 10, 26)
    _rect(g, 3, 1, 28, 1, 19)
    _rect(g, 3, 10, 28, 1, 12)
    for y in range(2, 10):
        g[y][3] = 12
        g[y][30] = 12
    for x, y in ((8, 4), (9, 4), (21, 5), (22, 5), (14, 6), (15, 6),
                 (23, 7), (10, 8), (11, 8), (18, 8), (19, 8)):
        g[y][x] = 12

    # 三只卡槽自上而下叠压，从后往前绘制；左右各留边距，不碰折边。
    _card_slot(g, 4, 11, 26, 9)
    _card_slot(g, 4, 17, 26, 9)
    _card_slot(g, 4, 23, 26, 8)

    for x, y in _CORNERS:
        g[y][x] = TRANSPARENT
    return _freeze(g)


def _build_pocket_front() -> Pattern:
    """32×32 零钱袋前片：前 14 行透明，包边下为深色皮面，不画硬币。"""
    g = _blank(32, 32, TRANSPARENT)
    # 第 14 行起的开口包边：亮边、暖灰线迹、下沿阴影三层。
    _rect(g, 0, 14, 32, 1, 22)
    _rect(g, 1, 14, 30, 1, 23)
    _rect(g, 0, 15, 32, 1, 22)
    for x in range(2, 31, 4):
        g[15][x] = 5
    _rect(g, 0, 16, 32, 1, 26)

    # 深色皮面：上沿投影、主体、侧边压暗与底部阴影。
    _rect(g, 0, 17, 32, 1, 1)
    _rect(g, 0, 18, 32, 13, 18)
    for y in range(17, 31):
        g[y][0] = 19
        g[y][31] = 19
    for y in range(18, 30):
        g[y][1] = 2
        g[y][30] = 2
    for x, y in ((8, 20), (9, 20), (20, 22), (21, 22), (12, 24), (13, 24),
                 (22, 25), (7, 27), (17, 26), (18, 26), (24, 28), (11, 28)):
        g[y][x] = 2
    # 皮面三边的细窄暖灰明线，与钱包外皮呼应。
    for y in range(19, 29):
        if (y - 19) % 4 in (0, 1):
            g[y][3] = 5
            g[y][28] = 5
    _dashed_h(g, 5, 26, 29, 5)
    g[30] = [19] + [1] * 30 + [19]
    # 最后一行仅去掉左右角各一像素。
    g[31] = [TRANSPARENT] + [19] * 30 + [TRANSPARENT]
    return _freeze(g)


_COIN_TONES = {"G": 28, "H": 29, "C": 27, "D": 26, ".": TRANSPARENT}
_COIN_ROWS: tuple[str, ...] = (
    "..GHHG..",
    ".HHGGCC.",
    "GHHGGCCD",
    "GHGGCCCD",
    "GGGCCCDD",
    "GGCCCCDD",
    ".CCCDDD.",
    "..DDDD..",
)


def _build_coin() -> Pattern:
    """8×8 暖铜色零钱：像素圆轮廓、左上高光、右下暗边。"""
    return tuple(tuple(_COIN_TONES[ch] for ch in row) for row in _COIN_ROWS)


_PATTERNS: dict[str, Pattern] = {
    "payslip": _build_payslip(),
    "wallet_outer": _build_wallet_outer(),
    "wallet_inner": _build_wallet_inner(),
    "pocket_front": _build_pocket_front(),
    "coin": _build_coin(),
}
