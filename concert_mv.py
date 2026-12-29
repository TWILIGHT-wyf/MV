"""Cut 03. Build from the packed Cut 02 master, or preview only the changed ranges."""
from pathlib import Path
import sys
import bpy
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import cut_mv as cut
import revise_mv as previous
from modules import concert_pedal as pedal
from modules.acting_common import kit
from modules.acting_detail import b

CACHE=ROOT/'renders/cut03'
MASTER=ROOT/'scenes/acting/cut03/Parallel_01_10.blend'
SPANS={'street':(299,613),'pedal':(890,966),'stage':(1057,1484),'return':(1485,1560)}
TESTS={'street':(299,319,380,470,471,477,481,485,489,495,500,527,545,581,603,1485),
       'pedal':(898,899,900,901,902,905,910,915,916,930,945,963,967),
       'stage':(1060,1098,1126,1157,1213,1243,1251,1349,1395,1446,1466,1484)}


def portrait(s):
    from modules.acting_portrait import refine
    folder=CACHE/'hero'
    folder.mkdir(exist_ok=True)
    seen={}
    for ob in s.objects:
        if not ob.get('B3'):
            continue
        node=next(n for n in ob.active_material.node_tree.nodes if n.type=='TEX_IMAGE')
        src=int(node.image.name.split('.png')[0].split('_')[-1])
        if src not in seen:
            b.drawing_body=False
            rows=refine(s.name,src)
            if len(rows)==144:
                rows=[[p for c in r for p in (c,c)] for r in rows for _ in (0,1)]
            assert len(rows)==288 and all(len(r)==192 and r[0]==r[-1]=='.' for r in rows)
            name=f'{s.name}_{src:03}.png'
            b.png(folder/name,rows)
            pic=bpy.data.images.load(str(folder/name),check_existing=False)
            pic.pack()
            pic.filepath='//../../../renders/cut03/hero/'+name
            seen[src]=pic
        node.image=seen[src]
    print(s.name,'portraits',len(seen),flush=True)


def modify(master, sections):
    for part in sections:
        for name in {'street':['Window','Return'],'pedal':['Drive'],'stage':['Midnight']}[part]:
            s=bpy.data.scenes[name]
            bpy.context.window.scene=kit.scene=s
            kit.groups.clear()
            kit.materials.clear()
            s.frame_set(1)
            if part=='street':
                portrait(s)
            elif part=='pedal':
                pedal.build(s,CACHE)
                cue=next(t for t in master.sequence_editor.strips
                         if t.type=='TEXT' and t['scene_id']==9)
                # A hard typographic attack with the physical click.
                previous.key(cue,cue.left_handle,blend_alpha=1.0,location=(.5,.088))
            elif part=='stage':
                from modules import concert_stage
                concert_stage.build(s)
    bpy.context.window.scene=master


def check():
    cut.MASTER=MASTER
    master=cut.check()
    drive=bpy.data.scenes['Drive']
    bpy.context.window.scene=drive
    stamp=next(t for t in master.sequence_editor.strips if t.type=='TEXT' and t['scene_id']==9)
    assert stamp.left_handle==785+pedal.CONTACT==902
    for f in range(113,132):
        drive.frame_set(f)
        shoe=drive.objects['B3 / black leather']
        switch=drive.objects['Latching switch']
        assert (drive.camera.location.x>8)==(pedal.INSERT<=f<pedal.OUT)
        if 116<=f<=125:
            assert abs(shoe.location.z-.0534-switch.location.z)<.00001
        if f==117:
            assert abs(switch.location.z+.006)<.00001 and drive.objects['Signal'].data.energy>.5
        if f<117:
            assert drive.objects['Signal'].data.energy<.001
    stage=bpy.data.scenes['Midnight']
    bpy.context.window.scene=stage
    band=[stage.objects[n] for n in ('Bass / midnight blue','Drums / garnet')]
    audience=[o for o in stage.objects if 'audience_count' in o]
    assert len(audience)==8 and sum(o['audience_count'] for o in audience)==232
    ghost=next(o for o in stage.objects if o.name.startswith('Traveller in'))
    for f in (47,48,88,160,191,192,231,431,472):
        stage.frame_set(f)
        assert all(o.hide_render==(f<48) for o in band+audience)
        assert all(o.hide_render==(f>=192) for o in ghost.children)
    for name in ('Window','Return'):
        s=bpy.data.scenes[name]
        bpy.context.window.scene=s
        s.frame_set(191 if name=='Window' else 1)
        lead,=[o for o in s.objects if o.get('B3') and not o.hide_render]
        img=next(n.image for n in lead.active_material.node_tree.nodes if n.type=='TEX_IMAGE')
        assert img.packed_file and tuple(img.size)==(192,288)
        if name=='Window':
            profile=img.packed_file.data
        else:
            assert profile==img.packed_file.data
    bpy.context.window.scene=master
    master.frame_set(902)
    assert stamp.blend_alpha>.95
    master.frame_set(1243)
    print('Cut 03 / verified RAT, stage, 8 rows, 2 players and matching profiles',flush=True)
    return master


def preview(parts):
    previous.CACHE=CACHE
    for part in (parts or SPANS):
        previous.view(check(),SPANS[part],part+'.mp4')


def run(args):
    mode,*parts=args
    CACHE.mkdir(parents=True,exist_ok=True)
    if mode in ('test','build','deliver'):
        cut.MASTER=previous.MASTER
        master=cut.check()
        modify(master, parts if mode=='test' else TESTS)
        if mode=='test':
            for s in bpy.data.scenes:
                s.eevee.taa_render_samples=2
            for part in parts:
                cut.v2.sample(master,TESTS[part],CACHE/part,2/3)
            return
        MASTER.parent.mkdir(exist_ok=True,parents=True)
        master.frame_set(1243)
        master.render.filepath='//../../../renders/cut03/master/f'
        doc=bpy.data.texts['Read me']
        doc.clear()
        doc.write('Cut 03  /  24 fps · 00:20 – 01:25 · 总工程内含原声、字幕与精灵。\n'
                  '选择 Window 调整转身，Drive 第 117 帧踩实 RAT，Midnight 第 48 帧进入大舞台。\n'
                  '总时间线 471 转身、671 扫弦、902 踩下、1060 舞台、1243 腾空、1485 回到街头。\n')
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),compress=True,relative_remap=False)
        check()
        if mode=='deliver':
            preview(parts)
    elif mode=='check':
        check()
    elif mode=='preview':
        preview(parts)
    else:
        raise ValueError(mode)


if __name__=='__main__':
    run(sys.argv[sys.argv.index('--')+1:])

