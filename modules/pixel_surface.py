"""CX-007. Reference tiles and Blender adapter for indexed material samples."""
from random import Random
import bpy

DENSITY = {'near': 64, 'middle': 32, 'far': 16}
# From mortar/shadow to glint. LIGHT controls the wet highlight per index.
PALETTES = {
    'metal': ('101426','192338','293952','485572','775145','be9870'),
    'slate': ('131927','21283e','2e344b','383f56','474d62','606680'),
    'wine': ('280f1c','411422','581d27','702630','87313a','aa4e45'),
    'amber': ('683618','90471a','af6221','c77929','d88b39','eda550'),
    'wood': ('180f19','301523','421e27','542731','672f32','894235'),
}
BLEND = {'metal': .58, 'slate': .86, 'wine': .71, 'wood': .71, 'amber': .47}
LIGHT = (.23,.60,.85,1.03,1.17,1.38)
ORIGIN = (-1.081,-6.1)
PITCH = (.609,.407)


def sample(kind, *, seed=1998):
    """Return rectangular rows of palette indices, bottom row first."""
    rng = Random(seed)
    if kind=='slate':
        w,h,nx,ny = 39,26,5,6
    elif kind=='wine':
        w,h,nx,ny = 22,9,6,12
    elif kind in ('wood','amber'):
        w,h,nx,ny = 10,64,8,2
    else:
        raise ValueError(kind)
    width,height = w*nx,h*ny
    cells = [[0]*width for _ in range(height)]
    for j in range(ny):
        for i in range(nx):
            sx = i*w + (w//2 if kind=='wine' and j%2 else 0)
            sy = j*h
            base = rng.choice((2,2,3,3,3,3,4))
            def paint(x,y,value):
                cells[sy+y][(sx+x)%width] = max(0,min(5,value))
            for y in range(h):
                for x in range(w):
                    v = base
                    if kind in ('wood','amber'):
                        if x==0:
                            v = 1
                        elif x==1:
                            v = min(4,base+1)
                    elif x==0 or y==0:
                        v = 0
                    elif x==1 or y==h-1:
                        v = min(5,base+1)
                    elif x==w-1 or y==1:
                        v = max(1,base-1)
                    paint(x,y,v)
            for _ in range(w*h//23):
                x,y = rng.randrange(1,w),rng.randrange(1,h)
                grain = kind in ('wood','amber')
                dx,dy = (1,rng.randrange(2,15)) if grain else (rng.randrange(2,7),rng.randrange(1,3))
                v = base+rng.choice((-1,-1,1))
                for a in range(x,min(w,x+dx)):
                    for b in range(y,min(h,y+dy)):
                        paint(a,b,v)
    return cells


def packed_tile(kind,rows):
    palette = PALETTES[kind]
    h,w = len(rows),len(rows[0])
    if not w or any(len(row)!=w for row in rows):
        raise ValueError('Tile must be rectangular')
    if any(type(v)!=int or not 0<=v<len(palette) for row in rows for v in row):
        raise ValueError('Invalid palette index')
    img = bpy.data.images.new('CX007 / '+kind,width=w,height=h,alpha=True)
    img.alpha_mode = 'CHANNEL_PACKED'
    img.colorspace_settings.name = 'sRGB'
    colors = [tuple(c/255 for c in bytes.fromhex(hexcode))+(LIGHT[i]/1.5,)
              for i,hexcode in enumerate(palette)]
    img.pixels.foreach_set([c for row in rows for v in row for c in colors[v]])
    img.update()
    img.pack()
    return img


def attach(material,img,kind,density):
    t = material.node_tree
    def add(node_type,x,y):
        n=t.nodes.new(node_type)
        n.location=(x,y)
        return n
    link=t.links.new
    bsdf=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    base=bsdf.inputs['Base Color'].default_value[:]
    uv=add('ShaderNodeTexCoord',-1510,1060)
    mapping=add('ShaderNodeMapping',-1280,1060)
    link(uv.outputs['Object'],mapping.inputs['Vector'])
    tex=add('ShaderNodeTexImage',-1000,1060)
    tex.image,tex.interpolation,tex.extension=img,'Closest','REPEAT'
    if kind=='slate':
        # Snap 39 x 26 texels to the actual 609 x 407 mm slab grid.
        sx,sy=39/(img.size[0]*PITCH[0]),26/(img.size[1]*PITCH[1])
        mapping.inputs['Scale'].default_value=(sx,sy,1)
        mapping.inputs['Location'].default_value=(-ORIGIN[0]*sx,-ORIGIN[1]*sy,0)
    else:
        tex.projection='BOX'
        mapping.inputs['Scale'].default_value=(density/img.size[0],density/img.size[0],density/img.size[1])
    link(mapping.outputs[0],tex.inputs[0])
    mix=add('ShaderNodeMixRGB',-623,1040)
    mix.inputs[0].default_value=BLEND[kind]
    mix.inputs[1].default_value=base
    link(tex.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bsdf.inputs['Base Color'])
    emission=bsdf.inputs['Emission Color']
    if kind=='slate':
        old=emission.links[0].from_socket
        gain=add('ShaderNodeMath',-629,774)
        gain.operation='MULTIPLY'
        gain.inputs[1].default_value=1.5
        link(tex.outputs['Alpha'],gain.inputs[0])
        tint=add('ShaderNodeVectorMath',40,750)
        tint.operation='SCALE'
        link(old,tint.inputs[0])
        link(gain.outputs[0],tint.inputs['Scale'])
        link(tint.outputs[0],emission)
    else:
        link(mix.outputs[0],emission)


def apply(scene, *, pattern=sample, metal=False):
    # Only edit copied slots, leaving shared paints and all hero inks alone.
    specs = [
        ('rain joints','granite','slate','near'),
        ('shopfront','601e2a','wine','near'),
        ('shopfront','48232a','wood','near'),
        ('shopfront','bc7022','amber','near'),
        ('upper storeys','49303e','wine','middle'),
    ]
    if metal:
        specs.append(('Rain rail / foreground','192336','metal','near'))
    images = {k:packed_tile(k,pattern(k)) for k in dict.fromkeys(row[2] for row in specs)}
    for match,suffix,kind,band in specs:
        obj=next(o for o in scene.objects if match in o.name)
        slot=next(s for s in obj.material_slots if s.material.name.endswith(suffix))
        mat=slot.material.copy()
        mat.name='CX007 / '+suffix
        attach(mat,images[kind],kind,DENSITY[band])
        slot.material=mat
