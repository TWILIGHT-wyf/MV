"""DS-003. Seamless six-level pixel patterns for the 1990s Tokyo rain scenes.

Only :func:`generate_pattern` is public.  The module uses a local
``random.Random(seed)`` instance, has no import-time side effects, and does
not read files, touch Blender, or use salted ``hash()`` values.
"""

import math as _math
import random as _random

__all__ = ["generate_pattern"]


# ---------------------------------------------------------------------------
# Central configuration: palette indices run 0 (deepest) .. 5 (highlight).
# ---------------------------------------------------------------------------

_PATTERN_SIZES = {
    "slate": (195, 156),
    "wine": (132, 108),
    "wood": (80, 128),
    "amber": (80, 128),
    "metal": (64, 64),
}

# Wet slate: 5 x 6 slabs of 39 x 26 pixels.  Seams are fixed at x % 39 == 0
# or y % 26 == 0; variation only affects slab interiors.
_SLATE_WIDTH, _SLATE_HEIGHT = _PATTERN_SIZES["slate"]
_SLATE_SLAB_W, _SLATE_SLAB_H = 39, 26
_SLATE_COLS, _SLATE_ROWS = 5, 6
_SLATE_BASE_LEVELS = (2, 2, 3, 3, 3, 3, 4)
_SLATE_MOTTLE_OCTAVES = ((5, 4, 0.46), (11, 9, 0.29), (23, 19, 0.17), (37, 30, 0.08))
_SLATE_SHADOW_CUTOFF = 0.36
_SLATE_LIGHT_CUTOFF = 0.66
_SLATE_GLINT_CUTOFF = 0.88
_SLATE_HIGHLIGHT_EDGE_CUTOFF = 0.56
_SLATE_SHADOW_EDGE_CUTOFF = 0.56
_SLATE_NICK_PROBABILITY = 0.42
_SLATE_NICK_LENGTH_RANGE = (2, 5)
_SLATE_WEAR_COUNT_RANGE = (2, 4)
_SLATE_WEAR_RADIUS_RANGE = (1.6, 3.2)
_SLATE_WEAR_ASPECT_RANGE = (0.45, 0.9)
_SLATE_WEAR_TEXTURE_OCTAVES = ((13, 10, 0.6), (26, 20, 0.4))
_SLATE_WEAR_CORE_CUTOFF = 0.70

# Wine brick: 6 x 12 bricks of 22 x 9 pixels.  Odd rows wrap by 11 pixels.
_WINE_WIDTH, _WINE_HEIGHT = _PATTERN_SIZES["wine"]
_WINE_BRICK_W, _WINE_BRICK_H = 22, 9
_WINE_COLS, _WINE_ROWS = 6, 12
_WINE_ROW_OFFSET = 11
_WINE_BASE_LEVELS = (2, 2, 2, 3, 3, 3, 3, 4)
_WINE_MOTTLE_OCTAVES = ((6, 5, 0.45), (12, 11, 0.29), (24, 22, 0.18), (40, 36, 0.08))
_WINE_SHADOW_CUTOFF = 0.35
_WINE_LIGHT_CUTOFF = 0.72
_WINE_GLINT_CUTOFF = 0.90
_WINE_HIGHLIGHT_EDGE_CUTOFF = 0.58
_WINE_SHADOW_EDGE_CUTOFF = 0.58
_WINE_PEEL_PROBABILITY = 0.22
_WINE_PEEL_PEAK_PROBABILITY = 0.30

# Deep lacquer wood: warped vertical grain, wear, and a few fine cracks.
_WOOD_WIDTH, _WOOD_HEIGHT = _PATTERN_SIZES["wood"]
_WOOD_GRAIN_BANDS = 7
_WOOD_WARP_OCTAVES = ((3, 2, 0.50), (6, 3, 0.32), (12, 5, 0.18))
_WOOD_WARP_AMOUNT = 4.8
_WOOD_STREAK_CELLS = (18, 3)
_WOOD_FINE_CELLS = (30, 6)
_WOOD_GRAIN_WEIGHTS = (0.62, 0.26, 0.34, 0.16)
_WOOD_PHASE_SHIFT = 0.7
_WOOD_LEVEL_CUTOFFS = (-1.00, -0.24, 0.66, 1.34)
_WOOD_WEAR_TEXTURE_OCTAVES = ((12, 10, 0.6), (24, 20, 0.4))
_WOOD_WEAR_COUNT_RANGE = (2, 3)
_WOOD_WEAR_RADIUS_RANGE = (1.4, 2.4)
_WOOD_WEAR_ASPECT_RANGE = (1.8, 3.2)
_WOOD_WEAR_CORE_CUTOFF = 0.66
_WOOD_CRACK_COUNT_RANGE = (2, 3)
_WOOD_CRACK_LENGTH_RANGE = (8, 20)
_WOOD_CRACK_JITTER = 0.25

# Honey-amber shop backboard: same vertical grain, deliberately low contrast.
# It stays on levels 1..4; no deep crack 0 and no glint 5.
_AMBER_WIDTH, _AMBER_HEIGHT = _PATTERN_SIZES["amber"]
_AMBER_GRAIN_BANDS = 9
_AMBER_WARP_OCTAVES = ((3, 2, 0.55), (6, 3, 0.30), (12, 5, 0.15))
_AMBER_WARP_AMOUNT = 3.8
_AMBER_STREAK_CELLS = (20, 3)
_AMBER_FINE_CELLS = (32, 6)
_AMBER_GRAIN_WEIGHTS = (0.64, 0.20, 0.28, 0.14)
_AMBER_PHASE_SHIFT = 0.5
_AMBER_LEVEL_CUTOFFS = (-1.05, 0.00, 0.78)

# Old metal: wrapped plate seam, rivets, sparse rust clusters, and scratches.
_METAL_WIDTH, _METAL_HEIGHT = _PATTERN_SIZES["metal"]
_METAL_BRUSH_CELLS = (5, 30)
_METAL_PATINA_CUTOFF = 0.44
_METAL_POLISH_HIGH_CUTOFF = 0.76
_METAL_POLISH_LOW_CUTOFF = 0.20
_METAL_PATINA_OCTAVES = ((4, 3, 0.46), (8, 6, 0.30), (16, 12, 0.16), (32, 24, 0.08))
_METAL_RUST_TEXTURE_OCTAVES = ((8, 8, 0.55), (16, 16, 0.30), (32, 32, 0.15))
_METAL_RUST_GROUP_RANGE = (2, 3)
_METAL_RUST_RADIUS_RANGE = (2.4, 4.2)
_METAL_RUST_ASPECT_RANGE = (0.58, 0.88)
_METAL_RUST_COMPANION_RANGE = (1, 2)
_METAL_RUST_COMPANION_DISTANCE_RANGE = (0.8, 1.2)
_METAL_RUST_COMPANION_SCALE_RANGE = (0.28, 0.48)
_METAL_RUST_IRREGULARITY = 0.55
_METAL_RUST_CORE_CUTOFF = 0.52
_METAL_SCRATCH_COUNT_RANGE = (3, 5)
_METAL_SCRATCH_LENGTH_RANGE = (8, 20)
_METAL_SCRATCH_SLOPES = (-0.38, -0.22, -0.10, 0.08, 0.20, 0.32)
_METAL_SCRATCH_GLINT_PROBABILITY = 0.45
_METAL_RIVET_POSITIONS = ((6, 6), (56, 6), (6, 56), (56, 56))
_METAL_RIVET_SHAPE = ((0, 0, 5), (1, 0, 4), (0, 1, 4), (1, 1, 2))
_METAL_SEAM_TONE_OCTAVES = ((6, 6, 0.65), (12, 12, 0.35))
_METAL_SEAM_HIGHLIGHT_CUTOFF = 0.50
_METAL_SEAM_SHADOW_CUTOFF = 0.55

# Shared wear-patch shaping.
_WEAR_IRREGULARITY = 0.50


# ---------------------------------------------------------------------------
# Periodic fields and wrapped stamps.  Every field wraps at the tile edge.
# ---------------------------------------------------------------------------


def _smooth_step(value: float) -> float:
    return value * value * (3.0 - 2.0 * value)


def _noise_field(
    rng: _random.Random, width: int, height: int, cells_x: int, cells_y: int
) -> list[list[float]]:
    """Periodic bilinear value noise with smooth interpolation."""
    lattice = [[rng.random() for _ in range(cells_x)] for _ in range(cells_y)]
    sample_x = [((x + 0.5) * cells_x / width) for x in range(width)]
    x0 = [int(value) % cells_x for value in sample_x]
    x1 = [(index + 1) % cells_x for index in x0]
    blend_x = [_smooth_step(value - int(value)) for value in sample_x]

    field: list[list[float]] = []
    for y in range(height):
        sample_y = (y + 0.5) * cells_y / height
        y0 = int(sample_y) % cells_y
        y1 = (y0 + 1) % cells_y
        blend_y = _smooth_step(sample_y - int(sample_y))
        top = lattice[y0]
        bottom = lattice[y1]
        row: list[float] = []
        for x in range(width):
            left = x0[x]
            right = x1[x]
            tx = blend_x[x]
            low = top[left] + (top[right] - top[left]) * tx
            high = bottom[left] + (bottom[right] - bottom[left]) * tx
            row.append(low + (high - low) * blend_y)
        field.append(row)
    return field


def _fbm_field(
    rng: _random.Random,
    width: int,
    height: int,
    octaves: tuple[tuple[int, int, float], ...],
) -> list[list[float]]:
    """Weighted sum of periodic value-noise octaves, normalized to 0..1."""
    field = [[0.0] * width for _ in range(height)]
    total_weight = 0.0
    for cells_x, cells_y, weight in octaves:
        layer = _noise_field(rng, width, height, cells_x, cells_y)
        for y in range(height):
            field_row = field[y]
            layer_row = layer[y]
            for x in range(width):
                field_row[x] += layer_row[x] * weight
        total_weight += weight
    inverse = 1.0 / total_weight
    for row in field:
        for x in range(width):
            row[x] *= inverse
    return field


def _clamp_level(value: int) -> int:
    if value < 1:
        return 1
    if value > 5:
        return 5
    return value


def _set_wrapped(rows: list[list[int]], x: int, y: int, level: int) -> None:
    rows[y % len(rows)][x % len(rows[0])] = level


def _patch_offsets(radius_x: float, radius_y: float, irregularity: float) -> range:
    reach = int(_math.ceil(max(radius_x, radius_y) * (1.0 + irregularity * 0.5))) + 1
    return range(-reach, reach + 1)


def _paint_wear_blob(
    rows: list[list[int]],
    *,
    cx: int,
    cy: int,
    radius_x: float,
    radius_y: float,
    angle: float,
    texture: list[list[float]],
    irregularity: float,
    core_cutoff: float,
) -> None:
    """Raise an irregular wrapped patch to 4 with an optional 5 core."""
    height = len(rows)
    width = len(rows[0])
    cos_a = _math.cos(angle)
    sin_a = _math.sin(angle)
    reach = _patch_offsets(radius_x, radius_y, irregularity)
    for oy in reach:
        y = (cy + oy) % height
        row = rows[y]
        texture_row = texture[y]
        for ox in reach:
            x = (cx + ox) % width
            ex = (ox * cos_a + oy * sin_a) / radius_x
            ey = (-ox * sin_a + oy * cos_a) / radius_y
            shape = 1.0 - _math.hypot(ex, ey) + (texture_row[x] - 0.5) * irregularity
            if shape <= 0.02:
                continue
            level = 5 if shape > core_cutoff else 4
            # Never lighten a seam/crack (0), and only brighten existing marks.
            if row[x] != 0 and level > row[x]:
                row[x] = level


def _paint_rust_blob(
    rows: list[list[int]],
    *,
    cx: int,
    cy: int,
    radius_x: float,
    radius_y: float,
    angle: float,
    texture: list[list[float]],
    irregularity: float,
    core_cutoff: float,
) -> None:
    """Darken an irregular wrapped rust cluster (1 core, 2 halo)."""
    height = len(rows)
    width = len(rows[0])
    cos_a = _math.cos(angle)
    sin_a = _math.sin(angle)
    reach = _patch_offsets(radius_x, radius_y, irregularity)
    for oy in reach:
        y = (cy + oy) % height
        row = rows[y]
        texture_row = texture[y]
        for ox in reach:
            x = (cx + ox) % width
            ex = (ox * cos_a + oy * sin_a) / radius_x
            ey = (-ox * sin_a + oy * cos_a) / radius_y
            shape = 1.0 - _math.hypot(ex, ey) + (texture_row[x] - 0.5) * irregularity
            if shape <= 0.02:
                continue
            level = 1 if shape > core_cutoff else 2
            if level < row[x]:
                row[x] = level


# ---------------------------------------------------------------------------
# Builders.  Each consumes one local RNG and returns fresh rows, bottom first.
# ---------------------------------------------------------------------------


def _generate_slate(rng: _random.Random) -> list[list[int]]:
    width, height = _SLATE_WIDTH, _SLATE_HEIGHT
    rows = [[0] * width for _ in range(height)]
    mottle = _fbm_field(rng, width, height, _SLATE_MOTTLE_OCTAVES)
    slab_bases = [
        rng.choice(_SLATE_BASE_LEVELS) for _ in range(_SLATE_COLS * _SLATE_ROWS)
    ]

    for y in range(height):
        ly = y % _SLATE_SLAB_H
        if ly == 0:
            continue
        slab_row = y // _SLATE_SLAB_H
        row = rows[y]
        mottle_row = mottle[y]
        for x in range(width):
            lx = x % _SLATE_SLAB_W
            if lx == 0:
                continue
            base = slab_bases[slab_row * _SLATE_COLS + x // _SLATE_SLAB_W]
            value_noise = mottle_row[x]
            value = base
            if value_noise < _SLATE_SHADOW_CUTOFF:
                value -= 1
            elif value_noise > _SLATE_LIGHT_CUTOFF:
                value += 1
            if value_noise > _SLATE_GLINT_CUTOFF:
                value += 1
            # Broken wet bevel: light catches the left/top interior edge,
            # the right/bottom interior edge falls into shade.
            if lx == 1 or ly == _SLATE_SLAB_H - 1:
                if value_noise > _SLATE_HIGHLIGHT_EDGE_CUTOFF:
                    value = max(value, min(4, base + 1))
            elif lx == _SLATE_SLAB_W - 1 or ly == 1:
                if value_noise < _SLATE_SHADOW_EDGE_CUTOFF:
                    value = min(value, max(1, base - 1))
            row[x] = _clamp_level(value)

    # Small chipped nicks hugging the inside of each slab's edges.
    for slab_row in range(_SLATE_ROWS):
        for slab_col in range(_SLATE_COLS):
            if rng.random() >= _SLATE_NICK_PROBABILITY:
                continue
            side = rng.randrange(4)
            length = rng.randint(*_SLATE_NICK_LENGTH_RANGE)
            origin_x = slab_col * _SLATE_SLAB_W
            origin_y = slab_row * _SLATE_SLAB_H
            if side < 2:
                lx = 1 if side == 0 else _SLATE_SLAB_W - 1
                inward = 1 if side == 0 else -1
                start = rng.randint(2, _SLATE_SLAB_H - 2 - length)
                for step in range(length):
                    _set_wrapped(rows, origin_x + lx, origin_y + start + step, 1)
                _set_wrapped(
                    rows, origin_x + lx + inward, origin_y + start + length // 2, 1
                )
            else:
                ly = 1 if side == 2 else _SLATE_SLAB_H - 1
                inward = 1 if side == 2 else -1
                start = rng.randint(2, _SLATE_SLAB_W - 2 - length)
                for step in range(length):
                    _set_wrapped(rows, origin_x + start + step, origin_y + ly, 1)
                _set_wrapped(
                    rows, origin_x + start + length // 2, origin_y + ly + inward, 1
                )

    wear_texture = _fbm_field(rng, width, height, _SLATE_WEAR_TEXTURE_OCTAVES)
    for _patch in range(rng.randint(*_SLATE_WEAR_COUNT_RANGE)):
        cx = rng.randrange(width)
        cy = rng.randrange(height)
        radius = rng.uniform(*_SLATE_WEAR_RADIUS_RANGE)
        _paint_wear_blob(
            rows,
            cx=cx,
            cy=cy,
            radius_x=radius,
            radius_y=radius * rng.uniform(*_SLATE_WEAR_ASPECT_RANGE),
            angle=rng.random() * _math.tau,
            texture=wear_texture,
            irregularity=_WEAR_IRREGULARITY,
            core_cutoff=_SLATE_WEAR_CORE_CUTOFF,
        )
    return rows


def _generate_wine(rng: _random.Random) -> list[list[int]]:
    width, height = _WINE_WIDTH, _WINE_HEIGHT
    rows = [[0] * width for _ in range(height)]
    mottle = _fbm_field(rng, width, height, _WINE_MOTTLE_OCTAVES)
    brick_bases = [
        [rng.choice(_WINE_BASE_LEVELS) for _ in range(_WINE_COLS)]
        for _ in range(_WINE_ROWS)
    ]

    for y in range(height):
        brick_row = y // _WINE_BRICK_H
        ly = y % _WINE_BRICK_H
        if ly == 0:
            continue
        offset = _WINE_ROW_OFFSET if brick_row % 2 else 0
        row = rows[y]
        mottle_row = mottle[y]
        for x in range(width):
            shifted_x = (x - offset) % width
            lx = shifted_x % _WINE_BRICK_W
            if lx == 0:
                continue
            brick_col = shifted_x // _WINE_BRICK_W
            base = brick_bases[brick_row][brick_col]
            value_noise = mottle_row[x]
            value = base
            if value_noise < _WINE_SHADOW_CUTOFF:
                value -= 1
            elif value_noise > _WINE_LIGHT_CUTOFF:
                value += 1
            if value_noise > _WINE_GLINT_CUTOFF:
                value += 1
            # Restrained aged-paint bevel along the two lit edges.
            if lx == 1 or ly == _WINE_BRICK_H - 1:
                if value_noise > _WINE_HIGHLIGHT_EDGE_CUTOFF:
                    value = max(value, min(4, base + 1))
            elif lx == _WINE_BRICK_W - 1 or ly == 1:
                if value_noise < _WINE_SHADOW_EDGE_CUTOFF:
                    value = min(value, max(1, base - 1))
            # Field tones cap at 4; 5 is reserved for tiny peel highlights.
            row[x] = min(4, _clamp_level(value))

    # Peel clusters stay inside a brick and wrap with odd rows.
    for brick_row in range(_WINE_ROWS):
        row_offset = _WINE_ROW_OFFSET if brick_row % 2 else 0
        origin_y = brick_row * _WINE_BRICK_H
        for brick_col in range(_WINE_COLS):
            if rng.random() >= _WINE_PEEL_PROBABILITY:
                continue
            origin_x = (brick_col * _WINE_BRICK_W + row_offset) % width
            lx = rng.randint(3, 17)
            ly = rng.randint(2, 6)
            length = rng.randint(2, 4)
            for step in range(length):
                _set_wrapped(rows, origin_x + lx + step, origin_y + ly, 4)
            _set_wrapped(
                rows, origin_x + lx + length // 2, origin_y + max(2, ly - 1), 4
            )
            if rng.random() < _WINE_PEEL_PEAK_PROBABILITY:
                _set_wrapped(rows, origin_x + lx + length // 2, origin_y + ly, 5)
    return rows


def _grain_signal(
    rng: _random.Random,
    width: int,
    height: int,
    *,
    bands: int,
    warp_octaves: tuple[tuple[int, int, float], ...],
    warp_amount: float,
    streak_cells: tuple[int, int],
    fine_cells: tuple[int, int],
    weights: tuple[float, float, float, float],
    phase_shift: float,
) -> list[list[float]]:
    """Warped, integer-band vertical grain that is periodic on both axes."""
    warp = _fbm_field(rng, width, height, warp_octaves)
    streak = _noise_field(rng, width, height, streak_cells[0], streak_cells[1])
    fine = _noise_field(rng, width, height, fine_cells[0], fine_cells[1])
    first_weight, second_weight, streak_weight, fine_weight = weights
    angular_step = _math.tau * bands / width
    signal: list[list[float]] = []
    for y in range(height):
        warp_row = warp[y]
        streak_row = streak[y]
        fine_row = fine[y]
        row: list[float] = []
        for x in range(width):
            angle = angular_step * (x + 0.5) + (warp_row[x] - 0.5) * warp_amount
            value = first_weight * _math.sin(angle)
            value += second_weight * _math.sin(2.0 * angle + phase_shift)
            value += streak_weight * (streak_row[x] - 0.5) * 2.0
            value += fine_weight * (fine_row[x] - 0.5) * 2.0
            row.append(value)
        signal.append(row)
    # Rotate the phase so the wrap edge cuts through ordinary grain rather than
    # the symmetric noise knots; the field remains periodic on both axes.
    shift = height // 5
    return signal[shift:] + signal[:shift]


def _generate_wood(rng: _random.Random) -> list[list[int]]:
    width, height = _WOOD_WIDTH, _WOOD_HEIGHT
    signal = _grain_signal(
        rng,
        width,
        height,
        bands=_WOOD_GRAIN_BANDS,
        warp_octaves=_WOOD_WARP_OCTAVES,
        warp_amount=_WOOD_WARP_AMOUNT,
        streak_cells=_WOOD_STREAK_CELLS,
        fine_cells=_WOOD_FINE_CELLS,
        weights=_WOOD_GRAIN_WEIGHTS,
        phase_shift=_WOOD_PHASE_SHIFT,
    )
    shadow_cutoff, low_cutoff, high_cutoff, bright_cutoff = _WOOD_LEVEL_CUTOFFS
    rows: list[list[int]] = []
    for y in range(height):
        row: list[int] = []
        for x in range(width):
            value = signal[y][x]
            if value < shadow_cutoff:
                level = 1
            elif value < low_cutoff:
                level = 2
            elif value < high_cutoff:
                level = 3
            elif value < bright_cutoff:
                level = 4
            else:
                level = 5
            row.append(level)
        rows.append(row)

    wear_texture = _fbm_field(rng, width, height, _WOOD_WEAR_TEXTURE_OCTAVES)
    for _patch in range(rng.randint(*_WOOD_WEAR_COUNT_RANGE)):
        cx = rng.randrange(width)
        cy = rng.randrange(height)
        radius = rng.uniform(*_WOOD_WEAR_RADIUS_RANGE)
        _paint_wear_blob(
            rows,
            cx=cx,
            cy=cy,
            radius_x=radius,
            radius_y=radius * rng.uniform(*_WOOD_WEAR_ASPECT_RANGE),
            angle=rng.random() * _math.tau,
            texture=wear_texture,
            irregularity=_WEAR_IRREGULARITY,
            core_cutoff=_WOOD_WEAR_CORE_CUTOFF,
        )

    # Short wrapped hairline cracks: the only 0 cells in wood.
    for _crack in range(rng.randint(*_WOOD_CRACK_COUNT_RANGE)):
        x = rng.randrange(width)
        y = rng.randrange(height)
        length = rng.randint(*_WOOD_CRACK_LENGTH_RANGE)
        for _step in range(length):
            _set_wrapped(rows, x, y, 0)
            y += 1
            if rng.random() < _WOOD_CRACK_JITTER:
                x += rng.choice((-1, 1))
    return rows


def _generate_amber(rng: _random.Random) -> list[list[int]]:
    width, height = _AMBER_WIDTH, _AMBER_HEIGHT
    signal = _grain_signal(
        rng,
        width,
        height,
        bands=_AMBER_GRAIN_BANDS,
        warp_octaves=_AMBER_WARP_OCTAVES,
        warp_amount=_AMBER_WARP_AMOUNT,
        streak_cells=_AMBER_STREAK_CELLS,
        fine_cells=_AMBER_FINE_CELLS,
        weights=_AMBER_GRAIN_WEIGHTS,
        phase_shift=_AMBER_PHASE_SHIFT,
    )
    deep_cutoff, low_cutoff, high_cutoff = _AMBER_LEVEL_CUTOFFS
    rows: list[list[int]] = []
    for y in range(height):
        row: list[int] = []
        for x in range(width):
            value = signal[y][x]
            if value < deep_cutoff:
                level = 1
            elif value < low_cutoff:
                level = 2
            elif value < high_cutoff:
                level = 3
            else:
                level = 4
            row.append(level)
        rows.append(row)
    return rows


def _generate_metal(rng: _random.Random) -> list[list[int]]:
    width, height = _METAL_WIDTH, _METAL_HEIGHT
    brushed = _noise_field(rng, width, height, *_METAL_BRUSH_CELLS)
    patina = _fbm_field(rng, width, height, _METAL_PATINA_OCTAVES)
    rust_texture = _fbm_field(rng, width, height, _METAL_RUST_TEXTURE_OCTAVES)
    seam_tone = _fbm_field(rng, width, height, _METAL_SEAM_TONE_OCTAVES)

    rows = [[0] * width for _ in range(height)]
    for y in range(height):
        row = rows[y]
        for x in range(width):
            value = 3 if patina[y][x] > _METAL_PATINA_CUTOFF else 2
            if brushed[y][x] > _METAL_POLISH_HIGH_CUTOFF:
                value = min(4, value + 1)
            elif brushed[y][x] < _METAL_POLISH_LOW_CUTOFF:
                value = max(2, value - 1)
            row[x] = value

    # Sparse rust groups: one main irregular blob plus nearby companions.
    for _group in range(rng.randint(*_METAL_RUST_GROUP_RANGE)):
        cx = rng.randrange(width)
        cy = rng.randrange(height)
        radius = rng.uniform(*_METAL_RUST_RADIUS_RANGE)
        angle = rng.random() * _math.tau
        _paint_rust_blob(
            rows,
            cx=cx,
            cy=cy,
            radius_x=radius,
            radius_y=radius * rng.uniform(*_METAL_RUST_ASPECT_RANGE),
            angle=angle,
            texture=rust_texture,
            irregularity=_METAL_RUST_IRREGULARITY,
            core_cutoff=_METAL_RUST_CORE_CUTOFF,
        )
        for _companion in range(rng.randint(*_METAL_RUST_COMPANION_RANGE)):
            theta = rng.random() * _math.tau
            distance = radius * rng.uniform(*_METAL_RUST_COMPANION_DISTANCE_RANGE)
            offset_x = int(round(_math.cos(theta) * distance))
            offset_y = int(round(_math.sin(theta) * distance))
            small_radius = radius * rng.uniform(*_METAL_RUST_COMPANION_SCALE_RANGE)
            _paint_rust_blob(
                rows,
                cx=(cx + offset_x) % width,
                cy=(cy + offset_y) % height,
                radius_x=small_radius,
                radius_y=small_radius * rng.uniform(*_METAL_RUST_ASPECT_RANGE),
                angle=rng.random() * _math.tau,
                texture=rust_texture,
                irregularity=_METAL_RUST_IRREGULARITY,
                core_cutoff=_METAL_RUST_CORE_CUTOFF,
            )

    # A few thin, mostly horizontal scratches; some catch one glint pixel.
    for _scratch in range(rng.randint(*_METAL_SCRATCH_COUNT_RANGE)):
        x0 = rng.randrange(width)
        y0 = rng.randrange(height)
        length = rng.randint(*_METAL_SCRATCH_LENGTH_RANGE)
        slope = rng.choice(_METAL_SCRATCH_SLOPES)
        if rng.random() < 0.5:
            slope = -slope
        has_glint = rng.random() < _METAL_SCRATCH_GLINT_PROBABILITY
        cursor_x = float(x0)
        cursor_y = float(y0)
        for step in range(length):
            x = int(round(cursor_x)) % width
            y = int(round(cursor_y)) % height
            rows[y][x] = 5 if step == 0 and has_glint else 4
            cursor_x += 1.0
            cursor_y += slope

    # Four small rivets near the plate corners.
    for rivet_x, rivet_y in _METAL_RIVET_POSITIONS:
        for dx, dy, level in _METAL_RIVET_SHAPE:
            _set_wrapped(rows, rivet_x + dx, rivet_y + dy, level)

    # Fixed seam at the wrapped tile boundary, with broken bevel lines.
    for y in range(height):
        row = rows[y]
        for x in range(width):
            if x == 0 or y == 0:
                row[x] = 0
                continue
            value = row[x]
            tone = seam_tone[y][x]
            if (x == 1 or y == height - 1) and tone > _METAL_SEAM_HIGHLIGHT_CUTOFF:
                if value < 4:
                    row[x] = min(4, value + 1)
            elif (x == width - 1 or y == 1) and tone < _METAL_SEAM_SHADOW_CUTOFF:
                if value > 2:
                    row[x] = max(2, value - 1)
    return rows


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def generate_pattern(kind: str, *, seed: int = 1998) -> list[list[int]]:
    """Return a seamless six-level pixel tile, bottom row first.

    kind is one of ``slate``, ``wine``, ``wood``, ``amber`` or ``metal``.
    seed must be an int (bool is rejected).  Each call returns fresh rows.
    """
    if not isinstance(kind, str) or kind not in _PATTERN_SIZES:
        raise ValueError(f"unknown pixel pattern kind: {kind!r}")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError(f"seed must be an integer, not {type(seed).__name__}")

    rng = _random.Random(seed)
    if kind == "slate":
        return _generate_slate(rng)
    if kind == "wine":
        return _generate_wine(rng)
    if kind == "wood":
        return _generate_wood(rng)
    if kind == "amber":
        return _generate_amber(rng)
    return _generate_metal(rng)
