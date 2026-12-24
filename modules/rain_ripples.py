"""MV_Ripple: lightweight procedural rain ripples for Blender 5.3.1.

The module adds one Geometry Nodes driven render surface plus two tiny hidden
prototype meshes. All timing and randomness live inside the node tree, so the
animation needs no keyframes, drivers, Python handlers, add-ons or external
files. Importing this module creates no datablocks and changes no settings.

Typical use::

    import sys
    from pathlib import Path
    import bpy

    sys.path.insert(0, str(Path(bpy.data.filepath).parent))
    from modules.rain_ripples import create_rain_ripples

    ripple_collection = bpy.data.collections.new("MV_Ripple_Puddles")
    bpy.context.scene.collection.children.link(ripple_collection)
    result = create_rain_ripples(
        ripple_collection,
        regions=[
            {"name": "road", "x_min": -5.45, "x_max": -1.32,
             "y_min": -3.5, "y_max": 12.0, "z": 0.0},
            {"name": "sidewalk", "x_min": -1.04, "x_max": 0.90,
             "y_min": -3.0, "y_max": 2.50, "z": 0.14},
        ],
    )

``create_rain_ripples`` adds everything to the given collection and leaves the
existing scene, timeline, render settings and materials untouched.
"""

from __future__ import annotations

from collections.abc import Mapping
import math
import random

import bpy

# ============================================================================
# User-tunable parameters (the function arguments override the starred ones)
# ============================================================================
PREFIX = "MV_Ripple_"

SURFACE_OBJECT_NAME = PREFIX + "Surface"
ARC_PROTOTYPE_NAME = PREFIX + "ArcPrototype"
DOUBLE_PROTOTYPE_NAME = PREFIX + "DoublePrototype"
MATERIAL_NAME = PREFIX + "Waterline"
NODE_GROUP_NAME = PREFIX + "Dynamics"

# Material look: restrained cool water highlight with a few warmer accents.
COOL_COLOR_HEX = "6F9DCC"          # steel-blue reflection, dark enough not to blow out
WARM_COLOR_HEX = "D39766"          # muted warm store-light tint
EMISSION_STRENGTH = 0.80
WARM_PROBABILITY = 0.35            # share of slots that take the warm accent
GAIN_RANGE = (0.72, 1.12)          # per-slot brightness variation
DOUBLE_PROBABILITY = 0.10          # share of slots that use the double-ring mesh

# Animation shape. For normalized age u in [0, 1]:
#   growth = 1 - (1 - u) ** GROWTH_POWER
#   radius = max_radius * (GROWTH_START + (1 - GROWTH_START) * growth)
GROWTH_POWER = 2.0                 # starts quick, eases out at maximum radius
GROWTH_START = 0.05                # small initial radius as a fraction of max radius
FADE_IN_FRACTION = 0.12            # quick birth glow, then decay until u = 1
FADE_OUT_POWER = 1.65

# Low-poly arc prototypes. Each band is (inner_radius_fraction,
# outer_radius_fraction, ((start_degrees, end_degrees, segments), ...)).
# Angles are counter-clockwise from +X; open gaps make broken rain rings.
ARC_BANDS_SINGLE = (
    (
        0.875,
        1.0,
        (
            (7.0, 151.0, 7),       # main crescent, about 21-degree facets
            (183.0, 236.0, 2),     # open echo arc
            (273.0, 318.0, 2),     # short glint
        ),
    ),
)
ARC_BANDS_DOUBLE = (
    (
        0.885,
        1.0,
        (
            (5.0, 145.0, 6),       # outer broken ring
            (177.0, 243.0, 3),
        ),
    ),
    (
        0.50,
        0.57,
        (
            (35.0, 155.0, 5),      # shorter, thinner inner ring
            (215.0, 247.0, 1),
        ),
    ),
)

# String attribute names written to the sink mesh and consumed inside the node tree.
ATTR_BOUNDS_MIN = "ripple_bounds_min"
ATTR_BOUNDS_SIZE = "ripple_bounds_size"
ATTR_LIFE = "ripple_life"
ATTR_OFFSET = "ripple_offset"
ATTR_MAX_RADIUS = "ripple_max_radius"
ATTR_DOUBLE = "ripple_double"
ATTR_GAIN = "ripple_gain"
ATTR_SLOT_TONE = "ripple_slot_tone"
ATTR_ALPHA = "ripple_alpha"       # computed every evaluation, read by the material
ATTR_TONE_SHADER = "ripple_tone"  # computed every evaluation, read by the material

# Fixed Random Value seed in the node tree. Per-point IDs vary by slot + cycle.
MAX_TREE_SEED = 0x7FFFFFFF


# ============================================================================
# Small helpers (pure Python; no Blender datablocks are touched at import time)
# ============================================================================
def _linear_channel(byte: int) -> float:
    c = byte / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _linear_rgba(hex_color: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    value = hex_color.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"Expected RRGGBB hex colour, got {hex_color!r}")
    r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    return (_linear_channel(r), _linear_channel(g), _linear_channel(b), alpha)


def _require_number(value, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} must be a real number, got {value!r}")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite, got {value!r}")
    return result


def _require_int(value, label: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{label} must be an integer, got {value!r}")
    if value < minimum:
        raise ValueError(f"{label} must be >= {minimum}, got {value}")
    return value


def _require_pair(value, label: str, *, strictly_positive: bool) -> tuple[float, float]:
    try:
        low, high = value
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{label} must be a pair of numbers, got {value!r}") from exc
    low = _require_number(low, f"{label}[0]")
    high = _require_number(high, f"{label}[1]")
    if strictly_positive and low <= 0.0:
        raise ValueError(f"{label} lower bound must be > 0, got {low}")
    if low > high:
        raise ValueError(f"{label} lower bound {low} exceeds upper bound {high}")
    return low, high


def _normalize_regions(regions) -> list[dict]:
    if isinstance(regions, (str, bytes)) or not hasattr(regions, "__iter__"):
        raise TypeError("regions must be an iterable of region mappings")
    normalized = []
    for index, region in enumerate(regions):
        if not isinstance(region, Mapping):
            raise TypeError(f"regions[{index}] must be a mapping, got {type(region).__name__}")
        name = str(region.get("name", f"region_{index}"))
        x_min = _require_number(region.get("x_min"), f"regions[{index}].x_min")
        x_max = _require_number(region.get("x_max"), f"regions[{index}].x_max")
        y_min = _require_number(region.get("y_min"), f"regions[{index}].y_min")
        y_max = _require_number(region.get("y_max"), f"regions[{index}].y_max")
        z = _require_number(region.get("z", 0.0), f"regions[{index}].z")
        if x_min >= x_max:
            raise ValueError(f"regions[{index}] ({name}): x_min must be < x_max")
        if y_min >= y_max:
            raise ValueError(f"regions[{index}] ({name}): y_min must be < y_max")
        normalized.append({
            "name": name,
            "x_min": x_min, "x_max": x_max,
            "y_min": y_min, "y_max": y_max,
            "z": z,
            "area": (x_max - x_min) * (y_max - y_min),
        })
    return normalized


def _allocate_slots(rng: random.Random, regions: list[dict], count: int) -> list[int]:
    """Area-proportional slot allocation, randomized across regions per slot."""
    total_area = sum(region["area"] for region in regions)
    quotas = [count * region["area"] / total_area for region in regions]
    allocation = [int(math.floor(quota)) for quota in quotas]
    remainder = count - sum(allocation)
    order = sorted(
        range(len(regions)),
        key=lambda i: (quotas[i] - allocation[i], regions[i]["area"], -i),
        reverse=True,
    )
    for k in range(remainder):
        allocation[order[k % len(order)]] += 1

    # When the budget allows, every non-empty region gets at least one ripple.
    if count >= len(regions):
        for i in range(len(regions)):
            if allocation[i] == 0:
                donor = max(range(len(regions)), key=lambda j: (allocation[j], regions[j]["area"], -j))
                allocation[donor] -= 1
                allocation[i] = 1

    slots = [i for i, amount in enumerate(allocation) for _ in range(amount)]
    rng.shuffle(slots)
    return slots


def _generate_slots(
    regions: list[dict],
    count: int,
    rng: random.Random,
    radius_range: tuple[float, float],
    lifetime_range: tuple[float, float],
) -> dict[str, list]:
    """Generate all per-slot constants once, using only the local RNG instance."""
    region_ids = _allocate_slots(rng, regions, count)
    data = {
        "bounds_min": [], "bounds_size": [], "life": [], "offset": [],
        "max_radius": [], "double": [], "gain": [], "tone": [],
    }
    for region_id in region_ids:
        region = regions[region_id]
        lifetime = rng.uniform(*lifetime_range)
        data["life"].append(lifetime)
        # A uniform birth phase in [0, lifetime) puts different slots at different ages.
        # It also guarantees fresh ripples after one lifetime, without any time jump.
        data["offset"].append(rng.random() * lifetime)
        # Fit the entire arc even on a thin strip of pavement.
        max_radius = min(rng.uniform(*radius_range),
                         (region["x_max"] - region["x_min"]) / 2,
                         (region["y_max"] - region["y_min"]) / 2)
        data["max_radius"].append(max_radius)
        # Inset the landing box by the final radius when the rectangle is wide
        # enough, so the whole expanding ring stays on the requested surface.
        if region["x_max"] - region["x_min"] > 2.0 * max_radius:
            x_min, x_size = region["x_min"] + max_radius, region["x_max"] - region["x_min"] - 2.0 * max_radius
        else:
            x_min, x_size = 0.5 * (region["x_min"] + region["x_max"]), 0.0
        if region["y_max"] - region["y_min"] > 2.0 * max_radius:
            y_min, y_size = region["y_min"] + max_radius, region["y_max"] - region["y_min"] - 2.0 * max_radius
        else:
            y_min, y_size = 0.5 * (region["y_min"] + region["y_max"]), 0.0
        data["bounds_min"].append((x_min, y_min, region["z"]))
        data["bounds_size"].append((x_size, y_size, 0.0))
        data["double"].append(1.0 if rng.random() < DOUBLE_PROBABILITY else 0.0)
        data["gain"].append(rng.uniform(*GAIN_RANGE))
        data["tone"].append(1.0 if rng.random() < WARM_PROBABILITY else 0.0)
    return data


# ============================================================================
# Material and prototype meshes
# ============================================================================
def _build_material():
    material = bpy.data.materials.new(MATERIAL_NAME)
    if material.node_tree is None:
        material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()

    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (520, 0)
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.location = (260, 80)
    emission.inputs["Strength"].default_value = EMISSION_STRENGTH
    transparent = tree.nodes.new("ShaderNodeBsdfTransparent")
    transparent.location = (260, -140)
    mix = tree.nodes.new("ShaderNodeMixShader")
    mix.location = (40, 0)
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-200, 140)
    ramp.color_ramp.interpolation = "LINEAR"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = _linear_rgba(COOL_COLOR_HEX)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = _linear_rgba(WARM_COLOR_HEX)
    alpha_attr = tree.nodes.new("ShaderNodeAttribute")
    alpha_attr.location = (-440, -40)
    alpha_attr.label = "Per-ripple alpha (Geometry Nodes)"
    alpha_attr.attribute_type = "GEOMETRY"
    alpha_attr.attribute_name = ATTR_ALPHA
    tone_attr = tree.nodes.new("ShaderNodeAttribute")
    tone_attr.location = (-440, 140)
    tone_attr.label = "Per-ripple warm/cool tone"
    tone_attr.attribute_type = "GEOMETRY"
    tone_attr.attribute_name = ATTR_TONE_SHADER

    links = tree.links
    links.new(tone_attr.outputs["Factor"], ramp.inputs["Factor"])
    links.new(ramp.outputs["Color"], emission.inputs["Color"])
    links.new(alpha_attr.outputs["Factor"], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])

    # Eevee Next (Blender 4.2+, including 5.3.1) uses a two-mode transparency API.
    material.surface_render_method = "BLENDED"
    material.use_transparency_overlap = True
    material.use_backface_culling = False
    material.diffuse_color = _linear_rgba(COOL_COLOR_HEX, 0.6)
    return material


def _build_arc_mesh(name: str, bands: tuple, material):
    vertices = []
    faces = []
    for inner_fraction, outer_fraction, arcs in bands:
        for start_deg, end_deg, segments in arcs:
            for segment in range(segments):
                a = math.radians(start_deg + (end_deg - start_deg) * segment / segments)
                b = math.radians(start_deg + (end_deg - start_deg) * (segment + 1) / segments)
                ca, sa = math.cos(a), math.sin(a)
                cb, sb = math.cos(b), math.sin(b)
                base = len(vertices)
                vertices.extend([
                    (inner_fraction * ca, inner_fraction * sa, 0.0),
                    (outer_fraction * ca, outer_fraction * sa, 0.0),
                    (outer_fraction * cb, outer_fraction * sb, 0.0),
                    (inner_fraction * cb, inner_fraction * sb, 0.0),
                ])
                faces.append((base, base + 1, base + 2, base + 3))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    return mesh


def _build_surface_mesh(data: dict):
    count = len(data["life"])
    mesh = bpy.data.meshes.new(PREFIX + "Surface_Points")
    # Every slot is a separate point, even when coordinates coincide. Deliberately
    # no faces/edges: these points are inputs to Geometry Nodes, not render geometry.
    mesh.from_pydata([(0.0, 0.0, 0.0)] * count, [], [])

    def add_float(name: str, values: list[float]) -> None:
        attr = mesh.attributes.new(name=name, type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", [float(v) for v in values])

    def add_vector(name: str, values: list[tuple[float, float, float]]) -> None:
        attr = mesh.attributes.new(name=name, type="FLOAT_VECTOR", domain="POINT")
        flat = [component for row in values for component in row]
        attr.data.foreach_set("vector", flat)

    add_vector(ATTR_BOUNDS_MIN, data["bounds_min"])
    add_vector(ATTR_BOUNDS_SIZE, data["bounds_size"])
    add_float(ATTR_LIFE, data["life"])
    add_float(ATTR_OFFSET, data["offset"])
    add_float(ATTR_MAX_RADIUS, data["max_radius"])
    add_float(ATTR_DOUBLE, data["double"])
    add_float(ATTR_GAIN, data["gain"])
    add_float(ATTR_SLOT_TONE, data["tone"])
    mesh.update()
    return mesh


# ============================================================================
# Geometry Nodes graph
# ============================================================================
def _add_node(group, kind: str, x: float, y: float, label: str = ""):
    node = group.nodes.new(kind)
    node.location = (x, y)
    if label:
        node.label = label
    return node


def _feed(group, socket, value) -> None:
    """Connect an output socket or assign a constant to an input socket."""
    if hasattr(value, "is_output") and hasattr(value, "node"):
        group.links.new(value, socket)
    else:
        socket.default_value = value


def _math(group, operation: str, a, b=None, c=None, *, x: float, y: float,
          label: str = "", clamp: bool = False):
    node = _add_node(group, "ShaderNodeMath", x, y, label)
    node.operation = operation
    node.use_clamp = clamp
    inputs = node.inputs
    _feed(group, inputs[0], a)
    if b is not None:
        _feed(group, inputs[1], b)
    if c is not None:
        _feed(group, inputs[2], c)
    return node.outputs[0]


def _int_math(group, operation: str, a, b, *, x: float, y: float, label: str = ""):
    node = _add_node(group, "FunctionNodeIntegerMath", x, y, label)
    node.operation = operation
    _feed(group, node.inputs[0], a)
    _feed(group, node.inputs[1], b)
    return node.outputs[0]


def _named_float(group, name: str, *, x: float, y: float, label: str = ""):
    node = _add_node(group, "GeometryNodeInputNamedAttribute", x, y, label)
    node.data_type = "FLOAT"
    node.inputs["Name"].default_value = name
    return node.outputs["Attribute"]


def _named_vector(group, name: str, *, x: float, y: float, label: str = ""):
    node = _add_node(group, "GeometryNodeInputNamedAttribute", x, y, label)
    node.data_type = "FLOAT_VECTOR"
    node.inputs["Name"].default_value = name
    return node.outputs["Attribute"]


def _separate(group, vector, *, x: float, y: float, label: str = ""):
    node = _add_node(group, "ShaderNodeSeparateXYZ", x, y, label)
    group.links.new(vector, node.inputs[0])
    return node.outputs["X"], node.outputs["Y"], node.outputs["Z"]


def _combine(group, x_value, y_value, z_value, *, x: float, y: float, label: str = ""):
    node = _add_node(group, "ShaderNodeCombineXYZ", x, y, label)
    _feed(group, node.inputs["X"], x_value)
    _feed(group, node.inputs["Y"], y_value)
    _feed(group, node.inputs["Z"], z_value)
    return node.outputs[0]


def _map_range(group, value, from_min: float, from_max: float, to_min: float, to_max: float,
               *, x: float, y: float, label: str = ""):
    node = _add_node(group, "ShaderNodeMapRange", x, y, label)
    node.data_type = "FLOAT"
    node.interpolation_type = "SMOOTHSTEP"
    node.clamp = True
    _feed(group, node.inputs["Value"], value)
    node.inputs["From Min"].default_value = from_min
    node.inputs["From Max"].default_value = from_max
    node.inputs["To Min"].default_value = to_min
    node.inputs["To Max"].default_value = to_max
    return node.outputs["Result"]


def _store_float(group, geometry, name: str, value, *, x: float, y: float, label: str = ""):
    node = _add_node(group, "GeometryNodeStoreNamedAttribute", x, y, label)
    node.data_type = "FLOAT"
    node.domain = "POINT"
    group.links.new(geometry, node.inputs["Geometry"])
    node.inputs["Name"].default_value = name
    group.links.new(value, node.inputs["Value"])
    return node.outputs["Geometry"]


def _build_node_group(material, arc_proto, double_proto, *, count: int, seed: int,
                      frame_start: int, fps: float, intensity: float, z_offset: float):
    group = bpy.data.node_groups.new(NODE_GROUP_NAME, "GeometryNodeTree")
    # The INPUT socket must exist before Group Input is created/used; otherwise
    # the modifier-side geometry link is invalid and evaluates to an empty mesh.
    group.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    group.description = "Deterministic rain ripple dynamics; no handlers or external data."

    nodes = group.nodes
    links = group.links
    group_input = _add_node(group, "NodeGroupInput", -3000, 420)
    group_output = _add_node(group, "NodeGroupOutput", 2350, 420)

    # --- Inputs from the persistent mesh and the scene ------------------------
    life = _named_float(group, ATTR_LIFE, x=-2780, y=760, label="Lifetime (s)")
    birth_offset = _named_float(group, ATTR_OFFSET, x=-2780, y=680, label="Birth phase (s)")
    max_radius = _named_float(group, ATTR_MAX_RADIUS, x=-2780, y=600, label="Slot max radius (m)")
    double_attr = _named_float(group, ATTR_DOUBLE, x=-2780, y=520, label="Double-ring flag")
    gain = _named_float(group, ATTR_GAIN, x=-2780, y=440, label="Slot brightness")
    tone = _named_float(group, ATTR_SLOT_TONE, x=-2780, y=360, label="Slot tone")
    bounds_min = _named_vector(group, ATTR_BOUNDS_MIN, x=-2780, y=240, label="Region min XYZ")
    bounds_size = _named_vector(group, ATTR_BOUNDS_SIZE, x=-2780, y=160, label="Region size XY")

    scene_time = _add_node(group, "GeometryNodeInputSceneTime", -2780, 1040, "Scene time")
    index = _add_node(group, "GeometryNodeInputIndex", -2780, 960, "Slot index")

    # Normalized lifetime progress u. Clamp final division to guard float noise.
    frame_delta = _math(group, "SUBTRACT", scene_time.outputs["Frame"], float(frame_start),
                        x=-2520, y=1040, label="Frame - frame_start")
    timeline_seconds = _math(group, "DIVIDE", frame_delta, float(fps),
                             x=-2320, y=1040, label="/ fps")
    elapsed = _math(group, "ADD", timeline_seconds, birth_offset,
                    x=-2120, y=1020, label="Time + birth phase")
    cycle_float = _math(group, "FLOOR",
                        _math(group, "DIVIDE", elapsed, life,
                              x=-1900, y=1060, label="elapsed / lifetime"),
                        x=-1700, y=1060, label="Cycle number (floor)")
    age = _math(group, "SUBTRACT", elapsed,
                _math(group, "MULTIPLY", cycle_float, life,
                      x=-1500, y=1080, label="cycle * lifetime"),
                x=-1300, y=1020, label="Age in cycle (s)")
    progress = _math(group, "DIVIDE", age, life, x=-1100, y=1020,
                     label="Normalized age u", clamp=True)
    remaining = _math(group, "SUBTRACT", 1.0, progress, x=-900, y=1020,
                      label="1 - u", clamp=True)

    # Growth: quick initial spread, eased final approach to the slot's max radius.
    growth_curve = _math(group, "POWER", remaining, float(GROWTH_POWER),
                         x=-680, y=1120, label="(1 - u) ^ growth power")
    growth = _math(group, "SUBTRACT", 1.0, growth_curve,
                   x=-480, y=1120, label="Growth curve")
    radius_fraction = _math(
        group, "ADD",
        _math(group, "MULTIPLY", growth, float(1.0 - GROWTH_START),
              x=-260, y=1120, label="Grow from GROWTH_START"),
        float(GROWTH_START), x=-60, y=1120, label="Radius fraction",
    )
    scale_value = _math(group, "MULTIPLY", radius_fraction, max_radius,
                        x=140, y=1120, label="Radius (m)")
    scale_vector = _combine(group, scale_value, scale_value, scale_value,
                            x=340, y=1120, label="Uniform scale (m)")

    # Alpha: quick birth ramp * decay to zero at end of life * slot gain * intensity.
    birth_fade = _map_range(group, progress, 0.0, FADE_IN_FRACTION, 0.0, 1.0,
                            x=-680, y=800, label="Birth ramp (u: 0 -> 0.12)")
    decay = _math(group, "POWER", remaining, float(FADE_OUT_POWER),
                  x=-680, y=680, label="u decay")
    slot_alpha = _math(group, "MULTIPLY", gain, float(intensity),
                       x=-440, y=600, label="slot gain * intensity")
    alpha = _math(
        group, "MULTIPLY",
        _math(group, "MULTIPLY", birth_fade, decay,
              x=-440, y=760, label="Birth * decay"),
        slot_alpha, x=-220, y=680, label="Final alpha", clamp=True,
    )

    # Per-cycle, per-slot deterministic random vector in [0, 1]^3.
    cycle_int = _add_node(group, "FunctionNodeFloatToInt", -1480, 1180, "Floor to integer")
    cycle_int.rounding_mode = "FLOOR"
    links.new(cycle_float, cycle_int.inputs["Float"])
    cycle_times_count = _int_math(group, "MULTIPLY", cycle_int.outputs["Integer"], count,
                                  x=-1260, y=1220, label="cycle * slot count")
    point_id = _int_math(group, "ADD", cycle_times_count, index.outputs["Index"],
                         x=-1040, y=1220, label="Unique per-cycle slot ID")
    random_value = _add_node(group, "FunctionNodeRandomValue", -800, 1260, "Per-cycle random 3D vector")
    random_value.data_type = "FLOAT_VECTOR"
    random_value.inputs["Min"].default_value = (0.0, 0.0, 0.0)
    random_value.inputs["Max"].default_value = (1.0, 1.0, 1.0)
    random_value.inputs["Seed"].default_value = seed
    links.new(point_id, random_value.inputs["ID"])
    rand_x, rand_y, rand_angle = _separate(group, random_value.outputs["Value"],
                                            x=-560, y=1280, label="xf, yf, rotation fraction")

    # Landing point inside the slot's region + requested ground clearance.
    min_x, min_y, min_z = _separate(group, bounds_min, x=-2480, y=260, label="Region min")
    size_x, size_y, _size_z = _separate(group, bounds_size, x=-2480, y=80, label="Region size")
    pos_x = _math(group, "ADD", _math(group, "MULTIPLY", rand_x, size_x,
                                      x=-1720, y=260, label="x fraction * width"),
                  min_x, x=-1500, y=260, label="Position X")
    pos_y = _math(group, "ADD", _math(group, "MULTIPLY", rand_y, size_y,
                                      x=-1720, y=80, label="y fraction * depth"),
                  min_y, x=-1500, y=80, label="Position Y")
    pos_z = _math(group, "ADD", min_z, float(z_offset), x=-1720, y=-100, label="Position Z + offset")
    position = _combine(group, pos_x, pos_y, pos_z, x=-1260, y=160, label="Landing position")
    angle = _math(group, "MULTIPLY", rand_angle, math.tau, x=-560, y=1120,
                  label="Rotation angle (rad)")
    rotation = _combine(group, 0.0, 0.0, angle, x=-300, y=1320, label="Rotation around ground normal")

    # Write per-point alpha/tone, then place points. Stored attributes survive instancing.
    stored_alpha = _store_float(group, group_input.outputs["Geometry"], ATTR_ALPHA, alpha,
                                x=-40, y=620, label="Store point alpha")
    stored_tone = _store_float(group, stored_alpha, ATTR_TONE_SHADER, tone,
                               x=180, y=620, label="Store point tone")
    set_position = _add_node(group, "GeometryNodeSetPosition", 420, 560, "Land point in region")
    links.new(stored_tone, set_position.inputs["Geometry"])
    links.new(position, set_position.inputs["Position"])

    # Choose single or double ring per point with Separate Geometry.
    is_double = _add_node(group, "FunctionNodeCompare", 200, 340, "Double ring? (flag > 0.5)")
    is_double.data_type = "FLOAT"
    is_double.operation = "GREATER_THAN"
    links.new(double_attr, is_double.inputs["A"])
    is_double.inputs["B"].default_value = 0.5
    split = _add_node(group, "GeometryNodeSeparateGeometry", 640, 560, "Split single / double")
    split.domain = "POINT"
    links.new(set_position.outputs["Geometry"], split.inputs["Geometry"])
    links.new(is_double.outputs["Result"], split.inputs["Selection"])

    # Branch A: single broken arc.
    info_single = _add_node(group, "GeometryNodeObjectInfo", 860, 760, "Single-arc prototype")
    info_single.transform_space = "ORIGINAL"
    info_single.inputs["Object"].default_value = arc_proto
    info_single.inputs["As Instance"].default_value = False
    inst_single = _add_node(group, "GeometryNodeInstanceOnPoints", 1180, 720, "Single-ring instances")
    links.new(split.outputs["Inverted"], inst_single.inputs["Points"])
    links.new(info_single.outputs["Geometry"], inst_single.inputs["Instance"])
    links.new(rotation, inst_single.inputs["Rotation"])
    links.new(scale_vector, inst_single.inputs["Scale"])

    # Branch B: a few double concentric arcs.
    info_double = _add_node(group, "GeometryNodeObjectInfo", 860, 420, "Double-ring prototype")
    info_double.transform_space = "ORIGINAL"
    info_double.inputs["Object"].default_value = double_proto
    info_double.inputs["As Instance"].default_value = False
    inst_double = _add_node(group, "GeometryNodeInstanceOnPoints", 1180, 380, "Double-ring instances")
    links.new(split.outputs["Selection"], inst_double.inputs["Points"])
    links.new(info_double.outputs["Geometry"], inst_double.inputs["Instance"])
    links.new(rotation, inst_double.inputs["Rotation"])
    links.new(scale_vector, inst_double.inputs["Scale"])

    join = _add_node(group, "GeometryNodeJoinGeometry", 1440, 600, "Both ripple shapes")
    links.new(inst_single.outputs["Instances"], join.inputs[0])
    links.new(inst_double.outputs["Instances"], join.inputs[0])

    realize = _add_node(group, "GeometryNodeRealizeInstances", 1680, 560, "Realize for Eevee")
    realize.inputs["Selection"].default_value = True
    realize.inputs["Realize All"].default_value = True
    realize.inputs["Depth"].default_value = 0
    links.new(join.outputs[0], realize.inputs["Geometry"])

    set_material = _add_node(group, "GeometryNodeSetMaterial", 1940, 560, "Assign waterline material")
    set_material.inputs["Material"].default_value = material
    links.new(realize.outputs["Geometry"], set_material.inputs["Geometry"])
    links.new(set_material.outputs["Geometry"], group_output.inputs["Geometry"])
    return group


# ============================================================================
# Public API
# ============================================================================
def create_rain_ripples(
    collection,
    regions,
    *,
    seed=1998,
    count=96,
    frame_start=1,
    frame_end=120,
    fps=24,
    radius_range=(0.025, 0.115),
    lifetime_range=(0.25, 0.65),
    intensity=0.35,
    z_offset=0.003,
):
    """Create a self-contained, deterministic animated rain-ripple system.

    Parameters
    ----------
    collection : bpy.types.Collection
        Existing collection that receives all new objects.
    regions : iterable of mappings
        Ground rectangles with x_min, x_max, y_min, y_max, optional z (default 0)
        and optional name. Positions are sampled uniformly in area inside each;
        each landing box is inset by that slot's final radius when the rectangle
        is wide enough, keeping the whole expanding ring over the region.
    seed : int, default 1998
        Fixed seed in [0, 2**31 - 1] for a private random.Random instance and the
        Geometry Nodes Random Value nodes; global random is untouched.
    count : int, default 96
        Maximum number of ripples alive at any one instant (cycle slots).
    frame_start, frame_end : int, default 1, 120
        Timeline range validated against; the existing scene timeline is not edited.
    fps : float, default 24
        Playback rate used to convert Scene Time frames to seconds.
    radius_range, lifetime_range : pair of floats
        Final radius in metres (capped at half the smaller region dimension),
        and seconds from birth to disappearance.
    intensity : float, default 0.35
        Overall visual intensity (>= 0; 0 produces invisible ripples).
    z_offset : float, default 0.003
        Added to each region's z to avoid Z-fighting.

    Returns
    -------
    dict
        {"objects": [Surface, ArcPrototype, DoublePrototype],
         "materials": [Waterline material], "count": count}
        The two prototype objects are hidden render helpers read through Object
        Info; the Surface object holds the realization modifier and renders.
    """
    if not isinstance(collection, bpy.types.Collection):
        raise TypeError(f"collection must be a bpy.types.Collection, got {type(collection).__name__}")
    seed = _require_int(seed, "seed", 0)
    if seed > MAX_TREE_SEED:
        raise ValueError(f"seed must be <= {MAX_TREE_SEED}, got {seed}")
    count = _require_int(count, "count", 0)
    frame_start = _require_int(frame_start, "frame_start", -(2 ** 31))
    frame_end = _require_int(frame_end, "frame_end", -(2 ** 31))
    if frame_start > frame_end:
        raise ValueError(f"frame_start ({frame_start}) must be <= frame_end ({frame_end})")
    fps = _require_number(fps, "fps")
    if fps <= 0.0:
        raise ValueError(f"fps must be > 0, got {fps}")
    radius_range = _require_pair(radius_range, "radius_range", strictly_positive=True)
    lifetime_range = _require_pair(lifetime_range, "lifetime_range", strictly_positive=True)
    intensity = _require_number(intensity, "intensity")
    if intensity < 0.0:
        raise ValueError(f"intensity must be >= 0, got {intensity}")
    z_offset = _require_number(z_offset, "z_offset")

    normalized_regions = _normalize_regions(regions)
    if count > 0 and not normalized_regions:
        raise ValueError("regions must contain at least one non-empty rectangle when count > 0")

    # Private RNG: never calls random.seed()/random.* module functions.
    rng = random.Random(seed)
    data = _generate_slots(normalized_regions, count, rng, radius_range, lifetime_range)

    material = _build_material()
    surface_mesh = _build_surface_mesh(data)
    arc_mesh = _build_arc_mesh(PREFIX + "Arc_Mesh", ARC_BANDS_SINGLE, material)
    double_mesh = _build_arc_mesh(PREFIX + "Double_Mesh", ARC_BANDS_DOUBLE, material)

    surface = bpy.data.objects.new(SURFACE_OBJECT_NAME, surface_mesh)
    arc_proto = bpy.data.objects.new(ARC_PROTOTYPE_NAME, arc_mesh)
    double_proto = bpy.data.objects.new(DOUBLE_PROTOTYPE_NAME, double_mesh)

    collection.objects.link(surface)
    collection.objects.link(arc_proto)
    collection.objects.link(double_proto)

    for proto in (arc_proto, double_proto):
        proto.hide_render = True
        proto.visible_shadow = False
        proto.display_type = "WIRE"
        try:
            proto.hide_set(True)
        except RuntimeError:
            # Collection may be intentionally unlinked from the active view layer.
            pass

    surface.visible_shadow = False
    surface.display_type = "WIRE"

    group = _build_node_group(
        material, arc_proto, double_proto,
        count=count, seed=seed, frame_start=frame_start, fps=fps,
        intensity=intensity, z_offset=z_offset,
    )
    modifier = surface.modifiers.new(PREFIX + "Dynamics", "NODES")
    modifier.node_group = group

    return {
        "objects": [surface, arc_proto, double_proto],
        "materials": [material],
        "count": count,
    }


__all__ = ["create_rain_ripples"]
