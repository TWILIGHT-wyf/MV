"""Frame-accurate Cut 03 patch and packet validation. Keep the original AAC."""
import argparse
from encode_recut import MOVIE as BASE, ROOT, join

CACHE=ROOT/'renders/cut03'
MOVIE=ROOT/'output/Parallel_01_10_cut03_640x360.mp4'
SECTIONS=[(BASE,0,298),(CACHE/'street.mp4',0,315),(BASE,613,889),
          (CACHE/'pedal.mp4',0,77),(BASE,966,1056),
          (CACHE/'stage.mp4',0,428),(CACHE/'return.mp4',0,76)]

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    join(parser.parse_args().check, SECTIONS, BASE, MOVIE, CACHE)
