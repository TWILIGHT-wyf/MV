"""CX-006 lighting pass. All changes live in the derived scene."""
import bpy
from math import radians

EXPOSURE = .04
# Left red guitar, centre, right. Watts and warm light colours.
BAYS = ((32,'ffcb71'), (12,'ffac56'), (8,'ff9550'))
SIGN_GAIN = .68
STREET_GAINS = {'Neon bounce':.68, 'Tail lamps':.56, 'Blue skylight':.81,
                'Mercury':.76, 'Window  ': .69, 'Valance  ': .74}
KEY_WATTS = 19


def apply(scene,kit):
    scene.view_settings.exposure = EXPOSURE
    lights = [o for o in scene.objects if o.type=='LIGHT']
    for i,(power,color) in enumerate(BAYS,1):
        lamp = next(o for o in lights if o.name.startswith(f'Display {i} '))
        lamp.data.energy = power
        lamp.data.color = kit.linear(color)
        lamp.data.size = .44 if i==1 else .32
    for lamp in lights:
        for name,gain in STREET_GAINS.items():
            if lamp.name.startswith(name):
                lamp.data.energy *= gain
                break
    # Work on the copied scene only. Deduplicate materials used across signs.
    signs = [o for o in scene.objects if '/   neon' in o.name]
    if len(signs) != 10:
        raise ValueError('Cannot find blade signs in this stage')
    for mat in {m for obj in signs for m in obj.data.materials}:
        for n in mat.node_tree.nodes:
            if n.type=='EMISSION':
                n.inputs['Strength'].default_value *= SIGN_GAIN
    for mat in bpy.data.materials:
        if mat.name.startswith('Rain • '):
            for n in mat.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED':
                    n.inputs['Emission Strength'].default_value *= .76
    # The front of the red guitar should read independently of the bright back wall.
    key = kit.light('CX006 / cherry finish',kit.local_shop(.55,-.45,1.56),
                    'ffda92',9,.46,kit.local_shop(.84,.24,.91))
    key.data.spread = radians(61)
    bounce = kit.light('CX006 / window on cheek',(1.05,.37,1.88),
                       'ffcf99',KEY_WATTS,.87,(0,0,1.48))
    bounce.data.spread = radians(78)
    kit.light('CX006 / cool shoulder',(-1.23,.51,2.13),
              '80c6ff',14,1.05,(0,0,1.24))
