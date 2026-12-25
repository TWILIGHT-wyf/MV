"""Run in factory Blender. All fixture manifests and copied PNGs are temporary."""
import sys,json,bpy,shutil,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root.parents[1])]
from validate_output import read_png_rgba8
from tools.check_character_assets import check_manifest
from modules.sprite_player import build_player
def verify(source,tier,k,base):
    for view in ["front","right_front_45"]:
        for file in (root/source/tier/view).rglob("frame_*.png"):
            dest=base/file.relative_to(root/source/tier)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(file,dest)
    clips={}
    colors=set()
    for view in ['front','right_front_45']:
        paths=sorted((base/view).rglob('frame_*.png'))
        assert len(paths)==8
        clips['wave_'+view]=[dict(file=f.relative_to(base).as_posix(),frames=1) for f in paths]
        for f in paths:
            b=read_png_rgba8(f)[2]
            colors.update(b[i:i+3].hex() for i in range(0,len(b),4) if b[i+3])
    path=base/'hero.json'
    path.write_text(json.dumps(dict(canvas=[96*k,144*k],anchor=[48*k,138*k],palette=sorted(colors),fps=24,clips=clips)))
    result=check_manifest(path,tier)
    assert result['ok'],result['errors'][:2]
    bpy.ops.wm.read_factory_settings(use_empty=False)
    s=bpy.context.scene
    s.frame_end=24
    _,planes=build_player(s,path,[(1,'wave','front',False),(9,'wave','right_front_45',True)],tier)
    for f in list(range(1,25))+[17,9,1,24,8]:
        s.frame_set(f)
        target=clips['wave_front' if f<9 else 'wave_right_front_45'][(f-1)%8]['file']
        for prop in ['hide_render','hide_viewport']:
            assert [n for n,o in planes.items() if not getattr(o,prop)]==[target]
    print('PASS',source,tier,result['warnings'])

if __name__ == "__main__":
    for source in ("native","sprite_sheet"):
        for tier,k in (("normal",1),("close",2)):
            with tempfile.TemporaryDirectory() as folder:
                verify(source,tier,k,Path(folder))
