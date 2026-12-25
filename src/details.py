"""Small-scale activity, perimeter footpaths, lighting and shadow-casting details."""
import math,random
from math import pi, sin, cos, tau, hypot, atan2
from geo import G, make_mesh, link, collection
import mobility
import corridor

from students import people

def lamp(g,variant):
    post='#52605C'
    if variant==1:
        g.cyl((0,0,.29),.13,.56,'#717372',8)
        g.cyl((0,0,2.36),.066,4.42,post,8)
        for i in (-1,1):
            g.beam((0,0,3.9),(.21*i,0,4.2),.05,post)
            g.cyl((.21*i,0,4.4),.111,.42,'#F8ECD1',8)
            g.cyl((.21*i,0,4.63),.149,.078,post,8)
        g.ell((0,0,4.75),(.12,.12,.24),'#F6E6C5')
    else:
        g.cyl((0,0,3.27),.075,6.54,post,9)
        g.cyl((0,0,.31),.169,.59,'#A9A598',8)
        g.beam((0,0,6.09),(1.3,0,6.87),.059,post)
        g.box((1.38,0,6.85),(.71,.3,.12),post)
        g.box((1.39,0,6.765),(.65,.27,.06),'#F3EBD5')

def decorate(c):
    r=random.Random(284)
    assets={}
    def place(fn,label,x,y,angle,variant,z=.07,scale=1.):
        key=(fn,variant)
        if key not in assets:
            h=G()
            fn(h,variant)
            assets[key]=make_mesh(label+'_'+str(variant),h.v,h.f,h.c)
        return link(c.c[12],label,assets[key],(x,y,z),angle,(scale,)*3)
    def walk(x,y,z,angle=None,v=None):
        return place(people,'行人',x,y,angle if angle is not None else r.random()*tau,v if v is not None else r.randrange(8),z,r.uniform(.92,1.06))
    for x,y in [(328,-45),(328.9,-45.5),(337,-47),(334.2,-41.9),(335,-42),(330.08,-29),(353,-45.8),(372,-45.63),(328.3,-65),(327.12,-72.3),(327.76,-72.1)]:
        walk(x,y,1.005)
    for x,y in [(589,-190),(588,-191),(620,-189),(621,-188),(619,-194),(616.8,-195),(619.1,-191),(590,-199),(591,-200),(586,-193),(588.2,-175.05),(589,-175.1),(619,-164),(619.5,-165),(620,-155),(589,-196.3),(619,-198.1),(590,-199.7)]:
        walk(x,y,.037)
    for _ in range(25):
        x=r.uniform(595,624); y=r.uniform(-98,-39)
        if -99<y<-67 and (abs(x-596.4)<2.66 or abs(x-620.65)<2.78): continue
        if hypot(x-605,y+62)>7 and not(abs(x-605)<12 and -70<y<-53) and hypot(x-622.6,y+53.5)>4.2:walk(x,y,.072)
    for i in range(24):
        x=r.uniform(283,378)
        if abs(x-331)>3:walk(x, r.uniform(29,33),.024)
    for i in range(14):
        walk(r.uniform(292,370),r.uniform(42.5,45.5),.75)
    for i in range(39):
        x,y=r.uniform(407,556),r.uniform(118.85,125.15)
        walk(x,y,.057+.375*min(1,max(0,(5.24-abs(x-517))/3.2)))
    for i in range(26):
        walk(r.uniform(111,389),r.choice((118,126,184)),.07)
    for x,y in [(300,100),(363,100),(262,97),(121,105),(231,98),(366,-110),(341,28.3),(722,192),(658,12),(731,35)]:
        for j in range(9):
            place(mobility.bike,'共享单车',x+j*.78,y,pi*.54+r.uniform(-.074,.074),j%4,.06)
    for a,b,w in c.paths:
        if w<10 or w>21:continue
        dx=b[0]-a[0];dy=b[1]-a[1];length=hypot(dx,dy)
        u=dx/length;v=dy/length
        avenue=a[1]==b[1] and a[1] in (-117,22)
        for j in range(15,int(length)-10,27):
            for side in (-1,1):
                x=a[0]+u*j-side*v*(w*.5-.63);y=a[1]+v*j+side*u*(w*.5-.63)
                if avenue or abs(y-122)<15 or (abs(x-331)<13 and abs(y-22)<12):continue
                if any(_distance(x,y,k,l)<max(2,d*.5-1.2) for k,l,d in c.paths if (k,l)!=(a,b)):continue
                place(lamp,'校园路灯',x,y,atan2(dy,dx)-side*pi*.5,1 if w<13 else 0,.04)
        for j in range(14,int(length)-10,37):
            x=a[0]+u*j+v*(w*.5-1.6);y=a[1]+v*j-u*(w*.5-1.6)
            if abs(y-122)<15:continue
            walk(x,y,.041,atan2(dy,dx))
    for x in (590.4,619.6):
        for y in (-170,-151,-133):
            place(lamp,'入口枝形路灯',x,y,0,1,.04,1.27)
    for x,y,a in [(613.2,-159,pi/2),(596.7,-133,-pi/2),(636,-225,0),(569,-215,pi),(731,98,0),(735,143,pi),
                  (305,19.7,0),(359,24.3,pi),(404.9,-78,pi/2),(401.1,8,-pi/2),(544,-119,0),
                  (480,-114.8,pi),(696,-119,0),(558,-215,pi),(670,-223,0),(510,-217,0),
                  (152,-115,pi),(87.9,-64,-pi/2),(167,138.2,pi),(291,182.3,0),
                  (673.8,-83,pi/2),(734,184,0),(23,97,0),(-113,147,pi),(335,-212,0)]:
        place(mobility.car,'小汽车',x,y,a,r.randrange(4),.048)
    for x,y in ((601,115),(625,125),(723,131),(832,118),(-58,125),(18,115)):
        z=corridor.height(x)
        place(mobility.car,'下穿道车辆',x,y,pi if y>122 else 0,r.randrange(4),z+.023)
    for x in (422,436,451,465,480,495,510,528,544,555):
        for y in (99,146):
            c.plants.plant(x,y,r.uniform(6.2,9.5),'broad')
            place(lamp,'广场路灯',x+3,y,0,1,.04)
    g=c.detail;g.group('入口街景')
    # Main drive leads up to the open campus square.
    for x in (590,620):
        for y in (-168,-156,-144,-133):
            g.cyl((x,y,.31),.42,.57,'#A89C8A',10)
            g.ell((x,y,.87),(.56,.56,.47),'#527D3A')
    for x in (584,627):
        for y in (-128,-121):
            g.cyl((x,y,.29),.34,.56,'#C3A67C')
            g.ell((x,y,.67),(.45,.45,.34),'#AA4257')

def _distance(x,y,a,b):
    u=b[0]-a[0];v=b[1]-a[1]
    t=min(1,max(0,((x-a[0])*u+(y-a[1])*v)/(u*u+v*v)))
    return hypot(x-a[0]-t*u,y-a[1]-t*v)

def promenades(c):
    """Unmeasured secondary routes fill the residential groups and the entrance gardens."""
    from plan import strip
    g=c.street;g.group('步道 · 推算')
    def path(pts,w=3.0,color='#CBC5B4'):
        for a,b in zip(pts,pts[1:]):
            strip(g,a,b,w,.029+.000007*len(c.paths),color,.06)
            c.paths.append((a,b,w))
            g.cyl((*b,-.002),w*.50,.067,color,12)
    path([(-90,-144),(-99,-117),(-99,95),(88,95)],4)
    for y in (-137,-65,9,80):path([(-202,y),(-99,y)])
    path([(-206,-148),(-208,-57),(-198,57),(-193,73),(-142,84)],4)
    path([(-90,-100),(-60,-100),(67,-100),(90,-100)])
    path([(67,-100),(67,90)])
    path([(-77,-100),(-77,72),(-72,95)])
    path([(97,-101),(244,-101)])
    path([(90,-33),(173,-33)])
    path([(177,4),(243,4)])
    path([(91,37),(237,37)])
    path([(412,-102),(549,-102),(578,-100)])
    path([(417,-117),(430,-140),(469,-143),(515,-137),(567,-138)],2.8)
    path([(420,-179),(483,-169),(510,-177),(556,-176)],2.1)
    path([(661,-137),(692,-162),(742,-142),(786,-149),(816,-161)],3.3)
    path([(679,-117),(710,-137),(760,-164),(812,-179)],2.8)
    path([(679,-116),(679,28),(672,28)],3)
    path([(246,350),(324,350),(335,334),(354,333)],5)
    path([(247,337),(250,363),(275,419),(315,449),(345,469),(386,469),(392,442),(401,416),(401,382),(476,320),(526,317)],4.3)
    path([(277,417),(271,442),(312,460),(321,450),(388,419),(429,345)],3)
    path([(398,313),(398,288),(389,248)])
    path([(177,314),(180,333),(230,334),(249,337)],3.5)
    path([(89,339),(86,371),(80,396),(65,410),(39,414),(13,411)],4)
    path([(-157,205),(-139,190),(-136,163),(-130,153),(-100,151),(-78,151)],4)
    path([(-60,153),(10,153),(86,153),(90,160)],4)
    path([(38,415),(13,424),(8,445),(12,453),(28,492),(55,514),(78,516)],3.5)
    path([(72,504),(78,563),(102,587),(126,587),(164,571)],4)
    path([(165,575),(195,562),(216,583)],3)
    path([(300,452),(285,446),(274,423),(260,402)],3)
    path([(175,633),(226,590),(249,552),(276,548),(310,511),(329,500),(345,478)],3.6)
    path([(283,546),(311,567),(350,570),(389,531),(385,515),(386,493),(386,469)],4)
    path([(345,567),(376,580),(409,573),(443,557),(451,518),(446,478),(445,441),(438,404),(466,353),(499,324)],3.6)
    path([(417,576),(445,584),(462,618),(516,605),(544,575),(539,528),(548,455),(515,408),(537,380),(737,380),(758,348)],3)
    path([(441,396),(501,400),(540,381)])
    path([(544,319),(522,320),(499,324),(466,319),(460,300),(489,266),(532,251)])
    path([(540,316),(568,318),(684,318),(733,321)])
    path([(540,260),(517,270),(498,267),(503,226),(499,208),(531,190)],3.1)
    path([(391,206),(417,199),(477,199),(514,200),(538,185)])
    path([(841,113-23),(861,73),(869,29)],3)
