"""Keep the supplied audio and the untouched opening and reprise."""
import argparse
from encode_recut import ROOT, join
from encode_concert import MOVIE as BASE

CACHE=ROOT/'renders/cut04'
MOVIE=ROOT/'output/Parallel_01_10_cut04_640x360.mp4'
SECTIONS=[(BASE,0,670),(CACHE/'band.mp4',0,814),(BASE,1484,1560)]

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    join(parser.parse_args().check,SECTIONS,BASE,MOVIE,CACHE)
