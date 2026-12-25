"""CH-006 V4: one fabric surface per trouser leg, eased across the knee."""
from math import sin


def smooth(t):
    t = min(1.,max(0.,t))
    return t*t*(3-2*t)


def trouser(skin,side,h,depth):
    near = side=='near'
    pixels = {}
    for y in range(7,68):
        # Relaxed thigh, knee crease, wider fabric gathered at the loafer.
        left,right = 7,7
        if y>=42:
            left,right = 9,9
        elif y>=35:
            left,right = 8,8
        elif y>=31:
            left,right = 7,8
        elif y>=27:
            left,right = 7,7
        elif y<=14:
            left,right = 8,7
        if y in (31,32,13):
            left -= 1
        if y in (9,10,11,12):
            right += 1
        for x in range(-left,right+1):
            c = '1' if near else '0'
            if not near and -left+1<=x<=right-3:
                c = '1'
            # Broken highlights, knee compression folds and hem turn-up.
            if -left+1<=x<=-2+round(1.6*sin(y*.24)):
                c = '2' if near else '6'
            if near and -left+2<=x<=-left+3 and 39<=y<=51:
                c = '3'
            if y>=38 and 2<=x<=4 and y<48+x:
                c = '0'
            if 26<=y<=39:
                if -6<=x<=1 and y-x//2==32:
                    c = '0'
                if -6<=x<=-2 and y-x//2==33:
                    c = '3' if near else '2'
                if -3<=x<=5 and y+x//3==30:
                    c = '2'
            if 9<=y<=18 and -6<=x<=3:
                if y-x//3 in (11,15):
                    c = '0'
                elif y-x//3 in (12,):
                    c = '3' if x<1 and near else '2'
            if x in (-left,right) or y==7:
                c = '0'
            if near and x==-left and (16<y<25 or 36<y<42):
                c='v'
            if not near and x==right and 15<=y<=27:
                c='r'
            pixels[x,y]=c

    def weights(x,y):
        thigh = smooth((y-23)/23)
        cuff = .65*smooth((14-y)/7)
        return {'Thigh.'+side:thigh,'Shin.'+side:1-thigh-cuff,
                'Foot.'+side:cuff}

    def rest(x,y):
        # Blend the two bone axes over the same interval as the skin weights.
        t = weights(x,y)['Thigh.'+side]
        center = h+8*(t*(63-y)+(1-t)*(y-6))/28.5
        return center+x,y

    obj = skin('Trouser.'+side,pixels,depth,weights,rest)
    obj.modifiers[0].use_deform_preserve_volume = True
    return obj


def stride(j):
    # Load, lift, pass, extend, plant. The swing toe trails the bent knee.
    return [(62.35,0,0,0),(63.05,5,3,-11),(64.65,27,5,-8),
            (64,52,2.6,5),(62.35,64,0,0)][j]
