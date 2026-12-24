"""星野楽器 / Midnight, Marunouchi — procedural, portable Eevee set.
Run with Blender --background --factory-startup --python create_scene.py.
Building this scene never invokes a renderer. No add-ons, fonts or assets required.
"""
from pathlib import Path
from math import sin, cos, atan2, exp, pi, radians, sqrt
from random import Random
import bpy
from mathutils import Vector

# ---- Art direction & playback. Dimensions are metres, +Y leads down the street. ----
ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "marunouchi_test.blend"
SEED = 19981123
FPS, FIRST, LAST = 24, 1, 120
PREVIEW_WIDTH, PREVIEW_HEIGHT, PREVIEW_SAMPLES = 768, 432, 6
LENS_MM, F_STOP = 40, 0.68
# (distance to actress, eye height, street yaw in degrees)
CAM_START, CAM_END = (10.0, 2.54, 13.0), (7.55, 2.10, 12.0)
AIM_HEIGHT, AIM_RIGHT = 1.26, 0.16
HERO_HEIGHT, PAVEMENT_Z = 1.73, 0.14
HERO_XY = (0.0, 0.0)
BLINK_FRAME = 55  # first closed frame, or None to disable
SPRITE_PNG = None  # optional, e.g. "art/coat.png" relative to this file; packed on build
SHOP_ORIGIN, SHOP_ANGLE = (1.46, 3.23, PAVEMENT_Z), -37.4
FOG_DENSITY, GLOW, GRAIN = 0.015, 0.49, 0.046
RAIN_DROPS, RAIN_WIND = 1875, 0.14
WORLD_BLUE, NEON_RED, TUNGSTEN, ICE = "112349", "ff283d", "ffb456", "76ceff"
rng = Random(SEED)
scene = None
materials, groups = {}, {}
UP = Vector((0, 0, 1))
TAU = 2 * pi


def eevee(sc):
    options = {item.identifier for item in sc.render.bl_rna.properties['engine'].enum_items}
    for name in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            sc.render.engine = name
            return name
        except (ValueError, TypeError):
            pass
    raise RuntimeError("Eevee unavailable: " + repr(options))


def linear(rgb):
    def channel(i):
        v = int(rgb[i:i+2], 16) / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(channel(i) for i in (0, 2, 4))


def rgba(rgb, power=1.0):
    return tuple(c * power for c in linear(rgb)) + (1.0,)


def node(tree, kind, x, y, label=""):
    n = tree.nodes.new(kind)
    n.location = (x, y)
    if label:
        n.label = label
    return n


def mat_tree(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputMaterial', 560, 0)
    return m, nt, out


def pigment(hue, glow=0.0, rough=0.55, metal=0.0, ambient=0.065):
    """Use unlit inks for signage, PBR for surfaces. Reuse each swatch."""
    key = (hue, glow, rough, metal, ambient)
    if key in materials:
        return materials[key]
    m, nt, out = mat_tree(('Light • ' if glow else 'Paint • ') + hue)
    m.diffuse_color = rgba(hue)
    if glow:
        s = node(nt, 'ShaderNodeEmission', 230, 0)
        s.inputs['Color'].default_value = rgba(hue)
        s.inputs['Strength'].default_value = glow
    else:
        s = node(nt, 'ShaderNodeBsdfPrincipled', 220, 0)
        s.inputs['Base Color'].default_value = rgba(hue)
        s.inputs['Roughness'].default_value = rough
        s.inputs['Metallic'].default_value = metal
        s.inputs['Emission Color'].default_value = rgba(hue)
        s.inputs['Emission Strength'].default_value = ambient
    nt.links.new(s.outputs[0], out.inputs[0])
    materials[key] = m
    return m


def lit(hue, strength=1.0):
    return pigment(hue, strength)


def add_object(name, data, section):
    if section not in groups:
        groups[section] = bpy.data.collections.new(section)
        scene.collection.children.link(groups[section])
    obj = bpy.data.objects.new(name, data)
    groups[section].objects.link(obj)
    return obj


class Batch:
    """One editable mesh per architectural assembly. No per-brick or per-pixel objects."""
    def __init__(self):
        self.v, self.f, self.ids, self.mats = [], [], [], {}

    def face(self, points, mat):
        k = len(self.v)
        self.v.extend(points)
        self.poly(tuple(range(k, len(self.v))), mat)

    def poly(self, indices, mat):
        self.f.append(indices)
        self.ids.append(self.mats.setdefault(mat, len(self.mats)))

    def box(self, x, y, z, w, d, h, mat):
        a, b, c = w/2, d/2, h/2
        k = len(self.v)
        self.v.extend([(x+i*a, y+j*b, z+l*c) for l in (-1, 1)
                       for i, j in ((-1,-1), (1,-1), (1,1), (-1,1))])
        for seq in ((3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)):
            self.poly(tuple(k + i for i in seq), mat)

    def card(self, x, y, z, w, h, mat):
        a, b = w/2, h/2
        self.face([(x-a,y,z-b), (x+a,y,z-b), (x+a,y,z+b), (x-a,y,z+b)], mat)

    def rod(self, start, end, r, mat, sides=8, top=None):
        p, q = Vector(start), Vector(end)
        direction = (q-p).normalized()
        a = direction.cross(UP if abs(direction.z) < 0.95 else Vector((0,1,0))).normalized()
        b = direction.cross(a)
        k = len(self.v)
        for pt, radius in ((p,r), (q,r if top is None else top)):
            for i in range(sides):
                t = TAU*i/sides
                self.v.append(tuple(pt + radius*(cos(t)*a + sin(t)*b)))
        self.poly(tuple(reversed(range(k, k+sides))), mat)
        self.poly(tuple(range(k+sides, k+sides*2)), mat)
        for i in range(sides):
            j = (i+1) % sides
            self.poly((k+i,k+j,k+j+sides,k+i+sides), mat)

    def finish(self, name, section, at=(0,0,0), angle=0, bevel=0):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.ids)
        me.update()
        ob = add_object(name, me, section)
        ob.location = at
        ob.rotation_euler.z = radians(angle)
        if bevel:
            edge = ob.modifiers.new('Catching light', 'BEVEL')
            edge.width = bevel
            edge.segments = 2
            edge.limit_method = 'ANGLE'
            edge.harden_normals = True
        return ob


def light(name, where, rgb, power, radius, target=None, shadow=False, width=None):
    data = bpy.data.lights.new(name, 'AREA' if target is not None else 'POINT')
    data.energy, data.color, data.use_shadow = power, linear(rgb), shadow
    if shadow and hasattr(data,'shadow_maximum_resolution'):
        data.shadow_maximum_resolution = .006 if target is not None else .011
    if target is not None:
        data.shape, data.size = 'DISK', radius
        if width:
            data.shape, data.size_y = 'RECTANGLE', width
    else:
        data.shadow_soft_size = radius
    ob = add_object(name, data, '07   Practical lights')
    ob.location = where
    if target is not None:
        ob.rotation_euler = (Vector(target)-Vector(where)).to_track_quat('-Z','Y').to_euler()
    return ob


def local_shop(u, v, h):
    a = radians(SHOP_ANGLE)
    return (SHOP_ORIGIN[0]+u*cos(a)-v*sin(a), SHOP_ORIGIN[1]+v*cos(a)+u*sin(a), SHOP_ORIGIN[2]+h)


# ---- Hand-drawn lettering. No fonts to install or relink. ----
def japanese_glyphs():
    """Hand-lettered 16×16 shop signs. Each hex word encodes a row, left bit first."""
    strikes = {
        "星": "3ffc 3ffc 300c 3ffc 300c 3ffc 3ffc 1980 1980 3ffe 7180 7ffc 0180 0180 ffff ffff",
        "野": "ff7f db03 db06 db6c ff30 db18 db7f db7f ff1b 181b ff1e ff18 1818 1f18 ff78 f878",
        "楽": "0180 0380 cff3 ec37 6c36 0ff0 6c36 ec37 cff3 0180 ffff ffff 07e0 1ff8 799e 6186",
        "器": "7e7e 6666 6666 6666 7e7e 0180 ffff 07e0 1c38 700e 0000 7e7e 6666 6666 6666 7e7e",
        "喫": "0100 07df f113 f7d3 9113 9133 97e3 916f 9060 9060 97ff f0f0 f1f8 039c 070e 0606",
        "茶": "0c30 ffff ffff 0c30 0ff0 0ff0 3e7c f81f e187 0180 3ffc 3ffc 0db0 1db8 399c 318c",
        "東": "0180 ffff ffff 0180 3ffc 318c 318c 3ffc 318c 318c 3ffc 07e0 0ff0 3dbc f18f c183",
        "京": "0180 0180 ffff ffff 0000 1ff8 1818 1818 1818 1ff8 0180 1998 399c 718e 6786 0780",
        "酒": "67ff 77ff 3090 0090 07ff c7ff e693 6693 071f 0603 3603 37ff 7603 6603 e7ff c7ff",
        "場": "01fe 3186 31fe 3186 31fe fc00 ffff 33ff 30c0 31ff 336f 3cdb fdb3 f363 00cf 018f",
        "駅": "ff7f c87f c863 fe63 c863 c863 fe7f c87f c86c fe6c 026c 2a6e aa66 a2e7 82c3 8ec3",
        "本": "0180 0180 0180 ffff ffff 07e0 0ff0 1db8 399c 718e e187 dffb 1ff8 0180 0180 0180",
        "店": "0180 0180 3fff 3fff 3000 3060 307f 307f 3060 37fe 37fe 7606 6606 e606 c7fe c7fe",
        "音": "0180 0180 3ffc 3ffc 0c30 0c30 ffff ffff 0000 3ffc 300c 300c 3ffc 300c 300c 3ffc",
        "レ": "0000 3000 3000 3000 3000 3000 3007 300f 301e 303c 3078 31f0 37c0 3f00 3c00 0000",
        "コ": "0000 0000 3ffc 3ffc 000c 000c 000c 000c 000c 000c 000c 000c 3ffc 3ffc 000c 0000",
        "ー": "0000 0000 0000 0000 0000 0000 0000 7ffe 7ffe 0000 0000 0000 0000 0000 0000 0000",
        "ド": "0000 0c0c 0c6e 0c76 0c30 0c00 0f80 0fe0 0cf8 0c3e 0c0e 0c00 0c00 0c00 0c00 0000",
        "ラ": "0000 1ff8 1ff8 0000 0000 7ffe 7ffe 000c 000c 001c 0018 0038 0070 01e0 0780 0600",
        "メ": "0000 000c 000c 001c 0018 1838 1e30 07f0 01e0 01e0 03f0 0738 1e1c 780c 6000 0000",
        "ン": "0000 0000 3800 3c00 1e00 0e07 000f 000e 001e 003c 0078 00f0 03e0 0f80 3e00 3800",
        "カ": "0000 0300 0300 0300 3ffe 3ffe 0306 0306 0706 060e 0e0c 1c0c 380c 707c 6078 0000",
    }
    ink = str.maketrans("01", ".#")
    return {
        char: [f"{int(line, 16):016b}".translate(ink) for line in rows.split()]
        for char, rows in strikes.items()
    }

LATIN = {
    'A':'0e11111f111111', 'B':'1e11111e11111e', 'C':'0f10101010100f',
    'D':'1e11111111111e', 'E':'1f10101e10101f', 'F':'1f10101e101010',
    'G':'0f10101711110f', 'H':'1111111f111111', 'I':'0e04040404040e',
    'J':'0702020212120c', 'K':'11121418141211', 'L':'1010101010101f',
    'M':'111b1515111111', 'N':'11191515131111', 'O':'0e11111111110e',
    'P':'1e11111e101010', 'Q':'0e11111115120d', 'R':'1e11111e141211',
    'S':'0f10100e01011e', 'T':'1f040404040404', 'U':'1111111111110e',
    'V':'11111111110a04', 'W':'1111111515150a', 'X':'11110a040a1111',
    'Y':'11110a04040404', 'Z':'1f01020408101f', ' ':'00000000000000',
    '0':'0e11131519110e', '1':'040c040404040e', '2':'0e11010204081f',
    '3':'1e01010e01011e', '4':'02060a121f0202', '5':'1f10101e01011e',
    '6':'0e10101e11110e', '7':'1f010204080808', '8':'0e11110e11110e',
    '9':'0e11110f01010e', '-':'0000001f000000', '.':'00000000000606',
}


def runs(row):
    start = 0
    for i, char in enumerate(row + ' '):
        if char != row[start]:
            if row[start] != '.':
                yield start, i, row[start]
            start = i


def lettering(batch, word, x, y, z, height, mat, vertical=False, spacing=2):
    """Pixel runs become contiguous faces in the sign's local XZ plane."""
    jp = japanese_glyphs()
    large = word[0] in jp
    w, h = (16,16) if large else (5,7)
    unit = height / h
    for j, ch in enumerate(word):
        bitmap = jp[ch] if large else [format(i, '05b').replace('0','.').replace('1','#')
                                       for i in bytes.fromhex(LATIN[ch])]
        if ch == 'ー' and vertical:
            bitmap = [''.join(r) for r in zip(*bitmap)]
        delta = j - (len(word)-1)/2
        cx = x if vertical else x+delta*(w+spacing)*unit
        cz = z-delta*(h+spacing)*unit if vertical else z
        for idx, row in enumerate(bitmap):
            for a,b,_ in runs(row):
                batch.card(cx+(a+b-w)*unit/2, y, cz+((h-1)/2-idx)*unit,
                           (b-a)*unit, unit, mat)


def star(b, x, y, z, r, m):
    for i in range(8):
        def tip(j):
            t = j*pi/4
            radius = r*(0.31 if j%2 else 1)
            return (x+radius*cos(t),y,z+radius*sin(t))
        b.face([(x,y,z), tip(i), tip(i+1)], m)



# ---- Hoshino Gakki. The façade has a recessed interior, not a flat poster. ----
def guitar(index, u, finish, rim, scratch, lean):
    """Solid body, pickguard, pickups, strings, fret markers and six tuners."""
    b = Batch()
    ebony, steel = pigment('1a1320'), pigment('ccb698',.0,.3,.48)
    edge, top, plate = pigment(rim,0,.32,.15), pigment(finish,0,.24,.12), pigment(scratch,0,.33)
    outline = [(-.022,.006),(-.122,.011),(-.175,.053),(-.197,.126),(-.188,.19),
               (-.139,.267),(-.129,.313),(-.151,.388),(-.14,.455),(-.104,.514),
               (-.076,.508),(-.07,.437),(-.042,.405),(.03,.403),(.073,.37),
               (.107,.434),(.143,.43),(.16,.38),(.148,.333),(.13,.284),
               (.169,.223),(.197,.161),(.184,.077),(.142,.03),(.08,.01)]
    if index == 2:
        outline[6:13] = [(-.14,.287),(-.158,.38),(-.137,.44),(-.092,.468),
                          (-.033,.474),(.024,.441),(.045,.396)]
    def cut(poly, depth, mat, scale=1):
        b.face([(x*scale,depth,(z-.23)*scale+.23) for x,z in reversed(poly)],mat)
    cut(outline,.034,edge)
    for (x,z),(xx,zz) in zip(outline,outline[1:]+outline[:1]):
        b.face([(x,.034,z),(xx,.034,zz),(xx,-.02,zz),(x,-.02,z)],edge)
    cut(outline,-.021,edge)
    cut(outline,-.024,top,.942)
    pick = [(-.062,.344),(-.085,.41),(-.081,.433),(-.024,.383),(.053,.363),(.118,.39),
            (.088,.303),(.104,.23),(.137,.151),(.113,.124),(.044,.167),(-.055,.192)]
    if index == 2:
        pick = [(.035,.345),(.098,.326),(.127,.218),(.041,.237)]
    cut(pick,-.027,plate)
    b.box(0,0,.699,.062,.052,.721,pigment('bd7741'))
    b.box(0,-.03,.69,.057,.01,.69,ebony)
    for i in range(17):
        z = 1.035-.94*(1-2**(-(i+1)/12))
        b.card(0,-.036,z,.055,.003,steel)
        if i in (2,4,6,8,11,14,16):
            b.card(0,-.037,z+.012,.011,.008,lit('ffc58c',.53))
    b.box(.009,0,1.093,.078,.052,.154,edge)
    b.box(.017,0,1.166,.066,.052,.042,top)
    for i in range(6):
        d = -1 if i%2 == 0 else 1
        height = 1.05+.041*(i//2)
        b.box(d*.045+.009,0,height,.04,.012,.009,steel)
        b.box(d*.06+.009,0,height,.013,.021,.025,steel)
        b.card((i-2.5)*.007,-.052,.611,.00165,.896,lit('fce5be',.56))
    chrome = pigment('e4d1b0',0,.24,.28)
    for z in (.224,.319):
        b.box(0,-.034,z,.112,.015,.039,chrome if index==2 else ebony)
        b.card(0,-.043,z,.087,.007,ebony if index==2 else steel)
    b.box(0,-.036,.166,.104,.019,.026,steel)
    for x,z in ((.079,.163),(.107,.125),(.081,.087)):
        b.rod((x,-.024,z),(x,-.046,z),.014,chrome,8)
    b.rod((-.052,-.049,.161),(-.118,-.055,.081),.004,steel)
    ob = b.finish('0%d  •  Electric / %s' % (index, finish), '03   In the window',
                  local_shop(u,.24,.515), SHOP_ANGLE)
    ob.rotation_euler.y = radians(lean)
    ob.scale = (1.18,1.18,1.2)


def music_shop():
    wine, claret = pigment('601e2a'), pigment('892531')
    frame, lacquer = pigment('241922',0,.29,.23), pigment('48232a')
    brass = pigment('d08f49',0,.29,.56)
    gold, cream, lamp = lit('ffae40',2.9), lit('ffce79',3.0), lit('ffdf93',7)
    section = '02   Hoshino Gakki'
    b = Batch()
    b.box(2.94,2.24,3.84,5.88,2,7.68,pigment('754137'))
    b.box(2.94,.64,5.62,5.88,1.32,5.1,pigment('653134'))
    for j in range(10):
        b.box(2.94,-.03,3.06+.21*j,5.86,.035,.017,lacquer)
    for x in (.72,2.22,3.72,5.22):
        b.box(x,-.085,4.39,1.23,.12,1.81,frame)
        b.card(x,-.155,4.39,1.12,1.68,lit('20345b',.65))
        for q in (-.27,.27):
            b.box(x+q,-.164,4.39,.021,.023,1.68,brass)
    # Ceiling, bay, plinth and raised panels
    b.box(2.94,.45,2.316,5.88,1.72,.118,frame)
    b.box(2.94,.56,2.232,5.81,1.18,.065,pigment('c67a3c'))
    b.box(2.94,.67,.08,5.88,1.34,.16,frame)
    b.box(2.11,.53,.216,3.92,1.33,.35,wine)
    b.box(2.11,.45,.396,3.99,1.53,.063,brass)
    b.box(2.11,.45,.432,3.98,1.50,.038,lacquer)
    for i in range(4):
        x = .707+i*.936
        b.box(x,-.149,.207,.87,.047,.27,lacquer)
        b.box(x,-.176,.207,.824,.014,.222,claret)
        b.box(x,-.185,.207,.79,.009,.19,wine)
    for x in (.107,4.035,5.42,5.78):
        b.box(x,.38,1.22,.214,1.29,2.44,wine)
        b.box(x,-.276,1.22,.15,.093,2.44,lacquer)
        b.box(x,-.326,1.22,.083,.018,2.28,brass)
        for h in (.13,2.232):
            b.box(x,-.22,h,.269,.26,.206,frame)
            b.box(x,-.22,h+.095,.285,.265,.027,brass)
    for x in (.27,1.462,2.685,3.894):
        b.box(x,-.064,1.377,.05,.075,1.89,frame)
        b.box(x,-.105,1.377,.012,.012,1.89,brass)
    for z in (.468,2.09,2.209):
        b.box(2.1,-.081,z,3.76,.086,.042,frame)
    b.box(2.1,-.129,.499,3.68,.021,.013,gold)
    b.box(2.08,1.066,1.36,3.98,.11,2.01,pigment('da8535',0,.65,0,.38))
    for i in range(31):
        x = .21+.122*i
        b.box(x,.992,1.34,.009,.017,1.76,pigment('935026'))
    for i,x in enumerate((.865,2.075,3.29)):
        b.box(x,.878,1.33,1.085,.081,1.65,pigment('9a5024'))
        b.box(x,.821,1.33,1.036,.057,1.604,pigment('efa54d',0,.68,0,.34))
        b.box(x,.78,1.327,.969,.016,1.538,pigment('bc7022',0,.64,0,.26))
        for dx in (-.469,.469):
            b.box(x+dx,.758,1.325,.009,.012,1.5,gold)
        b.rod((x,.235,.453),(x,.235,.548),.03,frame)
        b.box(x,.235,.466,.386,.18,.024,frame)
        b.rod((x,.163,2.213),(x,.163,2.125),.077,brass,12,.128)
        b.rod((x,.163,2.122),(x,.163,2.1),.104,lamp,12)
        b.box(x+.208,.071,.54,.184,.063,.127,frame)
        b.card(x+.208,.032,.54,.16,.111,pigment('ffdfac'))
        for j in range(3):
            b.card(x+.19,.029,.569-.026*j,.103-.022*j,.009,frame)
        light('Display %d  •  tungsten' % (i+1),local_shop(x,.172,2.044),
              'ffc34f',32,.37,local_shop(x,.56,1.04),True)
    b.box(2.08,.676,2.141,3.69,.034,.025,lamp)
    # Side door, open sign and hardware
    b.box(4.725,.254,1.196,1.188,.127,2.17,frame)
    b.card(4.725,.182,1.388,1.012,1.588,lit('243044',.61))
    for x in (4.27,4.725,5.18):
        b.box(x,.149,1.411,.03,.043,1.69,brass)
    for z in (.655,1.834,2.132):
        b.box(4.725,.134,z,1.026,.046,.045,brass)
    b.box(4.342,.041,1.021,.041,.111,.413,brass)
    b.box(4.707,.052,1.546,.793,.048,.312,lit('ba2431',1.26))
    lettering(b,'OPEN',4.707,.024,1.546,.139,lamp)
    b.box(4.72,-.1,.035,1.312,.648,.07,pigment('645567'))
    # Garnet enamel fascia with gold edge, lightbox and marquee bulbs
    b.box(2.934,-.033,2.681,5.91,.734,.725,frame)
    b.box(2.934,-.407,2.681,5.81,.06,.648,wine)
    b.box(2.934,-.449,2.681,5.736,.033,.59,lit('871424',.44))
    for h in (2.401,2.958):
        b.box(2.934,-.48,h,5.763,.04,.022,brass)
        b.card(2.934,-.505,h,5.75,.009,gold)
    for x in (.084,5.785):
        b.card(x,-.504,2.68,.017,.577,gold)
    star(b,.447,-.503,2.697,.22,cream)
    star(b,.632,-.503,2.789,.06,gold)
    lettering(b,'星野楽器',1.653,-.502,2.677,.356,cream,spacing=4)
    b.box(2.681,-.5,2.677,.015,.012,.374,brass)
    lettering(b,'HOSHINO',3.274,-.504,2.759,.136,cream,spacing=2)
    lettering(b,'GUITARS',3.274,-.504,2.564,.078,gold,spacing=6)
    for row in (-1,0,1):
        b.card(4.893,-.505,2.681+row*.069,1.599-abs(row)*.194,.012,brass)
    star(b,4.26,-.517,2.681,.116,gold)
    star(b,5.52,-.517,2.681,.116,gold)
    for h in (2.329,3.058):
        b.box(2.934,-.143,h,6.033,.846,.068,frame)
        b.box(2.934,-.576,h+.016,6.018,.027,.015,brass)
    for i in range(23):
        b.box(.106+.252*i,-.486,2.277,.061,.067,.048,lamp)
    # Cool reflected edges on the display glass, deliberately kept off the necks.
    glass = rain_ink('9abfff',.094)
    gleam = rain_ink('abd8ff',.16)
    for x in (.341,1.563,2.766):
        for start,z,w,span,ink in ((.0,.927,.04,.914,glass),(.082,1.173,.014,.764,gleam),
                                    (.785,.592,.078,.727,glass)):
            left = x+start
            right = left+span*.279
            b.face([(left,-.071,z),(left+w,-.071,z),
                    (right+w,-.071,z+span),(right,-.071,z+span)],ink)
    b.finish('星野楽器  •  shopfront and interior',section,SHOP_ORIGIN,SHOP_ANGLE)
    guitar(1,.816,'be1e21','580f16','ffe6b4',-8)
    guitar(2,2.135,'efae4c','6f301b','2c2023',7)
    guitar(3,3.285,'1f6571','122337','ffecbe',-5)
    light('Window  •  reflected amber',local_shop(2,-.57,1.71),'ff993f',109,3.22,
          local_shop(1.64,-2.51,0),False,1.38)
    light('Valance  •  red lacquer',local_shop(1.64,-1.13,2.57),'ff5829',28,2.75,
          local_shop(1.85,0,2.29),False,.38)


# ---- Ground. Anchor broad colour spills to the lamps in world space. They remain
# visible even when a light source lies outside Eevee's screen tracing buffer. ----
# X, Y, spread across / along the street, sRGB paint, radiant gain
SPILLS = [
    (-1.73, 2.69,.37,4.2, 'ffb249', .93), (-1.72,2.88,.119,3.31, 'ffe8a3',1.78),
    (-3.33,4.15,.45,6, 'ff142a',.88), (-3.76,7,.183,5.3,'ff915e',1.26),
    (-2.21,10,.52,7,'308afa',.72), (-1.36,12,.34,5,'33a2f5',.81),
    (-4.95,16.271,.287,4.181,'ff2332',3.95),(-3.69,16.271,.317,4.053,'ff282b',4.23),
    (-4.53,11.28,.42,5,'fc4057',1.43), (-3.24,18,.46,10.2,'40e0f9',1.42),
    (-4.95,4.75,.38,5,'1855ee',.43), (-2.55,-2.28,1.03,3,'175dc0',.26),
    ( .917,1.56,.274,2.88,'ff2317',.68), (.983,3.9,.43,3.59,'fc2362',.8),
    ( .42,5.7,.41,2.16,'52cbff',.46), (.73,-.31,.129,2.087,'ff9036',.66),
    (1.513,-.823,.53,1.77,'ff9d3d',1.05), (2.37,-1.516,.34,1.45,'ffb646',1.39),
    (3.22,-1.615,.7,1.778,'ff5229',.88), (4.13,-2.013,.32,1.66,'ffac56',.79),
    (-.62,-.75,.31,3.66,'579cfa',.26), (-.35,3.51,.41,2.13,'55becc',.24)
]


def wet_surface(walk):
    m, t, out = mat_tree('Rain • ' + ('granite' if walk else 'bitumen'))
    m.diffuse_color = rgba('273349' if walk else '152033')
    link = t.links.new
    p = node(t,'ShaderNodeBsdfPrincipled',210,60)
    p.inputs['Base Color'].default_value = rgba('32334a' if walk else '162038')
    p.inputs['Metallic'].default_value = .33 if walk else .49
    p.inputs['IOR'].default_value = 1.46
    p.inputs['Emission Strength'].default_value = .73 if walk else 1
    def calc(kind, a, b, x, y, clamp=False):
        n = node(t,'ShaderNodeMath',x,y)
        n.operation, n.use_clamp = kind, clamp
        for i,value in enumerate((a,b)):
            if isinstance(value,(int,float)):
                n.inputs[i].default_value = value
            else:
                link(value,n.inputs[i])
        return n.outputs[0]
    geo = node(t,'ShaderNodeNewGeometry',-1390,0)
    def noise(vec, scale, detail, y):
        n = node(t,'ShaderNodeTexNoise',-925,y)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = .645
        link(vec,n.inputs[0])
        return n.outputs['Fac']
    bands = node(t,'ShaderNodeVectorMath',-1180,260)
    bands.operation = 'MULTIPLY'
    bands.inputs[1].default_value = (3.3,22.0,1.0)
    link(geo.outputs['Position'],bands.inputs[0])
    stream = noise(bands.outputs[0],1,4,300)
    puddles = noise(geo.outputs['Position'],1.83,3,-70)
    grit = noise(geo.outputs['Position'],43.2,2,-428)
    rough = calc('MULTIPLY',calc('SUBTRACT',puddles,.325,-703,-71),1.14,-529,-71,True)
    link(calc('ADD',rough,.097,-357,-71),p.inputs['Roughness'])
    bump = node(t,'ShaderNodeBump',-84,-374)
    bump.inputs['Strength'].default_value = .29 if walk else .37
    bump.inputs['Distance'].default_value = .015
    high = calc('ADD',stream,calc('MULTIPLY',grit,.56,-735,-361),-516,-363)
    link(high,bump.inputs['Height'])
    link(bump.outputs[0],p.inputs['Normal'])
    var = calc('MULTIPLY',calc('SUBTRACT',stream,.395,-703,338),4.3,-519,338,True)
    sheen = calc('MULTIPLY',calc('POWER',var,2.7,-350,337),
                 calc('SUBTRACT',1.06,rough,-355,135),-175,236)
    spill = node(t,'ShaderNodeVertexColor',-343,539,'Streetlight colour')
    spill.layer_name = 'Reflections'
    mix = node(t,'ShaderNodeVectorMath',30,377)
    mix.operation = 'SCALE'
    link(spill.outputs['Color'],mix.inputs[0])
    link(calc('ADD',sheen,.044,-137,461),mix.inputs['Scale'])
    link(mix.outputs[0],p.inputs['Emission Color'])
    link(p.outputs[0],out.inputs[0])
    return m


def surface(walk):
    """A single tiled pavement or continuous asphalt mesh with vertex-colour wash."""
    b = Batch()
    mat = wet_surface(walk)
    x0, z = (-1.081,PAVEMENT_Z) if walk else (-6.05,0.0)
    spill_data = [(u,v,1/w,1/d,rgba(c,k)) for u,v,w,d,c,k in SPILLS]
    def tint(x,y):
        r,g,blue = (.014,.022,.048) if walk else (.006,.012,.032)
        for a,c,bx,cy,col in spill_data:
            dy = (y-c)*cy
            if abs(dy)>2.8:
                continue
            dx = (x-a-(y-c)*(a+1.78)/max(3.85,c+8.8))*bx
            if abs(dx)>2.9:
                continue
            w = exp(-dx*dx-dy*dy)
            r += col[0]*w
            g += col[1]*w
            blue += col[2]*w
        return (r,g,blue,1.0)
    if walk:
        for j in range(75):
            y = -6.1+j*.407
            for i in range(12 if y<3.24 else 6):
                x = x0+i*.609
                # 4x2 subdivisions keep the wet streaks smooth across brick joints.
                k = len(b.v)
                for row in range(3):
                    for col in range(5):
                        b.v.append((x+.004+col*.15025,y+.004+row*.1995,z))
                for row in range(2):
                    for col in range(4):
                        a = k+row*5+col
                        b.poly((a,a+1,a+6,a+5),mat)
    else:
        for j in range(144):
            for i in range(49):
                a = len(b.v)
                b.v.append((x0+i*.108,-8+j*.413,z))
                if j and i:
                    b.poly((a-50,a-49,a,a-1),mat)
    ob = b.finish('Granite •  rain joints' if walk else 'Asphalt  •  wet carriageway','04   Rain on stone')
    attr = ob.data.color_attributes.new(name='Reflections', type='FLOAT_COLOR', domain='POINT')
    attr.data.foreach_set('color',[v for x,y,_ in b.v for v in tint(x,y)])


def ground():
    surface(False)
    surface(True)
    b = Batch()
    dark = pigment('151628')
    curb, paint = pigment('687082',0,.41), pigment('b9b5a6',0,.37,.07)
    b.box(2.37,21,.045,7,58,.167,dark)
    b.box(-7.38,21,.052,3.62,58,.176,pigment('373449'))
    for i in range(48):
        y = i*.978-5.42
        b.box(-1.165,y,.071,.159,.962,.147,curb)
        b.box(-5.536,y,.071,.135,.962,.147,curb)
        if i%4 == 0:
            b.box(-1.416,y,.006,.266,.446,.012,dark)
            for j in range(10):
                b.box(-1.416,y-.2+.044*j,.015,.24,.012,.009,curb)
    b.box(-1.777,21,.003,.073,55,.005,paint)
    b.box(-5.054,21,.003,.069,55,.005,paint)
    for i in range(16):
        b.box(-3.42,-1.3+i*3.08,.004,.082,1.574,.006,paint)
    for i in range(9):
        b.box(-5.27+i*.478,13.26,.006,.236,2.04,.009,paint)
    for x in (-2.58,-4.29):
        for a in (-1,1):
            for s in (-1,1):
                b.rod((x,7.91+s*1.131,.011),(x+a*.327,7.91,.011),.032,paint,4)
    b.finish('Kerbs, drains & road markings','04   Rain on stone')
    # Sparse specular arcs, at water level. The rain above them moves independently.
    b = Batch()
    glints = [lit(c,k) for c,k in [('c69979',.46),('659ccb',.67),('4193ee',.49),
                                    ('ec7b55',.64),('ffb269',1.18),('67789e',.51)]]
    for i in range(560):
        y = rng.uniform(-3.6,12)
        x = rng.uniform(-5.48,3.46)
        if -1.31<x<-1.05 or (abs(x)<.4 and abs(y)<.21):
            continue
        z = .012 if x < -1.3 else PAVEMENT_Z+.004
        r,t = rng.uniform(.024,.114),rng.random()*TAU
        mat = rng.choice(glints[:4] if x<.55 else glints[3:])
        for j in range(rng.randint(2,7)):
            a = t+j*.353
            def point(v, radius):
                return (x+radius*cos(v),y+radius*sin(v),z)
            b.face([point(a,r),point(a+.35,r),point(a+.35,r+.005),point(a,r+.005)],mat)
    b.finish('Splashes  •  pooled highlights','04   Rain on stone')


# ---- Street architecture. Elevations use the same local XZ frame on either side. ----
def buildings():
    section = '05   The blocks'
    dark, pipe, concrete = pigment('141727'), pigment('464258',0,.36,.27), pigment('575268')
    brick = [pigment(i) for i in ('313653','242e47','49303e','404056','293651')]
    glass = [lit(c,k) for c,k in [('10203e',.42),('132849',.76),('203252',.69),
             ('174263',.84),('3776a2',.56),('548bc0',.84),('ffb765',.8),('e8a06a',.52)]]
    trims = [lit('fc3641',1.76),lit('48b7ff',1.72),lit('ff8242',1.93),lit('79dfdd',1.4)]
    # Right-hand return of the corner.
    b = Batch()
    b.box(1.525,3.836,4.18,.13,1.219,8.36,brick[2])
    b.box(1.441,3.836,1.281,.044,1.183,2.33,dark)
    for j in range(6):
        b.box(1.409,3.367+j*.185,1.337,.035,.045,2.222,brick[2])
    b.box(1.389,3.831,2.492,.214,1.31,.096,pipe)
    b.box(1.387,3.831,2.441,.207,1.28,.026,lit('ff892c',1.65))
    b.box(7.65,1.74,4.11,3.2,4.15,8.22,brick[2])
    b.finish('Corner  •  upper storeys',section)
    for side, x, start in ((1,1.46,4.42),(-1,-6.89,3.1)):
        offset = start
        for idx,width in enumerate((4.35,4.9,3.75,6.42,5.2,6.0,5.72,7.84,8.5)):
            b = Batch()
            levels = rng.randrange(3,8)
            wall = rng.choice(brick)
            b.box(0,2.62,levels*1.54,width,5.24,levels*3.08,wall)
            b.box(0,-.043,.27,width,.091,.48,dark)
            color = trims[(idx+(2 if side==1 else 0))%4]
            b.box(0,-.096,1.495,width-.388,.181,2.51,dark)
            bays = round(width/.96)
            span = (width-.55)/bays
            for j in range(bays):
                cx = (j-(bays-1)/2)*span
                g = glass[rng.choice([1,2,3,4,5,6,7])]
                b.card(cx,-.201,1.37,span-.045,1.98,g)
                b.box(cx,-.224,1.86,span-.048,.035,.054,pipe)
                if idx<4:
                    for k in range(6):
                        ux = cx+rng.uniform(-.29,.27)*span
                        b.card(ux,-.227,rng.uniform(.6,1.73),rng.uniform(.04,.24),rng.uniform(.056,.4),rng.choice(glass))
            b.box(0,-.34,2.465,width-.137,.893,.23,rng.choice((brick[2],dark,wall)))
            b.box(0,-.79,2.449,width-.163,.035,.051,color)
            b.box(0,-.311,2.884,width-.205,.53,.525,dark)
            if idx<5:
                word = (['レコード','喫茶','本店','カメラ','東京'] if side==1 else
                        ['喫茶','酒場','ラーメン','東京','駅'])[idx]
                lettering(b,word,0,-.59,2.891,.327,color,spacing=6)
                if idx in (1,2):
                    for j in range(6):
                        cx = width*(j/6-.407)
                        b.rod((cx,-.591,1.883),(cx,-.591,2.277),.132,lit('ff4522',2.81),10)
                        for z in (1.884,2.279):
                            b.rod((cx,-.591,z-.025),(cx,-.591,z+.027),.097,dark,8)
            for level in range(1,levels):
                z = level*3.08
                columns = int(width/1.24)
                w = (width-.53)/columns
                b.box(0,-.079,z,width,.19,.126,pipe)
                for j in range(columns):
                    u = w*(j-(columns-1)/2)
                    b.box(u,-.051,z+1.365,w-.124,.114,1.786,dark)
                    g = glass[rng.choice([0,0,0,1,1,1,2,2,3,4,5,6,7])]
                    b.card(u,-.12,z+1.354,w-.219,1.586,g)
                    b.card(u,-.126,z+1.667,w-.185,.052,pipe)
                    if idx<4:
                        b.box(u,-.169,z+.483,w-.034,.246,.076,concrete)
                        b.card(u,-.13,z+1.352,.029,1.552,dark)
                        if rng.random()<.29:
                            for n in range(7):
                                b.card(u,-.132,z+2.071-n*.075,w-.19,.031,pipe)
            if idx < 5:
                for dx in (-.4,-.31):
                    b.rod((width*dx,-.198,.23),(width*dx,-.198,7.85),.034,pipe)
                b.box(-width*.22,-.326,3.573,1.02,.46,.56,concrete)
                for i in range(7):
                    b.box(-width*.22,-.561,3.38+i*.058,.92,.028,.026,dark)
            b.finish(('East' if side==1 else 'West')+'   %02d' % (idx+1),section,
                     (x,offset+width/2,PAVEMENT_Z),-90*side)
            offset += width
    # Deep skyline and a steel rail bridge, split by atmospheric perspective.
    b = Batch()
    for i in range(19):
        x = (i%8-3.7)*4.43+rng.uniform(-1,1)
        h = rng.uniform(9.5,34.0)
        y = 41.5+7.57*(i//8)+rng.uniform(-3.2,3.2)
        w = rng.uniform(3.9,7.63)
        b.box(x,y,h/2,w,5,h,rng.choice(brick))
        for row in range(2,int(h/1.83)):
            for col in range(4):
                if rng.random()<.64:
                    b.card(x+(col-1.5)*w*.204,y-2.514,row*1.83,w*.127,.814,rng.choice(glass))
        b.rod((x,y,h),(x,y,h+1.281),.045,pipe)
        b.box(x,y,h+1.325,.103,.103,.112,lit('ff1433',7))
    b.box(-2.61,31.5,5.294,9.61,3.71,1.38,brick[1])
    for z in (4.64,5.946):
        b.box(-2.60,29.55,z,9.56,.18,.105,pipe)
    for i in range(13):
        b.box(i*.749-7.1,29.5,5.28,.059,.16,1.34,dark)
    b.box(-2.6,29.512,4.572,8.52,.137,.042,trims[3])
    b.finish('Viaduct and the last train district',section)
    # A single late-night cab on the far side of the crossing.
    cab = Batch()
    body = pigment('142035',0,.21,.47)
    cab.box(0,0,.588,1.708,4.421,.665,body)
    cab.box(0,-2.21,.473,1.776,.121,.14,pipe)
    cab.box(0,-.03,1.119,1.47,2.343,.584,lit('17233a',.56))
    cab.box(0,-.03,1.424,1.54,2.407,.079,body)
    cab.box(0,-.42,1.538,.416,.149,.159,lit('ffcc67',4.8))
    cab.box(0,-2.219,.662,.354,.052,.176,lit('f9cd82',.51))
    for i in (-1,1):
        cab.box(i*.592,-2.237,.719,.401,.058,.178,lit('ff1321',8.57))
        cab.box(i*.699,-2.239,.828,.195,.058,.061,lit('ff8824',2.76))
        for y in (-1.362,1.362):
            cab.rod((i*.616,y,.327),(i*.814,y,.327),.327,dark,12)
    cab.finish('The last taxi',section,(-4.32,22.1,0))
    light('Tail lamps',(-4.32,19.72,.645),'ff1019',42,.66)


def blade(x,y,z,word,ink,panel,w,h):
    b = Batch()
    frame = pigment('222033',0,.32,.29)
    face = lit(panel,.755)
    sign = lit(ink,3.3)
    sign_h = len(word)*h*1.24+.29
    b.box(0,0,0,w,.32,sign_h,frame)
    b.box(0,-.181,0,w-.064,.065,sign_h-.077,face)
    for dx in (-1,1):
        b.box(dx*(w/2-.061),-.222,0,.018,.012,sign_h-.14,sign)
        b.box(0,-.222,dx*(sign_h/2-.075),w-.111,.011,.017,sign)
    lettering(b,word,0,-.229,0,h,sign,True,4)
    wall = 1.53 if x>0 else -6.95
    for dz in (-.37,.37):
        b.box((wall-x)/2,.03,sign_h*dz,abs(wall-x),.11,.082,frame)
    b.finish(word+'   /   neon','06   Signs & street furniture',(x,y,z))


def streetlights():
    street = '06   Signs & street furniture'
    pole, cap = pigment('27304a',0,.29,.47), pigment('162237',0,.26,.39)
    gold, red = lit('ffbe68',6.8), lit(NEON_RED,4.95)
    metal = pigment('62677a',0,.35,.61)
    for x,y,z,word,fg,bg,w,h in [
        (.71,7.14,5.53,'レコード','ff5333','630f22',.703,.385),
        (.698,9.15,3.99,'喫茶','ff3660','74122f',1.071,.715),
        (.61,13.81,2.825,'本','ffbc5c','662313',.942,.673),
        (.52,17.71,5.08,'カメラ','5fdefb','093269',1.011,.693),
        (.57,25.41,4.61,'東京','ff3241','49102d',1.247,.75),
        (-6.09,9.65,3.74,'酒場','ff4b35','832221',1.15,.797),
        (-5.79,13.74,3.68,'ラーメン','ff4554','7e0f23',1.13,.761),
        (-6.07,18.73,4.74,'カメラ','6bbaff','081966',1.254,.873),
        (-5.93,24.32,3.686,'喫茶','ffa25f','510b2b',1.172,.854),
        (-6.03,31.43,4.0,'駅','5be4df','083c50',1.37,.926)]:
        blade(x,y,z,word,fg,bg,w,h)
    b = Batch()
    for j,(x,y,h) in enumerate([(-.901,5.012,3.46),(-5.744,10.73,3.963),(-.873,14.78,4.631),
                                (-5.706,21.59,4.544),(-.936,27.963,4.916),(-5.759,35.38,4.214)]):
        direction = -1 if x>-4 else 1
        xx = x+direction*.71
        warm = j in (0,3,4)
        bulb = gold if warm else lit('96defa',7.5)
        b.rod((x,y,.15),(x,y,h+.025),.067,pole,10,.044)
        b.rod((x,y,.14),(x,y,.56),.119,cap,10,.092)
        for z in (.216,.54,1.074,h-.524,h-.103):
            b.rod((x,y,z),(x,y,z+.064),.076,metal,10)
        b.rod((x,y,h-.15),(xx,y,h-.03),.047,pole)
        b.rod((x,y,h-.47),(xx-direction*.093,y,h-.044),.023,pole)
        b.rod((xx,y,h-.171),(xx,y,h+.017),.308,cap,12,.087)
        b.rod((xx,y,h-.196),(xx,y,h-.17),.305,metal,12)
        b.rod((xx,y,h-.346),(xx,y,h-.197),.146,bulb,12,.249)
        b.rod((xx,y,h-.372),(xx,y,h-.346),.152,cap,12)
        light('Sodium' if warm else 'Mercury',(xx,y,h-.402),'ffad53' if warm else '7fcbff',
              186 if warm else 157,.28,shadow=(j==0))
    # Vintage roadside barrier, signal heads, cables, conduit, transformer
    for side,x,at in ((1,-.948,5.11),(-1,-5.682,5.81),(1,-.954,16.35)):
        for i in range(5):
            y = at+1.532*i
            b.rod((x,y,.132),(x,y,.922),.039,pole)
            b.rod((x,y,.889),(x,y,.943),.044,metal)
            if i%2==0:
                b.rod((x,y,.719),(x,y,.816),.043,gold)
        for h in (.426,.849):
            b.rod((x,at,h),(x,at+6.128,h),.027,pole)
    for i in range(2):
        y = 16.13+17.62*i
        x = -5.765 if not i else -.691
        b.rod((x,y,.14),(x,y,5.486),.082,pole)
        b.rod((x,y,4.259),(-3.157,y,4.259),.044,metal)
        b.box(-3.31,y,4.287,1.36,.351,.528,cap)
        for j in range(3):
            xx = -3.737+j*.423
            b.rod((xx,y-.171,4.285),(xx,y-.293,4.285),.178,pole,12)
            b.rod((xx,y-.293,4.285),(xx,y-.305,4.285),.13,
                  (red if not i else lit('37ffde',6)) if j==2-2*i else cap,12)
    for y in (7.25,19.23,31.65):
        b.rod((-5.914,y,.127),(-5.914,y,9.387),.117,pole,10,.071)
        for z in (5.88,6.27,7.463):
            b.box(-5.914,y,z,1.14,.124,.11,cap)
        for z in (5.81,6.09,6.34,7.17):
            trail = [(-6.76+8.19*i/12, y+.71*i/12,z-.685*sin(i*pi/12)) for i in range(13)]
            for p,q in zip(trail,trail[1:]):
                b.rod(p,q,.012,cap,4)
            if y<31:
                trail = [(-5.92+(z-6)*.39,y+i,z-.456*sin(i*pi/12)) for i in range(13)]
                for p,q in zip(trail,trail[1:]):
                    b.rod(p,q,.017,cap,4)
    b.finish('Enamel lamps, wires & crossing',street)
    for x,y,z,hue,power,r in [(-4.94,11.18,1.84,'ff2538',315,.86),(-4.578,15,2.94,'ee264e',185,.84),
             (-2.87,21.3,2.85,'3496ff',422,1.3),(.35,5.272,2.17,'ff191f',97,.61),
             (.31,11.221,2.4,'4abcff',119,.73),(-3.22,29.21,3.683,'32d0ef',511,1.16)]:
        light('Neon bounce',(x,y,z),hue,power,r)


# ---- Actress. Replace only this mesh factory to change the artwork. ----
def draw_hero():
    """Original 42 x 86 sprite. Rows run top to bottom, "." is transparent."""
    palette = {
        "0": "090b18", "1": "141423", "2": "222239", "3": "34324a",
        "4": "555671", "5": "8b91ac", "a": "202337", "s": "30354d",
        "d": "434a62", "f": "61677a", "g": "83889d", "b": "406693",
        "B": "74bae2", "C": "b5eeff", "k": "805047", "K": "c0794f",
        "y": "f3a353", "Y": "ffd47e", "r": "9c4f4d", "p": "cf7763",
        "P": "f39874", "h": "ffc694", "H": "ffe2b2", "w": "898096",
        "W": "d7beaf", "e": "fff1cd", "t": "59182c", "T": "9d2334",
        "R": "f4443f", "i": "312131", "I": "784242", "x": "c5aead",
        "X": "fff6df",
    }
    rows = [
        ".................0b33322kk0...............",
        "...............0B4322222221ky0............",
        "..............B4322111111112kY0...........",
        ".............B32111111111111ky0...........",
        "............b4211111111111221kY0..........",
        "............B32221112222333232kY0.........",
        "...........b332243334452322231ky0.........",
        "...........B243455443222111311kY0.........",
        "...........C343422222111122212ky0.........",
        "...........B3422111121122P12112K0.........",
        "...........b321111122112Php2h12y0.........",
        "...........b21111112112PPhhhPp1K0.........",
        "...........b2111112112IIirhhIi1y0.........",
        "...........B212112112PPhhhhhhh1K0.........",
        "...........B21211211i0000ihi001K0.........",
        "...........b21212211PXX0IhhXX01k0.........",
        "...........b2121p21hpXx0IhhxiI1k0.........",
        "...........b2121r21hPPPPhhhHHp1k0.........",
        "...........B2121Ky1pPhhhhhhHHk1y0.........",
        "..........0B2121Y11prPhhhprhHk1k0.........",
        "..........b32110111prrPhhhhHk111K0........",
        "..........B32111211prrrPPhhK1112y0........",
        ".........0B32111211pprrrrK111112Y0........",
        ".........b32111211rhhPphK111112ky0........",
        ".........B2312111fWehPpHYk111112y0........",
        "........0B2021111gWeWPhWhY21122ky0........",
        "........b220b4101dWeeWWeYdf1112ky0........",
        ".......bB21042101dWeeWWeegdf121ky0........",
        ".......Bff3012101sfWeTReffdss1dgy0........",
        ".......Bfd3013101sfgWTRWddsas1dfy0........",
        ".......Bfd30b2101dfsfWTtWfs0s1dfy0........",
        ".......Bdds0rPphPk0dfwTRWfdssdadfy0.......",
        ".......Bdsa0rhHhhp0sdwTRWfdsg1adffK0......",
        "......bddds1pPhhhp10fwTRWfsdg11asfgK0.....",
        "......Bddsa1rhPhHp1dfwTRWfsdg11adfgY0.....",
        "......Bfdss1rpPhPr1dfwTRWfsdf11sdffK0.....",
        "......BfdsdWPrphr0ssdfTRWfsdf11sdffY0.....",
        ".....bBfdddWeWp10sssdfTRWdssf1asffyK0.....",
        ".....Bffssddgfg00sssdfTRWdssf1sffgy0......",
        ".....BfsadddfgK0asssdfTRWdsd1sdfgyK0......",
        ".....Bdssddffg0aasssdfTtwdsssadfgY0.......",
        ".....Bdsddffgk0aassssdftwdssaaffyK0.......",
        ".....Bbfsddfa0111ssassfgfdssasfgY0........",
        ".....bfsddfg0112k0ssss0K0ds1sdgy0.........",
        ".....bssdfgk00kKy0ssss010ds1sdfY0.........",
        ".....bssdfk0a01k100dsssdssssWfY0..........",
        ".....bsss1011111100assswddspHhK0..........",
        "....bb011143334443KasswWddsfKpdy0.........",
        "....b3240344333222KasdwWddssdfgy0.........",
        "....B2210322222112kasd1001sddffy0.........",
        "....B221032221kK12k0sd11K11addffy0........",
        "....B221032211KY11k0d111111assffy0........",
        "....b2210222110K11k011111111assgK0........",
        "....b221012111ky11k011111111111k0.........",
        "....b2210122111011k011112211111k0.........",
        "....b2210121111111k011012321111k0.........",
        "....0b21011111111k0121012321111k0.........",
        ".....00000000000001211012321111k0.........",
        ".............b21232210.01322111k0.........",
        ".............b21232110.01322112k0.........",
        "............b321232110.01322112k0.........",
        "............b321322110.01322112k0.........",
        "............B212322110.01322112k0.........",
        "............b212221100.01232113k0.........",
        "...........b321332110..01123112K0.........",
        "...........B321122110..01122222k0.........",
        "...........b212331100..01133321K0.........",
        "...........b212322110..01232212k0.........",
        "...........b21232110...012322112k0........",
        "...........b21232110...012322113K0........",
        "..........b321232110...012222112K0........",
        "..........b321232110...012222112k0........",
        "..........B311322110...012232112K0........",
        "..........b211322110...012232112K0........",
        "..........b211222110...012232112k0........",
        "..........b2111121k0...012232112K0........",
        "..........0b221111k0...012221112K0........",
        "..........0b111111k0...011221222K0........",
        "..........0b1222221k0..01122212kk0........",
        "..........0b12213444k0.011111221k0........",
        "..........0b1101111110.011111111k0........",
        "...........00000000000.0b1232211k0........",
        ".......................0b12221111K00......",
        ".......................0b122121111ky0.....",
        ".......................0b11101111111k0....",
        "........................00000000000000....",
    ]
    return rows, palette


def make_pixel_sprite(png=None):
    b = Batch()
    if png:
        image = bpy.data.images.load(str((ROOT / png).resolve()))
        image.pack()
        m,t,out = mat_tree('Actress • packed RGBA')
        tex = node(t,'ShaderNodeTexImage',-460,100)
        tex.image, tex.interpolation = image, 'Closest'
        transparent = node(t,'ShaderNodeBsdfTransparent',-153,-120)
        ink = node(t,'ShaderNodeEmission',-161,98)
        mix = node(t,'ShaderNodeMixShader',259,80)
        t.links.new(tex.outputs['Color'],ink.inputs[0])
        t.links.new(tex.outputs['Alpha'],mix.inputs[0])
        t.links.new(transparent.outputs[0],mix.inputs[1])
        t.links.new(ink.outputs[0],mix.inputs[2])
        t.links.new(mix.outputs[0],out.inputs[0])
        b.card(0,0,HERO_HEIGHT/2,HERO_HEIGHT*image.size[0]/image.size[1],HERO_HEIGHT,m)
    else:
        rows, palette = draw_hero()
        unit = HERO_HEIGHT/len(rows)
        assert all(len(r)==len(rows[0]) for r in rows)
        for j, row in enumerate(rows):
            for lo,hi,key in runs(row):
                b.card((lo+hi-len(row))*unit/2,0,HERO_HEIGHT-(j+.5)*unit,
                       (hi-lo)*unit,unit,lit(palette[key],1.09))
    ob = b.finish('01   Waiting at midnight  •  sprite','01   Camera & actress')
    if png:
        uv = ob.data.uv_layers.new()
        for loop, value in zip(uv.data, [(0,0),(1,0),(1,1),(0,1)]):
            loop.uv = value
    elif BLINK_FRAME is not None:
        # One held cel for three frames. The art and the blink share the same pixel grid.
        lids = Batch()
        for row_number, row in enumerate(('PPPhhhhhhh','pPPPhhhHHp','p0000Ih00I'),14):
            for lo,hi,key in runs(row):
                lids.card((20+(lo+hi)/2-len(rows[0])/2)*unit,-.0018,
                          HERO_HEIGHT-(row_number+.5)*unit,(hi-lo)*unit,unit,lit(palette[key],1.09))
        blink = lids.finish('02   Blink  •  three frames','01   Camera & actress')
        blink.parent = ob
        for offset, visible in ((-1,False),(0,True),(2,True),(3,False)):
            blink.hide_render = blink.hide_viewport = not visible
            for prop in ('hide_render','hide_viewport'):
                blink.keyframe_insert(prop,frame=BLINK_FRAME+offset)
    return ob


def camera_and_actress():
    section = '01   Camera & actress'
    cam = add_object('Dolly   /   40 mm',bpy.data.cameras.new('Night lens'),section)
    scene.camera = cam
    cam.data.lens = LENS_MM
    cam.data.sensor_width = 36
    cam.data.clip_end = 120
    # Parent is kept parallel to the image plane. Only Blender constraints are needed.
    pivot = add_object('Billboard   /   move here',None,section)
    pivot.location = (*HERO_XY,PAVEMENT_Z+.007)
    pivot.empty_display_size = .22
    pivot.constraints.new('COPY_ROTATION').target = cam
    actress = make_pixel_sprite(SPRITE_PNG)
    actress.parent = pivot
    actress.rotation_euler.x = radians(-90)
    focus = add_object('Focus   /   heroine',None,section)
    focus.parent = pivot
    focus.location = (0,HERO_HEIGHT*.72,0)
    focus.empty_display_size = .087
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = focus
    cam.data.dof.aperture_fstop = F_STOP
    cam.data.dof.aperture_blades = 7
    for frame,(dist,z,angle) in ((FIRST,CAM_START),(LAST,CAM_END)):
        a = radians(angle)
        forward = Vector((sin(a),cos(a),0))
        right = Vector((cos(a),-sin(a),0))
        line = Vector((*HERO_XY,0))+right*AIM_RIGHT
        cam.location = line - forward*dist + UP*z
        cam.rotation_euler = (line+UP*AIM_HEIGHT-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.keyframe_insert('location',frame=frame)
        cam.keyframe_insert('rotation_euler',frame=frame)
    # Gentle acceleration into a long ease-out, no drift after the last frame.
    act = cam.animation_data.action
    curves = (act.fcurves if hasattr(act,'fcurves') else
              act.layers[0].strips[0].channelbag(cam.animation_data.action_slot).fcurves)
    for fc in curves:
        for p in fc.keyframe_points:
            p.interpolation = 'BEZIER'
            p.handle_left_type = p.handle_right_type = 'AUTO_CLAMPED'
    # Transparent, feathered ground contact and a longer shadow opposite the window.
    m,t,out = mat_tree('Actress • contact falloff')
    if hasattr(m,'surface_render_method'):
        m.surface_render_method = 'BLENDED'
    else:
        m.blend_method = 'BLEND'
    uv = node(t,'ShaderNodeTexCoord',-592,87)
    dist = node(t,'ShaderNodeVectorMath',-367,87)
    dist.operation = 'LENGTH'
    fade = node(t,'ShaderNodeMapRange',-122,87)
    fade.interpolation_type = 'SMOOTHERSTEP'
    fade.inputs[1].default_value = .16
    fade.inputs[3].default_value = .236
    shade = node(t,'ShaderNodeBsdfTransparent',199,87)
    t.links.new(uv.outputs['Object'],dist.inputs[0])
    t.links.new(dist.outputs['Value'],fade.inputs[0])
    t.links.new(fade.outputs[0],shade.inputs[0])
    t.links.new(shade.outputs[0],out.inputs[0])
    for i,(x,y,rx,ry,angle) in enumerate([(0,.012,.565,.287,-13),(-.106,.329,.241,.177,-13),
                                         (.126,-.024,.285,.131,-13),(-.188,-.252,.819,.366,48)]):
        b = Batch()
        b.face([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],m)
        ob = b.finish("Contact %d"%(i+1),section,(x+HERO_XY[0],y+HERO_XY[1],PAVEMENT_Z+.003+.0004*i),angle)
        ob.scale = (rx,ry,1)
        ob.visible_shadow = False
        ob.display_type = 'WIRE'


def rain_ink(rgb,power):
    m,t,out = mat_tree('Glints • '+rgb)
    m.diffuse_color = rgba(rgb)
    if hasattr(m,'surface_render_method'):
        m.surface_render_method = 'BLENDED'
    else:
        m.blend_method = 'BLEND'
    if hasattr(m,'use_transparency_overlap'):
        m.use_transparency_overlap = True
    a = node(t,'ShaderNodeBsdfTransparent',-201,59)
    e = node(t,'ShaderNodeEmission',-201,-95)
    e.inputs[0].default_value = rgba(rgb)
    e.inputs[1].default_value = power
    n = node(t,'ShaderNodeAddShader',117,46)
    t.links.new(a.outputs[0],n.inputs[0])
    t.links.new(e.outputs[0],n.inputs[1])
    t.links.new(n.outputs[0],out.inputs[0])
    return m


def weather():
    section = '08   Rain & mist'
    rain = [rain_ink('7099cf',.332),rain_ink('83c7ff',.466),rain_ink('ffc175',.487)]
    # Three periodic curtains. The repeated upper strips are exactly one period
    # apart, so the modulo driver does not jump as a curtain cycles.
    period = 7.2
    for j, speed in enumerate((.269,.346,.428)):
        b = Batch()
        for i in range(RAIN_DROPS//3):
            y = rng.uniform(-5.4,16.7)
            x = rng.uniform(-5.91,3.57 if y<2.64 else 1.21)
            z = rng.uniform(0,period)
            w = rng.uniform(.0034,.0078)
            length = rng.uniform(.063,.193)*(1+j*.16)
            mat = rain[2 if (x>.87 or abs(x+1.54)<.578 and abs(y-5)<1.51) else rng.choice([0,0,1])]
            for k in range(3):
                high = z+k*period
                xx = x+high*RAIN_WIND
                dx = length*RAIN_WIND
                b.face([(xx-dx-w*.65,y,high-length),(xx-dx+w*.65,y,high-length),
                        (xx+w*.27,y,high),(xx-w*.27,y,high)],mat)
        ob = b.finish('Passing shower  •  layer %d' % (j+1),section)
        # A continuous oblique trajectory across both sides of the wrap.
        for axis,scale in ((0,RAIN_WIND),(2,1.0)):
            ob.driver_add('location',axis).driver.expression = f'-((frame*{speed})%{period})*{scale}'
        ob.hide_select, ob.visible_shadow = True, False
        ob.display_type = 'WIRE'
    m,t,out = mat_tree('Midnight haze  •  bounded medium')
    volume = node(t,'ShaderNodeVolumePrincipled',20,80)
    volume.inputs['Density'].default_value = FOG_DENSITY
    volume.inputs['Color'].default_value = rgba('8eaadd')
    volume.inputs['Anisotropy'].default_value = .29
    volume.inputs['Emission Color'].default_value = rgba('3568ba')
    volume.inputs['Emission Strength'].default_value = .0038
    t.links.new(volume.outputs[0],out.inputs['Volume'])
    b = Batch()
    b.box(0,23,10.23,43,69,21,m)
    ob = b.finish('Blue hour  •  volume',section)
    ob.display_type, ob.hide_select = 'WIRE',True


def compositor():
    """Optical glow, soft lens falloff and one-pixel noise, never a mosaic pass."""
    if hasattr(scene,'compositor_effects') or hasattr(scene,'compositing_node_group'):
        tree = bpy.data.node_groups.new('Midnight print','CompositorNodeTree')
        if hasattr(scene,'compositor_effects'):
            scene.compositor_effects.new('Midnight print').node_group = tree
        else:
            scene.compositing_node_group = tree
        tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
        out = node(tree,'NodeGroupOutput',1080,300)
    else:
        scene.use_nodes = True
        tree = scene.node_tree
        tree.nodes.clear()
        out = node(tree,'CompositorNodeComposite',1080,300)
    link = tree.links.new
    view = node(tree,'CompositorNodeRLayers',-1010,300)
    glow = node(tree,'CompositorNodeGlare',-744,300,'Sodium halation')
    if glow.inputs.get('Type'):
        glow.inputs['Type'].default_value = 'Fog Glow'
        glow.inputs['Quality'].default_value = 'Medium'
    else:
        glow.glare_type = 'FOG_GLOW'
        glow.quality = 'MEDIUM'
    if glow.inputs.get('Threshold'):
        for k,v in [('Threshold',.71),('Strength',GLOW),('Size',.53)]:
            if glow.inputs.get(k):
                glow.inputs[k].default_value = v
    else:
        glow.threshold, glow.size, glow.mix = .78,7,GLOW-1
    link(view.outputs['Image'],glow.inputs[0])
    last = glow.outputs[0]
    if hasattr(bpy.types,'CompositorNodeImageCoordinates'):
        xy = node(tree,'CompositorNodeImageCoordinates',-752,-61)
        link(view.outputs[0],xy.inputs[0])
        noise = node(tree,'ShaderNodeTexWhiteNoise',-507,-381,'Silver grain')
        noise.noise_dimensions = '4D'
        noise.inputs['W'].driver_add('default_value').driver.expression = 'frame*0.357'
        link(xy.outputs['Pixel'],noise.inputs['Vector'])
        distance = node(tree,'ShaderNodeVectorMath',-492,-20)
        distance.operation = 'DISTANCE'
        distance.inputs[1].default_value = (.5,.5,0)
        link(xy.outputs['Normalized'],distance.inputs[0])
        def math(op,a,b,x,y):
            n = node(tree,'ShaderNodeMath',x,y)
            n.operation = op
            for i,v in enumerate((a,b)):
                if isinstance(v,(float,int)):
                    n.inputs[i].default_value = v
                else:
                    link(v,n.inputs[i])
            return n.outputs[0]
        def tint(src, factor, op, x):
            n = node(tree,'ShaderNodeMix',x,300)
            n.data_type,n.blend_type = 'RGBA',op
            n.inputs[0].default_value = 1
            link(src,n.inputs[6])
            link(factor,n.inputs[7])
            return n.outputs[2]
        radius = math('POWER',distance.outputs['Value'],2.8,-264,-51)
        edge = math('SUBTRACT',1.026,math('MULTIPLY',radius,.94,-74,-52),114,-51)
        grain = math('MULTIPLY',math('SUBTRACT',noise.outputs[0],.5,-245,-414),GRAIN,-47,-414)
        last = tint(last,math('ADD',edge,grain,331,-42),'MULTIPLY',532)
        last = tint(last,math('MULTIPLY',grain,.046,343,-359),'ADD',765)
    link(last,out.inputs[0])
    scene.render.use_compositing = True



def configure():
    global scene
    # Preserve other files on disk. Run in a fresh background Blender process.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'Marunouchi   •   00.17'
    engine = eevee(scene)
    print('Blender',bpy.app.version_string,'/',engine,flush=True)
    scene.unit_settings.system = 'METRIC'
    scene.frame_start,scene.frame_end,scene.render.fps = FIRST,LAST,FPS
    r = scene.render
    r.resolution_x,r.resolution_y,r.resolution_percentage = PREVIEW_WIDTH,PREVIEW_HEIGHT,100
    r.fps_base = 1.0
    r.filepath = '//previews/marunouchi_'
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.film_transparent = False
    ee = scene.eevee
    for k,v in [('taa_samples',4),('taa_render_samples',PREVIEW_SAMPLES),('use_raytracing',False),
                ('volumetric_tile_size','8'),('volumetric_samples',20),('use_volumetric_shadows',False),
                ('shadow_ray_count',1),('shadow_step_count',3),('shadow_resolution_scale',.5),('shadow_pool_size','128'),
                ('use_volume_custom_range',True),('volumetric_start',.45),('volumetric_end',62.0)]:
        if hasattr(ee,k):
            setattr(ee,k,v)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .28
    world = bpy.data.worlds.new('Inky midnight')
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value = rgba(WORLD_BLUE)
    bg.inputs[1].default_value = .61
    scene.timeline_markers.new('Street',frame=FIRST)
    scene.timeline_markers.new('Hoshino',frame=LAST)


def build():
    configure()
    camera_and_actress()
    music_shop()
    buildings()
    ground()
    streetlights()
    weather()
    light('Blue skylight',(-2,2.5,8.7),'779bff',611,10.5,(-1,3.39,0),False,12.31)
    light('Shop threshold',(.6,2.57,1.33),'ff723a',32,.64)
    light('Arcade rim',(-3.18,9.65,5.4),'458bff',466,5.86,(-1,11,1.24))
    compositor()
    scene.frame_set(LAST)
    # Open straight into the intended framing. Solid material colours keep playback light.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.region_3d.view_perspective = 'CAMERA'
                space.region_3d.view_camera_zoom = 12
                space.shading.type = 'SOLID'
                space.shading.color_type = 'MATERIAL'
                space.shading.light = 'FLAT'
                space.overlay.show_overlays = False
                space.clip_end = 180
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(PROJECT),relative_remap=False,compress=True)
    print('Saved',PROJECT,' / objects:',len(scene.objects),
          ' / faces:',sum(len(o.data.polygons) for o in scene.objects if o.type=='MESH'),flush=True)


if __name__ == '__main__':
    build()

