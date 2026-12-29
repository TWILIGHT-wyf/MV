"""Scene 10. The red lamp becomes a city moon. Work only on copies of the V2 shots."""
import json
from math import cos,sin,pi
from random import Random

import bpy
from modules import acting_detail as d, acting_direction as camera
from modules.acting_common import Batch, SHOTS, UNIT, kit, key, lit, save, actor, light
from modules.sprite_player import build_player

DEST=SHOTS/'cut01'
CACHE=kit.ROOT/'renders/cut01'
LENGTH=472
TAIL=76
SEC='10  /  Midnight skyline'


def start(source,name,count):
    bpy.ops.wm.open_mainfile(filepath=str(camera.V2/(source+'.blend')))
    s=kit.scene=bpy.context.scene
    kit.groups.clear()
    kit.materials.clear()
    s.name=name
    s.frame_start,s.frame_end=1,count
    s.frame_set(1)
    s.timeline_markers.clear()
    s.camera.animation_data_clear()
    s.camera.data.animation_data_clear()
    s.camera.data.dof.focus_object=None
    s.render.filepath='//../../../renders/cut01/'+name+'/f'
    s.eevee.taa_render_samples=4
    s.eevee.volumetric_samples=14
    s.eevee.volumetric_tile_size='8'
    return s


def switch(ob,f,on):
    key(ob,f,hide_render=not on,hide_viewport=not on)


def pulse(socket,levels):
    socket.id_data.animation_data_clear()
    for f,v in levels:
        key(socket,f,default_value=v)


def mask(rows):
    # A faceless, anonymous guitarist in a long coat. Keep only a few rim lights.
    g=[['0' if c!='.' else '.' for c in row] for row in rows]
    d.b.grid=g
    d.P('0',-12,54,12,53,19,84,9,78,4,73,-3,83,-7,77,-21,86,-15,68)
    for y in range(1,140):
        for x in range(1,94):
            if g[y][x]=='0':
                if g[y-1][x]=='.' or g[y][x-1]=='.':
                    g[y][x]='r'
                elif g[y][x+1]=='.':
                    g[y][x]='3'
    for j in range(50,91):
        for x,c in enumerate(rows[j]):
            if c in 'lotw' and g[j][x]!='.':
                g[j][x]='s' if c=='o' and (j+x)%3==0 else '4'
    return [row[::-1] for row in g]


def draw_clips():
    CACHE.mkdir(parents=True,exist_ok=True)
    meta=json.loads((d.ART/'b3/hero.json').read_text(encoding='utf8'))
    meta['clips']={}
    # Existing V2 playing poses. Hold long enough for the distant silhouette
    # to answer the foreground movement before both line up at centre.
    keys=[(1,226),(12,220),(24,214),(33,206),(48,196),(56,194),(76,208),
          (88,210),(98,220),(106,222),(116,214),(127,206),(140,210),
          (149,218),(163,194),(175,202),(185,206),(192,208),(207,216),
          (221,222),(232,220),(243,206),(250,206),(264,218),(278,196),
          (291,208),(300,212),(307,218),(322,222),(336,206),(350,208),
          (365,220),(379,222),(393,208),(415,210),(424,214),(436,222),
          (451,210),(463,206),(472,206)]
    for role in ('lead','shadow'):
        clip=[]
        for f in range(1,LENGTH,2):
            j=f if role=='lead' else max(1,f-10)
            src=2*round(d.value(j,keys)/2)
            name=f'{role}_{src}.png'
            if not any(rec['file']==name for rec in clip):
                g=d.drive(src,'leather')
                d.b.png(CACHE/name, mask(g) if role=='shadow' else g)
            if not clip or name!=clip[-1]['file']:
                clip.append(dict(file=name,frames=0))
            clip[-1]['frames']+=2
        meta['clips'][role+'_3qR']=clip
    out=CACHE/'act.json'
    out.write_text(json.dumps(meta,indent=2),encoding='utf8')
    return out


def skyline():
    """Three staggered layers of windows with an annular disc behind them."""
    rng=Random(20620)
    back=Batch()
    # Sky gradient in broad screen-print bands, from the horizon upwards.
    for i,color in enumerate(('37172e','651d42','972441','b2394a','762648',
                              '492243','321d40','231c3d','191937','101433','0d112a','090f23')):
        back.card(0,13,-.55+i*.62,48,.625,lit(color,1.26))
    back.card(0,13.2,2,56,26,lit('090f23',1))
    for j in range(165):
        x,z=rng.uniform(-15,15),rng.uniform(2.5,9)
        k=rng.choice((.012,.017,.029))
        back.card(x,12.6,z,k,k,lit('f8cef0',2))
    back.finish('Horizon / ink bands',SEC)
    for k,(depth,high,pale,deep) in enumerate(((10.1,3.6,'47223e','2d1b36'),
                                               (7.3,2.4,'202039','17152f'),
                                               (4.3,1.56,'13132b','090f20'))):
        b=Batch()
        lamp=[lit(c,w) for c,w in [('ed6e53',2),('ffc075',2.5),('6692ba',1.4),('483754',1)]]
        x=-16
        while x<16:
            w=rng.uniform(.55,1.35)
            h=high*rng.uniform(.42,1.21)*min(1,.32+abs(x)*.23)
            m=lit(rng.choice((pale,deep)),1)
            y=depth+rng.uniform(-.22,.22)
            b.box(x,y,h/2,w,.41,h,m)
            b.box(x-.1,y,h+.052,w*.5,.35,.11,m)
            if rng.random()<.31:
                b.box(x,y,h+.29,.022,.03,.58,m)
                b.card(x,y-.05,h+.59,.042,.052,lit('ff3a37',5))
            z=h-.114
            base=rng.choice(lamp[:3])
            while z>.02:
                for i in range(int(w/.125)-1):
                    if rng.random()<.55:
                        continue
                    b.card(x-w/2+.12+i*.125,y-.209,z,.067,.046,
                           base if rng.random()>.48 else lamp[3])
                z-=.143
            x+=w+.04
        b.finish(f'City / plane {k+1}',SEC)
    b=Batch()
    for i in range(64):
        a=i*pi/64
        h=2*cos(a)
        r=2*sin(a)
        if i:
            hue=('ffc278','ff9c55','ff7746','fe4c41','e0324e','bd264b')[min(5,i//11)]
            b.card(0,0,h,2*r,.103 if i<30 else .084,lit(hue,2.8))
    b.finish('Afterglow / sun',SEC,(0,11.3,3.15))
    for i,(radius,hue) in enumerate(((2.23,'ffb06d'),(2.31,'ff6249'),(2.74,'fd484f'))):
        b=Batch()
        for j in range(160):
            if i==2 and j%5 in (0,1):
                continue
            a=j*pi/80
            b.rod((radius*cos(a),0,radius*sin(a)),
                  (radius*cos(a+pi/80),0,radius*sin(a+pi/80)),.012 if i else .02,lit(hue,3),4)
        ring=b.finish(f'Grooves / {i}',SEC,(0,11.1,3.15))
        for f in range(1,LENGTH+1,6):
            r=1+.022*sin(f*.22+i)+.022*i*sin(f*.075)
            key(ring,f,scale=(r,1,r),rotation_euler=(0,(i+1)*f*.002,0))
    b=Batch()
    # Glints on dark horizontal planes. Broken colour bands echo the wet street.
    for j in range(880):
        x,y=rng.uniform(-6,6),rng.uniform(-3.3,4.1)
        if abs(x)<.52 and -.5<y<.5:
            continue
        if abs(x)<.7+.23*cos(y*5):
            color=rng.choice(('ed7051','fc944f','e63345','73314e'))
        elif x<0:
            color=rng.choice(('2f557d','5998ac','224074','232345'))
        else:
            color=rng.choice(('96324e','89213b','312140','471f46'))
        b.box(x,y,.002+rng.random()*.001,rng.uniform(.045,.33),.016,.0006,lit(color,1.2))
    b.finish('Water / reflected lights',SEC)
    b=Batch()
    b.box(0,2,-.07,27,22,.13,lit('100f22',1))
    b.finish('Water / horizon',SEC)


def phantoms(s,manifest,root):
    # Billboard with a delayed counter-pose, followed by brief coloured
    # afterimages. All use packed RGBA cels, without dependencies on playback.
    for label,delay,color in [('shadow',0,None),('lead',-1,'f22953'),('lead',1,'298dd8')]:
        pivot,planes=build_player(s,manifest,[(1,label,'3qR',False)])
        pivot.name='Traveller in the smoke' if not delay else 'Trace / '+color
        if not delay:
            positions=[(1,4,1.19,1.39),(47,4,1.19,1.39),(48,2.12,1.19,1.39),(70,1.33,1.19,1.39),
                       (98,1.06,1.21,1.49),(149,.91,1.21,1.39),(192,.76,1.08,1.31),
                       (243,.21,.78,1.22),(264,.03,.62,1.16),(278,0,.32,1.07),
                       (300,-.22,.8,1.15),(336,-1.02,1.13,1.42),(365,-1.1,1.08,1.4),
                       (393,-.45,.75,1.25),(415,0,.28,1.06),(422,0,.31,.001)]
        else:
            positions=[(1,0,.13,.001),(97,0,.13,.001),(98,delay*.24,.13,1),
                       (115,delay*.035,.13,1),(127,0,.13,.001),(219,0,.13,.001),
                       (221,delay*.43,.13,1),(245,delay*.24,.13,1),(264,delay*.032,.13,1),
                       (278,0,.13,.001),(320,0,.13,.001),(322,delay*.21,.16,1),
                       (336,delay*.56,.16,1),(357,delay*.18,.16,1),(365,0,.13,.001)]
        for f,x,y,size in positions:
            key(pivot,f,location=(x,y,.002),scale=(size,)*3)
        for ob in planes.values():
            nt=ob.active_material.node_tree
            em=next(n for n in nt.nodes if n.type=='EMISSION')
            if delay:
                socket=em.inputs[0]
                nt.links.remove(socket.links[0])
                socket.default_value=kit.rgba(color)
                em.inputs[1].default_value=.78
            else:
                em.inputs[1].default_value=1.28
    root.location=(0,0,.004)


def stage():
    s=start('Drive','Midnight',LENGTH)
    root=next(o.parent for o in s.objects if o.get('B3'))
    for ob in list(s.objects):
        if ob.get('B3'):
            bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.name.startswith(('Lamps & truss','Vocal boom','Mic cable','Stack','Marshall')) or (
                ob.parent and ob.parent.name.startswith('Pedal under toe')):
            switch(ob,1,True)
            switch(ob,48,False)
    bpy.data.orphans_purge(do_recursive=True)
    root.animation_data_clear()
    manifest=draw_clips()
    root,planes=actor(s,[(1,'lead','3qR',False)],1.78,root,(1.09,.86,1.13),manifest)
    skyline()
    for ob in kit.groups[SEC].objects:
        switch(ob,1,False)
        switch(ob,48,True)
    phantoms(s,manifest,root)
    for name,dx in [('Sole shadow',-31.5),('Sole shadow.001',21)]:
        ob=s.objects[name]
        ob.animation_data_clear()
        ob.parent=root
        ob.location=(dx*UNIT,0,-.0025)
    # Keep the two rigs physically separate. The revolving gels and haze stay
    # in the foreground as the flat wall of the club disappears.
    for i,ob in enumerate(o for o in s.objects if o.name.startswith('Ribbon')):
        for f in range(48,LENGTH+20,18):
            a=f*.048+i*1.19
            key(ob,f,rotation_euler=(.8+.16*cos(a),.18*sin(a),.96*sin(a)))
            key(ob.data,f,energy=135+78*(1+sin(a)))
    dust=s.objects['Motes']
    dust.animation_data_clear()
    for f,x,z in [(1,0,0),(472,1.6,2.3)]:
        key(dust,f,location=(x,0,z))
    fog=next(n for n in s.objects['Smoke'].active_material.node_tree.nodes if n.type=='PRINCIPLED_VOLUME')
    pulse(fog.inputs['Density'],[(1,.079),(32,.123),(47,.23),(56,.09),(127,.045),
                                 (215,.09),(276,.043),(336,.076),(415,.059),(472,.112)])
    gel=light('Rose through haze',(0,1.23,1.35),'ff4238',0,.61)
    for f,e in [(1,0),(33,17),(47,186),(55,12),(127,6),(243,23),(278,42),(315,11),(415,18),(472,3)]:
        key(gel.data,f,energy=e)
    tree=s.compositor_effects[0].node_group
    tree.animation_data_clear()
    fx=next(n for n in tree.nodes if n.type=='LENSDIST')
    for f,k in [(1,.017),(33,.045),(47,.152),(54,.02),(98,.074),(114,.014),(211,.008),
                (221,.078),(241,.014),(278,.116),(300,.02),(336,.071),(365,.017),(436,.008),(472,0)]:
        key(fx.inputs['Dispersion'],f,default_value=k)
        key(fx.inputs['Distortion'],f,default_value=-.2*k)
    camera.emissive_keys(planes,[(1,1.79),(42,1.25),(47,3.6),(52,1.67),(127,1.34),
                                  (214,1.47),(278,2.91),(299,1.74),(336,2.33),(379,1.65),
                                  (415,1.99),(451,1.36),(472,1.12)])
    camera.blocking(s,[
        ('01:02.16   /   Red room',[
            (1,(.034,0,.88),5.49,0,2,49,1.94,0,(0,0,.004)),
            (31,(.06,0,1.12),3.32,0,1,49,1.8,0,(0,0,.004)),
            (47,(.094,0,1.27),2.61,0,1,49,1.65,0,(0,0,.004))]),
        ('The wall falls away',[
            (48,(.024,0,1.203),2.69,0,1,49,1.74,0,(0,0,.004)),
            (76,(.104,0,1.087),4.35,-4,1,49,2.25,0,(0,0,.004)),
            (126,(.22,0,1.068),5.8,-6,1,49,2.65,0,(1,1.2,1))]),
        ('The other player',[
            (127,(1.09,1,1.74),4.28,7,0,54,1.35,0,(.95,1.2,1.35)),
            (162,(.92,1,1.69),4.12,4,0,54,1.35,0,(.92,1.2,1.35))]),
        ('Two headstocks',[
            (163,(.156,0,.91),2.14,3,1,51,2.62,0,(0,0,.41)),
            (191,(.175,0,1.06),2.44,0,1,51,2.8,0,(0,0,.41))]),
        ('Into phase',[
            (192,(.19,0,1.021),5.86,-4,0,47,2.85),
            (243,(.04,0,.987),5.37,0,0,47,2.85),
            (277,(0,0,.95),4.78,0,0,47,2.55)]),
        ('The downstroke',[
            (278,(.056,0,1.079),3.14,-5,1,53,1.84,-2),
            (321,(-.041,0,1.055),3.48,3,1,53,1.84,1)]),
        ('Split colours',[
            (322,(-.027,0,.993),5.92,4,0,46,3.1),
            (364,(-.261,0,1.055),6.31,7,1,46,3.1)]),
        ('Look up',[
            (365,(.175,0,1.253),2.82,0,1,54,1.59),
            (393,(-.094,0,1.35),2.45,0,1,54,1.59),
            (414,(-.108,0,1.38),2.41,0,1,54,1.59)]),
        ('One reflection',[
            (415,(0,0,.956),5.37,0,1,46,2.88),
            (451,(0,0,1.315),8.85,0,2,43,3.44),
            (472,(0,0,1.526),10.3,0,2,43,3.44)]),
    ])
    save(s,120,DEST)


def street():
    s=start('Window','Return',TAIL)
    s.frame_set(191)
    # Hold the original close-profile pose and let the passing rain take over.
    lead,=[o for o in s.objects if o.get('B3') and not o.hide_render]
    for o in list(s.objects):
        if o.get('B3') and o!=lead:
            bpy.data.objects.remove(o,do_unlink=True)
        elif o.name.startswith('Commuter '):
            for part in [o,*o.children]:
                part.animation_data_clear()
                part.hide_viewport=part.hide_render=True
    for o in [lead,lead.parent,s.objects['Contact 2'],s.objects['Contact 3']]:
        o.animation_data_clear()
    lead.hide_render=lead.hide_viewport=False
    lead.parent.location=camera.STREET_END
    bpy.data.orphans_purge(do_recursive=True)
    p=tuple(camera.STREET_END)
    camera.blocking(s,[
        ('Back in the rain',[
            (1,(.895,.08,1.125),5.38,11,3,47,1.88,0,p),
            (48,(.86,.08,1.206),7.96,10,4,43,2.53,0,p),
            (76,(.85,.08,1.221),8.29,10,4,43,2.53,0,p)]),
    ])
    save(s,38,DEST)

