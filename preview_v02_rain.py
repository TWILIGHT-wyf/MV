"""Reuse the validated DS-001 encoder with isolated input and output paths."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import render_preview


if __name__ == '__main__':
    render_preview.BLEND_FILE = ROOT / 'marunouchi_v02_rain.blend'
    render_preview.OUTPUT_FILE = ROOT / 'previews' / 'v02_rain' / 'rain.mp4'
    render_preview.main()
