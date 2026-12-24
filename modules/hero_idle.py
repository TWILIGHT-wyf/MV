"""CX-005. Keep pixel art on the camera plane, contact on the horizontal pavement."""
import bpy
from math import sin, pi
from random import Random

SECTION = '11   Hero / grounded idle'
UNIT = 1.73 / 86
GROUND = .14
SOLE_CLEARANCE = .0008
# Original left shin, extended by four rows before the shoe.
INSERT_ROWS = (70, 71, 73, 74)
BREATH = [(1,0),(12,.36),(23,1),(28,1),(43,.32),(56,0),
          (65,.12),(81,.93),(86,1),(103,.34),(116,0),(120,0)]
WIND = [(1,0),(12,.25),(22,.07),(36,.98),(46,.46),(53,.65),
        (69,.06),(82,.38),(91,.14),(102,.93),(111,.37),(120,.12)]


def aligned_rows(kit):
    rows, palette = kit.draw_hero()
    left = [row[:22] for row in rows]
    left[75:75] = [left[j] for j in INSERT_ROWS]
    return [left[j]+row[22:] for j,row in enumerate(rows)], palette


def paint(kit, color, side):
    # Palette emission keeps the face readable. Two virtual planes catch the
    # real shop and street lights without smoothing the hand-drawn contours.
    m,tree,out = kit.mat_tree('Idle / '+color+' / '+str(side))
    m.diffuse_color = kit.rgba(color)
    emission = kit.node(tree,'ShaderNodeEmission',-230,180)
    emission.inputs[0].default_value = kit.rgba(color)
    emission.inputs[1].default_value = .93 if side else 1.01
    diffuse = kit.node(tree,'ShaderNodeBsdfDiffuse',-230,-40)
    base = kit.linear(color)
    diffuse.inputs[0].default_value = tuple(.38*v+.022 for v in base)+(1,)
    normal = kit.node(tree,'ShaderNodeCombineXYZ',-440,-60)
    for socket,component in zip(normal.inputs,(side*.84,.25 if side else -.72,.48 if side else .66)):
        socket.default_value = component
    tree.links.new(normal.outputs[0],diffuse.inputs['Normal'])
    add = kit.node(tree,'ShaderNodeAddShader',120,60)
    for i,n in enumerate((emission,diffuse)):
        tree.links.new(n.outputs[0],add.inputs[i])
    tree.links.new(add.outputs[0],out.inputs[0])
    return m


def idle(kit, pivot, blink):
    rows, palette = aligned_rows(kit)
    batch = kit.Batch()
    inks = {}
    for j,row in enumerate(rows):
        for a,b,key in kit.runs(row):
            side = -1 if a+b < 33 else (1 if a+b > 49 else 0)
            if (key,side) not in inks:
                inks[key,side] = paint(kit,palette[key],side)
            batch.card((a+b-42)*UNIT/2,0,(85.5-j)*UNIT,(b-a)*UNIT,UNIT,inks[key,side])
    actor = batch.finish('01   Idle / sprite',SECTION)
    actor.parent = pivot
    actor.rotation_euler.x = -pi/2
    actor.visible_shadow = False
    actor.shape_key_add(name='Basis')
    breath = actor.shape_key_add(name='Breath')
    breeze = actor.shape_key_add(name='Hair and lapel')
    for v in actor.data.vertices:
        x,_,z = v.co
        row = round(86-z/UNIT)
        col = round(21+x/UNIT)
        # Interpolate only across the jacket. All vertices below it stay fixed.
        rise = min(1,max(0,(49-row)/20))
        breath.data[v.index].co.z += UNIT*rise
        sway = 0
        if 8 < row < 29:
            sway = -(1.35 if col<=17 else .85 if col>=29 else 0)*sin(pi*(row-8)/21)**2
        if 29 <= row <= 44 and 19<=col<=26:
            sway = -.85*sin(pi*(row-29)/15)**2
        breeze.data[v.index].co.x += UNIT*sway
    for key,keys in ((breath,BREATH),(breeze,WIND)):
        for frame,value in keys:
            key.value = value
            key.keyframe_insert('value',frame=frame)
    # Same motion curve for the eyelids. Keep the original three-frame blink.
    blink.parent = actor
    for frame,value in BREATH:
        blink.location.z = UNIT*value
        blink.keyframe_insert('location',index=2,frame=frame)
    return actor


def shadows(kit, scene, pivot):
    root = kit.add_object('Ground / camera yaw only',None,SECTION)
    root.location.z = GROUND
    follow = root.constraints.new('COPY_LOCATION')
    follow.target = pivot
    follow.use_z = False
    yaw = root.constraints.new('COPY_ROTATION')
    yaw.target = scene.camera
    yaw.use_x = yaw.use_y = False
    yaw.euler_order = 'XYZ'
    contacts = [scene.objects['Contact '+str(i)] for i in range(1,5)]
    # Local shoe spans are [-10,1] and [3,17] sprite pixels.
    poses = [(0,.016,.48,.18,0),(-4.5*UNIT,0,.202,.105,0),
             (10*UNIT,0,.244,.115,0),(-.2,-.21,.735,.26,.71)]
    for i,(ob,(x,y,w,d,a)) in enumerate(zip(contacts,poses)):
        ob.parent = root
        ob.location = (x,y,.0002+i*.00012)
        ob.scale = (w,d,1)
        ob.rotation_euler.z = a
    # Dark, interrupted vertical reflections confined to the wet paving.
    b = kit.Batch()
    rng = Random(65)
    tones = []
    for i in range(6):
        m,t,out = kit.mat_tree('Wet shoe / '+str(i))
        tr = kit.node(t,'ShaderNodeBsdfTransparent',110,0)
        strength = .55+i*.081
        tr.inputs[0].default_value = (strength,strength,min(1,strength+.03),1)
        t.links.new(tr.outputs[0],out.inputs[0])
        m.surface_render_method = 'BLENDED'
        tones.append(m)
    rows,_ = aligned_rows(kit)
    for i in range(42):
        y = -.035-i*.038
        for row,x0,x1 in ((rows[85-i//2],0,22),(rows[85-i//2],22,42)):
            pixels = [k for k in range(x0,x1) if row[k]!='.']
            if not pixels or rng.random()<i*.009:
                continue
            dx = rng.uniform(-.001,.001)*i
            a = (pixels[0]-21)*UNIT+dx
            c = (pixels[-1]-20)*UNIT+dx
            depth = rng.uniform(.014,.036)
            b.face([(a,y-depth,.001),(c,y-depth,.001),(c,y,.001),(a,y,.001)],
                   tones[min(5,i//8+rng.randrange(2))])
    reflection = b.finish('Broken shoe reflections',SECTION)
    reflection.parent = root
    reflection.visible_shadow = False
    reflection.display_type = 'WIRE'


def apply(kit,scene):
    old = next(o for o in scene.objects if 'Waiting at midnight' in o.name)
    pivot = old.parent
    blink = next(o for o in old.children if 'Blink' in o.name)
    pivot.location.z = GROUND+SOLE_CLEARANCE
    idle(kit,pivot,blink)
    old.hide_render = old.hide_viewport = True
    shadows(kit,scene,pivot)
