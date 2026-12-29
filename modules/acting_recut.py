"""Music pass for the three editable performance sets, on a copy of the VSE."""
from pathlib import Path
import bpy
from modules import acting_phrases as motion, acting_finale, acting_direction as d
from modules.acting_common import UNIT, key

CACHE=Path(__file__).resolve().parents[1]/'renders/cut02'
PALETTES={'Backline':[(1,1.93),(8,1.51),(16,1.78),(31,1.44),(45,1.87),(63,1.58),
                       (74,1.96),(87,1.51),(104,1.81),(115,1.94)],
          'Drive':[(1,1.85),(16,2.21),(27,1.62),(66,1.87),(78,1.97),(102,1.67),
                   (166,1.62),(182,2.64),(193,1.76),(217,2.12),(227,1.79)]}


def prepare():
    CACHE.mkdir(parents=True,exist_ok=True)
    for name in motion.LENGTHS:
        frames=motion.sheet(name,CACHE,acting_finale.mask if name=='Midnight' else None)
        print('Cel atlas',name,len(frames),flush=True)


def atlas(s,group,texture,delay=0):
    """Keep one original billboard and step its UV offset instead of swapping objects."""
    first,*rest=group
    for ob in rest:
        bpy.data.objects.remove(ob,do_unlink=True)
    first.animation_data_clear()
    first.hide_render=first.hide_viewport=False
    first.name='02 / '+s.name+' / '+first.parent.name
    first.active_material=first.active_material.copy()
    nt=first.active_material.node_tree
    tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
    tex.image=texture
    tex.interpolation='Closest'
    tex.extension='CLIP'
    coords=nt.nodes.new('ShaderNodeTexCoord')
    coords.location=(-780,145)
    stride=nt.nodes.new('ShaderNodeVectorMath')
    stride.operation='MULTIPLY_ADD'
    stride.location=(-540,145)
    stride.label='Pose / 96 x 144'
    nt.links.new(coords.outputs['UV'],stride.inputs[0])
    nt.links.new(stride.outputs['Vector'],tex.inputs['Vector'])
    cols=texture.size[0]//96
    rows=texture.size[1]//144
    stride.inputs[1].default_value=(1/cols,1/rows,1)
    for index,f in enumerate(motion.exposures(s.name)):
        key(stride.inputs[2],f+delay,default_value=((index%cols)/cols,1-(1+index//cols)/rows,0))
    for curve in d.curves(nt):
        if 'Vector Math' in curve.data_path or stride.name in curve.data_path:
            for pt in curve.keyframe_points:
                pt.interpolation='CONSTANT'
    return first


def performance(s):
    name=s.name
    s.frame_set(1)
    def packed(label):
        pic=bpy.data.images.load(str(CACHE/(label+'.png')),check_existing=False)
        pic.pack()
        pic.filepath='//../../../renders/cut02/'+label+'.png'
        return pic
    tex=packed(name)
    hero=atlas(s,[o for o in s.objects if o.get('B3')],tex)
    if name in PALETTES:
        d.emissive_keys({'live':hero},PALETTES[name])
    root=hero.parent
    root.animation_data_clear()
    if name=='Midnight':
        pivots=[o for o in s.objects if o.name.startswith(('Trace /','Traveller in the smoke'))]
        assert len(pivots)==3
        for pivot in pivots:
            other=pivot.name.startswith('Traveller')
            atlas(s,list(pivot.children),packed('Other') if other else tex,
                  9 if other else (3 if 'f22953' in pivot.name else 5))
            if not other:
                # Keep the jump readable against the single guitarist. Reserve
                # split colours for the phrase before and the response after it.
                layer,=pivot.children
                for f,hidden in [(1,False),(192,True),(278,False)]:
                    key(layer,f,hide_render=hidden,hide_viewport=hidden)
                pivot.delta_location.y=.027 if 'f22953' in pivot.name else -.027
    feet=sorted([o for o in s.objects if o.name.startswith('Sole shadow')],key=lambda o:o.name)
    assert len(feet)==2
    for foot in feet:
        foot.animation_data_clear()
        foot.parent=None
    for f in motion.exposures(name):
        _,step,angle,tilt,air=motion.gesture(name,f)
        key(root,f,location=(0,0,.004+UNIT*air))
        for ob,(x,z) in zip(feet,[(-13.5+step.left,step.lift_l),(15+step.right,step.lift_r)]):
            weight=max(.28,1-(z+air)*.03)
            key(ob,f,location=(x*UNIT,0,.001),scale=(.19*weight,.104*weight,1))
    for ob in (root,*feet):
        d.stepped(ob)
    if name=='Backline':
        rehearsal(s)
    if name=='Drive':
        show(s)
    if name=='Midnight':
        # The take now includes a real jump. Leave headroom for the apex.
        for f,z,dist in [(192,1.035,5.91),(226,1.022,5.82),(243,1.016,5.79),(277,.95,4.88)]:
            d.shoot(s,f,(.07,0,z),dist,0,0,47,2.85)
        # Preserve the hard cut to the close-up after the jump sequence.
        for owner in (s.camera,s.camera.data):
            for curve in d.curves(owner):
                for pt in curve.keyframe_points:
                    if round(pt.co.x) in (191,277):
                        pt.interpolation='CONSTANT'
    for f in motion.ATTACKS[name]:
        s.timeline_markers.new('Pick',frame=f)
    s.frame_set(1)


def reset(s):
    s.timeline_markers.clear()
    for o in (s.camera,s.camera.data):
        o.animation_data_clear()


def rehearsal(s):
    reset(s)
    # The hard cut from the basement sign now lands on the strings. There
    # must be no duplicate guitar, unoccupied stand or hand at the amplifier.
    for o in s.objects:
        if o.name.startswith(('The red guitar','Guitar cradle','Index and thumb','Tube flare')):
            o.animation_data_clear()
            o.hide_render=o.hide_viewport=True
    tree=s.compositor_effects[0].node_group
    fx=next(n for n in tree.nodes if n.type=='LENSDIST')
    tree.animation_data_clear()
    for f,v in [(1,.014),(5,0),(85,.004),(104,.015),(115,.029)]:
        key(fx.inputs['Dispersion'],f,default_value=v)
        key(fx.inputs['Distortion'],f,default_value=-.45*v)
    d.blocking(s,[
        ('00:47.92  /  Marshall - strike',[
            (1,(-.054,0,.915),1.88,0,0,49,2.5),
            (15,(-.054,0,.915),2.03,0,0,49,2.5)]),
        ('Wrist and shoulders',[
            (16,(.118,0,1.163),3.54,0,2,49,2.3),
            (43,(.118,0,1.176),3.58,0,2,49,2.3)]),
        ('Cabinet and strings',[
            (44,(-.333,0,.857),2.72,0,0,50,4.5),
            (61,(-.26,0,.857),2.72,0,0,50,4.5)]),
        ('Slide down the fingerboard',[
            (62,(.231,0,1.038),1.54,0,0,52,2.2),
            (74,(.14,0,.93),1.54,0,0,52,2.2),
            (87,(.14,0,.93),1.54,0,0,52,2.2)]),
        ('Release the stance',[
            (88,(.065,0,.855),5.21,0,2,49,1.85),
            (115,*d.STRIKE)])])


def show(s):
    reset(s)
    d.blocking(s,[
        ('00:52.71  /  Side step',[
            (1,*d.STRIKE),(17,(.035,0,.805),5.47,0,2,49,1.85),
            (29,(.035,0,.805),5.47,0,2,49,1.85)]),
        ('Pick, then frets',[
            (30,(-.08,0,.839),1.7,0,0,50,2.4),
            (43,(-.06,0,.91),1.7,0,0,50,2.4),
            (58,(.13,0,1.01),1.7,0,0,50,2.4),
            (65,(.13,0,1.01),1.7,0,0,50,2.4)]),
        ('Lift and sustain',[
            (66,(-.011,0,1.245),3.37,0,2,50,1.48),
            (86,(-.084,0,1.225),3.19,0,2,50,1.48)]),
        ('Locate the switch',[
            (87,(.092,0,.93),5.58,0,3,49,2.3),
            (104,(.092,0,.93),5.58,0,3,49,2.3),
            (116,(.14,0,.82),5.58,0,3,49,2.3)]),
        ('00:57.56  /  RAT',[
            (117,(9,.002,.032),.361,-6,58,49,6.3),
            (139,(9,-.009,.034),.306,-6,58,49,6.3)]),
        ('Contact',[
            (140,(8.992,-.023,.053),.277,-4,17,49,6.3),
            (167,(8.992,-.023,.053),.277,-4,17,49,6.3)]),
        ('Signal',[
            (168,(9,-.008,.038),.277,-6,58,49,6.3),
            (181,(9,-.008,.038),.41,-6,58,49,6.3)]),
        ('The return',[
            (182,(.076,0,.963),3.85,0,2,49,1.75,-1.4),
            (201,(.034,0,.88),5.49,0,2,49,1.94),
            (227,(.034,0,.88),5.49,0,2,49,1.94)])])
    d.mark(s,[(151,'Footswitch / contact'),(158,'Release')])
    tree=s.compositor_effects[0].node_group
    for curve in d.curves(tree):
        for pt in curve.keyframe_points:
            if round(pt.co.x) in (190,192):
                pt.co.x-=10
        curve.update()
