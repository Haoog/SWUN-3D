"""Interpreted site plan, not a survey. Datum is the centre of the south pitch.
Relative placements: public university map + 2026 campus video, cross-checked
against the track and pool proportions. X follows the long direction of Minda Rd.
"""
import math, random
from math import pi,atan2,sin,cos,hypot,tau
from geo import G, collection
from planting import Nursery
import academics, arts, blocks, dining, eastgate, flanks, housing, northteaching, library, sports, lake, gate, zhiyuan, square, commons, promenade, shiliuzi, corridor

GATE=(605,-182)
LAKE=(331,-46)
ZY=(331,65)
SOUTH=(605,-15)
NORTH=(485,63)
NFIELD=(190,442)
GRASS='#89AA65'; STONE='#D6D3C8'; PAVE='#C6C4B9'; ROAD='#57616A'
STREET='#6A7171'; CHALK='#F5F3E3'; BRICK='#AD5644'
S=[(-189,108),(-210,54),(-224,-3),(-233,-58),(-236,-129),(-235,-205),(-223,-228),(-198,-236),(-77,-212),(96,-196),(377,-193),(559,-204),(648,-204),(908,-224),(923,-211),(928,-179),(880,55),(862,84),(849,108)]
N=[(-176,136),(-159,183),(-127,234),(-60,329),(80,569),(158,665),(204,665),(333,611),(375,645),(590,595),(550,520),(558,406),(618,402),(687,402),(779,441),(865,171),(846,136)]
BOUNDARY=S+list(reversed(N))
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
        self.pads.box((*NFIELD,-.031),(193,140,.10),'#CECCC2',1.)
        for name,x,y,w,d in [('智远楼',*ZY,86,43),('南馆',*SOUTH,121.8,42.9),('北馆',*NORTH,165.5,44),('南大门',*GATE,66,16)]:
            self.rectangles.append((name,x,y,w,d))
    def teaching(self):
        b=self.building
        academics.build(self)
        self.street.group('明德慧智楼前 · 连续球形隔离墩')
        for x in range(420, 526, 10):
            self.street.ell((x, -112.45, .34), (.34, .34, .34), '#8D918B', n=8, rings=4)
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
        b(5,'二食堂','canteen',204,-154,60,37,2)
        b(5,'三食堂','canteen',282,-154,58,32,2)
        b(5,'校医院','academic',356,-150,52,23,3)
        b(5,'建筑学院','academic',-171,-181,79,17,5,.12)
        b(5,'后勤管理处','office',390,-159,24,10,2,pi/2)
        # North #17 is the green-glass commercial service hall in the 720yun
        # reference. It sits on the east-side approach without changing the
        # unresolved south-gate mapping.
        b(8,'后勤服务大厅 · 民大超市','service',758,123,42,16,2)
        self.road((779,123),(817,123),6,False,False,1.8)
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
        for s in (-1,1):
            b(7,'30栋 · 敬文园北楼','dorm',117+s*25,539,50,15,5,pi/2)
        b(7,'敬文园北楼横翼','dorm',117,568,31,15,5)
        res=[(176,609,63,-.45),(224,554,42,-.52),(248,599,54,-.42),(277,524,49,-.55),
             (313,481,44,-.52),(350,546,42,-.49),(362,491,40,-.54),(407,553,47,-.49),
             (422,605,48,-.36),(492,589,64,-.37),(487,539,53,-.41),(507,483,58,-.31),
             (409,495,37,-.52),(417,446,46,-.37),(368,442,43,-.52),(471,424,52,-.35),(502,378,43,-.27),
             (530,344,48,0),(603,346,71,0),(694,350,75,0)]
        for j,(x,y,w,a) in enumerate(res):
            b(9,f'北侧住宅 {j+1:02}号楼','residence',x,y,w,15,4+j%3,a)
    def road(self,a,b,width=7,mark=True,trees=False,side=2,city=False):
        g=self.street; dx=b[0]-a[0];dy=b[1]-a[1]; length=hypot(dx,dy)
        u=dx/length;v=dy/length
        def pt(t,k):return (a[0]+t*u-k*v,a[1]+t*v+k*u)
        z=.042+.000024*len(self.paths)
        self.paths.append((a,b,width+side*2))
        if side>0:
            strip(g,a,b,width+2*side,.027+.00001*len(self.paths),'#CECEC5',.075)
        strip(g,a,b,width,z,ROAD if width>5.9 else STREET,.074)
        if mark and width>=6.5:
            avenue=a==(90,-117) and b==(669,-117)
            gate_entry=a==(605,-181.8) and b==(605,-118)
            # Keep the T-junction open. The two pedestrian crossings are on
            # perpendicular roads. No longitudinal paint crosses either one.
            limit=length-9 if gate_entry else length
            for k in (-1,1):
                runs=[(0,limit)]
                if avenue:
                    gap=12.5 if k<0 else 2.4
                    runs=[(0,605-gap-a[0]),(605+gap-a[0],limit)]
                for begin,end in runs:
                    strip(g,pt(begin,k*(width/2-.36)),pt(end,k*(width/2-.36)),.12,.059,'#DBE0D9')
            for t in range(2,int(limit-3),8):
                if avenue and 590<a[0]+t<618:continue
                strip(g,pt(t,0),pt(t+3,0),.14,.061,'#EDD183')
            if width>13:
                for k in (-1,1):
                    for t in range(1,int(limit-4),9):
                        strip(g,pt(t,k*width*.25),pt(t+4,k*width*.25),.14,.065,CHALK)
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
        g.box((329,122,-.47),(468,28, .94),GRASS)
        # base of the pedestrian plaza over the underpass
        g.box((329,122,-1.15),(468,28, .5),'#94988B')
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
        for x0,x1,z0,z1 in [
            (-179.0,corridor.WEST_RAMP_START,
             corridor.SURFACE_Z,corridor.SURFACE_Z),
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
            ramp(108,136,0,.85,'#424D5B')
            ramp(121.42,122.58,.69,.72,'#A7AD9E')
            for y in (110,115.5,120.6,123.4,128.5,134):
                ramp(y-.078,y+.078,.024,.027,'#D5D5C6')
            for y in (108.65,135.35):
                top = .018 if (x0, x1) == (95,563) else .6
                g.box(((x0+x1)/2,y,(top-8)/2),(x1-x0,1.29,top+8),'#BBBDB0')
                if (x0, x1) != (95,563):
                    g.box(((x0+x1)/2,y,.75),(x1-x0,1.48,.42),'#B1B7A7')
        for x in (95,563):
            g.box((x,122,-.48),(1.2,27,2.05),'#ACAFA5')
            for y in (108.8,122,135.2):
                g.box((x,y,-4),(1.2,1,6.9),'#B9B8A6')
        # Western and eastern loops run beside the open approach ramps.
        self.street.group('民大路两侧辅路')
        for y in (99,145):
            self.road((-170 if y==99 else -162,y),(96,y),8)
        for y in (97,145):
            self.road((571,y),(851,y),8)
        self.street.group('校园道路')
        for a,b,w,trees in [
          ((-90,-199),(-90,100),7,True),((90,-191),(90,102),8,True),((90,136),(90,341),8,True),
          ((-211,-148),(-88,-148),7,False),((-91,-109),(90,-109),8,False),
          ((-91,-183),(91,-183),6,False),((90,-117),(669,-117),9,True),
          ((669,-117),(826,-117),8,True),((672,-117),(672,97),9,True),
          ((403,-116),(403,22),7,True),((395,22),(395,113),7,True),((537,-116),(537,22),7,True),
          ((244,-181),(244,114),7,True),((248,22),(672,22),10,True),
          ((89,31),(243,31),5,False),((177,-115),(177,114),5,False),
          ((97,114),(410,114),6,False),((100,137),(398,137),6,False),
          ((91,184),(389,184),7,True),((99,274),(179,274),5,False),
          ((177,139),(177,314),6,False),((248,139),(248,336),6,True),
          ((321,141),(321,315),6,True),((391,138),(391,246),6,False),
          ((392,249),(437,249),6,False),((394,141),(461,141),5,False),
          ((536,186),(826,186),8,True),((538,314),(753,314),6,False),
          ((541,192),(541,311),7,True),((694,188),(694,317),6,False),
          ((839,159),(805,353),7,True),
          ((805,353),(736,353),6,False),((678,28),(863,28),7,True),
          ((822,-191),(813,28),7,False),((914,-196),(881,25),6,False),
          ((822,-192),(914,-196),5,False),((662,-124),(662,-189),5,False),
          ((605,-181.8),(605,-118),24,False),((100,136),(100,98),6,False),
          ((578,72),(578,100),7,False)]:
            self.road(a,b,w,w>=7,trees,1.9)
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
                      ((809,2),(809,28),4),((87,340),(87,355),4),
                      ((317,-117),(317,-186),5),
                      ((403,-117),(403,-184),4),((170,-117),(170,-182),4),
                      ((96,132),(395,132),5),((101,314),(101,344),5),
                      ((478,193),(532,193),4),((541,256),(496,256),4),
                      ((563,381),(732,381),5),((379,397),(433,382),4)]:
            strip(self.street,a,b,w,.0301,'#DBCAB0',.07)
            self.paths.append((a,b,w))
        self.street.group('斑马线')
        for x,y,w,a in [(605,-125,23,pi/2),(331,22,9.5,0),(403,-42,7.7,pi/2),(537,-42,7,pi/2),(605,-117,8,0),(244,-26,6,pi/2),(179,184,6,0),(245,184,6,0),(89,87,7,pi/2),(548,186,7,0),(673,-117,7,0),(380,333,6.5,.58),(365,344,6.5,.58),(294.9,369.3,7.2,1.28)]:
            for i in range(-int(w*.54),int(w*.54)+1):
                self.street.box((x-i*sin(a)*.84,y+i*cos(a)*.84,.077),(3.6,.42,.014),'#F4F1E5',a)
        self.pads.group('跨区步行空间')
        self.pad(329,122,464,26.7,'#CBAE9B',.019)
        self.pad(478,124,158,67,'#DBD7CA',z=.024)
        self.pad(598,78,56,28,'#DBD7CA')
        self.pad(615,153,76,22)
        for x in (440,455,470,485,500,515,530):
            strip(self.street,(x,95),(x,150),.24,.026,'#B5A599')
        self.reserve(490,120,159,50)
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
        for j,(u,v) in enumerate(zip(BOUNDARY,BOUNDARY[1:]+BOUNDARY[:1])):
            if abs(u[1]-v[1])==28:continue
            length=hypot(u[0]-v[0],u[1]-v[1]);n=max(1,round(length/4.4))
            for k in range(n):
                xy=lambda t:(u[0]+(v[0]-u[0])*t/n,u[1]+(v[1]-u[1])*t/n)
                a=xy(k);b=xy(k+1)
                if (557<a[0]<648 and a[1]<-185) or (86<a[1]<151 and (a[0]<0 or a[0]>820)):continue
                self.street.box((*a,1.02),(.53,.53,2.04),BRICK)
                self.street.box((*a,2.085),(.6,.6,.145),STONE)
                strip(self.street,a,b,.31,.53,'#A98971',.55)
                for zz in (1.07,1.74):strip(self.street,a,b,.1,zz,'#454F48',.12)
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
        w,d=windcourt.ROOF_SIZE
        co,si=abs(cos(windcourt.ANGLE)),abs(sin(windcourt.ANGLE))
        self.reserve(*windcourt.CENTER,w*co+d*si+1,w*si+d*co+1)
        import northhall
        self.put(6,'北区排球·羽毛球场馆',northhall.CENTER,northhall.build)
        self.stats[-1].update(kind='landmark',width=northhall.WIDTH,
                              depth=northhall.DEPTH,floors=2)
        self.reserve(*northhall.CENTER,northhall.WIDTH+2,northhall.DEPTH+2)
        import nwgate
        self.put(6,'西北门',nwgate.GATE_CENTER,nwgate.build)
        self.stats[-1].update(kind='gate',width=7.2,depth=5.0,floors=1)
        self.reserve(*nwgate.GATE_CENTER,10.5,8.5)
        self.put(6,'西北门外幼儿园',nwgate.KINDERGARTEN_CENTER,
                 nwgate.build_kindergarten,nwgate.KINDERGARTEN_ANGLE)
        self.stats[-1].update(kind='kindergarten',
                              width=nwgate.KINDERGARTEN_SIZE[0],
                              depth=nwgate.KINDERGARTEN_SIZE[1],floors=2)
        self.reserve(*nwgate.KINDERGARTEN_CENTER,78.0,47.0)
        g.finish()
        import athletics
        athletics.build(self)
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
            self.plants.plant(x,y,r.uniform(.95,2.22),'bush')

def _dist2(x,y,a,b):
    u=b[0]-a[0];v=b[1]-a[1]
    t=max(0,min(1,((x-a[0])*u+(y-a[1])*v)/(u*u+v*v)))
    return (x-a[0]-t*u)**2+(y-a[1]-t*v)**2
