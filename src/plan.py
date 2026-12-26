"""Interpreted site plan, not a survey. Datum is the centre of the south pitch.
Relative placements: public university map + 2026 campus video, cross-checked
against the track and pool proportions. X follows the long direction of Minda Rd.
"""
import math, random
from math import pi,atan2,sin,cos,hypot,tau
from geo import G, collection, make_mesh, link
from planting import Nursery
import academics, arts, blocks, dining, eastgate, flanks, housing, northteaching, library, sports, lake, gate, zhiyuan, square, commons, promenade, shiliuzi, corridor

GATE=(605,-182)
LAKE=(331,-46)
ZY=(331,65)
SOUTH=(605,-15)
NORTH=(485,63)
NFIELD=(190,442)
GRASS='#89AA65'; STONE='#D6D3C8'; PAVE='#BEBBB2'; ROAD='#525C62'
STREET='#525C62'; CHALK='#F5F3E3'; BRICK='#AD5644'
S=[(-189,108),(-210,54),(-224,-3),(-233,-58),(-236,-129),(-235,-205),(-223,-228),(-198,-236),(-77,-212),(96,-196),(377,-193),(559,-204),(648,-204),(908,-224),(923,-211),(928,-179),(880,55),(862,84),(849,108)]
N=[(-176,136),(-159,183),(-127,234),(-60,329),(80,569),(158,665),(204,665),(333,611),(375,645),(590,595),(550,520),(558,406),(618,402),(687,402),(779,441),(865,171),(846,136)]
# Boundary wall detours around the south tennis precinct without altering S
# (S[6:14] still drives the municipal avenue geometry).
WALL_S=S[:9]+[(96,-196),(99.0,-171.8),(166.05,-171.8),(166.05,-194.9),(176.0,-194.6),(377,-193)]+S[11:]
BOUNDARY=WALL_S+list(reversed(N))
EXTERNAL_CROSSWALK_CENTERS=((398.1,-117),(465.,-117),(542.7,-117),(664.52,-117),(679.2,-117),(814.35,-117))

def _obb(cx,cy,w,d,a=0.0):
    ca,sa=cos(a),sin(a)
    return [(cx+i*w*.5*ca-j*d*.5*sa,cy+i*w*.5*sa+j*d*.5*ca) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]

def _pen(p,q):
    gap=1e6
    for shape in (p,q):
        for (x,y),(u,v) in zip(shape,shape[1:]+shape[:1]):
            dx,dy=x-u,y-v
            dd=hypot(dx,dy)
            if dd<1e-12:continue
            m=[(i*(y-v)+j*(u-x))/dd for i,j in p]
            n=[(i*(y-v)+j*(u-x))/dd for i,j in q]
            g=min(max(m)-min(n),max(n)-min(m))
            if g<gap:gap=g
            if gap<0:return gap
    return gap

def _merge_intervals(runs):
    if not runs:return []
    runs=sorted(runs);out=[list(runs[0])]
    for a,b in runs[1:]:
        if a<=out[-1][1]+1e-6:out[-1][1]=max(out[-1][1],b)
        else:out.append([a,b])
    return out

def _pt_in_poly(x,y,poly):
    sign=0
    for (ax,ay),(bx,by) in zip(poly,poly[1:]+poly[:1]):
        cr=(bx-ax)*(y-ay)-(by-ay)*(x-ax)
        if abs(cr)<1e-9:continue
        s=1 if cr>0 else -1
        if sign==0:sign=s
        elif s!=sign:return False
    return True

def _subtract_runs(lo,hi,excl,min_len=.6):
    segs=[(lo,hi)]
    for a,b in excl:
        nxt=[]
        for x0,x1 in segs:
            if b<=x0 or a>=x1:nxt.append((x0,x1));continue
            if a>x0:nxt.append((x0,min(a,x1)))
            if b<x1:nxt.append((max(b,x0),x1))
        segs=nxt
    return [(x0,x1) for x0,x1 in segs if x1-x0>=min_len]
def inside(x,y,poly=BOUNDARY):
    yes=False
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:yes=not yes
    return yes

def strip(g,a,b,w,z,col,h=.035):
    x,y=a;xx,yy=b
    l=hypot(xx-x,yy-y)
    g.box(((x+xx)*.5,(y+yy)*.5,z-h*.5),(l,w,h),col,atan2(yy-y,xx-x))

class Campus:
    def __init__(self):
        self.floors=[];self.stats=[]; self.rectangles=[]; self.paths=[];self.reserved=[]
        self.r=random.Random(19510601)
        self.areas={k:collection(k) for k in ['00 · 校园基底','01 · 南门与腾飞广场','02 · 梦云湖与智远楼','03 · 南区教学','04 · 艺术学院与新星剧场','05 · 南区生活','06 · 体育设施','07 · 北区生活','08 · 北区教学','09 · 北侧住宅','10 · 道路与广场','11 · 园林与树木','12 · 校园生活']}
        self.c=list(self.areas.values());self.base=G(self.c[0],'地形')
        self.street=G(self.c[10],'校园');self.pads=G(self.c[10],'铺地')
        self.detail=G(self.c[12],'生活');self.garden=G(self.c[11],'绿地')
        self.plants=Nursery(self.c[11]);self.clearings=[];self.woods=[]
        self.road_surfaces=[];self.corridors=[];self.infrastructure_reserves=[]
        self.crosswalks_drawn=[];self._crosswalk_grid={};self.skipped_crosswalks=[]
        self.wall_segments=[]
    def reserve(self,x,y,w,d):
        self.reserved.append((x-w/2,y-d/2,x+w/2,y+d/2))
    def put(self,idx,name,p,fn,angle=0,scale=(1,1,1)):
        c=collection(name,self.c[idx]) if fn in (lake.build,gate.build,zhiyuan.build,library.build_north,library.build_south,square.build,sports.build,sports.build_south) else self.c[idx]
        g=G(c,name,(*p,0),angle,scale);fn(g);obs=g.finish()
        self.stats.append(dict(zone=self.c[idx].name,name=name,center=list(p),parts=len(obs),orientation=round(angle,4)))
        return obs
    def pad(self,x,y,w,d,c=PAVE,z=.018):
        self.pads.box((x,y,z-.065),(w,d,.13),c)
    def building(self,idx,name,kind,x,y,w,d,f,angle=0,v=None):
        if v is None:v=len(self.stats)%4
        ex=abs(w*cos(angle))+abs(d*sin(angle))
        ey=abs(w*sin(angle))+abs(d*cos(angle))
        self.reserve(x,y,ex+4,ey+4)
        self.rectangles.append((name,x,y,ex,ey))
        self.pads.box((x,y,-.033+len(self.stats)*.000009),(w+4,d+5.2,.099),self.r.choice(['#C1BFB2','#D7D5C9','#CCC8BA']),angle)
        frontage = {'北区行政楼': promenade.office, '北区学术报告厅': promenade.hall}.get(name)
        def generate(g):
            if name.startswith(('慧智楼','明德楼')):
                academics.building(g,name,w,d,f,v)
            elif northteaching.matches(name):
                northteaching.build(g,name,w,d,f,v)
            elif name in flanks.NAMES:
                flanks.build(g,name,w,d,f,v)
            elif kind in ('dorm','residence'):
                housing.build(g,kind,w,d,f,v)
            elif name in dining.NAMES:
                dining.build(g,name,w,d,f,v)
            elif name in arts.NAMES:
                arts.build(g,name,w,d,f,v)
                if name=='舞韵楼':
                    arts.wuyun_forecourt(g,w,d)
                    self.reserve(x,y-d/2-2.7,50,5.65)
            elif frontage:
                frontage(g,w,d,f,v)
            else:
                blocks.build(g,kind,w,d,f,v)
        self.put(idx,name,(x,y),generate,angle)
        self.stats[-1].update(kind=kind,width=w,depth=d,floors=f)
    def core(self):
        self.put(1,'南大门',GATE,gate.build,scale=(1,1,.92))
        self.reserve(*GATE,75,20)
        self.reserve(605,-194,90,25)
        self.put(2,'梦云湖',LAKE,lake.build)
        self.reserve(*LAKE,158,119)
        for x,y,h,k in lake.TREES:
            if x>=70 and -30<y<27: continue
            self.plants.plant(LAKE[0]+x,LAKE[1]+y,h*(1.37 if k=='willow' else 1.26),'platanus' if k=='broad' else k)
        for x,y,h in ((257,-49,5.2),(264,-63,4.8),(271,-71,5.1),(264,-25,5.5),
                      (271,-15,4.9),(255,-73,4.7),(319,-99,5.0),(366,-99,4.9)):
            self.plants.plant(x,y,h,'redbud')
        # Cycads at the lake's north landing, in staggered pairs by the bridge.
        for x,y,h in ((324.1,12.91,2.13),(322.5,12.32,1.95),(334.95,13.67,2.18),(336.91,13.04,1.88)):
            self.plants.plant(x,y,h,'palm',z=.085)
        self.put(2,'智远楼',ZY,zhiyuan.build)
        self.reserve(331,62,100,53)
        offset = zhiyuan.WEST_ANNEX_OFFSET
        annex = (ZY[0]+offset[0], ZY[1]+offset[1])
        self.put(2,'智远楼 · 西侧附楼',annex,zhiyuan.build_west_annex)
        aw,ad = zhiyuan.WEST_ANNEX_WIDTH,zhiyuan.WEST_ANNEX_DEPTH
        self.stats[-1].update(kind='hall',width=aw,depth=ad,floors=3)
        self.reserve(*annex,aw+4,ad+4)
        self.rectangles.append(('智远楼 · 西侧附楼',*annex,aw,ad))
        self.pad(325.7,60,142.4,65)
        self.put(3,'图书馆南馆与钟塔',SOUTH,library.build_south)
        self.reserve(*SOUTH,120,45)
        self.reserve(622.62,-53.5,7,7)
        self.pad(*SOUTH,120,47)
        self.reserve(604,-14,124,47)
        self.reserve(557,23,10,39)
        # Open intervals above the internal road and the library's east entrance.
        self.reserve(591,30.5,19,11)
        self.put(8,'图书馆北馆',NORTH,library.build_north)
        self.reserve(*NORTH,167,50)
        self.reserve(583.2,57.77,33.9,31.8)
        self.pad(*NORTH,169,53)
        self.put(6,'南区田径场',(0,0),sports.build_south,-pi/2)
        self.reserve(-9,0,119,188); self.pad(-8,0,135,192,'#CBCAC0')
        self.put(6,'北区田径场',NFIELD,sports.build,1.00)
        self.reserve(*NFIELD,211,228)
        self.pads.box((*NFIELD,-.031),(178.0,104.0,.10),'#CECCC2',1.)
        for name,x,y,w,d in [('智远楼',*ZY,86,43),('南馆',*SOUTH,121.8,42.9),('北馆',*NORTH,165.5,44),('南大门',*GATE,66,16)]:
            self.rectangles.append((name,x,y,w,d))
    def teaching(self):
        b=self.building
        academics.build(self)
        self.street.group('明德慧智楼前 · 连续球形隔离墩')
        x=420.0
        while x<=525.01:
            self.street.ell((x, -112.45, .32), (.28, .28, .28), '#C9C7BE', n=8, rings=4)
            x+=3.8
        b(1,'群言堂','hall',555.8,-80,27,23.5,2,-pi/2)
        b(1,'同辉堂','hall',580.4,-80,28,24.5,2,pi/2)
        b(1,'南区行政楼','office',650,-76,46,29,6,pi/2)
        self.put(1,'双堂西侧过街连廊',(568.6,-64),lambda g:flanks.build_link(g,38.24))
        self.reserve(548,-64,41,4.5)
        b(8,'北区行政楼','office',491,173,61,21,10)
        b(8,'北区学术报告厅','hall',560,169,34,24,3)
        b(8,'博闻楼 · 西','academic',590,289,50,29,6)
        b(8,'博闻楼 · 东','academic',658,289,50,29,6)
        b(8,'博学楼 · 西','academic',590,213,50,29,6)
        b(8,'博学楼 · 东','academic',658,213,50,29,6)
        b(8,'博才楼','academic',711,239,92,18,6,pi/2,1)
        b(8,'博识楼','academic',761,165,125,20,6)
        b(8,'电子信息学院','office',771,309,35,24,9)
        for j,y in enumerate((206,239,272)):
            b(8,f'博识楼 · 实验翼 {j+1}','academic',775,y,65,16,5,v=3)
        b(8,'博识楼 · 纵向连廊','academic',734,239,100,12,4,pi/2,0)
        northteaching.court(self)
        for name,x,y,w,d,f,a in [('琴韵楼',705,-70,55,18,4,pi/2),('心韵楼',728,-26,61,22,5,0),('神韵楼',781,-49,64,22,5,pi/2),('舞韵楼',754,-95,61,20,4,0)]:
            b(4,name,'academic',x,y,w,d,f,a)
        b(4,'新星剧场','hall',737,55,75,40,3)
        b(4,'四食堂','canteen',832,55,53,32,2)
        b(5,'一食堂','canteen',134,-153,48,30,2)
        b(5,'二食堂','canteen',206,-153,58,35,2)
        b(5,'三食堂','canteen',282,-154,58,32,2)
        b(5,'校医院','academic',356,-150,52,23,3)
        b(5,'建筑学院','academic',-171,-181,79,17,5,.12)
        b(5,'后勤管理处','office',390,-159,24,10,2,pi/2)
        # North #17 is the green-glass commercial service hall in the 720yun
        # reference. It sits on the east-side approach without changing the
        # unresolved south-gate mapping.
        b(8,'后勤服务大厅 · 民大超市','service',677,158.2,34,12,2)
        b(7,'六食堂','canteen',306,392,58,46,3,-.48)
        b(7,'五食堂','canteen',377,358,49,28,3,-.48)
    def homes(self):
        b=self.building
        south=['珠峰苑','天山苑','敦煌苑','洱海苑','花溪苑','玉龙苑','漓江苑','南区八栋','巴山苑']
        north=['燕山苑','华山苑','北区十七栋','武夷苑','荆江苑','岳麓苑','北区二十一栋','泰山苑','嵩山苑','汾河苑','长白苑','敕勒苑','昆仑苑','贺兰苑','阿里山苑']
        for j,(x,y) in enumerate([(143,-85),(211,-85),(143,-53),(143,-21),(143,11),(211,-23),(143,51),(143,89),(211,64)]):
            name=f'{j+1:02}栋 · '+south[j];b(5,name,'dorm',x,y,52,14,6)
            if j in (0,1,3,5,6,8):
                b(5,name+'侧楼','dorm',x+(19 if j in (1,5,8) else -19),y+14.6,13.3,11.5,6,pi/2)
        for j,(x,y) in enumerate([(848,-15),(863,-86),(878,-159)]):
            name=f'{j+10}栋 · '+['艺韵轩','伊景苑','佳韵苑'][j]
            b(5,name,'dorm',x,y-18,46,13,6)
            b(5,name+' 北楼','dorm',x,y+18,46,13,6)
            b(5,name+' 东廊','dorm',x+17,y,19,11,6,pi/2)
        for j,(x,y) in enumerate([(-150,43),(-158,-30),(-158,-103)]):
            name=['13、14栋','敬文园南楼 A','敬文园南楼 B'][j]
            for side in (-1,1):
                b(5,name+(' · 西翼' if side<0 else ' · 东翼'),'dorm',x+side*28,y,48,15,6,pi/2)
            b(5,name+' · 连楼','dorm',x,y+19,37,12,6)
        pts=[(143,161),(208,161),(143,227),(212,213),(212,265),(143,300),(212,318),(283,161),(354,161),(283,211),(354,211),(283,264),(283,314),(354,286),(425,288)]
        for j,(x,y) in enumerate(pts):
            name=f'{j+15}栋 · '+north[j];b(7,name,'dorm',x,y,51,14,6)
            if j not in (0,1,6,7,8,9):
                side=1 if j in (3,5,10,13,14) else -1
                b(7,name+' 转角','dorm',x+side*19,y+20,22,12,6,pi/2)
                if j in (2,5,10,13,14):
                    b(7,name+' 回廊','dorm',x-side*3,y+38,35,12,6)
        # The two northern L blocks have their short wings turned into the court.
        self._maker_center()
        res=[(176,609,63,-.45),(224,554,42,-.52),(248,599,54,-.42),(277,524,49,-.55),
             (313,481,44,-.52),(350,546,42,-.49),(362,491,40,-.54),(407,553,47,-.49),
             (422,605,48,-.36),(492,589,64,-.37),(487,539,53,-.41),(507,483,58,-.31),
             (409,495,37,-.52),(417,446,46,-.37),(368,442,43,-.52),(471,424,52,-.35),(502,378,43,-.27),
             (530,344,48,0),(603,346,71,0),(694,350,75,0)]
        for j,(x,y,w,a) in enumerate(res):
            b(9,f'北侧住宅 {j+1:02}号楼','residence',x,y,w,15,4+j%3,a)
    def _maker_center(self):
        ang=-0.5778;ca,sa=cos(ang),sin(ang)
        brick='#A65140';line='#D8D4CA';glass='#3E5866';roof_col='#8E4338'
        def loc(wx,wy):
            dx,dy=wx-134.0,wy-545.0
            return (dx*ca+dy*sa,-dx*sa+dy*ca)
        def win_y(g,ly,sign,xc,z,w,h):
            g.box((xc,ly+sign*.045,z),(w,.05,h),glass)
            g.box((xc,ly+sign*.062,z-h/2-.055),(w+.14,.11,.08),line)
        def win_x(g,lx,sign,yc,z,w,h):
            g.box((lx+sign*.045,yc,z),(.05,w,h),glass)
            g.box((lx+sign*.062,yc,z-h/2-.055),(.11,w+.14,.08),line)
        wc_x,wc_y=loc(112,535);nc_x,nc_y=loc(135,568);sc_x,sc_y=loc(138,527)
        fx=sc_x
        # Red portal frame local Y bounds: front -21.49, back embedded .14 into skirt wall.
        rf_y0,rf_y1=-21.49,-17.75;rf_yc=(rf_y0+rf_y1)/2;rf_d=rf_y1-rf_y0
        def build_maker(g):
            # Main 5-storey red-brick hall (slightly inset east wall avoids tower coplanarity).
            g.group('红砖主楼与暗红檐口')
            g.box((-.1,0,9.2),(53.8,20.0,18.4),brick)
            g.box((-.1,0,18.52),(53.8,20.24,.24),roof_col)
            # Roof emblem discs (stepped layers, no coplanar faces).
            g.cyl((0,-4.0,18.68),1.6,.08,'#D4D2CA',32)
            g.cyl((0,-4.0,18.745),1.08,.05,'#5A6468',32)
            g.cyl((0,-4.0,18.785),.45,.03,'#D4D2CA',24)
            # Front wall windows clear of west wing and skirt footprints.
            for xc in (-25.2,-22.6,-20.4):
                if xc>-19.6:continue
                for z in (1.9,5.3,8.7,12.1,15.5):
                    win_y(g,-10.0,-1,xc,z,1.8,2.0)
            for xc in (-5.0,-2.4):
                for z in (8.7,12.1,15.5):
                    win_y(g,-10.0,-1,xc,z,1.8,2.0)
            for z in (3.55,6.95,10.35,13.75):
                g.box((-23.2,-10.05,z),(7.6,.10,.2),line)
            # North and west walls.
            for xc in (-23,-18.5,-14,-9.5,-5,-.5,4,8.5,13):
                for z in (1.9,5.3,8.7,12.1,15.5):
                    win_y(g,10.0,1,xc,z,1.9,2.0)
            for z in (3.55,6.95,10.35,13.75):
                g.box((-.1,10.05,z),(53.4,.10,.2),line)
            for yc in (-8.0,8.0):
                for z in (1.9,5.3,15.5):
                    win_x(g,-27.0,-1,yc,z,1.8,2.0)
            g.box((-27.05,0,3.55),(.10,19.4,.2),line)
            g.box((-27.05,0,6.95),(.10,19.4,.2),line)
            g.box((-27.05,0,16.4),(.10,19.4,.2),line)
            # Grey striped corner tower inside main +X end (13x18, H=22).
            g.group('灰色条纹角楼')
            g.box((20.5,0,11.0),(13.0,18.0,22.0),'#B9BAB4')
            for i in range(1,10):
                z=i*2.2
                g.box((20.5,0,z),(13.16,18.16,.24),'#E5E4DC')
            for yc in (-5.4,-1.8,1.8,5.4):
                for i in range(0,9):
                    zc=1.15+i*2.2
                    g.box((27.012,yc,zc),(.05,1.05,1.42),glass)
            for xc in (16.8,20.5,24.2):
                g.box((xc,-9.012,20.5),(1.1,.05,1.6),glass)

            g.group('大红框门洞与玻璃大堂')
            for side in (-1,1):
                px=fx+side*11.9
                g.box((px,rf_yc,8.25),(2.2,rf_d,16.5),'#C93328')
            g.box((fx,rf_yc,15.4),(26.0,rf_d,2.2),'#C93328')
            # Recessed glass curtain wall (3 m behind frame front), white mullions and steps.
            gy=rf_y0+3.0
            g.box((fx,gy,(.36+14.3)/2),(21.5,.12,14.3-.36),'#3E5866')
            for i in range(13):
                mx=fx-10.2+i*1.7
                g.box((mx,gy-.085,7.33),(.08,.06,13.9),line)
            for z in (3.5,7.0,10.5):
                g.box((fx,gy-.085,z),(21.4,.06,.09),line)
            g.box((fx,-18.52,3.42),(20.6,1.98,.24),line)
            for cx in (-7.5,-2.5,2.5,7.5):
                g.cyl((fx+cx,-19.35,1.66),.11,3.32,line,10)
            for i,(yy,hh) in enumerate(((-20.85,.12),(-20.15,.24),(-19.45,.36))):
                g.box((fx,yy,hh/2),(21.0,.72,hh),line)
            g.poly([(fx-10.8,-21.5),(fx+10.8,-21.5),(fx+10.8,-17.89),(fx-10.8,-17.89)],0,.021,'#C9C5BA')
            promenade._wall_text(g,'MAKER CENTER',(fx,rf_y0-.06,14.86),1.05,'#F0EEE6',theta=pi,spacing=1.08)

            # LED black screen on west side wall of main hall.
            g.group('LED 大屏')
            g.box((-27.09,0,11.5),(.14,12.4,5.4),'#6A7377')
            g.box((-27.185,0,11.5),(.05,12.0,5.0),'#14181B')

            # West wing (13x28, H=15).
            g.group('西翼红砖配楼')
            g.box((wc_x,wc_y,7.5),(13.0,28.0,15.0),brick)
            g.box((wc_x,wc_y,15.11),(13.26,28.26,.22),roof_col)
            for off in (-4.2,-1.4,1.4,4.2):
                for z in (1.9,5.3,8.7,12.1):
                    win_y(g,wc_y-14.0,-1,wc_x+off,z,1.8,1.9)
            for ly in (wc_y-11.5,wc_y-8.0,wc_y-4.5):
                for z in (1.9,5.3,8.7,12.1):
                    win_x(g,wc_x+6.5,1,ly,z,1.7,1.9)
            for ly in (wc_y-11.5,wc_y-8.0,wc_y-4.5,wc_y-1.0,wc_y+2.5,wc_y+5.5):
                for z in (1.9,5.3,8.7,12.1):
                    win_x(g,wc_x-6.5,-1,ly,z,1.7,1.9)
            for z in (3.55,6.95,10.35):
                g.box((wc_x,wc_y-14.05,z),(12.6,.10,.2),line)
                g.box((wc_x+6.55,wc_y-8.0,z),(.10,11.6,.2),line)
                g.box((wc_x-6.55,wc_y-4.2,z),(.10,22.4,.2),line)

            # North cross wing (36x14, H=17.5).
            g.group('北横翼红砖配楼')
            g.box((nc_x,nc_y,8.75),(36.0,14.0,17.5),brick)
            g.box((nc_x,nc_y,17.62),(36.26,14.26,.24),roof_col)
            for off in (-14,-10,-6,-2,2,6,10,14):
                for z in (1.9,5.2,8.5,11.8,15.1):
                    win_y(g,nc_y+7.0,1,nc_x+off,z,2.0,1.9)
                    win_y(g,nc_y-7.0,-1,nc_x+off,z,2.0,1.9)
            for off in (-4.0,0.0,4.0):
                for z in (1.9,5.2,8.5,11.8,15.1):
                    win_x(g,nc_x-18.0,-1,nc_y+off,z,1.8,1.9)
                    win_x(g,nc_x+18.0,1,nc_y+off,z,1.8,1.9)
            for z in (3.45,6.75,10.05,13.35):
                g.box((nc_x,nc_y+7.05,z),(35.6,.10,.2),line)
                g.box((nc_x,nc_y-7.05,z),(35.6,.10,.2),line)

            # Front low podium (40x10, H=6.5) with flat roof and roof iron railing.
            g.group('裙房平房与屋顶铁栏')
            g.box((sc_x,sc_y,3.25),(40.0,10.0,6.5),'#A85443')
            g.box((sc_x,sc_y,6.61),(40.26,10.26,.22),'#B7B6AD')
            rail_z0,rail_z1=6.72,7.72
            fy_r=sc_y-4.65
            for zz in (7.15,7.62):
                g.box((sc_x,fy_r,zz),(39.1,.055,.055),'#5D666B')
            lx_l,lx_r=sc_x-19.55,sc_x+19.55
            ly0_r,ly1_r=-17.24,-10.35
            ly_mid=(ly0_r+ly1_r)/2
            for zz in (7.15,7.62):
                g.box((lx_l,ly_mid,zz),(.055,abs(ly1_r-ly0_r),.055),'#5D666B')
                g.box((lx_r,ly_mid,zz),(.055,abs(ly1_r-ly0_r),.055),'#5D666B')
            n_p=max(2,int(39.1/2.0))
            for i in range(n_p+1):
                px=lx_l+(lx_r-lx_l)*i/n_p
                g.box((px,fy_r,(rail_z0+rail_z1)/2),(.055,.055,1.0),'#5D666B')
            for xx in (lx_l,lx_r):
                for k in range(5):
                    py=ly1_r+(ly0_r-ly1_r)*k/4
                    g.box((xx,py,(rail_z0+rail_z1)/2),(.055,.055,1.0),'#5D666B')
            for xc in (-4.8,-1.8,27.6,30.6):
                for z in (1.85,5.05):
                    win_y(g,sc_y-5.0,-1,xc,z,2.2,1.6)

        self.put(7,'Maker Center',(134,545),build_maker,ang)
        vols=[(134.0,545.0,54.0,20.0,ang,0.0,18.64),
              (112.0,535.0,13.0,28.0,ang,0.0,15.22),
              (135.0,568.0,36.0,14.0,ang,0.0,17.74),
              (138.0,527.0,40.0,10.0,ang,0.0,7.72)]
        rfx,rwy=fx,rf_yc
        wx_rf=134.0+rfx*ca-rwy*sa;wy_rf=545.0+rfx*sa+rwy*ca
        vols.append((round(wx_rf,4),round(wy_rf,4),26.0,round(rf_d,4),ang,0.0,16.5))
        vols=[[round(v,4) if isinstance(v,float) else v for v in row] for row in vols]
        self.stats[-1].update(kind='landmark',width=54.0,depth=20.0,floors=5,volumes=vols)
        for wx,wy,w,d,a,_,_h in vols:
            ex=abs(w*cos(a))+abs(d*sin(a));ey=abs(w*sin(a))+abs(d*cos(a))
            self.reserve(wx,wy,ex+3,ey+3)
        # Parking lot and barrier-free ramp, painted on world-frame paving G.
        pg=self.pads
        lx0,lx1,ly0,ly1=14.0,38.5,-44.0,-21.0
        def tow(lx,ly):
            return (134.0+lx*ca-ly*sa,545.0+lx*sa+ly*ca)
        lcx,lcy=(lx0+lx1)/2,(ly0+ly1)/2
        wcx,wcy=tow(lcx,lcy)
        pg.group('Maker Center · 深灰沥青停车场')
        pg.box((wcx,wcy,.010),(lx1-lx0,ly1-ly0,.020),'#5C6368',ang)
        pg.group('Maker Center · 白色车位线')
        sx0=17.2
        for sy0,sy1 in ((-27.5,-22.5),(-38.0,-33.0)):
            for c in range(8):
                sx=sx0+c*2.6
                a2,b2=tow(sx,sy0),tow(sx,sy1)
                strip(pg,a2,b2,.12,.023,'#F0EEE6',.006)
            # Back line of row A at north end (-22.5), row B at south end (-38.0).
            back_y=sy1 if sy1>sy0 else sy0
            p1,p2=tow(sx0,back_y),tow(sx0+6*2.6+2.5,back_y)
            strip(pg,p1,p2,.12,.023,'#F0EEE6',.006)
        pg.group('Maker Center · 无障碍坡道与不锈钢栏杆')
        rx0,rx1=34.8,37.2
        ramp_verts=[(*tow(rx0,-40.5),.022),(*tow(rx1,-40.5),.022),
                    (*tow(rx1,-28.0),.42),(*tow(rx0,-28.0),.42)]
        pg.mesh(ramp_verts,[(0,1,2,3)],'#6C7378')
        for rx in (rx0+.15,rx1-.15):
            p_a=tow(rx,-40.5);p_b=tow(rx,-28.0)
            pg.beam((p_a[0],p_a[1],.92),(p_b[0],p_b[1],1.32),.035,'#CFD5D8',8)
            pg.beam((p_a[0],p_a[1],.55),(p_b[0],p_b[1],.95),.025,'#CFD5D8',6)
            for k in range(6):
                t=k/5;py_l=-40.5+(-28.0-(-40.5))*t;zz=.022+(.42-.022)*t
                px,py=tow(rx,py_l)
                pg.beam((px,py,zz),(px,py,zz+.92),.024,'#CFD5D8',6)
        self.reserve(wcx,wcy,abs((lx1-lx0)*ca)+abs((ly1-ly0)*sa)+2,abs((lx1-lx0)*sa)+abs((ly1-ly0)*ca)+2)
    def road(self,a,b,width=7,mark=True,trees=False,side=2,city=False):
        g=self.street; dx=b[0]-a[0];dy=b[1]-a[1]; length=hypot(dx,dy)
        if length<1e-6:return
        u=dx/length;v=dy/length
        def pt(t,k):return (a[0]+t*u-k*v,a[1]+t*v+k*u)
        z=.042+.000024*len(self.paths)
        self.paths.append((a,b,width+side*2))
        self.road_surfaces.append((a,b,width,z,side,bool(mark and width>=7)))
        if side>0:
            strip(g,a,b,width+2*side,.027+.00001*len(self.paths),'#BEBDB4',.075)
        strip(g,a,b,width,z,ROAD,.074)
        if trees:
            for t in range(5,int(length)-3,10 if not city else 13):
                for k in (-1,1):
                    x,y=pt(t+.25*k,k*(width*.5+side+1.35))
                    self.woods.append((x,y,self.r.uniform(7,10.6),'broad'))
    def ground(self):
        g=self.base;g.group('校园底座')
        # A single cutaway of the grade-separated Minda Road, with 2 ramps.
        g.poly(BOUNDARY,-11,-8,'#556459')
        g.poly(BOUNDARY,-11.9,-10.91,'#344A46')
        g.group('南北草坪与中央步行区')
        g.poly(S,-8.03,0,GRASS);g.poly(N,-8.03,0,GRASS)
        # Structural cover slabs only where Minda Road is not in open cut.
        for xa,xb in ((-204.0,corridor.WEST_RAMP_START),
                      (corridor.WEST_RAMP_END,corridor.EAST_RAMP_START),
                      (corridor.EAST_RAMP_END,851.0)):
            g.box(((xa+xb)/2,122,-.51),(xb-xa,28.0,.99),'#B2AFA5')
        g.group('大件路与校园南侧绿化带')
        verge=[(x,y) for x,y in S[6:14]]
        cityline=[(x,y-31) for x,y in verge]
        g.poly(verge+cityline[::-1],-11.9,-.006,'#647564')
        self.street.group('大件路文星段')
        for (x,y),(xx,yy) in zip(verge,verge[1:]):
            self.road((x,y-16),(xx,yy-16),23,True,False,3,True)
            if not (x<=605<=xx):
                strip(self.street,(x,y-16),(xx,yy-16),1.3,.21,'#678551',.22)
            else:
                for t in (578,632):
                    mid=y-16+(yy-y)*(t-x)/(xx-x)
                    strip(self.street, (x,y-16) if t<605 else (t,mid), (t,mid) if t<605 else (xx,yy-16),1.3,.21,'#678551',.22)
        g.group('民大路 · 下穿通道')
        self.reserve(337,122,1055,28)
        self.infrastructure_reserves.append((337.0,122.0,1055.0,28.0))
        self.corridors.append([(-204.0,108.65),(851.0,108.65),(851.0,135.35),(-204.0,135.35)])
        for x0,x1,z0,z1 in [
            (corridor.WEST_RAMP_START,corridor.WEST_RAMP_END,
             corridor.SURFACE_Z,corridor.DEPTH_Z),
            (corridor.WEST_RAMP_END,corridor.EAST_RAMP_START,
             corridor.DEPTH_Z,corridor.DEPTH_Z),
            (corridor.EAST_RAMP_START,corridor.EAST_RAMP_END,
             corridor.DEPTH_Z,corridor.SURFACE_Z),
        ]:
            def ramp(yl,yr,h,thick,col):
                vv=[(xx,yy,z+h+dh) for dh in (-thick,0) for xx,yy,z in ((x0,yl,z0),(x1,yl,z1),(x1,yr,z1),(x0,yr,z0))]
                g.mesh(vv,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],col)
            ramp(108,136,0,.85,ROAD)
            if abs(z0-corridor.DEPTH_Z)<1e-6 and abs(z1-corridor.DEPTH_Z)<1e-6:
                ramp(121.42,122.58,.69,.72,'#A7AD9E')
                for y in (115.5,120.6,123.4,128.5):
                    ramp(y-.06,y+.06,.014,.022,'#D5D5C6')
            for y in (108.65,135.35):
                top = -0.01
                g.box(((x0+x1)/2,y,(top-8)/2),(x1-x0,1.29,top+8),'#BBBDB0')
        # Flat ground carriageways (C15 west and C18 east, split around the
        # eastern open-cut ramp). Registered in road_surfaces for markings,
        # not duplicated in paths (northroads registers C15/C18).
        self.street.group('民大路地面平层主路')
        for a,b,w in (((-204.0,121.0),(corridor.WEST_RAMP_START,121.0),20.0),
                      ((562.35,123.0),(corridor.EAST_RAMP_START,123.0),14.0),
                      ((corridor.EAST_RAMP_END,123.0),(723.0,123.0),14.0)):
            strip(self.street,a,b,w,corridor.SURFACE_Z,ROAD,.074)
            self.road_surfaces.append((a,b,w,corridor.SURFACE_Z,0,True))
        # Eastern loops run beside the open approach ramps. The western
        # service carriageways are drawn by northroads from OSM/satellite.
        self.street.group('民大路两侧辅路')
        self.road((571,97),(851,97),8)
        self.road((571,145),(723,145),8)
        self.street.group('校园道路')
        for a,b,w,trees in [
          ((-90,-199),(-90,100),7,True),((90,-191),(90,102),8,True),
          ((-211,-148),(-88,-148),7,False),((-91,-109),(90,-109),8,False),
          ((-91,-183),(91,-183),6,False),((90,-117),(669,-117),9,True),
          ((669,-117),(826,-117),8,True),((672,-117),(672,97),9,True),
          ((403,-116),(403,22),7,True),((395,22),(395,105),7,True),((537,-116),(537,22),7,True),
          ((244,-181),(244,105),7,True),((248,22),(672,22),10,True),
          ((89,31),(243,31),5,False),((177,-115),(177,105),5,False),
          ((394,141),(461,141),5,False),
          ((536,186),(826,186),8,True),((538,314),(753,314),6,False),
          ((541,192),(541,311),7,True),
          ((839,159),(805,353),7,True),
          ((805,353),(736,353),6,False),((678,28),(863,28),7,True),
          ((822,-191),(813,28),7,False),((914,-196),(881,25),6,False),
          ((822,-192),(914,-196),5,False),((662,-124),(662,-189),5,False),
          ((605,-181.8),(605,-118),24,False),
          ((578,72),(578,100),7,False)]:
            self.road(a,b,w,w>=7,trees,1.9)
        self.road((688,188),(688,317),4.5,False,False,1.2)
        self.road((170.5,-190),(170.5,-117),7,True,False,1.6)
        # Five Canteen's local lane is a real asphalt corridor in the public
        # panorama. Keep it in the authored street network so its pavement,
        # side strips and path data agree with the visual entrance approach.
        self.street.group('北区五食堂周边车行道')
        for a,b in [((393,310),(368,340)),((345,353),(395,326))]:
            self.road(a,b,6.5,False,False,1.5)
        # The living precinct has a second approach from the sixth canteen.
        # Keep it tied to existing authored nodes so the road and walk graph
        # share the same connection while the precise curb survey is pending.
        for a,b in [((368,340),(345,353)),((345,353),(324,350)),((324,350),(289.4,352.5))]:
            self.road(a,b,5.2,False,False,1.5)
        # The sixth-canteen panorama has a short vehicle approach continuing
        # from this bend to the broad front court. Keep it separate from the
        # pedestrian paving so the path report and the rendered road agree.
        self.road((289.4,352.5),(295.0,371.37),6.8,True,False,1.2)
        self.street.group('湖畔通道与步行小径')
        for a,b,w in [((331.1,13.8),(331.1,40),6),((326.2,-117),(326.2,-113.6),4),
                      ((395.5,-37.15),(403,-42),4),((403,-42),(537,-42),4),
                      ((470,-117),(470,22),4),((672,2),(809,2),4),
                      ((809,2),(809,28),4),
                      ((317,-117),(317,-186),5),
                      ((403,-117),(403,-184),4),
                      ((96,132),(395,132),5),
                      ((478,193),(532,193),4),((541,256),(496,256),4),
                      ((563,381),(732,381),5),((379,397),(433,382),4)]:
            strip(self.street,a,b,w,.0301,'#C6BFB2',.07)
            self.paths.append((a,b,w))
        self.pads.group('跨区步行空间')
        self.pad(478,124,158,67,'#DBD7CA',z=.024)
        self.pad(598,78,56,28,'#DBD7CA')
        self.pad(615,153,76,22)
        for x in (440,455,470,485,500,515,530):
            strip(self.street,(x,95),(x,150),.24,.026,'#9E9B92')
        self.reserve(490,120,159,50)
    def _seed_crosswalk_grid(self):
        if getattr(self,'_crosswalk_seeded',False):return
        self._crosswalk_seeded=True
        for x,y in EXTERNAL_CROSSWALK_CENTERS:
            self._crosswalk_grid.setdefault((int(x//8),int(y//8)),[]).append((x,y))
    def _crosswalk_clear(self,cx,cy,radius=6.0):
        gx,gy=int(cx//8),int(cy//8)
        for i in range(gx-1,gx+2):
            for j in range(gy-1,gy+2):
                for x,y in self._crosswalk_grid.get((i,j),()):
                    if hypot(x-cx,y-cy)<radius:return False
        return True
    def crosswalk(self,cx,cy,road_angle,span,width=3.0):
        self._seed_crosswalk_grid()
        best=None
        for idx,(a,b,w,top_z,side,mark) in enumerate(self.road_surfaces):
            dx,dy=b[0]-a[0],b[1]-a[1]; L=hypot(dx,dy)
            if L<6.0:continue
            ux,uy=dx/L,dy/L;nx,ny=-uy,ux
            s=(cx-a[0])*ux+(cy-a[1])*uy
            lat=(cx-a[0])*nx+(cy-a[1])*ny
            if abs(lat)>w/2+1.5:continue
            smin,smax=width*.5+.4,L-(width*.5+.4)
            ss=min(max(s,smin),smax)
            sx,sy=a[0]+ux*ss,a[1]+uy*ss
            d=hypot(sx-cx,sy-cy)
            if d>8.0:continue
            ra=atan2(uy,ux)
            score=d+.35*abs(lat)+2.0*(1.0-abs(cos(road_angle-ra)))
            if best is None or score<best[0]:
                best=(score,idx,sx,sy,ra,w,top_z)
        if best is None:
            self.skipped_crosswalks.append((round(cx,2),round(cy,2),round(road_angle,3),'no-asphalt'))
            return None
        _,idx,sx,sy,ra,w,top_z=best
        span_eff=min(span,w-.7)
        cw_obb=_obb(sx,sy,width,span_eff,ra)
        for j,oa in enumerate(self.road_surfaces):
            if j==idx:continue
            a2,b2,w2=oa[0],oa[1],oa[2]
            ra2=atan2(b2[1]-a2[1],b2[0]-a2[0])
            if abs(cos(ra-ra2))>=.90:continue
            ob=_obb((a2[0]+b2[0])/2,(a2[1]+b2[1])/2,hypot(b2[0]-a2[0],b2[1]-a2[1]),w2,ra2)
            if _pen(cw_obb,ob)>.08:
                self.skipped_crosswalks.append((round(sx,2),round(sy,2),round(ra,3),'on-crossroad'))
                return None
        if not self._crosswalk_clear(sx,sy,6.0):
            self.skipped_crosswalks.append((round(sx,2),round(sy,2),round(ra,3),'too-close'))
            return None
        count=max(1,int((span_eff-.45)//1.0)+1)
        sa,ca=sin(ra),cos(ra)
        for i in range(count):
            off=(i-(count-1)/2)*1.0
            px,py=sx-sa*off,sy+ca*off
            self.street.box((px,py,top_z+.005),(width,.45,.014),'#EAE8DF',ra)
        self.crosswalks_drawn.append((round(sx,4),round(sy,4),round(ra,6),round(span_eff,4),width,top_z,idx))
        self._crosswalk_grid.setdefault((int(sx//8),int(sy//8)),[]).append((sx,sy))
        return (sx,sy)
    def _junction_crosswalks(self,jx,jy):
        ew=None;ns=None
        for a,b,w,top_z,side,mark in self.road_surfaces:
            dx,dy=b[0]-a[0],b[1]-a[1];L=hypot(dx,dy)
            if L<1e-6:continue
            ux,uy=dx/L,dy/L
            t=max(0.0,min(L,(jx-a[0])*ux+(jy-a[1])*uy))
            d=hypot(jx-(a[0]+t*ux),jy-(a[1]+t*uy))
            if abs(cos(atan2(uy,ux)))>.80 and d<20.0:
                if ew is None or d<ew[0]:ew=(d,atan2(uy,ux),w/2)
            if abs(sin(atan2(uy,ux)))>.80 and d<20.0:
                if ns is None or d<ns[0]:ns=(d,atan2(uy,ux),w/2)
        ewa=ew[1] if ew else 0.0;eh=ew[2] if ew else 4.5
        nsa=ns[1] if ns else pi/2;nh=ns[2] if ns else 3.5
        for sx in (-1,1):
            self.crosswalk(jx+sx*(nh+3.0),jy,ewa,2*eh)
        for sy in (-1,1):
            self.crosswalk(jx,jy+sy*(eh+3.0),nsa,2*nh)
    def draw_crosswalks(self):
        self._seed_crosswalk_grid()
        self.street.group('斑马线')
        for cx,cy,ra,span in [
            (605,-125,pi/2,22.0),(331,22,0,9.2),(403,-42,pi/2,6.2),(537,-42,pi/2,6.2),
            (244,-26,pi/2,6.2),(90,87,pi/2,7.2),(548,186,0,7.2),
            (380,333,2.25,6.0),(365,344,2.63,5.5),(294.9,369.3,1.28,6.2),
            (244,184,pi/2,9.0),
        ]:
            self.crosswalk(cx,cy,ra,span)
        for jx,jy in ((356,-117),(403,-117),(537,-117),(403,22),(244,22),(605,-117),(170.5,-174),(170.5,-117)):
            self._junction_crosswalks(jx,jy)
    def _finish_road_markings(self):
        rs=self.road_surfaces
        n=len(rs)
        robb=[];rframe=[]
        for a,b,w,top_z,side,mark in rs:
            dx,dy=b[0]-a[0],b[1]-a[1];L=hypot(dx,dy)
            ux,uy=(dx/L,dy/L) if L>1e-6 else (1.0,0.0)
            robb.append(_obb((a[0]+b[0])/2,(a[1]+b[1])/2,L,w,atan2(dy,dx)))
            rframe.append((ux,uy,L,w,atan2(dy,dx)))
        cw_polys=[_obb(cx,cy,width,span,ra) for cx,cy,ra,span,width,top_z,idx in self.crosswalks_drawn]
        for ex,ey in EXTERNAL_CROSSWALK_CENTERS:
            cw_polys.append(_obb(ex,ey,3.31,7.5,0.0))
        avenue_art=_obb(673.0,-117.0,46.0,11.0,0.0)
        yellow_art=_obb(670.9,-117.0,18.0,3.0,0.0)
        def pt_on(r,a,u,nrm,s,lat):
            return (a[0]+u[0]*s+nrm[0]*lat,a[1]+u[1]*s+nrm[1]*lat)
        def proj_range(poly,ux,uy,a):
            us=[(x-a[0])*ux+(y-a[1])*uy for x,y in poly]
            return min(us),max(us)
        inter_excls=[];cross_excls=[];curb_excls=[];block_polys=[]
        for i,(a,b,w,top_z,side,mark) in enumerate(rs):
            ux,uy,L,ww,ang=rframe[i];nrm=(-uy,ux)
            iex=[];cex=[];kex=[];polys=[]
            for j in range(n):
                if i==j:continue
                if _pen(robb[i],robb[j])>.05:
                    s0,s1=proj_range(robb[j],ux,uy,a)
                    iex.append((s0-.6,s1+.6));kex.append((s0-.6,s1+.6))
                    polys.append(robb[j])
            for cp in cw_polys:
                xs=[(x-a[0])*nrm[0]+(y-a[1])*nrm[1] for x,y in cp]
                if max(xs)<-w/2 or min(xs)>w/2:continue
                s0,s1=proj_range(cp,ux,uy,a)
                cex.append((s0-1.4,s1+1.4));kex.append((s0-.2,s1+.2))
            s0,s1=proj_range(yellow_art,ux,uy,a)
            if _pen(robb[i],yellow_art)>.01:cex.append((s0,s1))
            inter_excls.append(_merge_intervals(iex));cross_excls.append(_merge_intervals(cex));curb_excls.append(_merge_intervals(kex))
            # OBBs that must stay free of stop lines and arrows on road i.
            bp=list(polys)
            for cp in cw_polys:
                xs=[(x-a[0])*nrm[0]+(y-a[1])*nrm[1] for x,y in cp]
                us=[(x-a[0])*ux+(y-a[1])*uy for x,y in cp]
                if max(xs)>=0 and min(xs)<=w or (max(us)>-5 and min(us)<L+5):
                    bp.append(cp)
            if _pen(robb[i],avenue_art)>.01:bp.append(avenue_art)
            block_polys.append(bp)
        self.street.group('道路标线 · 黄色中心线与白边线')
        for i,(a,b,w,top_z,side,mark) in enumerate(rs):
            ux,uy,L,ww,ang=rframe[i];nrm=(-uy,ux)
            if not mark:continue
            excl_y=[(max(-5,x0),min(L+5,x1)) for x0,x1 in cross_excls[i]+inter_excls[i]]
            s0=2.0
            while s0+3.0<=L-1.0:
                for x0,x1 in _subtract_runs(s0,s0+3.0,excl_y,.6):
                    strip(self.street,pt_on(i,a,(ux,uy),nrm,x0,0),pt_on(i,a,(ux,uy),nrm,x1,0),.14,top_z+.010,'#E5C76B',.012)
                s0+=9.0
            for k in (-1,1):
                lat=k*(w/2-.36)
                exl=[]
                for cp in cw_polys+[robb[j] for j in range(n) if j!=i and _pen(robb[i],robb[j])>.05]:
                    xs=[(x-a[0])*nrm[0]+(y-a[1])*nrm[1] for x,y in cp]
                    if max(xs)<lat-.08 or min(xs)>lat+.08:continue
                    exl.append(proj_range(cp,ux,uy,a))
                exl=_merge_intervals([(x0-.3,x1+.3) for x0,x1 in exl])
                for x0,x1 in _subtract_runs(.4,L-.4,exl,.6):
                    strip(self.street,pt_on(i,a,(ux,uy),nrm,x0,lat),pt_on(i,a,(ux,uy),nrm,x1,lat),.12,top_z+.010,'#DBE0D9',.012)
            if w>13:
                for k in (-1,1):
                    lat=k*w*.25;s0=2.0
                    while s0+3.5<=L-1.0:
                        for x0,x1 in _subtract_runs(s0,s0+3.5,excl_y,.6):
                            strip(self.street,pt_on(i,a,(ux,uy),nrm,x0,lat),pt_on(i,a,(ux,uy),nrm,x1,lat),.13,top_z+.010,'#DBE0D9',.012)
                        s0+=9.0
        self.street.group('道路标线 · 停止线与导向箭头')
        def rect_clear(i,a,ux,uy,nrm,sc,lc,hl,hw):
            corners=[pt_on(i,a,(ux,uy),nrm,sc+ds*hl,lc+dn*hw) for ds in (-.85,0,.85) for dn in (-.85,.85,0)]
            for px,py in corners:
                if not _pt_in_poly(px,py,robb[i]):return False
                for bp in block_polys[i]:
                    if _pt_in_poly(px,py,bp):return False
            return True
        arrow_local=((-2.1,-.16),(.55,-.16),(.55,-.55),(2.1,0),(.55,.55),(.55,.16),(-2.1,.16))
        for cx,cy,ra,span_eff,width,top_z,idx in self.crosswalks_drawn:
            a,b,w,_,_,_=rs[idx]
            ux,uy=rframe[idx][0],rframe[idx][1];nrm=(-uy,ux);L=rframe[idx][2]
            sc=(cx-a[0])*ux+(cy-a[1])*uy
            for ds in (1,-1):
                s_stop=sc-ds*(width/2+1.2)
                l_lo,l_hi=(-w/2+.45,-.30) if ds==1 else (.30,w/2-.45)
                lc=(l_lo+l_hi)/2;hw=(l_hi-l_lo)/2
                if rect_clear(idx,a,ux,uy,nrm,s_stop,lc,.16,hw):
                    p0=pt_on(idx,a,(ux,uy),nrm,s_stop,l_lo)
                    p1=pt_on(idx,a,(ux,uy),nrm,s_stop,l_hi)
                    strip(self.street,p0,p1,.30,top_z+.011,'#EAE8DF',.012)
                s_arr=s_stop-ds*5.5
                lat_c=-ds*w/4
                if rect_clear(idx,a,ux,uy,nrm,s_arr,lat_c,2.25,.65):
                    ax,ay=pt_on(idx,a,(ux,uy),nrm,s_arr,lat_c)
                    da=atan2(ds*uy,ds*ux);ca,sa=cos(da),sin(da)
                    pts=[(ax+x*ca-y*sa,ay+x*sa+y*ca) for x,y in arrow_local]
                    self.street.poly(pts,top_z+.002,top_z+.011,'#EAE8DF')
        self.street.group('道路标线 · 支路路缘石与坡道')
        for i,(a,b,w,top_z,side,mark) in enumerate(rs):
            if w>=9 or side<=0:continue
            ux,uy,L,ww,ang=rframe[i];nrm=(-uy,ux)
            for k in (-1,1):
                lat=k*(w/2+.14)
                exl=list(curb_excls[i])
                for x0,x1 in _subtract_runs(.3,L-.3,exl,1.2):
                    strip(self.street,pt_on(i,a,(ux,uy),nrm,x0,lat),pt_on(i,a,(ux,uy),nrm,x1,lat),.25,top_z+.002,'#C5C4BB',.05)
        for cx,cy,ra,span_eff,width,top_z,idx in self.crosswalks_drawn:
            a,b,w,_,side,_=rs[idx]
            if side<=0:continue
            ux,uy=rframe[idx][0],rframe[idx][1];nrm=(-uy,ux)
            sc=(cx-a[0])*ux+(cy-a[1])*uy
            for k in (-1,1):
                p_mid=pt_on(idx,a,(ux,uy),nrm,sc,k*(w/2+.2))
                if any(_pt_in_poly(p_mid[0],p_mid[1],bp) for bp in block_polys[idx]):continue
                lin=pt_on(idx,a,(ux,uy),nrm,sc-.75,k*(w/2-.15))
                lin2=pt_on(idx,a,(ux,uy),nrm,sc+.75,k*(w/2-.15))
                lout2=pt_on(idx,a,(ux,uy),nrm,sc+.75,k*(w/2+.45))
                lout=pt_on(idx,a,(ux,uy),nrm,sc-.75,k*(w/2+.45))
                self.street.mesh([(lin[0],lin[1],top_z+.004),(lin2[0],lin2[1],top_z+.004),
                                  (lout2[0],lout2[1],top_z-.010),(lout[0],lout[1],top_z-.010)],
                                 [(0,1,2,3)],'#C9C7BC')
    def plazas(self):
        g=G(self.c[1],'腾飞广场')
        self.reserve(*square.PAVING_CENTER, *square.FOOTPRINT)
        self.put(1, '腾飞广场', square.CENTER, square.build)
        commons.garden(self,g)
        g.finish()
        shiliuzi.build(self.c[10])
        eastgate.build(self)
        import gardens
        gardens.build(self)
        # Boundary wall with brick piers, broken where the campus gates sit.
        self.street.group('围墙')
        wall_poly=WALL_S+list(reversed(N))
        wall_coll=collection('围墙铁栅栏',self.c[10])
        iron_cache={}
        for j,(u,v) in enumerate(zip(wall_poly,wall_poly[1:]+wall_poly[:1])):
            if abs(u[1]-v[1])==28:continue
            length=hypot(u[0]-v[0],u[1]-v[1]);n=max(1,round(length/4.4))
            for k in range(n):
                xy=lambda t:(u[0]+(v[0]-u[0])*t/n,u[1]+(v[1]-u[1])*t/n)
                a=xy(k);b=xy(k+1)
                mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2
                if (557<mx<648 and my<-185) or (86<my<151 and (mx<0 or mx>820)):continue
                self.wall_segments.append((a,b))
                if mx>820 and 30<my<220:
                    pcol,ccol,bcol,icol='#D6CCB2','#E1D8C0','#A64333','#3A4042'
                elif mx<-140 and 90<my<195:
                    pcol,ccol,bcol,icol='#D1C6A7','#E1D8C0','#C2B696','#3B4244'
                else:
                    pcol='#AD5644' if (j+k)%2==0 else '#A34A3B'
                    ccol,bcol,icol='#D6D3C8','#A98971','#3B4244'
                self.street.box((*a,1.02),(.53,.53,2.04),pcol)
                self.street.box((*a,2.085),(.6,.6,.145),ccol)
                strip(self.street,a,b,.31,.53,bcol,.55)
                seg_len=hypot(b[0]-a[0],b[1]-a[1])
                if seg_len<.8:continue
                key=(round(seg_len,4),icol)
                if key not in iron_cache:
                    hg=G()
                    nb=max(1,int((seg_len-.72)/.16)+1)
                    for bi in range(nb):
                        xx=seg_len/2 if nb==1 else .36+bi*(seg_len-.72)/(nb-1)
                        hg.box((xx,0,1.135),(.025,.025,1.17),icol)
                    for zz in (.58,1.13,1.70):
                        hg.box((seg_len/2,0,zz),(max(.2,seg_len-.58),.045,.045),icol)
                    iron_cache[key]=make_mesh(f'围墙竖栏原型 {seg_len:.2f} {icol}',hg.v,hg.f,hg.c)
                link(wall_coll,'围墙 · 竖向铁栅栏',iron_cache[key],(a[0],a[1],0),atan2(b[1]-a[1],b[0]-a[0]))
    def facilities(self):
        g=G(self.c[6],'体育区')
        # Twin outdoor swimming pools behind the south stadium.
        g.group('游泳池')
        self.pad(44,-148,75,64,'#E2DDCD')
        self.reserve(44,-148,79,68)
        import poolside, windcourt
        # The supplied 720yun evidence is the operating pool scene, so keep
        # the blue water, lane markings, ladders and enclosure in the export.
        poolside.pool(g, state='swimming')
        self.put(6,'体育馆',(-43,-152),lambda g:poolside.gym(g,71,50))
        self.reserve(-43,-152,76,56)
        import natatorium
        self.put(6,'室内运动中心',(-61,251),lambda g:natatorium.build(g,72,70),1.01)
        # Subdivide the triangular court-side wing so that the diagonal
        # access path remains open at the eastern corner of the building.
        volumes=[]
        for left,right,front,rear,top in (
            (-22,26.8,-8,35,natatorium.ROOF_HEIGHT),
            (-36,-21.7,-7.8,34.6,6.92),(26.5,35.5,-11.7,23.8,8.01),
            (-36,-29.8,-14.4,-7.35,6.58),(-29.8,-23.6,-21.2,-7.35,6.58),
            (-23.6,-17.3,-28.11,-7.35,6.58),(-17.3,-11.1,-34.9,-7.35,6.58),
            (-11.1,-3.4,-34.9,-7.35,6.58),(-3.4,4.2,-31.1,-7.35,6.58),
            (4.2,11.9,-27.3,-7.35,6.58),(11.9,19.5,-23.5,-7.35,6.58),
            (19.5,27.1,-19.6,-7.35,6.58),(27.1,34.9,-15.9,-7.35,6.58)):
            u,v=(left+right)*.5,(front+rear)*.5
            volumes.append([round(-61+u*cos(1.01)-v*sin(1.01),4),
                round(251+u*sin(1.01)+v*cos(1.01),4),round(right-left,4),round(rear-front,4),1.01,0,top])
        self.stats[-1].update(volumes=volumes)
        self.reserve(-68,252,90,92)
        # Extend the indoor hall's recessed entrance to the existing path.
        g.group('室内运动中心 · 临球场入口铺装')
        self.reserve(-24.4,250.7,22.0,12.1)
        edge=[(-33.2,244.73,256.91),(-29.1,245.35,256.38),
              (-24.45,247.62,254.74),(-19.45,248.11,254.21),(-14.7,248.12,254.24)]
        for left,right in zip(edge,edge[1:]):
            x,a,b=left; xx,c,d=right
            g.poly([(x,a),(xx,c),(xx,d),(x,b)],-.012,.034,'#BFBAB0')
            for t in (0,.98):
                g.poly([(x,a+(b-a)*t),(xx,c+(d-c)*t),
                        (xx,c+(d-c)*(t+.02)),(x,a+(b-a)*(t+.02))],.031,.041,'#948B7D')
        self.put(6,'风雨球场',windcourt.CENTER,windcourt.build,windcourt.ANGLE)
        self.stats[-1].update(kind='landmark',width=windcourt.WIDTH,depth=windcourt.DEPTH)
        w,d=windcourt.WIDTH,windcourt.DEPTH
        co,si=abs(cos(windcourt.ANGLE)),abs(sin(windcourt.ANGLE))
        self.reserve(*windcourt.CENTER,w*co+d*si+1,w*si+d*co+1)
        import bluehall
        self.put(6,bluehall.NAME,bluehall.CENTER,bluehall.build,bluehall.ANGLE)
        self.stats[-1].update(kind='landmark',width=bluehall.WIDTH,
                              depth=bluehall.DEPTH,floors=2)
        co,si=abs(cos(bluehall.ANGLE)),abs(sin(bluehall.ANGLE))
        self.reserve(*bluehall.CENTER,bluehall.WIDTH*co+bluehall.DEPTH*si+1,
                     bluehall.WIDTH*si+bluehall.DEPTH*co+1)
        import northaux
        for s in northaux.SPECS:
            self.put(6,s['name'],s['center'],
                     lambda g,n=s['name']:northaux.build(g,n),s['angle'])
            self.stats[-1].update(kind='landmark',width=s['width'],
                                  depth=s['depth'],floors=s['floors'])
            co,si=abs(cos(s['angle'])),abs(sin(s['angle']))
            self.reserve(*s['center'],s['width']*co+s['depth']*si+2,
                         s['width']*si+s['depth']*co+2)
        import northhall
        self.put(6,'北区排球·羽毛球场馆',northhall.CENTER,northhall.build,northhall.ANGLE)
        self.stats[-1].update(kind='landmark',width=northhall.WIDTH,
                              depth=northhall.DEPTH,floors=2,
                              outline=[list(p) for p in northhall.OUTLINE],
                              convex_parts=[[list(p) for p in part] for part in northhall.CONVEX_PARTS],
                              skylights=[list(s) for s in northhall.SKYLIGHT_POSITIONS],
                              teal=[list(p) for p in northhall.TEAL_POLYGON])
        self.reserve(*northhall.CENTER,northhall.WIDTH+2,northhall.DEPTH+2)
        self._construction_site()
        g.finish()
        import athletics
        athletics.build(self)
        import northroads
        northroads.build(self)
        self.draw_crosswalks()
        self._finish_road_markings()
    def _construction_site(self):
        """Active construction site on the former kindergarten block (no gate)."""
        coll=collection('西北在建工地',self.c[10])
        sg=G(coll,'西北在建工地')
        # South green belt inside the wall boundary, trees kept clear of paths/walls.
        sg.group('工地南侧 · 常绿绿带')
        sg.poly([(-166,147),(-46,147),(-46,161),(-164,161)],-.005,.012,'#5E7A4B')
        planted=[]
        for row_y in (155.5,159.3):
            for i,x in enumerate(range(-174,-48,8)):
                px=float(x);py=row_y+((i%3)-1)*.45
                if not inside(px,py):continue
                if any(_dist2(px,py,a,b)<2.2**2 for a,b in self.wall_segments):continue
                if any(_dist2(px,py,a,b)<(w/2+1.2)**2 for a,b,w in self.paths):continue
                h=7.2+((i*7+int(row_y))%5)*.65
                self.plants.plant(px,py,h,'broad')
                planted.append((px,py))
        self.reserve(-105,154,122,14)

        # Bare earth with irregular patches and soil mounds on the west side.
        sg.group('工地内部 · 错落裸土面')
        sg.poly([(-129,162),(-48,162),(-48,197),(-129,197)],0,.008,'#8C795F')
        patches=[
            ([(-128,163),(-98,162.6),(-92,176),(-112,181),(-129,175)],.011,'#9A866B'),
            ([(-95,162.5),(-66,162.2),(-60,175),(-88,178)],.013,'#7C6A52'),
            ([(-62,162.4),(-48.5,162.5),(-48.5,181),(-58,176)],.010,'#9A866B'),
            ([(-128,181),(-110,177),(-95,183),(-104,196),(-129,195)],.015,'#7C6A52'),
            ([(-96,180),(-48.5,183),(-48.5,196.5),(-108,196.5)],.012,'#9A866B'),
        ]
        for pts,top,col in patches:
            sg.poly(pts,top-.004,top,col)
        sg.group('工地西侧 · 浅土堆缓坡')
        for mx,my,r,h in ((-122,170,4.2,1.05),(-113,175,3.8,.9),(-121,184,4.4,1.15),(-110,186,3.5,.85)):
            n=10;base=[];top_ring=[]
            for k in range(n):
                a=k*tau/n
                rr=r*(1.0+.12*sin(k*2.7))
                base.append((mx+rr*cos(a),my+rr*sin(a),.016))
                top_ring.append((mx+.32*r*cos(a+.2),my+.32*r*sin(a+.2),h))
            verts=base+top_ring
            faces=[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)]+[tuple(range(n,2*n))]
            sg.mesh(verts,faces,'#A08B6E')

        # Reinforced foundation slab with two-way dense rebar grid and pedestals.
        sg.group('工地基础 · 钢筋网底板与承台')
        x0,x1,y0,y1=-105.0,-58.0,166.0,192.0
        sg.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],0,.02,'#634233')
        nx=int((x1-x0)/2.2)+1
        for i in range(nx):
            xx=x0+(x1-x0)*i/(nx-1)
            sg.box((xx,(y0+y1)/2,.08),(.10,y1-y0,.12),'#4E3E36')
        ny=int((y1-y0)/2.2)+1
        for j in range(ny):
            yy=y0+(y1-y0)*j/(ny-1)
            sg.box(((x0+x1)/2,yy,.195),(x1-x0,.10,.12),'#4E3E36')
        for px in (-100.5,-82.0,-63.5):
            for py in (170.5,187.5):
                sg.box((px,py,.42),(2.2,2.2,.8),'#8B8276')

        # Blue-capped sandwich-panel hoarding with a 12 m east gate opening.
        sg.group('施工围挡 · 夹芯板与蓝压顶')
        for a,b in [((-130,162),(-46,162)),((-46,162),(-46,172)),((-46,184),(-46,200)),
                    ((-46,200),(-130,200)),((-130,200),(-130,162))]:
            strip(sg,a,b,.12,2.2,'#C3CFD6',2.2)
            strip(sg,a,b,.18,2.38,'#2F6690',.19)
            L=hypot(b[0]-a[0],b[1]-a[1]);np=max(1,round(L/6.0))
            for k in range(np+1):
                t=k/np;px=a[0]+(b[0]-a[0])*t;py=a[1]+(b[1]-a[1])*t
                sg.box((px,py,1.2),(.18,.18,2.4),'#8E9AA3')

        # Light-grey construction access drive entering through the east gap.
        sg.group('工地便道 · 浅灰施工通道')
        strip(sg,(-46.5,178),(-41,178),6.0,.026,'#B9B9B2',.04)
        strip(sg,(-41,177.5),(-41,202),6.0,.026,'#B9B9B2',.04)

        # Tower crane: lattice mast at (-132,193) and jib to (-68,187).
        sg.group('塔式起重机 · 塔身塔帽与起重臂')
        tx,ty=-132.0,193.0
        yellow='#D6A12B'
        sg.box((tx,ty,.2),(3.6,3.6,.4),'#9C978C')
        corners=((-1.1,-1.1),(1.1,-1.1),(1.1,1.1),(-1.1,1.1))
        for dx,dy in corners:
            sg.box((tx+dx,ty+dy,15.0),(.20,.20,30.0),yellow)
        for lv in range(1,11):
            z=lv*3.0;zb=z-3.0
            for k in range(4):
                d1=corners[k];d2=corners[(k+1)%4]
                p1=(tx+d1[0],ty+d1[1]);p2=(tx+d2[0],ty+d2[1])
                sg.beam((p1[0],p1[1],z),(p2[0],p2[1],z),.065,yellow,4)
                if lv%2==0:
                    sg.beam((p1[0],p1[1],zb),(p2[0],p2[1],z),.05,yellow,4)
                else:
                    sg.beam((p2[0],p2[1],zb),(p1[0],p1[1],z),.05,yellow,4)
        # Slewing cab and 4 m tower head.
        sg.box((tx+.8,ty+1.55,29.0),(1.5,1.1,1.9),'#E4E6E1')
        apex=(tx,ty,34.0)
        for dx,dy in corners:
            sg.beam((tx+dx*.85,ty+dy*.85,30.0),apex,.075,yellow,4)
        ux,uy=64.0,-6.0;L=hypot(ux,uy);ux/=L;uy/=L;ang_j=atan2(uy,ux)
        nx,ny=-uy,ux
        def jp(s,off,z):
            return (tx+ux*s+nx*off,ty+uy*s+ny*off,z)
        s_start=1.0;s_end=L
        for off in (-.65,.65):
            sg.beam(jp(s_start,off,30.2),jp(s_end,off,30.2),.08,yellow,4)
        sg.beam(jp(s_start,0,31.8),jp(s_end,0,31.8),.08,yellow,4)
        nb=max(4,int((s_end-s_start)/3.2))
        for i in range(nb+1):
            s=s_start+(s_end-s_start)*i/nb
            sg.beam(jp(s,-.65,30.2),jp(s,0,31.8),.048,yellow,4)
            sg.beam(jp(s,.65,30.2),jp(s,0,31.8),.048,yellow,4)
            if i<nb:
                s2=s_start+(s_end-s_start)*(i+1)/nb
                off1=-.65 if i%2==0 else .65
                sg.beam(jp(s,off1,30.2),jp(s2,-off1,30.2),.042,yellow,4)
        # Counter-jib and counterweight.
        cs=-14.0
        for off in (-.65,.65):
            sg.beam(jp(-1.0,off,30.2),jp(cs,off,30.2),.08,yellow,4)
        sg.beam(jp(cs,-.65,30.2),jp(cs,.65,30.2),.07,yellow,4)
        sg.box((tx+ux*(-12.4),ty+uy*(-12.4),29.3),(3.0,2.0,3.0),'#8A8D8F',ang_j)
        # Pendant cables from tower head to jib and counter-jib.
        sg.beam(apex,jp(L*.42,0,31.8),.024,'#4A4A46',6)
        sg.beam(apex,jp(L*.86,0,31.8),.024,'#4A4A46',6)
        sg.beam(apex,jp(cs+.8,0,30.3),.024,'#4A4A46',6)
        # Hoist rope and hook block near 80% of jib length.
        hx,hy,hz=jp(L*.80,0,30.2)
        sg.beam((hx,hy,30.2),(hx,hy,12.0),.028,'#232628',6)
        sg.box((hx,hy,11.6),(.36,.36,.8),'#2B2E30')
        sg.finish()
        self.reserve(-88,181,84,38)
    def landscape(self):
        r=self.r
        # A few characteristic rows, then open-space woodland with exclusion zones.
        for y in (-126.4,-107.5,12.8,31.2):
            for x in range(254 if y>0 else 412,651,10):
                if abs(x-331)<16 or abs(x-605)<23:continue
                self.woods.insert(0,(x,y,r.uniform(7.6,11.7),'ginkgo' if 240<x<411 else 'broad'))
        for x in (395,411,235,253,530.2,543.6):
            for y in range(-102,91,10):
                if 12<y<34:continue
                self.woods.insert(0,(x,y,r.uniform(7.3,10.7),'platanus' if x<420 else 'broad'))
        for x in (269,392,278,384,289,373):
            self.woods.insert(0,(x,34,6.7,'palm'))
        # The five-canteen panorama shows an established canopy along the
        # local lane. These four trees sit outside the authored road edges and
        # keep the crossing open while restoring that street-scale enclosure.
        for x,y,h in ((386,320,10.2),(351,329,10.6),(344,359,9.4),(400,298,9.0),
                      (384,302,10.4),(402,312,9.8)):
            self.woods.insert(0,(x,y,h,'broad'))
        for a,b in list(zip(BOUNDARY,BOUNDARY[1:]+BOUNDARY[:1])):
            dx=b[0]-a[0];dy=b[1]-a[1]
            ln=hypot(dx,dy)
            for j in range(3,round(ln),7):
                t=j/ln
                self.woods.append((a[0]+t*dx-4*dy/ln,a[1]+t*dy+4*dx/ln,r.uniform(6.8,11.8),'broad'))
        for j in range(6350):
            x=r.uniform(-231,925);y=r.uniform(-231,650)
            self.woods.append((x,y,r.triangular(5.2,13,9.4),'broad'))
        from collections import defaultdict
        grid=defaultdict(list)
        for x,y,h,k in self.woods:
            if not inside(x,y):continue
            if any(a-.7<x<b+.7 and c-.7<y<d+.7 for a,c,b,d in self.reserved):continue
            if any(abs(x-a)<(h*.3+w/2) and abs(y-b)<(h*.3+d/2) for _,a,b,w,d in self.rectangles):continue
            if any(_dist2(x,y,a,b)<(width/2+.44)**2 for a,b,width in self.paths):continue
            if any(_dist2(x,y,a,b)<.9**2 for a,b in self.wall_segments):continue
            if 555<x<657 and y<-123: continue
            if abs(x-331)<19 and 0<y<42:continue
            sq=(int(x//9),int(y//9))
            if any(hypot(x-u,y-v)<(h+z)*.337 for i in (-1,0,1) for j in (-1,0,1) for u,v,z in grid[sq[0]+i,sq[1]+j]):continue
            grid[sq].append((x,y,h))
            if -130<y<-106 and 98<x<816:
                k='ginkgo';h=max(9.1,h*1.12)
            elif 140<y<343 and 102<x<547 or -102<y<106 and 94<x<242:
                h=min(14,h*1.22)
            self.plants.plant(x,y,h,k)
        for j in range(490):
            x=r.uniform(-212,848);y=r.uniform(-182,548)
            if not inside(x,y):continue
            if any(a-1<x<b+1 and c-1<y<d+1 for a,c,b,d in self.reserved):continue
            if any(_dist2(x,y,a,b)<(width/2+1.5)**2 for a,b,width in self.paths):continue
            if any(_dist2(x,y,a,b)<.9**2 for a,b in self.wall_segments):continue
            self.plants.plant(x,y,r.uniform(.95,2.22),'bush')

def _dist2(x,y,a,b):
    u=b[0]-a[0];v=b[1]-a[1]
    t=max(0,min(1,((x-a[0])*u+(y-a[1])*v)/(u*u+v*v)))
    return (x-a[0]-t*u)**2+(y-a[1]-t*v)**2
