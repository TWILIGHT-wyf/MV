"""Standalone DS-003 checks. Run with python tests/check_patterns.py."""
from pathlib import Path
import hashlib
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
state = random.getstate()
from modules.pixel_patterns import generate_pattern

SIZES = {'slate':(195,156), 'wine':(132,108), 'wood':(80,128), 'amber':(80,128), 'metal':(64,64)}
digest = hashlib.sha256()
for name,(w,h) in SIZES.items():
    tile = generate_pattern(name)
    other = generate_pattern(name,seed=1998)
    assert tile == other and tile != generate_pattern(name,seed=999)
    assert len(tile)==h and len({id(row) for row in tile+other})==2*h
    for y,row in enumerate(tile):
        assert len(row)==w and all(type(i) is int and 0<=i<=5 for i in row)
        digest.update(bytes(row))
        if name in ('slate','wine'):
            bw,bh=(39,26) if name=='slate' else (22,9)
            shift=11 if name=='wine' and y//9%2 else 0
            assert all(v==0 for x,v in enumerate(row) if y%bh==0 or (x-shift)%bw==0)
    assert tile[0]!=tile[-1] and any(row[0]!=row[-1] for row in tile)
for args,error in [({'kind':'unknown'},ValueError),({'kind':None},ValueError),
                   ({'kind':'metal','seed':False},TypeError),({'kind':'wine','seed':.4},TypeError)]:
    try:
        generate_pattern(**args)
    except error:
        continue
    raise AssertionError(args)
assert random.getstate()==state
if '--child' not in sys.argv:
    second=subprocess.check_output([sys.executable,'-B',__file__,'--child'],text=True)
    assert second.strip()==digest.hexdigest()
print(digest.hexdigest())
