"""C shot: an elevated 50 mm push with gentle lateral parallax."""
from math import sin, cos, radians
from mathutils import Vector

LENS_MM = 50
F_STOP = 0.63
# frame, horizontal distance, camera height, yaw, look height, right offset
KEYS = ((1, 13.2, 4.64, 14, 1.39, .22),
        (120, 10.35, 3.80, 11, 1.44, .29))


def apply_camera(scene):
    cam = scene.camera
    cam.animation_data_clear()
    cam.name = 'C / 50 mm elevated dolly'
    cam.data.lens = LENS_MM
    cam.data.dof.aperture_fstop = F_STOP
    for frame, distance, height, yaw, aim, right in KEYS:
        a = radians(yaw)
        target = Vector((cos(a)*right, -sin(a)*right, aim))
        cam.location = target + Vector((-sin(a)*distance, -cos(a)*distance, height-aim))
        cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
        for prop in ('location','rotation_euler'):
            cam.keyframe_insert(prop,frame=frame)
    anim = cam.animation_data
    bag = anim.action.layers[0].strips[0].channelbag(anim.action_slot)
    for curve in bag.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = 'BEZIER'
            point.handle_left_type = point.handle_right_type = 'AUTO_CLAMPED'
