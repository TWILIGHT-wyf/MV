"""The pit. Eight cheering cycles staggered across tiered rows in world space."""
from math import pi, sin, cos
from random import Random
from modules.arena_players import Cel, save_sheet, CACHE
from modules.acting_phrases import ATTACKS

INKS=dict(zip('0123456789abcdef', '''
0d0d24 171632 242448 28214f 2a395c 42537b 548ab2 8ed6ec
241b35 402343 692d4d 8d4a60 f68875 ffc68b de466a 48dadd
'''.split(),strict=True))


def cheer(role, phase):
    g=Cel()
    a=phase*pi/4
    sway=round(4*sin(a))
    up=round((2 if role in (0,2,7) else 4)*cos(2*a))
    h=66+up
    x=sway
    warm=role in (2,4,5,7)
    rim='b' if warm else '5'
    face='9' if warm else '4'
    hair='1' if role%3 else '0'
    body='2' if role%2 else '8'
    # A thrown fist, a pair of clapping hands, pointing and rock gestures.
    def arm(sign,style):
        side=sign*19
        base=(x+side,h-24)
        if style=='clap':
            elbow=(x+sign*(21+round(4*sin(a))),h+6)
            wrist=(x+sign*round(4+10*(1-cos(2*a))),h+31)
        else:
            bend=round(sin(a+sign)*9)
            elbow=(x+sign*31+bend,h+3+round(4*cos(2*a)))
            wrist=(x+side+sign*6+round(14*sin(a)),h+30+round(10*cos(2*a)))
        wx,wy=wrist
        g.line(rim,base,elbow,wrist,width=11)
        g.line('1',(base[0]+1,base[1]),(elbow[0]+1,elbow[1]),(wx+1,wy),width=9)
        g.line(body,(wx-1,wy-2),(elbow[0]-1,elbow[1]),width=3)
        g.line('0',base,elbow,width=11)
        g.disc(rim,wx,wy+4,6,7)
        g.disc('1',wx+1,wy+3,5,7)
        if style=='clap':
            g.line(rim,(wx,wy+1),(wx-sign*4,wy+15),width=5)
            g.line('2',(wx,wy+1),(wx-sign*4,wy+13),width=3)
        if style in ('point','horns'):
            g.line(rim,(wx-3,wy+5),(wx-6,wy+18),width=3)
            g.line('2',(wx-2,wy+5),(wx-5,wy+17),width=3)
        if style=='horns':
            g.line('a',(wx+4,wy+4),(wx+7,wy+15),width=3)
            g.line('1',(wx+3,wy+4),(wx+6,wy+14),width=3)
        g.line('c' if warm else '6',(wx-4,wy+7),(wx-2,wy+10),(wx+2,wy+10))
        if role in (1,3,6):
            g.line('e' if sign<0 else 'f',(wx-4,wy-2),(wx+4,wy-3),width=3)
    for sign,style in ((-1,('','fist','','clap','point','','horns','')[role]),
                       (1,('','','horns','clap','','fist','point','')[role])):
        if style:
            arm(sign,style)
    g.shape('0',(x-32,1),(x-28,h-31),(x-23,h-21),(x-7,h-16),
            (x+7,h-16),(x+25,h-23),(x+31,h-35),(x+33,1))
    g.shape(body,(x-31,1),(x-25,h-27),(x-15,h-21),(x+10,h-17),
            (x+20,h-27),(x-11,h-29),(x-18,1))
    g.line(rim,(x-28,h-31),(x-23,h-21),(x-9,h-17))
    g.line('a',(x+8,h-17),(x+24,h-23),(x+28,h-34))
    g.line('1',(x-16,h-20),(x,h-29),(x+17,h-21),width=5)
    g.disc(face,x,h-13,8,9)
    g.disc(rim,x,h,12,15)
    g.disc(hair,x+1,h-2,12,15)
    g.disc(hair,x+2,h-1,10,13)
    g.line('a' if warm else '4',(x+3,h+14),(x+10,h+9),(x+12,h+2))
    g.line('c' if warm else '6',(x-10,h+8),(x-6,h+13),(x-1,h+15))
    if role in (1,4,7):
        g.shape(hair,(x-11,h+4),(x+9,h+7),(x+14,h-22),(x+16,h-30),
                (x+6,h-25),(x+8,h-35),(x-7,h-30),(x-13,h-22),(x-16,h-24))
        g.line(rim,(x-11,h+6),(x-13,h-12),(x-16,h-24))
    elif role in (2,6):
        g.shape('1',(x-12,h+5),(x-15,h+12),(x-7,h+10),(x-10,h+17),(x,h+13),
                (x+3,h+19),(x+7,h+13),(x+13,h+15),(x+9,h+5))
        g.line(rim,(x-15,h+12),(x-7,h+10),(x-10,h+17),(x,h+13))
    else:
        g.line('2',(x-7,h+6),(x-1,h+9),(x+4,h+9))
    return g.rows


def build(s):
    import bpy
    from modules.sprite_player import make_plane
    from modules.acting_common import key
    from modules.acting_direction import stepped
    CACHE.mkdir(parents=True,exist_ok=True)
    path=save_sheet(CACHE/'pit.png',[cheer(r,p) for r in range(8) for p in range(8)],INKS)
    image=bpy.data.images.load(str(path),check_existing=False)
    image.pack()
    image.filepath='//../../../renders/cut03/players/pit.png'
    group=bpy.data.collections.new('10 / Audience')
    s.collection.children.link(group)
    rng=Random(199809)
    # Each row is one draw, with varied widths, hair, clothes, hand signs
    # and a different phase per person. UV wraps horizontally over eight poses.
    hits=[f for f in ATTACKS['Midnight'] if f>=48]+[477]
    for j in range(8):
        ob=make_plane(s,None,image,(0,0),1)
        s.collection.objects.unlink(ob)
        group.objects.link(ob)
        ob.name=f'Cheering / tier {j+1}'
        vertices,uvs,faces=[],[],[]
        for i in range(-14,15):
            x=.43*i+rng.uniform(-.09,.09)+.20*(j%2)
            y=-1.64-j*.47+rng.uniform(-.07,.07)
            # Keep the central sightline to the guitarist clear.
            u=rng.uniform(.0088,.0103)
            z=-.165+.04*j+rng.uniform(-.16,.09)-u*80
            center=abs(x)<.67 or (j%2==1 and rng.random()<.51)
            role=rng.choice((0,7,0,5)) if center else rng.randrange(8)
            phase=rng.randrange(8)
            start=len(vertices)
            mirror=rng.choice((-1,1))
            for a,b in [(0,0),(1,0),(1,1),(0,1)]:
                vertices.append((x+(a-.5)*u*160,y,b*160*u+z))
                uvs.append(((phase+(a if mirror>0 else 1-a))/8,(7-role+b)/8))
            faces.append(tuple(start+n for n in range(4)))
        mesh=ob.data
        mesh.clear_geometry()
        mesh.from_pydata(vertices,[],faces)
        uv=mesh.uv_layers.new()
        for loop,xy in zip(uv.data,uvs,strict=True):
            loop.uv=xy
        mesh.update()
        ob['audience_count']=len(faces)
        tree=ob.active_material.node_tree
        tex=next(n for n in tree.nodes if n.type=='TEX_IMAGE')
        tex.extension='REPEAT'
        transform=tree.nodes.new('ShaderNodeVectorMath')
        transform.operation='ADD'
        tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['UV'],transform.inputs[0])
        tree.links.new(transform.outputs[0],tex.inputs[0])
        em=next(n for n in tree.nodes if n.type=='EMISSION')
        em.inputs[1].default_value=1.50-.148*j
        for i,(start,end) in enumerate(zip(hits,hits[1:])):
            for k in (0,1,2):
                f=start+round((end-start)*k/3)+j%3
                key(transform.inputs[1],f,default_value=(((3*i+k)%8)/8,0,0))
            lift=.04+.09*(i%4==0)+.095*(225<=start<=250 or 420<=start<=454)
            key(ob,start+j%4,location=(.025*sin(.64*i+j),0,lift))
            key(ob,start+j%4+max(2,(end-start)//2),location=(.022*sin(.6*i+j),0,-.02))
        stepped(tree)
    return group
