"""Paired east entrances on either side of the grade-separated road.

Read from the northeast entrance of the university tour (scene 16528743).
The campus ground elevations, hut dimensions and planting details are estimates.
"""
from math import sin,cos,pi,tau
from geo import G
from gate import _chamfered

CENTER=836.,122.
STONE='#B2B2AF'; CAP='#C4C5C2'; DARK='#737875'
PINK='#B8AC9F'; RED='#862F29'; METAL='#464F54'
WHITE='#EBE8DE'; GREEN='#66753B'
WALL='#AAA8A3'

def sill(g,y,width,depth,layers):
    z=.013
    for h,over,col in layers:
        g.poly(_chamfered(0,y,width+over*2,depth+over*2,.058),z,z+h,col)
        z+=h
    return z

def badge(g,x,y,z):
    for r,col,i in ((.566,RED,0),(.543,WHITE,1),(.426,RED,2),(.409,STONE,3)):
        g.beam((x+i*.008,y,z),(x+(i+1)*.008,y,z),r,col,40)
    x+=.036
    arch=[(x,y+i*.066,z+.027-.128*(i/4)**2) for i in range(-4,5)]
    for a,b in zip(arch,arch[1:]):g.beam(a,b,.021,RED,6)
    g.beam((x,y,z-.135),(x,y,z+.271),.024,RED,6)
    for s,ink in ((1,'#496055'),(-1,'#A47E44')):
        g.beam((x,y+s*.056,z+.166),(x,y+s*.056,z+.257),.018,ink,6)
    g.text('1951',(x+.011,y,z-.235),.094,RED,pi/2)
    for a in (-1,1):
        for i in range(4):
            ang=a*(.29+i*.234)
            g.box((x,y+.489*sin(ang),z+.489*cos(ang)),(.013,.039,.036),RED)

def post(g,s):
    y=15.22*s
    g.group('花岗石高门柱')
    top=sill(g,y,1.96,2.28,[(.21,.227,DARK),(.47,.121,'#8E8B84'),
               (.084,.108,STONE),(7.362,0,STONE),(.053,.018,DARK),
               (.05,.055,CAP),(.053,.031,DARK),(.49,.244,STONE),(.096,.266,CAP)])
    for k in range(11):
        g.box((0,y,.845+k*.655),(1.962,2.282,.013),'#909494')
    g.group('圆徽与竖排校名')
    badge(g,.983,y,7.22)
    for i,ch in enumerate('西南民族大学'):
        g.text(ch,(1.014,y,6.156-.906*i),.857,RED,pi/2)
    g.group('侧柱 · 叠石压顶')
    y0=s*27.81
    sill(g,y0,1.385,1.53,[(.26,.159,DARK),(2.87,0,PINK),(.11,.12,CAP),
                            (.12,.205,DARK),(.158,.28,STONE),(1.315,.085,WALL),
                            (.118,.21,CAP),(.108,.284,DARK),(.19,.386,CAP)])
    for q in (-1,1):
        g.box((q*.696,y0,1.61),(.023,1.158,2.39),'#909392')
        g.box((q*.713,y0,1.70),(.018,.808,1.287),'#414C55')
        g.box((q*.729,y0,1.91),(.016,.712,.676),'#C2C5BF')
    # Projecting fixtures and folded gate. Keep a vehicle lane and a
    # pedestrian passage clearly legible on the roofs of both approaches.
    g.group('伸缩门与车道栏杆')
    for y1 in (17.57,24.24):
        y1*=s
        g.box((.22,y1,.678),(.51,.423,1.25),DARK)
        g.box((.35,y1,1.312),(.371,.513,.122),'#889497')
        for h in (.739,.994):g.box((.485,y1,h),(.024,.342,.108),'#D69A42')
    for j in range(7):
        a=s*(16.43+.178*j);b=a+s*.176
        g.box((.15,a,.664),(.294,.069,1.25),'#8F9793')
        for q in (-1,1):
            g.beam((.291,a,.701+q*.363),(.291,b,.701-q*.363),.025,'#596368',6)
    for k in range(3):
        y2=s*(24.44+1.24*k)
        g.box((0,y2,.571),(1.694,.217,1.06),'#6C7679')
        g.box((0,y2,1.126),(1.665,.221,.058),METAL)
        for q in (-.63,.63):
            g.box((q,y2,1.158),(.25,.164,.014),'#89B69B')
        if k<2:
            for a in (.51,-.51):g.beam((a,y2,.134),(a,y2,2.54),.034,METAL)
    g.box((0,25.665*s,2.59),(2.556,3.154,.13),'#919B97')
    # Compact stone guard room abutting the outside pier.
    g.group('侧门灰石值班室')
    y2=s*30.19
    g.box((-1.05,y2,1.439),(4.445,3.185,2.878),STONE)
    g.box((-1.1,y2,2.89),(4.754,3.393,.175),'#636767')
    for j in range(2):
        for x in (-2.11,-.08):
            g.box((x,y2+s*(1 if j else -1)*1.598,1.627),(1.892,.027,1.348),'#39525A')
    for dx in (1.18,-3.28):
        g.box((dx,y2,1.659),(.08,2.693,1.308),'#394E54')
        for k in (-1,0,1):
            g.box((dx+.044,y2+.681*k,1.659),(.033,.047,1.311),'#797F7D')

def median(g,s):
    g.group('红砖花箱与剪形绿篱')
    for j in range(5):
        x=1.97+j*2.304; y=s*18.984
        g.box((x,y,.262),(2.284,1.033,.429),'#984E38')
        g.box((x,y,.487),(2.308,1.072,.101),'#AA9B80')
        g.box((x,y,.548),(2.118,.948,.129),'#63823E')
        g.box((x+1.07,y,.331),(.236,1.243,.536),'#8B4535')
        g.box((x+1.07,y,.603),(.272,1.276,.071),PINK)
        if j%2==0:
            g.ell((x-.18,y,.77),(.748,.596,.651),'#506431',12,7)
            for i in range(9):
                a=i*tau/9
                g.ell((x-.18+.612*cos(a),y+.461*sin(a),.957),(.353,.272,.326),
                      (GREEN,'#5D7636','#48672E')[i%3],7,4)
        else:
            for i in range(9):
                g.ell((x+(i-4)*.209,y+(.19 if i%2 else -.19),.653),(.216,.212,.179),
                      '#D2A448' if j==1 else '#A34943',6,4)
    # A line of short rails, open at the side gate.
    g.group('入口护栏')
    for j in range(13):
        x=-2-j*2.07
        g.box((x,s*18.355,.569),(.081,.078,.962),METAL)
        for h in (.306,.945):g.box((x-1.034,s*18.355,h),(2.069,.043,.052),'#9FACA9')
        for k in range(8):
            g.box((x-.146-k*.259,s*18.355,.637),(.022,.028,.593),'#C4C9C1')

def build(c):
    g=G(c.c[10],'民大路东口 · 东北门与东南侧入口',(*CENTER,0.))
    for s in (-1,1):
        post(g,s);median(g,s)
        g.group('入口路灯')
        for x in (-23,-9,8):
            y=s*(27.49 if x!=8 else 27.17)
            g.cyl((x,y,3.669),.076,7.19,METAL,9)
            g.cyl((x,y,.34),.12,.64,DARK,9)
            g.beam((x,y,6.86),(x,y-s*1.99,7.13),.061,METAL)
            g.ell((x,y-s*2.13,7.121),(.18,.484,.121),METAL,10,4)
            g.ell((x,y-s*2.13,7.039),(.14,.414,.059),'#F6E9C9',8,4)
        c.reserve(834,122+s*22,33,21.3)
    g.finish()
