"""Entrance promenade and planting, based on the university spring fly-through."""
from math import cos,sin,pi,tau,atan2
import random

def flag(g,x,y):
    g.group('旗台 · 石阶与不锈钢旗杆')
    for j,(w,d,h,col) in enumerate([(5.26,3.26,.15,'#BBBEB7'),(4.72,2.75,.18,'#B8AEA8'),(4.2,2.18,.37,'#963C33')]):
        g.box((x,y,(.04,.19,.37)[j]+h/2),(w,d,h),col)
    g.cyl((x,y,8.55),.086,16.32,'#B7B9B9',16)
    g.ell((x,y,16.75),(.142,.142,.142),'#BC9C59')
    g.group('旗面 · 起风')
    # The stars and cloth belong to a single tessellated sheet. Constrained
    # edge loops keep their silhouettes intact when the wind deforms the flag.
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    width=3.63;unit=width/30
    def cloth(u,w):
        f=u/30.
        fold=.144*f*sin(.348*u+.067*w)+.048*f*sin(.873*u-.04*w)
        return x+.062+u*unit, y+.064*u*unit+fold,16.49-w*unit-.126*f*f+.053*f*sin(.35*u-.12*w)
    controls=[(0,0),(30.,0),(30.,20.),(0.,20.)]
    rings=[[0,1,2,3]]
    for u,v,R in [(5,5,3),(10,2,1),(12,4,1),(12,7,1),(10,9,1)]:
        theta=atan2(5-v,5-u) if R==1 else -pi/2
        start=len(controls)
        for j in range(10):
            r=R if j%2==0 else R*.381966011
            a=theta+j*pi/5
            controls.append((u+r*cos(a),v+r*sin(a)))
        rings.append(list(range(start,start+10)))
    controls.extend((.375*i,j*.5) for i in range(81) for j in range(41) if (i not in (0,80) or j not in (0,40)))
    verts,_,faces,_,_,ids=delaunay_2d_cdt([Vector(t) for t in controls],[],rings,1,.0001)
    surface=[cloth(u,w) for u,w in verts]
    assert min(v[2] for v in surface)>13.7
    assert set(t for tile in ids for t in tile)==set(range(6))
    g.mesh(surface,faces,'#E21728')
    g.c[-len(faces):]=['#FFDE3D' if len(tile)>1 else '#E21728' for tile in ids]

def _clip_y(poly, y_cut, keep_above=True):
    if not poly:
        return []
    out = []
    for i, cur in enumerate(poly):
        prv = poly[i - 1]
        cur_in = cur[1] >= y_cut if keep_above else cur[1] <= y_cut
        prv_in = prv[1] >= y_cut if keep_above else prv[1] <= y_cut
        if cur_in != prv_in:
            t = (y_cut - prv[1]) / (cur[1] - prv[1])
            out.append((prv[0] + (cur[0] - prv[0]) * t, y_cut))
        if cur_in:
            out.append(cur)
    return out


def _cone_frustum(g, x, y, z0, h, r0, r1, col, n=10):
    from math import tau
    verts = [(x + r * cos(tau * i / n), y + r * sin(tau * i / n), z)
             for z, r in ((z0, r0), (z0 + h, r1)) for i in range(n)]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    g.mesh(verts, faces, col)


def _forecourt_cone(g, x, y, z0=.053):
    g.box((x, y, z0 + .04), (.40, .40, .08), '#2B3032')
    _cone_frustum(g, x, y, z0 + .08, .26, .165, .105, '#B63E32', 10)
    _cone_frustum(g, x, y, z0 + .34, .11, .105, .075, '#F0EDE4', 10)
    _cone_frustum(g, x, y, z0 + .45, .20, .075, .028, '#B63E32', 10)


def _iron_horse(g, x, y, length=2.0, angle=0.0, z0=.053):
    """Black movable barrier (2.0m long, 1.05m high) with yellow/black feet."""
    ca, sa = cos(angle), sin(angle)
    def bx(dx, dy, dz, sx, sy, sz, col):
        px, py = x + dx * ca - dy * sa, y + dx * sa + dy * ca
        g.box((px, py, z0 + dz), (sx, sy, sz), col, angle)
    for dx in (-length * .45, length * .45):
        bx(dx, 0, .56, .065, .065, .96, '#252B2E')
        for fy in (-.22, .22):
            bx(dx, fy, .06, .24, .24, .12, '#D4AE3B')
            bx(dx, fy, .135, .17, .17, .03, '#2B3032')
    bx(0, 0, 1.015, length, .065, .07, '#252B2E')
    bx(0, 0, .54, length, .055, .055, '#252B2E')
    for k in range(6):
        dx = -length * .36 + k * (length * .72 / 5)
        bx(dx, 0, .78, .03, .03, .42, '#252B2E')


def forecourt(c,g):
    """The grey apron outside the tower is continuous up to the marble plaque."""
    g.group('门外广场 · 浅灰石铺装')
    c.reserve(605,-194,94,30)
    # A slightly flared entrance meets the paved sidewalk of Dajian Road.
    outline = [(568.4,-180.74),(641.6,-180.74),(642.25,-191.1),(630.88,-199.57),
               (628.47,-207.84),(581.53,-207.84),(579.12,-199.57),(567.75,-191.1)]
    g.poly(_clip_y(outline, -194.0, True), .009, .053, '#B0B0AE')
    # Beyond y=-194, #01 shows deep asphalt parking rather than pale stone slabs.
    g.group('门外广场 · 深沥青停车场')
    g.poly(_clip_y(outline, -194.0, False), .009, .053, '#525C62')
    g.group('门外广场 · 浅灰石铺装')
    for x in (591.92,618.08):
        y_lo, y_hi = -195.62 - 24.32 * .5, -195.62 + 24.32 * .5
        y_lo = max(y_lo, -194.0)
        g.box((x, (y_lo + y_hi) * .5, .059), (.18, y_hi - y_lo, .012), '#A19E99')
    for k in range(6):
        y=-185.24-k*4.28
        if y < -194.0:
            continue
        width=70 if k<=1 else 63 if k==2 else 51 if k==3 else 46.55
        g.box((605,y,.059),(width,.116,.012),'#AAA9A3')
    # Two staggered rows of iron horses on either flank, keeping x in [596,614] open.
    g.group('门外广场 · 交错黑色铁马阵与红白锥')
    for k in range(8):
        _iron_horse(g, 579.0 + k * 2.14, -200.5, 2.0, 0.0, .053)
        _iron_horse(g, 615.0 + k * 2.14, -200.5, 2.0, 0.0, .053)
    for k in range(7):
        _iron_horse(g, 580.07 + k * 2.14, -196.5, 2.0, 0.0, .053)
        _iron_horse(g, 616.07 + k * 2.14, -196.5, 2.0, 0.0, .053)
    for x, y in ((577.0, -200.5), (633.0, -200.5), (577.5, -196.5), (632.5, -196.5),
                 (575.5, -202.6), (634.5, -202.6), (576.2, -194.6), (633.8, -194.6)):
        _forecourt_cone(g, x, y, .053)
    # The gate is set back from the boundary. Stop the side fences at the lodges.
    g.group('南门两翼围墙 · 砌石基座与竖向铁栏')
    for side in (-1,1):
        line=[(605+side*35,-182),(605+side*43,-182),(605+side*43,-204)]
        for (x,y),(xx,yy) in zip(line,line[1:]):
            dx=xx-x;dy=yy-y;L=(dx*dx+dy*dy)**.5
            a=atan2(dy,dx)
            for z,w,h,co in ((.353,.47,.65,'#AAA99E'),(.721,.50,.115,'#B4B1A9'),(1.08,.08,.066,'#555D60'),(1.841,.09,.093,'#555D60')):
                g.box((x+dx/2,y+dy/2,z),(L,w,h),co,a)
            n=round(L/3.68)
            for k in range(n+1):
                if k==n and dx!=0:continue
                u=x+k*dx/n;v=y+k*dy/n
                g.box((u,v,1.181),(.67,.67,2.33),'#934B3D')
                g.box((u,v,2.39),(.815,.82,.135),'#B8BBBA')
            m=round(L/.22)
            for k in range(m):
                g.box((x+k*dx/m,y+k*dy/m,1.373),(.047,.047,1.246),'#3F4745')
        for i in range(3):
            x=605+side*(34.68+i*2.72)
            c.plants.plant(x,-185.2,4.2+(i%2)*1.14,'broad')
        # Low flower edging. Leave both traffic lanes and the pedestrian path clear.
        for i in range(3):
            u=605+side*(25.2+i*4.14)
            g.box((u,-186.54,.242),(3.99,1.035,.411),'#868880')
            g.box((u,-186.54,.556),(3.81,.944,.371),'#3E603A')
            for k in range(9):
                g.ell((u+.41*(k-4),-186.54,.784),(.30,.44,.177+.028*cos(k*2.08)),
                      ('#9D353B','#BD4854','#B4454B')[k%3],7,3)


def garden(c,g):
    """Pair of half-round planted beds. Leave the gatehouses and central drive clear."""
    r=random.Random(20260321)
    forecourt(c,g)
    g.group('两翼半圆花坛')
    c.pad(605,-151.93,99,59.9,'#BEB8AB',.018)
    for side in (-1,1):
        x=605+side*21.45;y=-150.28
        for j,(rd,h,co) in enumerate([(26.5,.135,'#ADA595'),(25.9,.246,'#829E54'),(22.2,.253,'#56763E'),
                         (21.3,.26,'#99785E'),(18.3,.28,'#849E4D'),(15.6,.291,'#784341'),(14.5,.306,'#779946')]):
            pts=[(x+side*rd*.94*cos(a),y+rd*sin(a)) for a in [-pi/2+pi*t/48 for t in range(49)]]
            g.poly(pts,.025,h,co)
        for rad,h,col in [(25.47,.46,'#436137'),(21.7,.29,'#587642'),(15.15,.48,'#792E42')]:
            for j in range(82):
                a=-1.552+3.104*j/81
                g.ell((x+side*rad*.94*cos(a),y+rad*sin(a),.245+h*.27),(.64,.68,h*r.uniform(.80,1.2)),col,6,3)
        for i in range(4):
            c.plants.plant(605+side*(30+6.5*i),-131.5,7+r.random()*2.1,'palm')
        for i in range(3):
            c.plants.plant(605+side*17.5,-146+i*7.2,1.45,'bush',.04)
        # Open sidewalks along both gatehouses and the white arrows on the inbound lane.
        xx=605+side*13
        g.box((xx,-152,.056),(.21,52,.072),'#B6ADA4')
        xx=605+side*5.28
        for k in (-.61,.61):
            g.box((605+side*5.33+k*.16,-152.05,.079),(.055,50,.012),'#E8E1D4')
        for yy in (-168,-140):
            for dx in (-2.2,3.56):
                u=xx+side*dx
                shape=[(-.15,-2.3),(.15,-2.3),(.15,.26),(.77,.26),(0,2.34),(-.77,.26),(-.15,.26)]
                g.poly([(u+a*side,yy+b*side) for a,b in shape],.072,.085,'#F2EEE0')
    c.reserve(605,-153,105,65)
    # The flag base can be seen between the crosswalk and the centrepiece.
    flag(g,605,-102)
    g.group('南门广场 · 石材边带与花箱')
    for s in (-1,1):
        for k in range(6):
            x=605+s*(19.4+2.3*k)
            g.box((x,-123.4,.03),(.57,4.0,.020),'#B7ABA3')
        for x0,y0 in [(22,-108),(21,-99),(20.9,-46)]:
            x=605+s*x0
            g.box((x,y0,.27),(5.2,1.62,.52),'#BAA697')
            g.box((x,y0,.64),(5.04,1.5,.38),'#4D763D')
            for i in range(11):
                g.ell((x-2.16+.425*i,y0,.86),(.34,.41,r.uniform(.17,.28)),r.choice(['#AD4344','#E5A549','#CD4752']),6,3)

def enrich(c):
    """Curb joints, crosswalks and matching planting on the two main avenues."""
    from plan import _dist2,inside
    g=c.street
    g.group('慢行带与盲道')
    # Alternating coloured paving, kerbs at the ends of long avenues.
    for y,lo,hi,span in [(-117,97,816,4.5),(22,254,654,5),(184,99,383,3.5)]:
        for side in (-1,1):
            start=lo
            for x in range(lo,hi):
                if (abs(x-605)<28 and y==-117) or (abs(x-331)<10 and y==22): continue
                if any(a!=b and abs(a[1]-b[1])>2 and _dist2(x,y+side*span,a,b)<(.5*w+1)**2 for a,b,w in c.paths):continue
                g.box((x,y+side*(span+.125),.078),(1.001,.25,.10),'#BBB9AD')
                if x%3 != 1:g.box((x,y+side*(span+1.28),.041),(1.001,.27,.017),'#C1AC80')
    import avenues
    avenues.build(c)
    g.group('南门外街道与开口')
    for side in (-1,1):
        g.box((605+side*19.43,-208.10,.073),(7.44,.27,.06),'#BBB9B3')
    # Trees tend to be denser in the residential courts than around ceremonial axes.
    r=random.Random(242391)
    from collections import defaultdict
    grid=defaultdict(list)
    for o in c.c[11].objects:
        if o.name.startswith(('阔叶','香樟','银杏','棕榈','垂柳')):
            x,y,z=o.location
            grid[int(x//10),int(y//10)].append((x,y,o.scale.z*9.9))
    def seed(x,y,h,k):
        if not inside(x,y):return
        if any(a-.4<x<b+.4 and t-.4<y<u+.4 for a,t,b,u in c.reserved):return
        if any(abs(x-a)<h*.33+w/2 and abs(y-b)<h*.33+d/2 for _,a,b,w,d in c.rectangles):return
        if any(_dist2(x,y,a,b)<(w/2+.52)**2 for a,b,w in c.paths):return
        a,b=int(x//10),int(y//10)
        if any((x-u)**2+(y-v)**2<((z+h)*.279)**2 for i in (-1,0,1) for j in (-1,0,1) for u,v,z in grid[a+i,b+j]):return
        grid[a,b].append((x,y,h)); c.plants.plant(x,y,h,k)
    for x,y,w,d in [(281,237,328,183),(163,3,123,189),(-146,-28,109,215),(840,-6,117,337),
                    (694,222,256,141),(670,74,319,43),(524,-165,225,58),(715,-166,103,49),
                    (320,409,389,149),(180,-195,201,27),(483,-28,122,121)]:
        for _ in range(round(w*d/64)):
            u=x+r.uniform(-w/2,w/2);v=y+r.uniform(-d/2,d/2)
            seed(u,v,r.uniform(9,15),r.choice(('platanus','broad','broad')))
    # The edge of the campus road follows the low green belt beside the ramps.
    for x in range(592,844,12):
        for y in (104,140):
            seed(x,y,r.uniform(7.2,10.4),'broad')
    # Fixed low hedges read as the continuous clipped green edge in the north
    # and south street panoramas. The seed guard keeps crossings and entrances
    # clear while preserving the existing shared bush geometry.
    for x in range(120, 820, 14):
        if any(abs(x - stop) < 24 for stop in (403, 537, 605, 672)):
            continue
        for y in (-130.8, -103.2):
            seed(x, y, .92, 'bush')
