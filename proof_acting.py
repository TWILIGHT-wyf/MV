"""Run Blender in background mode with -- street, office, entry, or stage."""
from pathlib import Path
import sys
from importlib import import_module

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
part = sys.argv[sys.argv.index('--')+1]
if part not in ('office','street','entry','stage'):
    raise ValueError(part)
import_module('modules.acting_'+part).build()

