"""Keep B3 expressions rigid while the shoulders and neck rotate."""
from math import cos,sin,radians
from modules import acting_phrases as m, concert_pedal as pedal
a=m.art


def frames(name):
    if name!='Drive':
        return m.exposures(name)
    return sorted({f for f in m.exposures(name) if f<114 or f>=182}
        |set(range(131,182,2))|{f+i for f in pedal.ACCENTS for i in (-1,0,1,2) if f+i>=131})


def cel(name,f):
    data=[]
    def capture(tilt,lid,wind,x,y,look):
        data.extend((tilt,lid,wind,x,y,look))
    if name=='Drive' and 131<=f<182:
        body=pedal.follow_pose(f,capture)
        lean=a.value(f,[(k[0],k[2]) for k in pedal.FOLLOW])
        hip,sink=-4,a.value(f,[(k[0],k[1]) for k in pedal.FOLLOW])
    else:
        body=m.pose(name,f,capture)
        step=m.gesture(name,f)[1]
        lean,hip,sink=step.lean,step.hip,step.sink
    tilt,lid,wind,x,y,look=data
    # Read the original expression once. Do not rotate it on the coarse body grid.
    a.b.grid=a.a.BLANK()
    a.expression(0,lid,wind,0,0,look)
    face=a.b.grid
    a.b.grid=body
    rows=[[v for c in r for v in (c,c)] for r in body for _ in range(2)]
    c,s=cos(radians(lean)),sin(radians(lean))
    u=50+hip+(x-1)*c-(y-36)*s
    v=67+sink+(x-1)*s+(y-36)*c
    angle=radians(max(-23,min(23,lean*.68+tilt)))
    c,s=cos(angle),sin(angle)
    for j in range(max(0,int(v*2)-70),min(288,int(v*2)+41)):
        dy=j*.5-.25-v
        for i in range(max(0,int(u*2)-53),min(192,int(u*2)+53)):
            dx=i*.5-.25-u
            ix,iy=round(49+c*dx+s*dy),round(31+c*dy-s*dx)
            if 0<=iy<144 and 0<=ix<96 and face[iy][ix]!='.':
                if iy>30 and rows[j][i] in 'jklot' and dx>6:
                    continue
                rows[j][i]=face[iy][ix]
    return rows


def generate(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name in m.LENGTHS:
        keys=frames(name)
        grid=[['.']*3072 for _ in range(288*((len(keys)+15)//16))]
        for i,f in enumerate(keys):
            g=cel(name,f)
            assert all(r[0]==r[-1]=='.' for r in g) and set(g[0]+g[-1])=={'.'},(name,f)
            for j,row in enumerate(g):
                grid[(i//16)*288+j][(i%16)*192:(i%16+1)*192]=row
        a.b.png(folder/(name+'.png'),grid)
        print(name,len(keys),flush=True)


if __name__=='__main__':
    generate(a.ROOT/'renders/cut04')
