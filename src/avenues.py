"""Repeated fixtures and paving on the two south campus avenues.

Lamp geometry based on the southern plaza photograph and campus scenes
16511494 and 16511499. Permanent features rather than festival banners.
"""
from math import pi, sin, cos, tau
from geo import G, make_mesh, link, sidefaces
INK='#2D373C'; BRONZE='#9D7847'; BRASS='#BE9A5F'; BASE='#4F5554'
AMBER='#F7EAD4'

def _flare(g,x,y,z,h,r1,r2,col,n=8):
    vertices=[(x+r*cos(tau*(i+.5)/n),y+r*sin(tau*(i+.5)/n),a)
              for a,r in ((z,r1),(z+h,r2)) for i in range(n)]
    g.mesh(vertices,sidefaces(n),col)

def _crown(g):
    # Stepped cast-iron base and fluted shaft. Opposite rising S arms.
    for z,h,r,col in ((.161,.276,.224,BASE),(.346,.109,.198,INK),
                      (.556,.366,.157,INK),(.739,.089,.169,BRONZE),
                      (2.384,3.26,.081,INK),(3.837,.062,.138,BRASS),
                      (3.948,.162,.119,BRONZE),(4.113,.13,.079,BRASS)):
        g.cyl((0,0,z),r,h,col,10)
    _flare(g,0,0,.766,.19,.136,.091,INK)
    _flare(g,0,0,3.798,.175,.094,.179,BRONZE)
    _flare(g,0,0,4.166,.178,.091,.141,BRASS)
    for s in (-1,1):
        def arc(profile,w):
            p=[(0,s*y,z) for y,z in profile]
            for a,b in zip(p,p[1:]):g.beam(a,b,w,BRONZE,6)
        arc([(.043,4.389),(.21,4.445),(.268,4.392),(.342,4.275),(.453,4.151),
             (.577,4.098),(.663,4.129),(.723,4.235),(.724,4.345)],.036)
        arc([(.056,4.154),(.225,4.256),(.29,4.321),(.355,4.302),(.39,4.23)],.026)
        g.ell((0,s*.562,4.092),(.058,.074,.053),BRASS,7,3)
    for i in (-1,0,1):
        y=.727*i;z=4.307 if i else 4.715
        if not i:g.cyl((0,0,4.467),.065,.49,BRONZE,8)
        g.cyl((0,y,z),.134,.084,BRONZE,6)
        _flare(g,0,y,z+.039,.427,.126,.222,AMBER,6)
        for j in range(6):
            a=(j+.5)*tau/6
            g.beam((.126*cos(a),y+.126*sin(a),z+.044),(.225*cos(a),y+.225*sin(a),z+.469),
                   .012,BRONZE,5)
        g.cyl((0,y,z+.47),.241,.062,BRONZE,6)
        _flare(g,0,y,z+.50,.165,.263,.061,BASE,6)
        g.cyl((0,y,z+.664),.076,.051,BRASS,8)
        g.ell((0,y,z+.719),(.043,.043,.063),BRASS,7,4)

def _bin(g):
    g.box((0,0,.094),(1.10,.543,.153),'#373B3D')
    for s in (-1,1):
        x=s*.254
        g.box((x,0,.466),(.458,.497,.667),'#2B4940')
        g.box((x,0,.995),(.518,.582,.096),'#485450')
        g.box((x,.142,.838),(.256,.097,.249),INK)
        g.box((x,-.251,.653),(.117,.018,.093),'#859C93')
        g.box((x,-.253,.568),(.143,.012,.016),'#8EABA2')
    g.box((0,0,.467),(.062,.52,.722),INK)

def _cone(g):
    g.box((0,0,.069),(.392,.384,.068),INK)
    for k in range(6):
        _flare(g,0,0,.102+k*.092,.094,.146-k*.019,.127-k*.019,
               '#D66D39' if k in (0,2,3,5) else '#F4E7D4',8)
    g.cyl((0,0,.665),.045,.039,'#434846',8)

def _markings(g):
    g.group('金杏大道 · 路口标线')
    for x in (398.1,465.,542.7,664.52,679.2,814.35):
        for k in range(-4,5):
            g.box((x,-117+k*.829,.072),(3.31,.42,.014),'#EAE7D9')
    for s in (-1,1):
        x,y=672+s*12.29,-117+s*1.952
        g.box((x-s*2.63,y,.07),(.24,3.77,.012),'#E4E3D9')
        pts=[(-1.91,-.136),(.34,-.136),(.34,-.493),(1.74,0),
             (.34,.493),(.34,.136),(-1.91,.136)]
        g.poly([(x-a*s,y-b*s) for a,b in pts],.066,.081,'#EFECD8')
        g.box((x+.274*s,y-.471,.073),(.226,.881,.013),'#EFECD8')
        g.poly([(x+.272*s-.371,y-.71),(x+.272*s+.371,y-.71),
                (x+.272*s,y-1.412)],.067,.08,'#EEEADD')
        for j in range(12):
            g.box((x+s*(5.4+j*.249),-117,.067),(.258,.144,.019),'#D9B96C')
    # Granite sidewalks have narrow brick-coloured cross joints at tree spacing.
    g.group('林荫道 · 石板铺装与砖红分缝')
    for y,x0,x1,d in ((-117,100,818,4.5),(22,256,665,5)):
        for x in range(x0,x1,6):
            if (y==-117 and (abs(x-605)<28 or abs(x-672)<13 or abs(x-403)<8 or abs(x-537)<8)
                or y==22 and (abs(x-331)<11 or abs(x-559)<8 or abs(x-395)<9 or abs(x-537)<7)):
                continue
            for s in (-1,1):
                g.box((x,y+s*(d+.98),.05),(.198,1.66,.014),'#986550')

def build(c):
    for name,builder,points in (
        ('金杏大道 · 三枝庭灯',_crown,[(x,-117+side,0) for side in (-5.29,6.02)
         for x in list(range(99,237,28))+list(range(263,401,28))+[419,450,478,517,549,570,587,623,646,686,725,752,797]]),
        ('银杏大道 · 三枝庭灯',_crown,[(x,22+side,0) for side in (-6.4,5.77)
         for x in [260,283,307,353,377,412,442,472,502,523,580,610,644]]),
        ('校园 · 双斗果皮箱',_bin,[(x,y,a) for x,y,a in ((326.41,15.76,pi),(366,15.73,pi),
         (556,-111.41,0),(451,-111.48,0),(467,-122.33,pi),(645,-111.45,0),(682,-111.95,0),
         (387,28.1,0),(704,-111.42,0),(528,28.25,0),(182,-111.76,0))]),
        ('金杏大道 · 南缘路锥',_cone,[(x,-120.86,.163*(j%4)) for j,x in enumerate(
         (654.21,658.56,662.86,665.17,668.27,671.21,674.05,677.16,680.31,683.34,686.33,689.44))])):
        h=G();builder(h)
        mesh=make_mesh(name,h.v,h.f,h.c)
        for x,y,turn in points:link(c.c[12],name,mesh,(x,y,.025),turn)
    _markings(c.street)
