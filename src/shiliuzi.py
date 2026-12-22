"""石榴籽广场纪念门。尺寸由实景中的柱距、过门行人和瓦垄估计。

西东两面均可观察。保持中轴有连续的花岗石缓坡，东西过门路径不切断。
参照全景 https://www.720yun.com/t/c5aje0enOm5?scene_id=16511501
"""
from math import cos, sin, pi, tau
from geo import G, sidefaces

X,Y=517.,122.
STONE='#D3C9B5'; LIGHT='#DED6C8'; GREY='#B2A798'; IVORY='#DDD8C7'
RED='#984436'; RUBY='#89392F'; DARK='#693028'
GOLD='#DAA759'; GILT='#F0C774'; RUSSET='#B37D45'; OXIDE='#853F28'
TIMBER='#653129'; BASE='#503B31'; TILE='#5D6160'; SLATE='#4B4F4F'
INK='#30433E'; TEAL='#244A51'
FLOOR=.052; TOP=FLOOR+.375; INNER=5.46; SIDE=9.08

def tapered(g,x,y,z0,z1,lo,hi,col):
    vs=[]
    for z,(w,d) in ((z0,lo),(z1,hi)):
        a,b=w/2,d/2
        vs.extend(((x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z)))
    g.mesh(vs,sidefaces(4),col)

def relief(g,x,y,z,curve,col,side=1,breadth=1.,height=1.,depth=.03):
    # Extrude in x. Local curve reads as y/z on the east elevation.
    plane=[(y+side*a*breadth,z+b*height) for a,b in curve]
    if sum(a*d-b*c for (a,b),(c,d) in zip(plane,plane[1:]+plane[:1]))<0:
        plane.reverse()
    g.mesh([(x+t,u,v) for t in (-depth/2,depth/2) for u,v in plane],
           sidefaces(len(plane)),col)

def stripe(g,x,y,z,curve,col,weight=.032,side=1,breadth=1.,height=1.):
    # Thin continuous metal inlays, drawn with joined flat strips.
    verts=[]
    for i,(a,b) in enumerate(curve):
        a0,b0=curve[max(i-1,0)];a1,b1=curve[min(i+1,len(curve)-1)]
        da=side*(a1-a0)*breadth;db=(b1-b0)*height
        k=.5*weight/max(1e-6,(da*da+db*db)**.5)
        for s in (-1,1):
            verts.append((x,y+side*a*breadth-s*db*k,z+b*height+s*da*k))
    fs=[(i,i+2,i+3,i+1) for i in range(0,len(verts)-2,2)]
    g.mesh(verts,fs if x>0 else [tuple(reversed(f)) for f in fs],col)

def platform(g):
    g.group('石榴籽广场 · 平层步行轴 · 玄灰花岗石台阶')
    # A pair of three-course aprons flanking a flush passage up to the deck.
    g.box((0,0,(TOP+FLOOR)/2),(4.08,20.82,TOP-FLOOR),'#777975')
    for s in (-1,1):
        for k,(span,reach,col) in enumerate(((11.36,3.08,'#7F807E'),
                                              (10.95,2.61,'#696E6E'),
                                              (10.42,2.07,'#777973'))):
            a=3.82;z=FLOOR+.125*k
            g.box((0,s*(a+span)/2,z+.0605),(reach*2,span-a,.121),col)
            g.box((0,s*(a+span)/2,z+.115),(reach*2+.036,span-a,.022),
                  ('#898984','#7A7A78','#82837F')[k])
        # Underside and two closed ends make the inclined stones editable solids.
        path=[(s*2.04,FLOOR-.012),(s*5.24,FLOOR-.012),
              (s*5.24,FLOOR+.001),(s*2.04,TOP)]
        if s>0:path.reverse()
        g.mesh([(x,y,z) for y in (-3.82,3.82) for x,z in path],sidefaces(4),'#818481')
        for n in range(1,7):
            t=n/7
            x=s*(2.04+t*3.2);z=TOP-t*.374
            g.box((x,0,z+.001),(.017,7.635,.005),'#686E6B')
    g.group('石榴籽广场 · 平层步行轴 · 石板铺装拼缝')
    for i in range(-3,4):
        g.box((0,i*1.075,TOP+.0009),(4.076,.012,.0025),'#5E615E')
    for side in (-1,1):
        for x in (.46,1.44):
            g.box((x*side,0,TOP+.001),( .009,7.50,.004),'#626A67')

def stone(g,y,z,parts):
    for w,d,h,col in parts:
        if isinstance(w,tuple):
            tapered(g,0,y,z,z+h,w,d,col)
        else:
            g.box((0,y,z+h/2),(w,d,h),col)
        z+=h
    return z

def scrollband(g,y,bottom,top,dx,dy):
    # A run of linked cloud heads, reflected across the pillar's central axis.
    ring=('#9D612B',GOLD,'#975129',GOLD,'#9D612B')
    for i,col in enumerate(ring):
        zt=(.00,.06,.12,.88,.94,1.00)
        a,b=zt[i:i+2]
        g.box((0,y,bottom+(top-bottom)*(a+b)/2),(dx,dy,(top-bottom)*(b-a)),col)
    pattern=((-.510,-.07),(-.42,-.15),(-.26,-.15),(-.20,-.065),
             (-.13,-.047),(-.19,.042),(-.115,.137),(-.011,.155),(.095,.097),
             (.074,.014),(-.009,.016),(-.018,.072))
    for s in (-1,1):
        x=s*(dx/2+.005)
        for j in range(3):
            for q in (-1,1):
                stripe(g,x,y+(j-1)*dy*.318,(bottom+top)/2,pattern,GILT,.04,
                       q,dy*.318,2.02*(top-bottom))
        for q in (-1,1):
            g.box((0,y+q*(dy/2+.001),(bottom+top)/2+s*(top-bottom)*.143),
                  (dx-.02,.012,.036),GOLD)

def posts(g):
    for s in (-1,1):
        y=s*INNER
        g.group('纪念门 · 叠涩石础与束腰')
        z=stone(g,y,TOP,[(2.68,2.94,.14,GREY),(2.54,2.79,.12,STONE),
                         ((2.42,2.7),(2.16,2.4),.12,LIGHT),(2.15,2.39,.56,STONE),
                         (2.29,2.53,.079,GREY),(2.39,2.63,.09,IVORY),
                         ((2.39,2.63),(2.55,2.81),.095,STONE),(2.65,2.91,.13,LIGHT)])
        g.group('纪念门 · 红石柱 · 下卷云')
        scrollband(g,y,z,z+.60,1.93,2.25);z+=.60
        # In the photographs the faces taper and have six broad courses,
        # interrupted by thin dark joints rather than regular brick courses.
        g.group('纪念门 · 赤色收分柱身')
        def shaft(t):return (1.912-.517*t,2.235-.82*t)
        for i,c in enumerate(('#A34839','#9C4337','#A4493E','#963F35','#9C4236','#9A4337')):
            t=i/6;u=(i+1)/6
            a=z+(6.68-z)*t;b=z+(6.68-z)*u
            tapered(g,0,y,a,b-.018,shaft(t),shaft(u),c)
            tapered(g,0,y,b-.018,b,shaft(u),shaft(u),DARK)
        g.group('纪念门 · 金饰与石质柱头')
        scrollband(g,y,6.68,6.95,1.47,1.54)
        stone(g,y,6.95,[(1.56,1.72,.104,STONE),((1.56,1.72),(1.83,2.09),.15,LIGHT),
                        (1.92,2.21,.092,GREY),(2.06,2.38,.105,STONE),
                        ((2.07,2.4),(2.25,2.7),.122,LIGHT),
                        (2.40,2.86,.089,GREY),(2.51,3.02,.17,IVORY)])
        # The two free-standing side posts do not support the tiled roof.
        y=s*SIDE
        g.group('纪念门 · 两侧独柱')
        stone(g,y,TOP,[(1.49,1.56,.144,GREY),(1.31,1.38,.14,STONE)])
        for k in range(7):
            t=k/7;u=(k+1)/7
            a=TOP+.283+(5.06)*t;b=TOP+.283+5.06*u
            tapered(g,0,y,a,b-.015,(1.14-.25*t,1.33-.39*t),
                    (1.14-.25*u,1.33-.39*u),('#A04A3C','#934036','#9D443B')[k%3])
            tapered(g,0,y,b-.015,b,(1.14-.25*u,1.33-.39*u),
                    (1.14-.25*u,1.33-.39*u),DARK)
        scrollband(g,y,5.765,5.96,.974,1.045)
        stone(g,y,5.96,[(1.17,1.23,.083,GREY),((1.17,1.23),(1.5,1.56),.162,STONE),
                        (1.67,1.71,.078,GREY),(1.87,1.95,.092,LIGHT),
                        (2.02,2.08,.105,STONE),(2.13,2.22,.107,IVORY)])
        for q in (-1,1):
            profile=[(.41,0),(.47,.27),(.67,.29),(.82,.55),(.98,.703),(1.22,.727),
                     (1.25,.962),(.36,.962)]
            relief(g,0,y,4.05,profile,STONE,q,1.,1.,.704)
            g.box((0,y+q*.83,4.995),(.834,.978,.102),'#AC6B54')
        g.group('纪念门 · 抱鼓石')
        # A curl in the stone wing leans against each side of the red post.
        profile=((.55,.28),(1.60,.28),(1.58,.43),(1.39,.55),(1.31,.94),
                 (1.17,1.07),(1.06,1.31),(.98,1.56),(.8,1.665),(.59,1.667))
        for q in (-1,1):
            for m in (-1,1):
                relief(g,q*.414,y,TOP,profile,IVORY,m,.87,.9,.338)
                g.box((q*.414,y+m*.947,TOP+.182),(.395,1.06,.195),STONE)
                line=[(1.07+(.017+.021*i)*cos(tau*i/11+.06),
                       .695+(.017+.021*i)*sin(tau*i/11+.06)) for i in range(13)]
                stripe(g,q*.586,y,TOP,line,GREY,.032,m,.87,.9)

def lintel(g):
    g.group('纪念门 · 跨梁与雀替')
    g.box((0,0,6.79),(1.03,9.82,.989),RED)
    g.box((0,0,6.295),(1.074,9.85,.068),DARK)
    g.box((0,0,7.28),(1.063,9.86,.074),'#AF5740')
    for s in (-1,1):
        relief(g,0,s*4.96,5.593,((0,0),(.42,.029),(.53,.172),(.93,.213),
                   (1.25,.446),(1.76,.48),(1.91,.685),(0,.685)),LIGHT,-s,1.,1.,.83)
        g.box((0,s*4.092,6.21),(.91,2.16,.112),'#C1B5A1')
        for y in (1.05,2.93):
            g.box((0,s*y,6.793),(1.036,.023,.904),'#793329')
    # Raised gilt leaves at both ends of the main beam.
    for face in (-1,1):
        for s in (-1,1):
            x=.523*face;y=3.904*s;z=6.79
            relief(g,x,y,z,[(-.83,0),(-.59,.16),(-.4,.38),(.76,.39),
                            (.82,-.38),(-.41,-.38),(-.56,-.135)],OXIDE,s,depth=.015)
            for h in (-1,1):
                arc=[(-.806,0),(-.62,.127*h),(-.448,.31*h),(-.03,.352*h),
                     (.37,.35*h),(.56,.237*h),(.74,.257*h)]
                stripe(g,x+face*.014,y,z,arc,RUSSET,.056,s)
                stripe(g,x+face*.016,y,z,arc,GILT,.021,s)
                curl=[(-.67,.045*h),(-.49,.013*h),(-.325,.19*h),(-.3,.225*h),
                      (-.178,.241*h),(-.087,.129*h),(-.14,.055*h),(-.214,.061*h),
                      (-.234,.109*h)]
                for j in range(2):
                    stripe(g,x+face*.017,y+s*.539*j,z,curl,GOLD,.044,s)
                for j in range(3):
                    relief(g,x+face*.025,y+s*(.14+.148*j),z-.008*h,
                           ((-.045,0),(.016,.152*h),(.185,.215*h),(.08,.075*h)),
                           GILT,s,depth=.012)
    g.group('纪念门 · 木作彩枋')
    g.box((0,0,8.4),(1.59,13.84,1.18),TIMBER)
    for j,h in enumerate((7.815,7.91,8.849,8.988)):
        g.box((0,0,h),(1.774,13.99,.079),(DARK,RED,'#244147',DARK)[j])
    for s in (-1,1):
        g.box((0,s*6.061,8.428),(2.015,2.55,1.097),BASE)
        g.box((0,s*6.096,8.181),(2.20,2.743,.105),RUBY)
        for x in (-.83,.83):
            g.box((x,s*4.387,8.381),(.174,2.01,.89),INK)
            for sign in (-1,1):
                stripe(g,x*1.116,s*4.387,8.39,
                       ((-.94,sign*.356),(.802,sign*.356),(.923,0),(.802,-sign*.076)),
                       GOLD,.025,s)
            for j in range(2):
                stripe(g,x*1.119,s*4.387,8.39,
                     [(cos(i*pi/12)*(.148+.052*cos(i*pi/3))+j*.47-.17,
                       sin(i*pi/12)*(.178+.053*cos(i*pi/3))) for i in range(25)],
                     (IVORY,'#819F8A')[j],.036,s)
    g.group('纪念门 · 校名与金边')
    for f in (-1,1):
        g.box((f*1.0,0,8.413),(.208,6.801,1.328),'#764129')
        g.box((f*1.109,0,8.413),(.019,6.45,1.076),TEAL)
        for k,ink in enumerate((GOLD,'#B28F5C')):
            d=3.265-k*.102;h=.57-.081*k
            for s in (-1,1):
                g.box((f*1.124,s*d,8.413),(.02,.041- .02*k,2*h),ink)
                g.box((f*1.124,0,8.413+s*h),(.02,2*d,.041-.02*k),ink)
        for j,ch in enumerate('西南民族大学'):
            g.text(ch,(f*1.152,f*(j-2.5)*.983,8.412),.884,'#E3B96C',f*pi/2)

def rise(t,v):
    # Hip ends and softly lifted wing tips. t runs ridge -> eaves.
    return 11.312 - 1.485*t + .592*t*t + (.104+.444*t)*abs(v)**6

def roofpoint(f,t,v):
    return (f*t*(2.20+.18*abs(v)**6), v*(8.09+1.92*t), rise(t,v))

def saddle(g):
    g.group('纪念门 · 赤漆椽头与斗拱')
    for s in (-1,1):
        for j in (-1,0,1):
            y=s*INNER+j*1.016
            for i,(z,x,span) in enumerate(((8.862,2.26,.41),(9.042,2.62,.6),
                                          (9.224,3.057,.838),(9.422,3.39,.971))):
                g.box((0,y,z),(x,span,.204),(RUBY,DARK,RED,TIMBER)[i])
                for f in (-1,1):
                    g.box((f*x*.499,y,z),(.025,span*.51,.109),('#54746A',GOLD)[i%2])
    # Raised beam ends follow the eave rather than stopping level in mid-air.
    for j,(w,h,z,col) in enumerate(((7.55,1.12,9.149,BASE),(8.16,1.34,9.371,RUBY),
                                    (8.83,1.55,9.612,DARK),(9.351,1.807,9.804,TIMBER))):
        n=22
        def band(v,y):
            return v*2*h,y*w,z+.403*abs(y)**6
        for i in range(n):
            a=2*i/n-1;b=2*(i+1)/n-1
            g.mesh([(x,y,h0+dh) for dh in (-.125,.127)
                    for x,y,h0 in (band(-.5,a),band(.5,a),band(.5,b),band(-.5,b))],
                    sidefaces(4),col)
    for row,(span,pitch,depth,z0) in enumerate(((8.83,.389,1.81,9.644),(9.623,.311,2.158,9.956))):
        n=int(span/pitch)
        for j in range(-n,n+1):
            t=j/n
            z=z0+.452*abs(t)**6; y=t*span
            c=TIMBER if j%3 else RUBY
            g.box((0,y,z),(depth*2,.166,.167),c)
            for f in (-1,1):
                x=f*depth
                g.box((x,y,z),(.041,.151,.146),'#B19472' if row else '#965244')
                g.beam((x,y,z),(x+f*.037,y,z),.050,IVORY,8)
    g.group('纪念门 · 灰瓦屋面与飞檐')
    tapered(g,0,0,9.82,10.388,(4.08,18.6),(3.18,17.66),TIMBER)
    tapered(g,0,0,10.375,11.122,(3.18,17.66),(.044,16.1),SLATE)
    sections=10; width=54
    for face in (-1,1):
        def orient(f):return f if face>0 else tuple(reversed(f))
        # Closed face, with a warm timber soffit set back from the slate lip.
        rows=[[roofpoint(face,k/sections,j*2/width-1) for j in range(width+1)]
              for k in range(sections+1)]
        vs=sum(rows,[])
        faces=[]
        for k in range(sections):
            for j in range(width):
                b=k*(width+1)+j
                faces.append(orient((b,b+width+1,b+width+2,b+1)))
        g.mesh(vs,faces,TILE)
        g.mesh([(x,y,z-.218) for x,y,z in vs],[tuple(reversed(a)) for a in faces],DARK)
        pts=rows[-1]
        for a,b in zip(pts,pts[1:]):
            g.mesh([a,b,(*b[:2],b[2]-.22),(*a[:2],a[2]-.22)], [orient((3,2,1,0))],SLATE)
        # Round barrel tile ribs run down each slope, with a fan at either end.
        # 69 ribs preserve the roof rhythm at the public viewing distance and
        # remove the over-dense far-view wire pattern.
        for i in range(-34,35):
            v=i/34
            pts=[]
            for k in range(7):
                t=k/6
                end=min(1,abs(v))**8
                x,y,z=roofpoint(face,t,v)
                pts.append((x,y+(1-t)*1.15*(v-v*end),z+.012))
            for a,b in zip(pts,pts[1:]):
                    g.beam(a,b,.051 if abs(i)!=34 else .081,('#5D6261','#696E6C','#767A76')[i%3],6)
            x,y,z=pts[-1]
            g.beam((x-face*.04,y,z-.028),(x+face*.046,y,z-.028),.071,'#767B79',9)
            g.beam((x+face*.044,y,z-.028),(x+face*.052,y,z-.028),.038,'#484D4D',8)
        for s in (-1,1):
            # Hipped triangle, ridge rising slightly at each end.
            q=rows[-1][-1 if s>0 else 0]
            edge=[r[-1 if s>0 else 0] for r in rows]
            mid=(0,q[1],q[2]-.029)
            fs=[(0,j+1,j+2) for j in range(sections)]
            if s*face<0:fs=[tuple(reversed(f)) for f in fs]
            g.mesh([mid,*edge],fs,SLATE)
            for a,b in zip(edge,edge[1:]):
                g.beam(a,b,.098,'#606663',9)
            g.beam(mid,q,.087,SLATE,8)
    for i in range(32):
        a=(i-16)/16;b=(i-15)/16
        g.beam((0,8.14*a,rise(0,a)+.079),(0,8.14*b,rise(0,b)+.079),
               .143,'#525652',10)
    for s in (-1,1):
        g.box((0,s*8.048,11.537),(.327,.417,.305),'#4F5553')

def build(coll):
    g=G(coll,'民大路广场',(X,Y,0))
    platform(g);posts(g);lintel(g);saddle(g)
    return g.finish()
