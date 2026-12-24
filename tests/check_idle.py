"""Run in Blender after opening marunouchi_idle.blend. Does not save changes."""
import bpy
s=bpy.context.scene
actor=s.objects['01   Idle / sprite']
ground=s.objects['Ground / camera yaw only']
blink=next(o for o in actor.children if 'Blink' in o.name)
assert abs(ground.location.z-.14)<.00001
heights=[]; eyes=[]; peaks=[]
for f in range(1,121):
 s.frame_set(f)
 dg=bpy.context.evaluated_depsgraph_get()
 ev=actor.evaluated_get(dg)
 m=ev.data
 for j,side in enumerate((False,True)):
  vs=[ev.matrix_world@v.co for v in m.vertices if v.co.z<.0001 and (v.co.x>.04)==side]
  assert vs
  a,b=min(vs,key=lambda v:v.x),max(vs,key=lambda v:v.x)
  center=(a+b)*.5
  sh=s.objects['Contact '+str(j+2)].matrix_world.translation
  assert (center-sh).length<.002,(f,center,sh)
  heights.extend([round(v.z,5) for v in vs])
 if not blink.hide_render:eyes.append(f)
 peaks.append(round(max(v.co.z for v in m.vertices),5))
print('shoe heights',min(heights),max(heights),'blink',eyes,'head',min(peaks),max(peaks),flush=True)
assert min(heights)==max(heights)==.1408 and eyes==[55,56,57] and max(peaks)>min(peaks)
assert all(m.node_tree.nodes.get('Diffuse BSDF').inputs['Normal'].is_linked for m in actor.data.materials)
