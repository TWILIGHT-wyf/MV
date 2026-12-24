"""Reuse the validated DS-001 encoder with isolated input and output paths."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import render_preview


if __name__ == '__main__':
    render_preview.BLEND_FILE = ROOT / 'marunouchi_patterns.blend'
    render_preview.OUTPUT_FILE = ROOT / 'previews' / 'patterns' / 'patterns.mp4'
    render_preview.main()
