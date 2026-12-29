"""Cut 04. Run python -m modules.stable_face before building."""
from pathlib import Path
import sys
import bpy
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import concert_mv as old
from modules import acting_direction as d, stable_face
CACHE=ROOT/'renders/cut04'
MASTER=ROOT/'scenes/acting/cut04/Parallel_01_10.blend'


def build():
    master=old.check()
    for name in ('Backline','Drive','Midnight'):
        s=bpy.data.scenes[name]
        bpy.context.window.scene=s
        for obj in [o for o in s.objects if not o.parent]:
            if obj.name.startswith(('Traveller in','Trace /')):
                for child in list(obj.children):
                    bpy.data.objects.remove(child,do_unlink=True)
                bpy.data.objects.remove(obj,do_unlink=True)
        hero,=[o for o in s.objects if o.get('B3')]
        tree=hero.active_material.node_tree
        tex=next(n for n in tree.nodes if n.type=='TEX_IMAGE')
        pic=bpy.data.images.load(str(CACHE/(name+'.png')),check_existing=False)
        assert tuple(pic.size)==(3072,288*((len(stable_face.frames(name))+15)//16))
        pic.pack()
        pic.filepath='//../../../renders/cut04/'+name+'.png'
        tex.image=pic
        s.render.use_motion_blur=False
        for curve in d.curves(s.camera.data):
            if 'aperture_fstop' in curve.data_path:
                for k in curve.keyframe_points:
                    k.co.y=max(3.6,k.co.y)
                curve.update()
        fx=s.compositor_effects[0].node_group
        for node in fx.nodes:
            if node.type=='LENSDIST':
                node.mute=True
        if name=='Midnight':
            # Return to the lead in the former duet close-up.
            for f,x,z in [(127,.06,1.19),(162,.10,1.13)]:
                d.shoot(s,f,(x,0,z),4.02,0,1,51,3.6)
            for curve in (*d.curves(s.camera),*d.curves(s.camera.data)):
                for pt in curve.keyframe_points:
                    if round(pt.co.x) in (126,162):
                        pt.interpolation='CONSTANT'
            for mark in s.timeline_markers:
                if mark.name.startswith('Duet'): mark.name='Lead / shoulder'
                if mark.name.startswith('Split colours'): mark.name='Trio'
    bpy.context.window.scene=master
    master.frame_set(1155)
    master.render.filepath='//../../../renders/cut04/master/f'
    bpy.data.texts['Read me'].write('\nCut 04 / 演奏使用独立头部取样，移除舞台剪影及彩色重影。')
    bpy.data.orphans_purge(do_recursive=True)
    MASTER.parent.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),compress=True,relative_remap=False)


def check():
    old.cut.MASTER=MASTER
    s=old.cut.check()
    assert not any(o.name.startswith(('Trace /','Traveller in')) for o in bpy.data.scenes['Midnight'].objects)
    return s


if __name__=='__main__':
    mode=sys.argv[-1]
    if mode in ('test','build'):
        build()
    s=check()
    if mode=='test':
        for scene in bpy.data.scenes:
            scene.eevee.taa_render_samples=2
        old.cut.v2.sample(s,[695,858,919,1049,1125,1158,1243,1351,1391,1466],CACHE/'test',2/3)
    elif mode=='render':
        old.previous.CACHE=CACHE
        old.previous.view(s,(671,1484),'band.mp4')


