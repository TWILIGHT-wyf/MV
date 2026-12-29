"""Blender 5.3 helpers shared by the three B3 screen tests."""
from pathlib import Path
from math import radians, sin, cos
import bpy
from mathutils import Vector
import create_scene as kit
from modules import optics
from modules.sprite_player import build_player, HEIGHT

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT/'scenes/acting'
PREVIEW = ROOT/'previews/acting'
CACHE = ROOT/'renders/acting'
ART = ROOT/'assets/characters/hero'
UNIT = HEIGHT/132
WIDTH,HEIGHT_PX = 960,540
Batch,paint,lit,light = kit.Batch,kit.pigment,kit.lit,kit.light


def setup(name,end,street=False):
    if street:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/'marunouchi_optics.blend'))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    s = kit.scene = bpy.context.scene
    kit.groups.clear()
    kit.materials.clear()
    s.name = name
    s.frame_start,s.frame_end = 1,end
    s.render.engine = 'BLENDER_EEVEE'
    s.render.fps,s.render.fps_base = 24,1
    s.render.resolution_x,s.render.resolution_y = WIDTH,HEIGHT_PX
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.compression = 17
    s.render.filepath = '//../../renders/acting/'+name+'/f'
    s.eevee.taa_render_samples = 4
    s.eevee.volumetric_samples = 12
    s.eevee.volumetric_tile_size = '8'
    s.eevee.use_raytracing = False
    if not street:
        s.world = bpy.data.worlds.new(name+' / night')
        s.world.color = (.02,.03,.07)
        s.camera = kit.add_object('Portrait',bpy.data.cameras.new('Prime'),'01 Camera')
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'
        s.view_settings.exposure = .04
        kit.compositor()
        optics.finish(s)
    cam = s.camera
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.data.dof.focus_object = None
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_blades = 8
    cam.data.clip_start = .02
    s.timeline_markers.clear()
    return s


def key(owner,frame,**values):
    for attr,value in values.items():
        setattr(owner,attr,value)
        owner.keyframe_insert(data_path=attr,frame=frame)


def shoot(s,f,target,distance,yaw=0,pitch=0,lens=52,stop=1.6,roll=0,focus=None):
    cam = s.camera
    az,el = radians(yaw),radians(pitch)
    aim = Vector(target)
    back = Vector((-sin(az)*cos(el),-cos(az)*cos(el),sin(el)))
    pos = aim + back*distance
    rot = (-back).to_track_quat('-Z','Y')
    from mathutils import Quaternion
    rot = (rot @ Quaternion((0,0,1),radians(roll))).to_euler()
    key(cam,f,location=pos,rotation_euler=rot)
    key(cam.data,f,lens=lens)
    depth = distance if focus is None else (pos-Vector(focus)).dot(back)
    key(cam.data.dof,f,focus_distance=depth,aperture_fstop=stop)


def mark(s,labels):
    for frame,word in labels:
        s.timeline_markers.new(word,frame=frame)


def actor(s,cues,strength=1.36,parent=None,tint=None,manifest=ART/'acting.json',tier='normal'):
    root,planes = build_player(s,manifest,cues,tier=tier,parent=parent)
    for obj in planes.values():
        tree = obj.active_material.node_tree
        emi = next(n for n in tree.nodes if n.type=='EMISSION')
        emi.inputs[1].default_value = strength
        if tint:
            tex = next(n for n in tree.nodes if n.type=='TEX_IMAGE')
            mix = tree.nodes.new('ShaderNodeMixRGB')
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1
            mix.inputs[2].default_value = (*tint,1)
            tree.links.new(tex.outputs['Color'],mix.inputs[1])
            tree.links.new(mix.outputs[0],emi.inputs[0])
        obj['B3'] = True
    return root,planes


def type_mesh(text,loc,width,mat,section,angle=0,font=None):
    curve = bpy.data.curves.new(text,'FONT')
    curve.body = text
    if font:
        curve.font = font
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.resolution_u = 4
    obj = kit.add_object(text,curve,section)
    obj.rotation_euler = (radians(90),0,radians(angle))
    obj.location = loc
    curve.materials.append(mat)
    bpy.context.view_layer.update()
    k = width/max(.001,obj.dimensions.x)
    obj.scale = (k,k,k)
    return obj


def save(s,poster,folder=SHOTS):
    folder.mkdir(exist_ok=True,parents=True)
    s.frame_set(poster)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                a = area.spaces.active
                a.region_3d.view_perspective = 'CAMERA'
                a.region_3d.view_camera_zoom = 10
                a.overlay.show_overlays = False
                a.shading.type = 'SOLID'
                a.shading.light = 'FLAT'
                a.shading.color_type = 'TEXTURE'
    target = folder/(s.name+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target))
    s = bpy.context.scene
    planes = [o for o in s.objects if o.get('B3')]
    for f in [*range(1,s.frame_end+1),1,poster,s.frame_end,2,poster]:
        s.frame_set(f)
        live = [o for o in planes if not o.hide_render]
        assert len(live)==1 and not live[0].hide_viewport,(f,live)
        assert s.camera.data.dof.focus_distance>0
    for img in bpy.data.images:
        if img.source=='FILE' and img.users:
            assert img.packed_file,img.name
    print('Reopened and checked',s.name,s.frame_end,len(planes),flush=True)

