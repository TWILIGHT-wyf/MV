"""Render the three alternatives in memory. This never saves a Blender project."""
from pathlib import Path
import sys
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from moves import cel,ROOT,COUNT,UNIT,draw,MOVES
from modules.acting_common import shoot,lit
from tests.test_acting_detail import disconnected,outline

CACHE=ROOT/'renders/acting_choices'
STAGE=ROOT/'scenes/acting/v2/Drive.blend'
WIDTH,HEIGHT=384,464


def setup():
    bpy.ops.wm.open_mainfile(filepath=str(STAGE))
    s=bpy.context.scene
    s.frame_set(1)
    actors=[o for o in s.objects if o.get('B3')]
    player,=[o for o in actors if not o.hide_render]
    for ob in actors:
        if ob!=player:
            bpy.data.objects.remove(ob,do_unlink=True)
    player.animation_data_clear()
    player.hide_render=False
    node=player.active_material.node_tree
    node.animation_data_clear()
    next(n for n in node.nodes if n.type=='EMISSION').inputs[1].default_value=1.79
    tex=next(n for n in node.nodes if n.type=='TEX_IMAGE')
    root=player.parent
    root.animation_data_clear()
    shadows=[s.objects[n] for n in ('Sole shadow','Sole shadow.001')]
    # In the portrait crop, keep the centre tube and the stage bulbs behind
    # the dark hair below peak white. All three takes use this one setup.
    rig=s.objects['Lamps & truss'].data
    rig.materials.append(lit('376995',.8))
    rig.materials.append(lit('ffb977',1.2))
    for face in rig.polygons:
        x,y,z=face.center
        if (abs(x)<.12 and 1.82<y<1.84 and abs(z-2.35)<.12) or (
                abs(x+.128)<.022 and 3.32<y<3.38):
            face.material_index=len(rig.materials)-2
        elif 2.30<y<2.35 and 1.33<z<2.09:
            face.material_index=len(rig.materials)-1
    for o in [s.camera,s.camera.data,*shadows]:
        o.animation_data_clear()
    s.camera.data.sensor_fit='HORIZONTAL'
    s.camera.data.sensor_width=36
    shoot(s,1,(0,0,1.003),2.67,0,3,50,2.8,0,(0,0,.004))
    s.render.resolution_x=WIDTH
    s.render.resolution_y=HEIGHT
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=10
    s.eevee.taa_render_samples=2
    s.eevee.volumetric_samples=12
    s.eevee.volumetric_tile_size='8'
    return s,root,tex,shadows


def render(indices):
    s,root,tex,shadows=setup()
    for name in MOVES:
        (CACHE/name).mkdir(parents=True,exist_ok=True)
    for i in indices:
        s.frame_set(1+i*2)
        for name in MOVES:
            pic,p,h=draw(name,i)
            ink=outline(pic)
            assert len(pic)==144 and all(len(row)==96 for row in pic)
            assert all(0<x<95 and 0<y<143 for x,y in ink) and not disconnected(ink),(name,i)
            assert set().union(*map(set,pic))<=set(cel.b.PAL)|{'.'}
            sprite=CACHE/'current.png'
            cel.b.png(sprite,pic)
            img=bpy.data.images.load(str(sprite), check_existing=False)
            tex.image=img
            root.location.z=.004+h*UNIT
            for obj,(x,lift) in zip(shadows,[(-13.5+p.left,p.lift_l),(15+p.right,p.lift_r)]):
                opacity=max(.28,1-(h+lift)*.03)
                obj.location=(x*UNIT,0,.001)
                obj.scale=(.195*opacity,.112*opacity,1)
            dest=CACHE/name/f'{i:03}.png'
            s.render.filepath=str(dest)
            if bpy.ops.render.render(write_still=True)!={'FINISHED'}:
                raise RuntimeError(str(dest))
            bpy.data.images.remove(img)


if __name__=='__main__':
    render([int(x) for x in sys.argv[sys.argv.index('--')+1:]] if '--' in sys.argv else range(COUNT))
