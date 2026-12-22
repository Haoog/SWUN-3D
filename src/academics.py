"""South teaching court. +Y faces campus north. Dimensions are interpretations.

Huizhi's audience rooms, stairs, glazed gallery and patio columns are informed
by scenes 16401759, 16401762 and 16401758 at https://www.720yun.com/t/c5aje0enOm5.
South-facing sign, fenestration and courtyards are from visible features. The
backs of the buildings, exact number of bays and interior lights are estimates.
"""
from math import cos, sin, pi, tau
from random import Random
from geo import G

AXIS,COURT = 470.,-42.
# Visible burnt-red clay brick, warm grey stone and cool metal.
BRICK,SIDE,LINTEL = '#98533E','#8E4937','#A55B43'
COCOA = '#723A2D'
LIGHT,WHITE,SILL = '#DAD7CC','#E6E3DC','#B7B1A8'
RAIL,FRAME,RECESS = '#999B96','#2E3537','#353939'
PANE = ('#465459','#3D4E54','#5E6B71','#4F5D65','#607078','#5F676A')
FLOOR,Z,GALLERY = 3.95,.18,4.05


def _edge(g,a,b,z,w,h,color):
    from math import hypot, atan2
    dx,dy=b[0]-a[0],b[1]-a[1]
    g.box(((a[0]+b[0])/2,(a[1]+b[1])/2,z),(hypot(dx,dy),w,h),color,atan2(dy,dx))


def _shutter(g,x,y,z,s):
    """A condenser with its two wall brackets."""
    g.box((x,y+s*.24,z),(.86,.42,.62),'#BEBFB4')
    g.box((x,y+s*.464,z),(.70,.035,.49),'#6E7471')
    for k in (-.15,0,.15):
        g.box((x,y+s*.49,z+k),(.7,.024,.022),SILL)
    for q in (-.34,.34):
        g.box((x+q,y+s*.245,z-.34),(.045,.52,.056),FRAME)
    g.box((x+.48,y+s*.122,z-.12),(.045,.045,.85),'#B7B7AC')


def _rail(g,x,y,span,z):
    for i in range(3):
        g.box((x,y,z+.39+i*.283),(span,.065,.041),RAIL)
    n=max(2,round(span/1.47))
    for i in range(n+1):
        g.box((x+span*(i/n-.5),y,z+.478),(.038,.045,.987),RAIL)


def _strip(g,x0,x1,y,s,z,count=4,seed=1,height=2.19):
    """Sill and individual reveals on grouped dark, recessed classroom windows."""
    w=x1-x0
    x=(x0+x1)*.5
    g.box((x,y+s*.061,z),(w,.139,height),RECESS)
    g.box((x,y+s*.139,z-.025),(w-.175,.037,height-.22),PANE[seed%6])
    g.box((x,y+s*.181,z+.548),(w-.055,.056,.075),FRAME)
    g.box((x,y+s*.144,z-height/2-.036),(w+.14,.33,.088),'#979790')
    g.box((x,y+s*.144,z+height/2+.055),(w+.07,.31,.16),BRICK)
    for k in range(count+1):
        g.box((x0+.033+(w-.066)*k/count,y+s*.176,z),(.071,.085,height-.026),FRAME)
    if w>4.5:
        for k in (x0-.12,x1+.12):
            g.box((k,y+s*.139,z),(.24,.29,height+.09),BRICK)


def _external_stair_core(g, x, y, facing):
    """White exterior stair with a red stairwell backing wall."""
    g.group('白色外置楼梯核心 · 红砖梯间')
    g.box((x, y + facing * .32, 7.72), (4.72, .72, 14.95), COCOA)
    for row in range(11):
        z = .44 + row * .56
        yy = y + facing * (1.02 + row * .36)
        g.box((x, yy, z), (4.02, .43, .12), WHITE)
    g.box((x, y + facing * 2.98, 7.55), (4.24, .15, 14.35), WHITE)
    for side in (-1, 1):
        g.beam((x + side * 1.76, y + facing * .84, .55),
               (x + side * 1.76, y + facing * 3.16, 6.78), .046, RAIL, n=6)


def _wing(g,name,w,d,f,v):
    east=1 if '东翼' in name else -1
    hue=BRICK if east>0 else '#9A5744'
    h=f*FLOOR+Z
    a,b=w*.5,d*.5
    court=1 if '慧智' in name else -1
    # Deep overhangs at both ends of the court. The room behind the arcaded
    # walk is set back by nearly four metres so the soffit casts real shade.
    g.group('中段砖体与退进首层')
    g.box((0,-court*1.91,2.09),(w-.08,d-3.90,4.18),SIDE)
    g.box((0,-court*1.84,(h+4.02)/2),(w,d-3.68,h-4.02),hue)
    g.box((0,-court*1.905,.25),(w+.14,d-3.68,.52),'#716F68')
    g.box((0,court*(b-1.8),.099),(w+.65,5.6,.198),'#C4B7A9')
    g.box((0,court*(b+.98),.057),(w+.73,.54,.104),'#AEA497')
    for q in (-1,1):
        g.box((q*(a-5.46),court*(b-1.96),9.94),(10.92,3.94,11.78),hue)
        g.box((q*(a-5.46),court*(b-1.98),4.08),(10.92,3.97,.19),SILL)
        g.box((q*(a-5.48),court*(b-1.90),15.90),(11.09,4.04,.19),SILL)
    g.group('庭院白柱和风雨廊')
    g.box((0,court*(b-1.885),3.91),(w-21.6,3.91,.26),LIGHT)
    g.box((0,court*(b+.06),3.91),(w-21.5,.26,.44),WHITE)
    for k in range(11):
        xx=(w-2.6)*(k/10-.5)
        yy=court*(b-.88)
        g.cyl((xx,yy,2.082),.315,3.84,LIGHT,n=12)
        g.cyl((xx,yy,.35),.354,.322,'#5C564F',n=12)
        g.cyl((xx,yy,3.825),.36,.19,SILL,n=12)
        if k in (3,5,7):
            g.box((xx,yy-court*.74,.597),(2.235,.45,.143),'#804833')
            for direction in (-1,1):
                g.box((xx+direction*.81,yy-court*.74,.36),(.127,.39,.38),'#797A72')
    # The 31/09 panoramas read the white stair towers as the principal red/
    # white identity of Mingde and Huizhi. Keep them within the existing wing
    # reserve while exposing the stair flight on the courtyard side.
    _external_stair_core(g, -east * (a - 5.45), court * (b + .72), court)
    g.group('庭院横窗与白色窗间墙')
    for q in (-1,1):
        for j in range(1,4):
            z=Z+j*FLOOR+1.98
            x=q*(a-5.475)
            for k in (-1,1):
                u=x+k*2.66
                _strip(g,u-1.84,u+1.84,court*(b+.01),court,z,3,j+k+v)
            g.box((x,court*(b+.078),z),(1.56,.148,2.14),LIGHT)
        x=q*(a-11.31)
        g.box((x,court*(b-1.959),10.),(.62,3.85,11.82),SIDE)
        for k in range(3):
            g.box((x,court*(b-1.89),6.1+FLOOR*k),(.74,2.67,2.46),PANE[1])
        _rail(g,q*(a-5.5),court*(b-.145),10.61,15.98)
    g.group('课室窗带与楼梯间')
    for side in (-1,1):
        for j in range(f):
            z=Z+1.95+j*FLOOR
            y=side*(b-(3.86 if j==0 else 3.68)) if side==court else side*b
            for k in range(6):
                xx=(k-2.5)*(w-2)/6
                if side==court and 0<j<4 and k in (0,5):continue
                if side==court and k in (2,3) and j in (1,2,3):
                    for n in (-1,0,1):
                        mid=xx+n*1.786
                        _strip(g,mid-.55,mid+.55,y,side,z,1,j+k+v,height=2.29)
                elif k in (1,4) and j==0:
                    g.box((xx,y+side*.034,1.74),(4.12,.22,3.14),LIGHT)
                    g.box((xx,y+side*.185,1.61),(3.46,.14,2.9),RECESS)
                    for n in (-1,1):
                        g.box((xx+n*.78,y+side*.274,1.59),(1.42,.055,2.61),PANE[1])
                        g.box((xx+n*.194,y+side*.332,1.51),(.047,.061,.62),LIGHT)
                else:
                    _strip(g,xx-3.176,xx+3.176,y,side,z,5,j+2*k+v)
            if side==court:
                g.box((0,y+side*.145,z),(.92,.306,4.03),'#38464F')
                for dx in (-.45,0,.45):
                    g.box((dx,y+side*.319,z),(.056,.054,4.03),FRAME)
                for dx in (-7.96,7.96):
                    if j>0:_shutter(g,dx,y+side*.04,z-.079,side)
    g.group('轴线侧外廊与端头窗')
    for s in (-1,1):
        px=s*(a+.09)
        for j in range(f):
            for k in range(3):
                yy=(k-1)*((d-5)/3)-court*1.79
                zz=Z+j*FLOOR+1.996
                if s==-east and j>0:
                    g.box((s*(a+.077),yy,zz),(.16,(d-5)/3-.245,3.43),RECESS)
                    g.box((s*(a+.30),yy,zz-1.102),(.40,(d-5)/3-.10,1.04),LIGHT)
                    g.box((s*(a+.36),yy,zz-1.735),(.75,(d-5)/3,.222),SILL)
                    g.box((s*(a+.521),yy,zz-.494),(.055,(d-5)/3,.069),RAIL)
                    for i in range(9):
                        g.box((s*(a+.51),yy+(i-4)*(d-5)/26,zz-.612),(.041,.038,.33),RAIL)
                else:
                    g.box((px,yy,zz),(.22,5.65,2.42),RECESS)
                    g.box((s*(a+.217),yy,zz),(.04,5.45,2.23),PANE[(j+k+v)%6])
                    for i in range(5):
                        g.box((s*(a+.273),yy+(i-2)*1.09,zz),(.056,.071,2.28),FRAME)
                    g.box((s*(a+.279),yy,zz+.526),(.049,5.5,.087),FRAME)
    g.group('屋面暗沟与机房')
    top=h+.08
    g.box((0,-court*1.83,top-.083),(w+.18,d-3.44,.175),'#AFAFA9')
    for s in (-1,1):
        g.box((s*(a-.061),-court*1.81,top+.238),(.166,d-3.53,.49),SILL)
        g.box((s*(a-6.7),-court*(b-2.91),top+.12),(12.3,5.31,.27),'#C4B19D')
    for y in (-court*(b-.10),court*(b-3.69)):
        g.box((0,y,top+.205),(w,.20,.49),SILL)
    g.box((east*(a-9.2),-court*(b-4.4),top+1.16),(7.4,5.5,2.39),SIDE)
    g.box((east*(a-9.2),-court*(b-4.4),top+2.40),(7.74,5.82,.18),LIGHT)
    for k in range(4):
        x=-east*(a-6.1-2.35*k)
        g.box((x,-court*2.2,top+.472),(1.25,1.23,.97),'#979891')
        g.cyl((x,-court*2.2,top+.983),.423,.065,'#575956',12)
    if name.startswith(('明德楼 · ', '慧智楼 · ')):
        from rooftops import teaching_wing

        teaching_wing(g, a, b, top, court, east)
    if east>0:
        g.group('入口楼名牌')
        g.box((-a+1.53,-b-.079,5.42),(2.66,.18,.96),'#493428')
        g.text(name[:3],(-a+1.53,-b-.194,5.449),.64,'#DEBD7F')


def _auditorium(g,name,w,d,f,v):
    """Tall, pale lecture-room shells on the Huizhi south front."""
    s=1 if '东' in name else -1
    a=w/2
    b=d/2
    h=14.1
    g.group('白色阶梯教室和侧墙')
    outline=[(-a,-b+2),(-a+4.15,-b),(-5,-b),(0,-b+.54),(5,-b),(a-4.15,-b),(a,-b+2),(a,b),(-a,b)]
    g.poly(outline,.011,h,WHITE)
    g.poly([(x*1.005,y*1.013) for x,y in outline],h,h+.18,SILL)
    g.poly([(x*.991,y*.975) for x,y in outline],h+.177,h+.26,'#8E8D89')
    for a0,a1 in zip(outline,outline[1:]+outline[:1]):
        _edge(g,a0,a1,.23,.06,.43,'#A29F94')
    g.group('连续竖向窗和外机')
    for sign in (-1,1):
        for k in range(10):
            x=sign*(5.32+k*1.27)
            g.box((x,-b-.045,7.36),(.685,.139,10.82),FRAME)
            for j in range(3):
                z=3.86+j*3.49
                g.box((x,-b-.12,z),(.54,.036,3.29),('#758A8C','#75848C','#646E75')[(j+k+v)%3])
                g.box((x,-b-.152,z-.44),(.568,.035,.091),FRAME)
            if k in (2,7):
                for z in (3.1,6.53,10.06):_shutter(g,x+sign*.695,-b-.018,z,-1)
        for k in range(3):
            g.box((sign*(8.32+k*3.6),-.51,h+.695),(2.68,2.34,.95),'#727B7D')
            g.box((sign*(8.32+k*3.6),-.51,h+1.22),(2.55,2.15,.12),'#949D9B')
    # Two stacked doglegs. Each has a white parapet and a red backing wall.
    g.group('两跑折梯与红砖梯间')
    x=-s*a
    g.box((x-s*2.474,4.73,10.06),(4.918,6.27,12.58),SIDE)
    g.box((x-s*5.05,3.66,10.114),(1.88,8.71,12.74),BRICK)
    g.box((x-s*5.06,3.71,16.529),(2.01,8.875,.138),SILL)
    g.cyl((x-s*5.26,.11,1.97),.348,3.94,LIGHT,n=14)
    g.box((x-s*3.28,6.86,2.13),(5.96,1.41,4.22),COCOA)
    g.box((x-s*2.676,6.084,1.91),(3.645,.155,3.124),FRAME)
    for i in range(3):
        g.box((x-s*(1.348+i*1.295),5.993,1.851),(1.167,.105,2.889),PANE[1])
    g.box((x-s*2.47,3.56,.235),(4.94,5.28,.47),SILL)
    for i in range(3):
        g.box((x-s*3.8,.67-i*.43,.197-i*.055),(2.54,.52,.361-i*.102),LIGHT)
    g.box((x-s*2.87,1.09,13.97),(5.71,1.28,4.87),BRICK)
    g.box((x-s*2.69,.388,13.57),(1.3,.17,1.48),FRAME)
    g.box((x-s*2.68,.289,13.595),(1.12,.064,1.292),PANE[1])
    g.box((x-s*1.23,-.12,11.88),(2.51,3.68,.34),LIGHT)
    # The plaque belongs on the brick jamb, clear of the stair rail.
    g.box((x-s*6.199,-.89,7.17),(1.66,.49,.73),'#4B372C')
    if s==1:
        g.text('慧智楼',(x-s*6.199,-1.17,7.185),.416,'#E0C48F')
    else:
        g.box((x-s*6.199,-1.15,7.17),(1.552,.055,.654),PANE[1])
    g.box((x-s*6.065,1.22,10.11),(2.45,3.99,12.31),SIDE)
    g.box((x-s*6.075,1.22,16.342),(2.58,4.087,.169),SILL)
    for k in range(2):
        z=3.98+FLOOR*k
        g.box((x-s*1.23,-.12,z),(2.51,2.98,.29),LIGHT)
        g.box((x-s*1.23,-1.57,z+.43),(2.51,.18,1.104),LIGHT)
        g.box((x-s*5.93,-.12,z+1.964),(1.038,3.22,.29),LIGHT)
        for u in range(13):
            xx=x-s*(2.506+u*.265)
            g.box((xx,-.794,z+.088+u*.156),(.292,1.31,.184),SILL)
            g.box((xx,.648,z+3.923-u*.156),(.292,1.31,.184),SILL)
        pts=[(x-s*a0,-1.72+y,z+z0) for y in (0,.21)
             for a0,z0 in ((2.42,-.127),(5.89,1.82),(5.89,2.946),(2.42,.991))]
        faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        if s<0:faces=[tuple(reversed(t)) for t in faces]
        g.mesh(pts,faces,LIGHT)
        g.box((x-s*5.73,1.09,z+2.43),(.28,5.32,1.06),WHITE)
        # The high return flight disappears behind the cooler red stairwell.
        for level in (0,1):
            q=level*1.32
            for run in (-1,1):
                g.beam((x-s*2.39,-1.26+q+run*.18,z+(.04 if level else -.074)+(3.74 if level else 0)),
                       (x-s*5.86,-1.26+q+run*.18,z+1.816),.127,SILL,6)
    g.group('楼前小径与坡道护栏')
    for dx in (.88,2.42):
        for j in range(10):
            g.cyl((x-s*dx,-6.75+j*.89,.51+.037*j),.035,.92,RAIL,6)
        g.beam((x-s*dx,-6.75,.986),(x-s*dx,1.26,1.32),.037,RAIL)
    pts=[(x-s*xx,y,z) for xx in (.81,2.49) for y,z in ((-6.82,.044),(1.36,.044),(1.36,.422),(-6.82,.079))]
    g.mesh(pts,faces,SILL)


def _gallery(g,y,name):
    """A continuous four-bay glazed bridge, open to pedestrians below."""
    a=10.2
    g.group(name+' · 双面玻璃连廊')
    for side in (-1,1):
        yy=y+side*2.56
        for i in range(4):
            x=AXIS+(i-1.5)*a*.5
            for j in range(3):
                z=GALLERY+1.60+3.23*j
                g.box((x,yy,z),(a*.5,.165,3.24),FRAME)
                g.box((x,yy+side*.109,z),(a*.5-.062,.083,3.061),PANE[(i+j*3+2)%6])
                for k in (-1,0,1):
                    g.box((x+k*1.265,yy+side*.167,z),(.071,.062,3.24),FRAME)
                for h in (-.47,.583):
                    g.box((x,yy+side*.167,z+h),(a*.5,.066,.082),FRAME)
        for i in range(5):
            x=AXIS+(i-2)*a*.5
            g.box((x,yy+side*.096,6.998),(.353,.528,13.996),LIGHT)
            g.box((x,yy+side*.096,.323),(.382,.56,.633),'#A39E96')
        g.box((AXIS,yy+side*.097,13.921),(a*2+.29,.435,.686),LIGHT)
        for j in range(1,3):
            g.box((AXIS,yy+side*.18,GALLERY+3.23*j),(2*a,.144,.15),SILL)
    for j in range(4):
        g.box((AXIS,y,GALLERY+3.23*j-.113),(2*a,5.22,.237),SILL)
    g.box((AXIS,y,13.815),(2*a+1.21,5.78,.264),'#8E908C')
    for i in (-2,2):
        g.box((AXIS+i*5.05,y,9.04),(.713,5.29,10.202),BRICK)
    for i in (-1,0,1):
        g.box((AXIS+i*4.992,y,3.777),(.158,1.48,.112),'#F8E7CA')


def _crossing(g,x0,y0,x1,y1,label,z=5.08,span=4.42,glazed=False):
    """Upper passage with clear street below. Short ends bear on the two wings."""
    from math import hypot, atan2
    a=atan2(y1-y0,x1-x0)
    length=hypot(x1-x0,y1-y0)
    def block(x,y,zc,w,d,h,col):
        g.box((x0+x*cos(a)-y*sin(a),y0+x*sin(a)+y*cos(a),zc),(w,d,h),col,a)
    g.group(label+' · 跨街连桥')
    block(length/2,0,z,length,span,.352,LIGHT)
    block(length/2,0,z+3.662,length+.16,span+.38,.22,SILL)
    for s in (-1,1):
        if not glazed:
            block(length/2,s*(span/2-.085),z+1.86,length,.246,3.56,BRICK)
            block(length/2,s*(span/2+.042),z+3.48,length,.11,.29,SIDE)
        else:
            block(length/2,s*(span/2-.09),z+1.837,length,.11,3.612,PANE[2])
            block(length/2,s*span/2,z+.69,length,.196,1.14,BRICK)
            n=round(length/1.96)
            for i in range(n+1):
                block(length*i/n,s*span/2,z+2.31,.105,.16,2.7,FRAME)
            block(length/2,s*span/2,z+2.78,length,.143,.087,FRAME)
        for t in (1.4,length-1.4):
            block(t,s*(span/2-.483),z*.5,.503,.503,z,LIGHT)


def _parterre(c,g):
    """A real court, with an axial pavement, inlaid circular node and clipped hedges."""
    rng=Random(72016401762)
    g.group('庭院 · 石板铺装')
    g.box((AXIS,COURT,.019),(127.24,28.28,.048),'#C9BDAF')
    g.box((AXIS,-52.78,.026),(20.54,119.75,.039),'#C7BCB0')
    for side in (-1,1):
        for s in (-1,1):
            x=AXIS+side*36.50
            y=COURT+s*6.896
            g.box((x,COURT+s*2.39,.045),(53.5,.50,.026),'#A87566')
            for j in range(5):
                xx=AXIS+side*(15.168+j*10.63)
                g.box((xx,y,.065),(9.54,7.35,.104),'#A29784')
                g.box((xx,y,.091),(9.21,6.99,.125),'#7A9954')
                for k in (-1,1):
                    g.box((xx,y+k*3.021,.49),(8.87,.825,.728),'#4C683C')
                    g.box((xx+k*4.023,y,.47),(.8,5.49,.69),'#506F3B')
                for u in range(25):
                    xx0=xx+.356*(u-12)
                    for v in (-1,1):
                        g.ell((xx0,y+v*3.046,.77),(.357,.457,rng.uniform(.147,.277)),rng.choice(('#59733D','#526B36','#55723F')),5,3)
                if j==0:
                    c.plants.plant(xx,y,3.29,'palm')
                    for dy in (-1.53,1.53):
                        c.plants.plant(xx+1.95,y+dy,1.25,'bush')
                elif j==2:
                    for dx in (-1.72,1.72):
                        c.plants.plant(xx+dx,y,3.26,'broad')
                else:
                    c.plants.plant(xx+rng.uniform(-.85,.85),y+rng.uniform(-.5,.5),rng.uniform(6.03,7.42),'platanus')
        g.box((AXIS+side*4.82,-76.94,.052),(.69,50.45,.032),'#A77664')
        g.box((AXIS+side*4.82,-14.4,.052),(.69,34.6,.032),'#A77664')
    for u in range(-4,5):
        for v in (-1,1):
            dx=v*(15.9+(u+4)*5.17)
            g.box((AXIS+dx,COURT,.053),(1.07,1.07,.025),'#9B7968',pi/4)
    for i in (-96,-82,-68,-55,-26,-13,0,11.0):
        g.box((AXIS,i,.061),(7.41,7.41,.027),'#AE8270')
        g.box((AXIS,i,.069),(6.695,6.695,.022),'#CFC6B6')
        g.box((AXIS,i,.079),(4.63,4.63,.02),'#A69B8C',pi/4)
        g.box((AXIS,i,.088),(3.66,3.66,.019),'#B8AC9D')
    g.group('庭院 · 圆形拼花与八向嵌带')
    def p(r,a):return (AXIS+r*cos(a),COURT+r*sin(a))
    rings=(.65,2.2,4.31,4.72,5.90,6.14,8.19,8.51,9.91,10.10)
    tones=('#888D80','#C3AB8D','#AD7D62','#C3BAAA','#895B4E','#C0B4A1','#C8BCAE','#AC806E','#CBC2B0','#9F9486')
    for i in range(80):
        a,b=i*tau/80,(i+1)*tau/80
        for j,(r,col) in enumerate(zip(rings,tones)):
            r0=rings[j-1] if j else 0
            pts=[p(r0,a),p(r,a),p(r,b)]
            if r0>0:pts.append(p(r0,b))
            if j in (2,4,6,8) and (i%10<3 or i%10>6):
                col=('#DBD2C3' if j in (2,4,6) else '#B48571')
            g.poly(pts,.083,.083,col)
    for i in range(8):
        a=i*pi/4
        g.poly([p(1.12,a),p(3.8,a-.21),p(4.28,a),p(3.8,a+.21)],.089,.089,'#DCD3BC')


def building(g,name,w,d,f,v):
    if '阶梯教室' in name:_auditorium(g,name,w,d,f,v)
    else:_wing(g,name,w,d,f,v)


def build(c):
    for side,label in ((-1,'西'),(1,'东')):
        x=AXIS+side*35.4
        c.building(3,'明德楼 · '+label+'翼','academic',x,-11.75,50.8,32.50,5,v=side+2)
        c.building(3,'慧智楼 · '+label+'翼','academic',x,-69.8,50.8,27.6,5,v=side+3)
        c.building(3,'慧智楼 · '+label+'阶梯教室','hall',AXIS+side*36.15,-91.1,43.50,15.,3,v=side+1)
    c.reserve(AXIS,-46,125,113)
    g=G(c.c[3],'南区教学庭院')
    _gallery(g,-15.34,'明德楼')
    _gallery(g,-68.77,'慧智楼')
    _crossing(g,530.51,-12,544.67,-12,'明德楼至图书馆南馆',z=5.04,span=5.17)
    _parterre(c,g)
    g.finish()
