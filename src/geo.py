"""Small, deterministic mesh builder. Z-up; dimensions are in metres.
All component parts remain editable by name in the .blend. No downloaded assets.
"""
import bpy
import math
from math import sin, cos, pi, tau
from mathutils import Vector, Euler, Matrix
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
import colorsys
import os

def linear(f):
    return f / 12.92 if f <= 0.04045 else ((f+.055)/1.055)**2.4

@lru_cache(None)
def rgba(c):
    c=c.strip().lstrip('#')
    assert len(c)==6,c
    return tuple(linear(int(c[i:i+2],16)/255) for i in (0,2,4))+(1.,)

@lru_cache(None)
def material(c):
    c=c.upper()
    m=bpy.data.materials.new(c)
    m.diffuse_color=rgba(c)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=.72
    p.inputs['Specular IOR Level'].default_value=.26
    r,g,b,a=m.diffuse_color
    if c=='#529596' or c=='#54999A':
        m.name='湖水 · '+c
        p.inputs['Base Color'].default_value=rgba('#347E76')
        p.inputs['Roughness'].default_value=.086
        p.inputs['Metallic'].default_value=.51
        p.inputs['IOR'].default_value=1.333
        p.inputs['Specular IOR Level'].default_value=.74
        nt=m.node_tree
        new=nt.nodes.new; l=nt.links.new
        tc=new('ShaderNodeTexCoord'); tc.location=(-1000,100)
        mp=new('ShaderNodeVectorMath');mp.operation='MULTIPLY'
        mp.inputs[1].default_value=(.8,3.2,1);mp.location=(-780,230)
        l(tc.outputs['Object'],mp.inputs[0])
        wave=new('ShaderNodeTexNoise'); wave.location=(-580,200)
        wave.inputs['Scale'].default_value=1.8
        wave.inputs['Detail'].default_value=3
        l(mp.outputs[0],wave.inputs[0])
        bump=new('ShaderNodeBump');bump.location=(-365,0)
        bump.inputs['Strength'].default_value=.18
        bump.inputs['Distance'].default_value=.024
        l(wave.outputs[0],bump.inputs['Height']);l(bump.outputs[0],p.inputs['Normal'])
        col=new('ShaderNodeTexNoise');col.location=(-580,-220)
        col.inputs['Scale'].default_value=.07;col.inputs['Detail'].default_value=2
        l(tc.outputs['Object'],col.inputs[0])
        ramp=new('ShaderNodeValToRGB');ramp.location=(-315,-255)
        ramp.color_ramp.elements[0].color=rgba('#295E4B')
        ramp.color_ramp.elements[1].color=rgba('#689B6D')
        l(col.outputs[0],ramp.inputs[0]);l(ramp.outputs[0],p.inputs['Base Color'])
    elif c not in ('#57616A','#424D5B','#586470','#58616A','#63727A') and b>r*1.50 and g>r*1.23 and b>g and b<.64:
        m.name='窗 · '+c
        p.inputs['Metallic'].default_value=.33
        p.inputs['Roughness'].default_value=.2
        p.inputs['Specular IOR Level'].default_value=.53
    elif c in ('#89AA65','#85AB64','#92AF71'):
        m.name='草地 · '+c
        nt=m.node_tree
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.location=(-720,300)
        noise.inputs['Scale'].default_value=.06;noise.inputs['Detail'].default_value=5
        coord=nt.nodes.new('ShaderNodeTexCoord');coord.location=(-925,280)
        nt.links.new(coord.outputs['Object'],noise.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.location=(-469,390)
        ramp.color_ramp.elements[0].color=rgba('#648946')
        ramp.color_ramp.elements[1].color=rgba('#A6BA78')
        nt.links.new(noise.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],p.inputs['Base Color'])
    return m

def collection(name,parent=None):
    c=bpy.data.collections.new(name)
    (parent if parent is not None else bpy.context.scene.collection).children.link(c)
    return c

@lru_cache(None)
def circle(n):
    return tuple((cos(tau*i/n),sin(tau*i/n)) for i in range(n))

@lru_cache(None)
def sidefaces(n):
    return [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]

@lru_cache(None)
def ball(n,rings):
    vs=[(0,0,-1)]
    for j in range(1,rings):
        a=pi*(j/rings-.5)
        vs.extend((x*cos(a),y*cos(a),sin(a)) for x,y in circle(n))
    top=len(vs);vs.append((0,0,1))
    fs=[(0,1+(i+1)%n,1+i) for i in range(n)]
    for j in range(rings-2):
        base=1+n*j
        fs.extend((base+i,base+(i+1)%n,base+(i+1)%n+n,base+i+n) for i in range(n))
    fs.extend((top,top-n+i,top-n+(i+1)%n) for i in range(n))
    return vs,fs

@lru_cache(None)
def font():
    candidates=[os.environ.get('CAMPUS_FONT',''), *map(str,Path('/System/Library/AssetsV2').glob('com_apple_MobileAsset_Font*/*/AssetData/Kaiti.ttc')), str(Path.home()/'Library/Fonts/SarasaUiSC-Bold.ttf'),'/System/Library/Fonts/Supplemental/Songti.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','C:/Windows/Fonts/simkai.ttf']
    for path in candidates:
        if path and Path(path).is_file():
            try:return bpy.data.fonts.load(path)
            except RuntimeError:pass
    raise RuntimeError('Set CAMPUS_FONT to a local Chinese font file for the signs.')

@lru_cache(None)
def glyph(s):
    data=bpy.data.curves.new('temporary sign','FONT')
    data.font=font();data.body=s;data.size=1.;data.resolution_u=4
    data.align_x='CENTER';data.align_y='CENTER';data.extrude=.014;data.fill_mode='BOTH'
    ob=bpy.data.objects.new('type',data)
    bpy.context.scene.collection.objects.link(ob)
    ob_eval=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=ob_eval.to_mesh()
    verts=[tuple(v.co) for v in me.vertices]
    polys=[tuple(f.vertices) for f in me.polygons]
    ob_eval.to_mesh_clear()
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(data)
    if not verts: return [],[]
    if len(s)==1 and ord(s)>127 and len(verts)<45: raise ValueError('Missing Chinese glyph in chosen font: '+s)
    mid=[(min(x[i] for x in verts)+max(x[i] for x in verts))/2 for i in (0,1)]
    return [(x-mid[0],y-mid[1],z) for x,y,z in verts],polys

def make_mesh(name,v,f,cols):
    data=bpy.data.meshes.new(name)
    data.from_pydata(v,[],f)
    palette={s:i for i,s in enumerate(dict.fromkeys(cols))}
    for col in palette:
        data.materials.append(material(col))
    if len(palette)>1:
        data.polygons.foreach_set('material_index',[palette[c] for c in cols])
    if data.validate(verbose=False):
        print('Validated/corrected:',name,flush=True)
    data.update()
    return data

class G:
    def __init__(self,coll=None,prefix='',origin=(0,0,0),angle=0,scale=(1,1,1)):
        self.coll=coll;self.prefix=prefix;self.origin=origin;self.angle=angle;self.scale=scale
        self.parts={}
        self.group('')
    def group(self,name):
        self.name=name
        if name not in self.parts: self.parts[name]=([],[],[])
        self.v,self.f,self.c=self.parts[name]
    def mesh(self,vertices,faces,color):
        start=len(self.v)
        self.v.extend(vertices)
        self.f.extend(tuple(start+i for i in face) for face in faces)
        self.c.extend([color.upper()]*(len(self.f)-len(self.c)))
    def box(self,center,size,color,angle=0):
        x,y,z=center; a,b,h=(k*.5 for k in size)
        u=cos(angle);v=sin(angle)
        xy=[(x+p*u-q*v,y+p*v+q*u) for p,q in ((-a,-b),(a,-b),(a,b),(-a,b))]
        self.mesh([(xx,yy,t) for t in (z-h,z+h) for xx,yy in xy],sidefaces(4),color)
    def cyl(self,center,radius,height,color,n=24):
        x,y,z=center
        self.mesh([(x+radius*a,y+radius*b,z+d) for d in (-height*.5,height*.5) for a,b in circle(n)],sidefaces(n),color)
    def poly(self,pts,z_bottom,z_top,color):
        xy=list(pts)
        if xy[-1]==xy[0]:xy.pop()
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(xy,xy[1:]+xy[:1]))<0:xy.reverse()
        if z_bottom==z_top:
            self.mesh([(x,y,z_top) for x,y in xy],[tuple(range(len(xy)))],color)
        else:
            self.mesh([(x,y,z) for z in (z_bottom,z_top) for x,y in xy],sidefaces(len(xy)),color)
    def beam(self,p1,p2,radius,color,n=8):
        p=Vector(p1);q=Vector(p2);d=q-p
        if d.length<1e-6:return
        a=d.orthogonal().normalized()*radius
        b=d.cross(a).normalized()*radius
        self.mesh([tuple(c+a*x+b*y) for c in (p,q) for x,y in circle(n)],sidefaces(n),color)
    def ell(self,center,radii,color,n=10,rings=6):
        x,y,z=center;w,d,h=radii
        v,f=ball(n,rings)
        self.mesh([(x+a*w,y+b*d,z+c*h) for a,b,c in v],f,color)
    def text(self,s,center,size,color,angle=0):
        x,y,z=center; v,f=glyph(s)
        cc=cos(angle)*size;ss=sin(angle)*size
        self.mesh([(x+a*cc+r*ss,y+a*ss-r*cc,z+b*size) for a,b,r in v],f,color)
    def finish(self):
        oblist=[]
        for group,(v,f,cols) in self.parts.items():
            if not f:continue
            name=self.prefix+(' · ' if group and self.prefix else '')+group
            mesh=make_mesh(name,v,f,cols)
            ob=bpy.data.objects.new(name,mesh)
            self.coll.objects.link(ob)
            ob.location=self.origin
            ob.rotation_euler[2]=self.angle
            ob.scale=self.scale
            oblist.append(ob)
        self.parts.clear()
        return oblist

def link(coll,name,data,pos,angle=0,scale=(1,1,1)):
    ob=bpy.data.objects.new(name,data)
    coll.objects.link(ob)
    ob.location=pos;ob.rotation_euler[2]=angle;ob.scale=scale
    return ob
