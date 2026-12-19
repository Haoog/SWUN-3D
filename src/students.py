"""Campus figures in metres, with +X forward and Z up.

0–7 are baked into the builder's current group. 8–15 emit rigid J01–J13
meshes in a common bind pose for film/walkcycle.metal. Build once per variant
and link the resulting meshes for repeated instances.
"""
from math import acos, cos, hypot, sin, sqrt

from geo import ball, circle


PELVIS = (0, 0, .920)
HEAD = (.026, 0, 1.475)
HIP_Y = .087
THIGH, SHIN = .430, .410
SHOULDER_Y, SHOULDER_Z = .175, 1.390
UPPER_ARM = .286
KNEE_Z, ANKLE_Z = .490, .080

# Skin, hair, top, trim, trousers, shoe, cut, hair shape, luggage, build.
_WARDROBE = (
    ('D7A485','292521','DFD8C5','898875','485565','E6E1D5','tee','crop','day',1.00),
    ('C28A67','342924','A95543','E6C9AB','49473F','E1D5BB','jacket','bob','none',.94),
    ('DEAA84','28272B','4F6760','B6BB9A','B5A58C','E8E0D1','hoodie','part','roll',1.05),
    ('C89677','242324','EEE4D1','AB927C','514957','E1DCD0','jacket','bun','cross',.92),
    ('B98362','342D28','48657A','CBD6D4','857661','D7D3C4','tee','part','box',1.04),
    ('E5B493','2A2525','BA9F7F','5C5348','454855','E9E2D5','hoodie','pony','none',.97),
    ('9E6F53','282522','B8BA98','E0D4A6','484A4A','DAD2C4','jacket','buzz','none',1.07),
    ('D8A988','3E3229','765C6D','D9BA9B','C2B099','E1DBD3','tee','bob','day',.93),
    ('D7A485','302923','E3DCC7','7B6752','465463','E2DDD3','jacket','part','box',1.02),
    ('BD8666','2F2625','A26053','DDC2A9','4B4441','E6DCD0','tee','pony','day',.94),
    ('DFAC8D','2B2725','536D61','BBB88A','BCAD95','E7E4DA','hoodie','crop','roll',1.05),
    ('C89677','3A2F2B','817083','D6B29B','4C535F','DED6CC','jacket','bob','cross',.97),
    ('D9A685','292827','20485A','7CB5B1','353B46','E1F0E1','singlet','crop','none',1.06),
    ('BF8B69','342825','B54C40','F2D4AB','303845','F4DFCF','sport','pony','none',.94),
    ('A16E50','272321','D9B856','634C49','3B4648','E9E4D8','singlet','buzz','none',1.03),
    ('E0B196','2D292A','6C737D','C8E1AE','4E5660','DEE6CD','sport','bun','none',.97),
)

# Pelvis fore/aft, lateral sway, height delta, heel X positions, and upper-body
# yaw. These are individual poses, independent of the shader cycle.
_STILL = (
    (.010, .005, -.036, .219, -.163, -.09),
    (-.025, -.025, -.018, -.059, .126, .14),
    (.036, .006, -.046, -.214, .269, .12),
    (.006, .024, -.014, .081, -.043, -.19),
    (-.037, -.004, -.042, .255, -.222, -.13),
    (.021, -.024, -.012, -.061, .059, .13),
    (-.018, .021, -.012, -.022, .103, -.05),
    (.006, -.006, -.035, -.193, .201, .10),
)


def _shade(color, target, amount):
    return '#' + ''.join(f'{round(int(color[i:i+2],16)*(1-amount)+t*amount):02X}'
                         for i, t in zip((1, 3, 5), target))


def _add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def _sag(p, angle):
    x, y, z = p
    c, s = cos(angle), sin(angle)
    return c*x-s*z, y, s*x+c*z


def _roll(p, angle):
    x, y, z = p
    c, s = cos(angle), sin(angle)
    return x, c*y-s*z, s*y+c*z


def _yaw(p, angle):
    x, y, z = p
    c, s = cos(angle), sin(angle)
    return c*x-s*y, s*x+c*y, z


def _rigid(bind, pivot, rotate):
    def transform(p):
        return _add(pivot, rotate(_sub(p, bind)))
    return transform


def _static_rig(variant):
    x, y, dz, heel_left, heel_right, yaw = _STILL[variant]
    pelvis = (x, y, PELVIS[2]+dz)
    lean = .031 if variant in (1, 3, 6) else -.047
    torso = _rigid(PELVIS, pelvis, lambda p: _yaw(_sag(_roll(p, -y*1.6), lean), yaw))
    head = _rigid(HEAD, torso(HEAD), lambda p: _yaw(_sag(p, lean*.35),
                                                    yaw*1.65+(.16 if variant == 3 else -.04)))
    rig = {1: _rigid(PELVIS, pelvis, lambda p: _yaw(_roll(p, y*1.3), -yaw*.58)),
           2: torso, 3: head}
    for side, heel_x in ((1, heel_left), (-1, heel_right)):
        leg, arm = (4, 10) if side == 1 else (7, 12)
        bind_hip = (0, side*HIP_Y, PELVIS[2])
        bind_knee = (0, side*HIP_Y, KNEE_Z)
        bind_ankle = (0, side*HIP_Y, ANKLE_Z)
        hip = rig[1](bind_hip)
        ankle = (heel_x, side*(.103 if variant in (1, 3, 6) else .092), ANKLE_Z)
        dx, dy, down = ankle[0]-hip[0], ankle[1]-hip[1], hip[2]-ankle[2]
        reach = hypot(dx, dy, down)
        knee_plane = acos(min(1., (THIGH**2+reach**2-SHIN**2)/(2*THIGH*reach)))
        # The small lateral offset is distributed between thigh and shank.
        kz = THIGH * cos(knee_plane)
        kx = THIGH * sin(knee_plane)
        planar = hypot(dx, down)
        knee = (hip[0]+(kz*dx+kx*down)/planar, hip[1]+.51*dy,
                hip[2]+(kx*dx-kz*down)/planar)
        for tag, bind, start, end in ((leg, bind_hip, hip, knee),
                                      (leg+1, bind_knee, knee, ankle)):
            ax, ay, az = _sub(end, start)
            pitch = acos(max(-1., min(1., -az/hypot(ax, az)))) * (1 if ax >= 0 else -1)
            spread = acos(hypot(ax, az)/hypot(ax, ay, az)) * (1 if ay >= 0 else -1)
            rig[tag] = _rigid(bind, start, lambda p, a=pitch, b=spread: _sag(_roll(p, b), a))
        rig[leg+2] = _rigid(bind_ankle, ankle, lambda p, a=side*.14+yaw*.15: _yaw(p, a))

        bind_shoulder = (0, side*SHOULDER_Y, SHOULDER_Z)
        bind_elbow = (0, side*SHOULDER_Y, SHOULDER_Z-UPPER_ARM)
        pitch = max(-.30, min(.27, -1.09*(heel_x-x))) + (.23 if variant == 3 and side == 1 else -.036)
        bend = .24 + (.74 if variant == 3 and side == 1 else .19 if variant == 5 and side == -1 else 0)
        spread = side*(.145 if variant in (2, 4, 6) else .103)
        upper = _rigid(bind_shoulder, torso(bind_shoulder),
                       lambda p, a=pitch, b=spread: _yaw(_sag(_roll(p, b), a), yaw))
        rig[arm] = upper
        rig[arm+1] = _rigid(bind_elbow, upper(bind_elbow),
                            lambda p, a=pitch+bend, b=spread-side*.10: _yaw(_sag(_roll(p, b), a), yaw))
    return rig


class _Figure:
    def __init__(self, g, variant):
        self.g = g
        self.rig = _static_rig(variant) if variant < 8 else None
        self.pose = None

    def section(self, tag):
        if self.rig is None:
            self.g.group(f'J{tag:02d}')
        else:
            self.pose = self.rig[tag]

    def mesh(self, vertices, faces, color):
        if self.pose is not None:
            vertices = [self.pose(p) for p in vertices]
        self.g.mesh(vertices, faces, color)

    def loft(self, rings, color, n=12, bands=None, power=1, panels=()):
        # Rings run upwards. Modest superellipses give garment seams and soles
        # a flatter section without the square corners of boxes.
        xy = circle(n)
        if power != 1:
            xy = tuple((u*abs(u)**(power-1) if abs(u)>1e-8 else 0.,
                        v*abs(v)**(power-1) if abs(v)>1e-8 else 0.) for u, v in xy)
        verts = [(x+a*u, y+b*v, z) for z, x, y, a, b in rings for u, v in xy]
        self.rings(verts, n, color, bands, panels)

    def rings(self, verts, n, color, bands=None, panels=()):
        levels = len(verts)//n
        faces = [tuple(reversed(range(n)))]
        for level in range(levels-1):
            base = level*n
            faces.extend((base+i, base+(i+1)%n, base+(i+1)%n+n, base+i+n) for i in range(n))
        faces.append(tuple(range(len(verts)-n, len(verts))))
        self.mesh(verts, faces, color)
        if bands is not None:
            self.g.c[-len(faces):] = [bands[0]] + [band for band in bands for _ in range(n)] + [bands[-1]]
        first_side = len(self.g.c)-len(faces)+1
        for level, meridian, tint in panels:
            self.g.c[first_side+level*n+meridian] = tint

    def ell(self, center, radii, color, n=8, levels=4):
        vertices, faces = ball(n, levels)
        x, y, z = center
        a, b, c = radii
        self.mesh([(x+a*u, y+b*v, z+c*w) for u, v, w in vertices], faces, color)

    def ribbon(self, path, width, color, back=False):
        # Each pair offsets in the surface's YZ plane; use opposite winding
        # when the ribbon is applied to the back of a garment.
        verts = []
        for i, (x, y, z) in enumerate(path):
            a = path[max(0, i-1)]
            b = path[min(len(path)-1, i+1)]
            dy, dz = b[1]-a[1], b[2]-a[2]
            scale = width*.5 / max(.00001, hypot(dy, dz))
            verts.extend(((x, y-dz*scale, z+dy*scale), (x, y+dz*scale, z-dy*scale)))
        faces = [(i, i+1, i+3, i+2) for i in range(0, len(verts)-2, 2)]
        if back:
            faces = [face[::-1] for face in faces]
        self.mesh(verts, faces, color)


def _body(f, top, trim, pants, skin, cut, luggage, build):
    athletic = cut in ('singlet', 'sport')
    outer = cut in ('jacket', 'hoodie')
    f.section(1)
    f.loft(((.851,-.028,0,.051,.118*build),(.887,-.022,0,.099,.152*build),
            (.942,-.018,0,.106,.152*build),(1.018,-.008,0,.091,.126*build)),
           pants, 10, power=.80)

    f.section(2)
    hem = 1.005 if outer else 1.026
    width = build * (1.038 if outer else .98 if athletic else 1.)
    profile = ((hem,-.008,.100,.137),(hem+.022,-.009,.108,.143),
               (1.126,-.013,.100,.133),(1.243,-.004,.113,.152),
               (1.323,-.007,.107,.172),(1.369,-.012,.084,.183 if not athletic else .155),
               (1.408,-.010,.068,.155 if not athletic else .126),(1.450,.012,.054,.063))
    bands = [top]*7
    if cut == 'hoodie':
        bands[0] = _shade(top,(35,31,28),.20)
    if athletic:
        bands[5] = _shade(top,(244,234,212),.10)
    side_panel = _shade(top,tuple(int(trim[i:i+2],16) for i in (1,3,5)),.43)
    panels = [(level, side, side_panel) for level in range(5) for side in (2,9)] if athletic else ()
    if cut == 'sport':
        panels += [(5,side,side_panel) for side in (2,9)]
    f.loft([(z,x,0,a,b*width) for z,x,a,b in profile], top, 12, bands, power=.84, panels=panels)
    f.loft(((1.426,.016,0,.054,.058),(1.466,.020,0,.049,.051),
            (1.516,.029,0,.051,.050)), skin, 8)
    f.loft(((1.437,.012,0,.058,.069),(1.452,.012,0,.054,.064)),
           _shade(top,(38,34,34),.21), 8)
    front = [(x+a+.0015, 0, z) for z,x,a,b in profile]
    if cut == 'jacket':
        zip_color = _shade(top,(34,32,31),.36)
        f.ribbon(front, .009, zip_color)
        f.ribbon([(x+.002,y-.008,z) for x,y,z in front], .0025, trim)
    if cut == 'hoodie':
        f.ell((-.078,0,1.373),(.083,.109,.084),_shade(top,(36,35,32),.14),8,4)
        for side in (-1,1):
            f.ribbon([(.093,side*.036,1.398),(.103,side*.041,1.333),
                      (.103,side*.047,1.275)],.004,trim)
    if luggage != 'none':
        _bag(f, luggage, trim)


def _bag(f, style, trim):
    strap = '#43443E' if style == 'roll' else '#333B41'
    if style == 'cross':
        f.loft(((1.021,-.080,-.153,.037,.054),(1.042,-.099,-.155,.052,.068),
                (1.171,-.099,-.156,.054,.070),(1.188,-.098,-.152,.044,.060)),
               '#5F5448', 10, power=.67)
        f.ribbon([(.068,.103,1.402),(.105,.046,1.346),(.110,-.015,1.264),
                  (.100,-.075,1.187),(.072,-.115,1.125),
                  (-.055,-.172,1.100)],.026,strap)
        return

    shell, pocket, width, high = {
        'day': ('#4F5A65','#5D6C77',.129,1.393),
        'box': ('#675746','#79664E',.138,1.374),
        'roll': ('#485449','#606C56',.116,1.429),
    }[style]
    f.loft(((1.062,-.167,0,.065,width*.73),(1.095,-.183,0,.090,width),
            (1.255,-.187,0,.095,width),(high-.047,-.166,0,.079,width*.96),
            (high,-.145,0,.054,width*.77)), shell,8,power=.61 if style != 'day' else .85)
    f.loft(((1.100,-.249,0,.025,width*.66),(1.123,-.257,0,.035,width*.84),
            (1.206,-.259,0,.036,width*.82),(1.221,-.252,0,.025,width*.70)),
           pocket,8,power=.67)
    f.ribbon([(-.277,-width*.58,1.217),(-.283,0,1.222),
              (-.277,width*.58,1.217)],.005,strap,back=True)
    for side in (-1,1):
        f.ribbon([(.035,side*.099,1.415),(.067,side*.136,1.367),
                  (.089,side*.130,1.305),(.095,side*.111,1.232),
                  (.065,side*.112,1.154),(-.068,side*.143,1.103)],.027,strap)
        if style == 'roll':
            f.ribbon([(-.207,side*.068,1.415),(-.239,side*.068,1.372),
                      (-.264,side*.075,1.300),(-.274,side*.077,1.225)],
                     .015,strap,back=True)
    f.ribbon([(-.287,-.017,1.156),(-.287,.017,1.156)],.011,trim,back=True)


# z, X centre, half depth, half width, central nose relief.
_FACE = ((1.503,.038,.041,.040,0),(1.524,.029,.060,.055,0),
         (1.548,.022,.071,.068,.002),(1.577,.018,.078,.075,.023),
         (1.594,.018,.077,.078,.010),(1.611,.017,.076,.078,.004),
         (1.635,.015,.079,.076,0),(1.661,.012,.069,.069,0),
         (1.682,.009,.052,.051,0),(1.697,.010,.024,.026,0))


def _face_x(row, u):
    _, x, depth, _, nose = row
    return x+depth*u+nose*max(0,u)**22


def _head(f, skin, hair, style):
    f.section(3)
    n = 16
    verts = [(_face_x(row,u),row[3]*v,row[0]) for row in _FACE for u,v in circle(n)]
    f.rings(verts,n,skin)
    for side in (-1,1):
        f.ell((.002,side*.075,1.580),(.021,.011,.028),skin,6,3)
        eye = _shade(skin,(47,33,30),.51)
        f.ribbon([(.0870,side*.026,1.609),(.0820,side*.039,1.612),
                  (.0740,side*.052,1.610)],.0028,eye)
        brow = _shade(skin,(51,39,31),.58)
        f.ribbon([(.090,side*.024,1.628),(.085,side*.039,1.630),
                  (.074,side*.055,1.626)],.0032,brow)
    f.ribbon([(.094,-.021,1.550),(.097,0,1.549),(.094,.021,1.550)],
             .0027,_shade(skin,(118,57,48),.43))

    longer = style in ('bob','pony','bun')
    buzz = style == 'buzz'
    crown = {'buzz':1.707, 'bob':1.715, 'part':1.722, 'crop':1.719,
             'pony':1.720, 'bun':1.716}[style]
    hair_rings = []
    for u,v in circle(n):
        front = max(0.,u)
        rear = max(0.,-u)
        rim = 1.598+.058*front-.060*rear
        if style == 'part':
            rim += .009*v+front*(.023*v-.010)
        elif style == 'crop':
            rim += .005*v+.013*front
        elif style == 'bob':
            rim += .012*v-.014*front
        elif style == 'pony':
            rim += .013*front
        if longer:
            rim -= (.094 if style == 'bob' else .049)*rear + .003*abs(v)
        if buzz:
            rim += .006
        depth = .081 if buzz else .087
        width = .078 if buzz else .084
        hair_rings.append((.009+depth*u, width*v, rim))
    hair_verts = hair_rings + [
        (x+a*u+.006*v, b*v, z+(.008*v if style == 'part' else 0))
        for z,x,a,b in ((1.676,.007,.080 if buzz else .091,.081),
                      (1.694,.008,.057 if buzz else .068,.064),
                      (crown,.012,.021,.026))
        for u,v in circle(n)
    ]
    # The cap is an open scalp shell. A non-planar hairline spans the face,
    # so closing its rim would introduce a face across the brow.
    hair_faces = []
    for layer in range(3):
        start = layer*n
        hair_faces.extend((start+i,start+(i+1)%n,start+(i+1)%n+n,start+i+n) for i in range(n))
    hair_faces.append(tuple(range(3*n,4*n)))
    f.mesh(hair_verts,hair_faces,hair)
    if style == 'bob':
        f.ell((-.059,0,1.541),(.042,.077,.092),hair,8,4)
    elif style == 'bun':
        f.ell((-.083,.006,1.641),(.037,.038,.037),hair,8,4)
    elif style == 'pony':
        f.ell((-.077,0,1.603),(.026,.030,.034),hair,8,4)
        f.loft(((1.414,-.118,0,.014,.016),(1.457,-.124,0,.023,.026),
                (1.526,-.108,0,.030,.034),(1.604,-.085,0,.027,.029)),
               hair,8)


def _shoe(f, y, shoe, trim, athletic):
    # The outsole's lowest rear/front points are the shader's roll pivots.
    # Higher rings never extend far enough to cut through the contact plane.
    profile = ((.0465,.1195,.044,0.,0.),
               (.048,.123,.046,.015,0.),
               (.048,.121,.047,.029,0.),
               (.043,.116,.045,.056,-.024),
               (.005,.063,.037,.093,-.034),
               (-.006,.036,.033,.107,-.010))
    verts = [
        (x+a*u,y+b*v*(1+.14*u),z+bias*u)
        for x,a,b,z,bias in profile for u,v in circle(10)
    ]
    f.rings(verts,10,shoe,('#555551','#DFD9C9',shoe,shoe,_shade(shoe,(54,56,58),.20)))
    for i in range(3):
        x = .034+.020*i
        z = .083-.009*i
        # A low, free-standing lace arc approximates the shaped vamp surface.
        f.mesh([(x-.0024,-.020+y,z-.006),(x+.0024,-.020+y,z-.006),
                (x+.0024,y,z),(x-.0024,y,z),
                (x+.0024,.020+y,z-.006),(x-.0024,.020+y,z-.006)],
               [(0,1,2,3),(3,2,4,5)],trim if athletic else '#E6E0D4')


def _leg(f, side, skin, pants, shoe, trim, build, athletic):
    y = HIP_Y*side
    tag = 4 if side == 1 else 7
    dark = _shade(pants,(37,35,34),.19)
    f.section(tag)
    if athletic:
        f.loft(((.462,.000,y,.030,.031),(.484,.002,y,.047,.045),
                (.554,.008,y,.057,.054),
                (.658,.008,y,.062,.058)),skin,8)
        stripe = _shade(pants,tuple(int(trim[i:i+2],16) for i in (1,3,5)),.34)
        panels = [(level,1 if side>0 else 6,stripe) for level in range(3)]
        f.loft(((.608,.007,y,.074,.069*build),(.629,.003,y,.076,.072*build),
                (.734,-.006,y,.090,.081*build),(.854,-.017,y,.091,.083*build),
                (.925,-.010,y,.081,.074*build)),pants,8,(dark,pants,pants,pants),panels=panels)
    else:
        f.loft(((.450,.002,y,.040,.043),(.479,.007,y,.058,.053),
                (.597,.002,y,.071,.062),
                (.782,-.009,y,.088,.081*build),(.921,-.012,y,.085,.074*build)),
               pants,8,power=.91)
    f.section(tag+1)
    if athletic:
        f.loft(((.087,-.008,y,.039,.035),(.163,-.006,y,.036,.034),
                (.312,-.020,y,.057,.049),(.482,-.001,y,.047,.043),
                (.519,.005,y,.034,.033)),skin,8)
        f.loft(((.081,-.009,y,.040,.037),(.165,-.006,y,.039,.037),
                (.184,-.008,y,.041,.038)), '#EDE6D8',8,('#EDE6D8',trim))
    else:
        cuff = 1.12 if build > 1.02 else .96
        f.loft(((.087,-.004,y,.045*cuff,.043*cuff),(.123,-.004,y,.047*cuff,.046*cuff),
                (.177,-.007,y,.044*cuff,.044*cuff),(.296,-.014,y,.056,.050),
                (.389,-.005,y,.056,.050),(.478,.003,y,.055,.049),
                (.524,.005,y,.036,.035)),pants,8,(dark,pants,pants,pants,pants,pants))
    f.section(tag+2)
    _shoe(f,y,shoe,trim,athletic)


def _arm(f, side, skin, top, trim, cut, variant):
    y = SHOULDER_Y*side
    long = cut in ('jacket','hoodie')
    f.section(10 if side == 1 else 12)
    cuff = 1.208 if cut == 'tee' else 1.233
    rings = ((1.074,.001,y,.030,.032),(1.116,-.005,y,.037,.036),
             (cuff,.001,y,.046,.046),(cuff+.017,.001,y,.049,.049),
             (1.329,.002,y,.056,.053),(1.382,-.003,y-.007*side,.051,.048),
             (1.410,-.004,y-.020*side,.033,.029))
    if cut == 'singlet':
        f.loft(rings,skin,8)
    else:
        sleeve = _shade(top,(29,30,27),.16)
        lower = top if long else skin
        f.loft(rings,top,8,(lower,lower,sleeve,top,top,top))

    f.section(11 if side == 1 else 13)
    arm_color = top if long else skin
    cuff_color = _shade(top,(35,32,30),.22)
    f.loft(((.853,.002,y,.026,.025),(.884,.000,y,.027,.027),
            (.979,.003,y,.035,.034),(1.045,-.001,y,.040,.037),
            (1.103,-.005,y,.034,.033),(1.131,-.004,y,.029,.029)),
           arm_color,8,(cuff_color,arm_color,arm_color,arm_color,arm_color) if long else None)
    f.loft(((.779,.012,y-.004*side,.015,.018),(.797,.005,y-.002*side,.023,.024),
            (.827,-.003,y,.025,.027),(.878,-.001,y,.022,.021)),skin,7,power=.78)
    f.ell((.013,y-.019*side,.823),(.015,.013,.023),skin,6,3)
    if variant == 3 and side == 1:
        # Screen rests into the palm, held low in a relaxed one-handed pose.
        f.loft(((.785,.032,y,.005,.030),(.791,.032,y,.006,.034),
                (.873,.032,y,.006,.034),(.878,.032,y,.005,.030)), '#3C4146', 8,power=.60)
        f.ribbon([(.039,y,.797),(.039,y,.865)],.049,'#626D72')


def people(g, variant):
    """Append one figure to a geo.G. Dynamic figures replace its active group."""
    if not 0 <= variant < len(_WARDROBE):
        raise ValueError(f'student variant must be 0–15, got {variant}')
    skin, hair, top, trim, pants, shoe = ('#'+c for c in _WARDROBE[variant][:6])
    cut, hair_shape, luggage, build = _WARDROBE[variant][6:]
    f = _Figure(g, variant)
    _body(f,top,trim,pants,skin,cut,luggage,build)
    _head(f,skin,hair,hair_shape)
    for side in (1,-1):
        _leg(f,side,skin,pants,shoe,trim,build,variant >= 12)
        _arm(f,side,skin,top,trim,cut,variant)
