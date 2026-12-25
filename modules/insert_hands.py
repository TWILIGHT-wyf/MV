"""CH-008 V3. Delicate pinch grips authored at insert resolution."""
from modules.insert_art import Cel

INK='482539'
RIM='914450'
ROSE='cf7368'
WARM='efa081'
SKIN='ffc6a3'
GLOW='ffe1be'


def palm():
    a=Cel()
    p,l=a.poly,a.line
    # Dorsal plane. The proximal joints form an arc across the palm.
    p(INK,-44,43,-34,23,-31,6,-25,-10,-17,-19,-8,-17,0,-10,4,2,
      3,13,-6,25,-16,32,-26,52)
    p(ROSE,-42,43,-33,23,-30,6,-24,-10,-17,-18,-9,-16,0,-9,3,4,
      1,13,-7,24,-17,31,-27,50)
    p(WARM,-40,40,-32,22,-29,5,-23,-9,-16,-16,-8,-13,1,2,-1,13,
      -9,23,-20,31,-29,47)
    p(SKIN,-38,38,-31,21,-28,5,-23,-8,-17,-14,-10,-11,-3,0,-5,11,
      -13,20,-23,27,-31,41)
    l(GLOW,-32,24,-29,14,-28,7,-24,-4)
    # Each finger changes direction at two joints. Taper the pads and
    # light the upper facets separately to keep the silhouette legible.
    digits=[
        ((-6,10),(3,5),(9,3),(13,3)),
        ((-9,2),(4,-7),(14,-11),(21,-11)),
        ((-14,-6),(0,-18),(14,-24),(23,-24)),
        ((-19,-13),(-10,-26),(1,-34),(10,-35))]
    for k,pts in enumerate(digits):
        size=3 if k==0 else 4
        for color,extra,dy in [(RIM,1,0),(WARM,0,0),(SKIN,-1,-1)]:
            for i,((x,y),(u,v)) in enumerate(zip(pts,pts[1:])):
                n=max(abs(u-x),abs(v-y))
                for j in range(n+1):
                    r=size+extra+int(i==0 and j<n//3)-int(i==2 and j>n//2)
                    cx,cy=round(x+(u-x)*j/n),round(y+(v-y)*j/n)+dy
                    a.disk(color,cx,cy,r)
        x,y=pts[0]
        p(SKIN,x-6,y+6,x-3,y-2,x+1,y-3,x+2,y+2)
        l(GLOW,x-2,y-2,x,y-3,x+2,y-3)
        x,y=pts[1]
        l(GLOW,x-2,y-2,x+1,y-3,x+3,y-3)
        l('e4947e',x,y+1,x+1,y+2)
        x,y=pts[3]
        p('da827b',x-5,y-1,x-3,y-3,x+1,y-2,x+2,y,x,y+1,x-4,y+1)
        p('ffbeac',x-4,y-1,x-3,y-2,x+1,y-2,x+1,y,x-3,y)
        l('ffe6cb',x,y-2,x+1,y-1)
    # Unite the knuckles into a single fan tapering toward the wrist.
    p(SKIN,-29,11,-24,-6,-18,-17,-15,-18,-15,-11,-10,-9,-10,-4,
      -5,-2,-6,4,-2,6,-4,12,-14,19,-25,25)
    p('f7b18d',-28,23,-17,4,-10,-4,-17,9)
    p('f7b18d',-22,23,-13,11,-6,6,-12,13)
    l(GLOW,-26,9,-21,-6,-17,-13)
    l(WARM,-24,19,-18,14,-12,10)
    l(GLOW,-25,17,-20,10,-15,5)
    l(ROSE,-28,35,-25,30,-21,27)
    # Short shirt cuff following the tapered wrist.
    p('352233',-50,44,-41,29,-32,32,-19,39,-14,44,-23,60)
    p('d9ab92',-48,43,-40,31,-31,34,-17,44,-25,58)
    p('fff0d2',-45,39,-40,31,-31,35,-19,43,-22,47,-33,40)
    l('b98a7f',-41,34,-33,37,-20,45)
    p('151324',-123,155,-46,36,-32,41,-14,51,-65,170)
    p('3c394c',-118,155,-45,38,-32,43,-16,52,-67,168)
    p('242337',-83,117,-46,59,-52,74,-25,48,-17,52,-69,168)
    p('575266',-84,100,-45,39,-37,42,-47,49,-51,57)
    l('75849d',-63,67,-45,39,-38,42)
    l('211d31',-47,43,-32,49,-20,57)
    for x,y in ((-38,53),(-45,64)):
        a.disk('131223',x,y,3)
        a.disk('302d40',x,y-1,2)
        l('746b80',x-1,y-2,x,y-2)
    return a


def thumb():
    a=Cel()
    p,l=a.poly,a.line
    # Diagonal shaft, lightly bent distal joint and narrow rounded nail.
    p(RIM,-28,18,-23,5,-18,-2,-11,-7,-5,-13,1,-17,8,-24,13,-26,
      17,-25,19,-22,19,-19,16,-14,9,-8,4,-5,-1,1,-5,10,-12,19,-19,24)
    p(WARM,-30,22,-25,9,-20,2,-13,-5,-6,-11,1,-16,9,-23,14,-25,
      17,-24,18,-21,16,-16,9,-10,3,-6,-3,0,-7,9,-14,18,-21,24,-31,30)
    p(SKIN,-30,21,-24,9,-18,1,-11,-5,-5,-11,2,-16,10,-23,14,-24,
      14,-19,7,-12,1,-8,-5,-2,-11,9,-19,18,-26,24,-31,27)
    p(ROSE,-19,23,-10,13,-5,4,-1,1,-5,11,-11,18)
    l(GLOW,-22,6,-16,0,-10,-4,-6,-9)
    l('d48978',-2,-12,1,-11,3,-8)
    l('eb9a87',1,-14,3,-13)
    p('b25f63',5,-16,10,-22,15,-24,18,-22,17,-18,10,-12,7,-12,5,-14)
    p('f6afa4',6,-16,11,-21,15,-23,17,-21,16,-18,10,-13,7,-13)
    p('ffd2bd',7,-16,12,-21,16,-22,13,-18,9,-15)
    l('fff1d9',13,-22,15,-23,17,-21,17,-20)
    # Blend into the thenar pad before the wrist.
    a.ink={(x,y):c for (x,y),c in a.ink.items() if y<19-(x+23)*.5}
    return a
