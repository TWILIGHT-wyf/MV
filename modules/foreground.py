"""Short pedestrian refuge on the center stripe, with raised reflectors."""
def add_foreground(kit):
    mesh = kit.Batch()
    enamel = kit.pigment('192336',0,.23,.52)
    silver = kit.pigment('657588',0,.26,.69)
    amber = kit.lit('ffa545',1.45)
    red = kit.lit('f73925',1.8)
    # The angled end of a narrow island exposes the side of the rail on approach.
    def center(y):
        return -3.28 + .34*(y+2.21)
    for i in range(15):
        y = -5.69+i*.24
        mesh.box(center(y),y,.075,.52,.24,.15,kit.pigment('48516a'))
    for y in (-5.57,-3.89,-2.21):
        x = center(y)
        mesh.rod((x,y,.15),(x,y,1.16),.076,enamel,12)
        mesh.rod((x,y,.15),(x,y,.37),.116,enamel,12,.095)
        for z,mat in ((.42,silver),(.77,amber),(.89,amber),(1.09,silver)):
            mesh.rod((x,y,z),(x,y,z+.054),.079,mat,12)
        mesh.rod((x,y,1.16),(x,y,1.21),.091,enamel,12,.061)
        mesh.rod((x,y-.07,1.024),(x,y-.092,1.024),.047,red,12)
    for z in (.62,1.04):
        mesh.rod((center(-5.57),-5.57,z),(center(-2.21),-2.21,z),.038,enamel,10)
        mesh.rod((center(-5.57),-5.57,z+.035),(center(-2.21),-2.21,z+.035),.006,silver,6)
    return mesh.finish('Rain rail / foreground','09   Foreground',bevel=.005)
