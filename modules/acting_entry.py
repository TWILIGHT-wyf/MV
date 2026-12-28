"""Warm-light walk, amp insert and guitar ready pose. Reuses the CH-009 stage."""
import json
from math import sin,cos
import bpy
from modules.acting_common import (setup,mark,shoot,save,actor,key,kit,lit,light,ART,UNIT,type_mesh)
from modules.acting_stage import stage
from modules.sprite_player import compile_sheet


def build():
    s = setup('B_side',115)
    stage(s)
    # The practicals are still on. Only the final beats switch to stage light.
    for name in ('Vocal boom','Mic cable'):
        s.objects[name].hide_viewport = s.objects[name].hide_render = True
    for obj in list(s.objects):
        if obj.type=='LIGHT':
            obj.data.animation_data_clear()
            is_key = obj.name.startswith('Stage key')
            obj.data.color = kit.linear('ffbf69' if is_key else 'ff7733')
            for f,w in [(1,1),(81,1.12),(99,1.6),(115,3.1)]:
                key(obj.data,f,energy=(81 if is_key else 17)*w)
    for ob in (s.objects['Lamps & truss'],s.objects['Motes']):
        for slot in ob.material_slots:
            if slot.material.name.startswith('Light'):
                slot.material = lit('ff9033',.83 if ob.name=='Lamps & truss' else 2)
    light('Foyer',(-1.4,.81,1.76),'ff8412',77,.64,(0,0,.71),True)
    light('Doorway',(.78,1.45,1.08),'ffb23f',41,.46,(.05,-.51,1.07),True)
    light('After midnight',(1.28,-.61,.68),'7c8fff',11,.56,(1.45,.81,.71),True)
    b = kit.Batch()
    ink = lit('34121a',.65)
    for j,word in enumerate(('PRESENCE','BASS','MIDDLE','TREBLE','VOLUME','GAIN','MASTER','REVERB','LEVEL')):
        x = 1.43-.18+j*.051
        type_mesh(word,(x,.889,.883),.031 if len(word)>5 else .022,ink,'06  /  Knob legends')
        for i in range(11):
            a = (i-5)*.451
            b.card(x+.021*sin(a),.888,.91+.021*cos(a),.0014,.0021,ink)
        a = (.73,-1.22,-.27,.63,1.82,1.25,-.96,.3,-.62)[j]
        b.rod((x,.867,.91),(x+.012*sin(a),.867,.91+.012*cos(a)),.0011,ink,6)
    b.finish('Nine dials', '06  /  Knob legends')
    cues = [(1,'walk','3qR',False),(33,'stop','3qR',False),
            (49,'idle','3qR',False),(90,'ready','3qR',False)]
    root,_ = actor(s,cues,1.42,tint=(1.22,.87,.68))
    motion = {r['file']:r for r in json.loads((ART/'walk_v2/motion.json').read_text())}
    schedule = compile_sheet(s,json.loads((ART/'acting.json').read_text()),cues)
    soles = [o for o in s.objects if o.name.startswith('Sole shadow')]
    pos = -64
    for f in range(1,116):
        if f in schedule:
            row = motion.get(schedule[f].split('/')[-1])
            x = pos*UNIT
            if row:
                pos += row['advance']
            dx = [-13.5,15.5]
            if f<33:
                dx[row['support']] = row['sole']
                dx[1-row['support']] = -row['sole']
        key(root,f,location=(x,0,.004))
        for ob,u in zip(soles,dx):
            key(ob,f,location=(x+u*UNIT,0,.001))
    assert pos==0
    mark(s,[(1,'00:47.92   /   Through the door'),(33,'Stop'),(49,'Cabinet'),
            (76,'Valves'),(90,'Strap'),(111,'Upstroke')])
    for f,x,z,d,yaw,roll in [(1,.023,1.033,5.93,7,-3),(48,.57,.992,4.73,2,1),
                             (90,.091,1.21,2.83,-3,-6),(115,.087,1.156,3.26,-8,-3)]:
        shoot(s,f,(x,0,z),d,yaw,3,47,1.4,roll,(0,0,.004))
    for f,x,z,d,yaw,roll in [(49,1.296,.721,1.928,24,4),(75,1.43,.654,1.143,5,-3),
                              (76,1.298,.915,.694,16,-6),(89,1.484,.926,.556,28,4)]:
        shoot(s,f,(x,.85,z),d,yaw,2,51,1.8,roll)
    tree = s.compositor_effects[0].node_group
    out = next(n for n in tree.nodes if n.type=='GROUP_OUTPUT')
    prev = out.inputs[0].links[0].from_socket
    fx = tree.nodes.new('CompositorNodeLensdist')
    fx.location = (1050,400)
    out.location.x = 1290
    tree.links.new(prev,fx.inputs[0])
    tree.links.new(fx.outputs[0],out.inputs[0])
    fx.inputs['Fit'].default_value = True
    for f,v in [(1,0),(62,0),(75,.059),(80,.018),(89,.122),(92,.013),(110,.005),(115,.058)]:
        key(fx.inputs['Dispersion'],f,default_value=v)
        key(fx.inputs['Distortion'],f,default_value=-.81*v)
    save(s,29)

