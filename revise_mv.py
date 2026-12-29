"""Cut 02. Reblock and retime the packed first cut without editing its sources."""
import sys
from math import cos, sin, radians, pi
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import cut_mv as cut
import edit_acting as edit
from modules.acting_common import key,kit
from modules import acting_direction as camera
from modules import acting_recut as recut

DEST=ROOT/'scenes/acting/cut02'
MASTER=DEST/'Parallel_01_10.blend'
CACHE=ROOT/'renders/cut02'
CROSSINGS=(-12,14,3,18,24,39,33,58,61,48,92,63,78,91,93,108,115,123)
FRONT={1,5,8,13,16}


def street(s):
    """The facade normal, not world Y, defines the three lanes."""
    old_scene=bpy.context.window.scene
    bpy.context.window.scene=s
    s.eevee.shadow_resolution_scale=.25
    a=radians(kit.SHOP_ANGLE)
    axis=Vector((cos(a),sin(a),0))
    normal=Vector((-sin(a),cos(a),0))
    sight=Vector((sin(radians(9)),cos(radians(9)),0))
    ref=Vector((-.48847,.21122,0))
    orig=Vector(kit.SHOP_ORIGIN)
    coats=[o for o in s.objects if o.name.startswith('Commuter ')]
    assert len(coats)==len(CROSSINGS)
    # The two near-end commuters must clear the frame before the cut to the face.
    for coat in coats:
        i=int(coat.name.split()[1].split('.')[0])
        front=i in FRONT
        direction=1 if coat.scale.x>0 else -1
        lane=-4.93 if front else (-1.83 if direction==1 else -2.62)
        centre=ref+sight*((lane-normal.dot(ref-orig))/normal.dot(sight))
        speed=.113 if front else .128
        at=CROSSINGS[i]
        for obj in [coat,*coat.children]:
            obj.animation_data_clear()
            switch(obj,1,True)
            switch(obj,173,False)
        for f in range(1,174,2):
            p=centre+axis*(speed*direction*(f-at))
            # Beyond the shop, turn into the crossing instead of the rail.
            if p.x < -1.08:
                p.y-=(-1.08-p.x)*.765
            phase=(f-at)*pi/8
            curb=min(1,max(0,(p.x+1.43)/.5))
            p.z=.007+curb*.14-.071*abs(sin(phase))
            key(coat,f,location=p)
            for n,leg in enumerate(coat.children):
                key(leg,f,rotation_euler=(0,(-1)**n*.47*sin(phase),0))
        for o in [coat,*coat.children]:
            camera.stepped(o)
    check_lanes(s)
    s.frame_set(110)
    bpy.context.window.scene=old_scene


def check_lanes(s):
    assert bpy.context.scene==s
    orig=Vector(kit.SHOP_ORIGIN)
    a=radians(kit.SHOP_ANGLE)
    normal=Vector((-sin(a),cos(a),0))
    coats=[o for o in s.objects if o.name.startswith('Commuter ')]
    assert len(coats)==len(CROSSINGS)
    # All bounding-box corners are on the street side, even for rotated legs.
    clearance=100
    for f in range(1,174):
        s.frame_set(f)
        for coat in coats:
            for ob in [coat,*coat.children]:
                if f==173:
                    assert ob.hide_render
                    continue
                w=ob.matrix_world
                outside=-.59-max(normal.dot(w@Vector(q)-orig) for q in ob.bound_box)
                assert outside>0,(ob.name,f,outside)
                clearance=min(clearance,outside)
    print('Facade and eaves clearance:',round(clearance,3),'m',flush=True)
    assert clearance<.9, 'Inactive camera scene during depsgraph evaluation'


def switch(ob,f,on):
    key(ob,f,hide_render=not on,hide_viewport=not on)


def view(s,span,filename):
    CACHE.mkdir(exist_ok=True,parents=True)
    for shot in bpy.data.scenes:
        shot.render.resolution_x=640
        shot.render.resolution_y=360
        shot.eevee.taa_render_samples=2
    for strip in s.sequence_editor.strips:
        if strip.type=='TEXT':
            strip.font_size*=640/edit.WIDTH
    s.frame_start,s.frame_end=span
    edit.movie(s,CACHE/filename)


def run():
    mode=sys.argv[sys.argv.index('--')+1]
    if mode=='crowd':
        s=cut.check()
        street(bpy.data.scenes['Window'])
        view(s,(299,470),'crowd.mp4')
    elif mode in ('build','refresh'):
        if mode=='build':
            recut.prepare()
        s=cut.check()
        street(bpy.data.scenes['Window'])
        for name in recut.motion.LENGTHS:
            shot=bpy.data.scenes[name]
            bpy.context.window.scene=shot
            recut.performance(shot)
        bpy.context.window.scene=s
        s.frame_set(671)
        s.render.filepath='//../../../renders/cut02/master/f'
        bpy.data.orphans_purge(do_recursive=True)
        DEST.mkdir(exist_ok=True,parents=True)
        bpy.data.texts['Read me'].write('\nCut 02 · 人群沿店面分流，671 开弹，936 踩踏，1249 落地。\n')
        bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),compress=True,relative_remap=False)
        check()
    elif mode=='check':
        check()
    elif mode=='music':
        view(check(),(671,1484),'performance.mp4')
    elif mode=='test':
        s=check()
        for shot in bpy.data.scenes:
            shot.eevee.taa_render_samples=2
        cut.v2.sample(s,[671,673,697,716,741,760,801,821,859,899,970,1001,1137,1243,1249,1390,1465],
                      CACHE/'test',.5)
    else:
        raise ValueError(mode)


def check():
    cut.MASTER=MASTER
    s=cut.check()
    window=bpy.data.scenes['Window']
    bpy.context.window.scene=window
    check_lanes(window)
    window.frame_set(110)
    for name in recut.motion.LENGTHS:
        shot=bpy.data.scenes[name]
        bpy.context.window.scene=shot
        lead,=[o for o in shot.objects if o.get('B3')]
        if name=='Backline':
            shot.frame_set(1)
            assert all(o.hide_render for o in shot.objects if o.name.startswith(
                ('The red guitar','Guitar cradle','Index and thumb','Tube flare')))
        nt=lead.active_material.node_tree
        node=next(n for n in nt.nodes if n.type=='VECT_MATH')
        tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
        cols,rows=tex.image.size[0]//96,tex.image.size[1]//144
        frames=recut.motion.exposures(name)
        j=0
        for f in range(1,shot.frame_end+1):
            shot.frame_set(f)
            if j+1<len(frames) and frames[j+1]==f:
                j+=1
            x,y,_=node.inputs[2].default_value
            assert abs(x*cols-j%cols)<.001 and abs((1-y)*rows-1-j//cols)<.001,(name,f,x,y,j)
            assert not lead.hide_render
            if name=='Midnight':
                height=lead.parent.location.z
                if 226<=f<=235:
                    assert height>.04,(f,height)
                else:
                    assert abs(height-.004)<.0001,(f,height)
        print('Checked poses',name,len(frames),flush=True)
    bpy.context.window.scene=s
    return s


if __name__=='__main__':
    run()
