"""Run with blender -b --factory-startup -Y --python-exit-code 1 -P tests/check_ripples.py."""
import sys, random, bpy
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from modules.rain_ripples import create_rain_ripples
s=bpy.context.scene
c=bpy.data.collections.new('Trial')
s.collection.children.link(c)
reg=[dict(x_min=-5.45,x_max=-1.32,y_min=-3.5,y_max=12,z=0),dict(x_min=-1.04,x_max=.9,y_min=-3,y_max=2.5,z=.14)]
state=random.getstate()
out=create_rain_ripples(c,reg)
assert random.getstate()==state and len(c.objects)==3
def check(i):
    s.frame_set(i)
    ev=out['objects'][0].evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.data
    assert len(m.loop_triangles)==2168
    for v in m.vertices:
        x,y,z=v.co
        assert (abs(z-.003)<.00001 and -5.45<=x<=-1.32 and -3.5<=y<=12) or (abs(z-.143)<.00001 and -1.04<=x<=.9 and -3<=y<=2.5)
    data=tuple(a.value for a in m.attributes['ripple_alpha'].data)
    assert min(data)>=0 and .1<max(data)<.36
    return hash((data,tuple(tuple(v.co) for v in m.vertices)))
states=[check(i) for i in range(1,121)]
assert len(set(states))==120
assert all(check(i)==states[i-1] for i in (120,63,17,1,37))
print('DS-002 default OK',flush=True)
small=create_rain_ripples(c,[dict(x_min=0,x_max=.04,y_min=0,y_max=.02)],count=5)
for frame in (1,2,3,9,20,60):
    s.frame_set(frame)
    m=small['objects'][0].evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    assert all(0<=v.co.x<=.04 and 0<=v.co.y<=.02 for v in m.vertices)
print('Narrow OK')
