import bpy, math, os, sys
from mathutils import Vector, Matrix
from geo import collection, G, rgba

# Each entry is also used by the local, z-up WebGL viewer.
def views():
    return [
      dict(name='校园总览',eye=[1131,-1287,1360],target=[290,74,2],fov=27),
      dict(name='南大门',eye=[612,-257,10],target=[605,-182,8.7],fov=30),
      dict(name='梦云湖',eye=[341,-149,40],target=[330,-15,5],fov=40),
      dict(name='智远楼',eye=[318,-46,17],target=[331,52,12.8],fov=40),
      dict(name='腾飞广场',eye=[618,-171,47],target=[604,-49,11],fov=37),
      dict(name='民大路广场',eye=[755,122,89],target=[442,122,-4],fov=31),
      dict(name='北区运动场',eye=[372,259,159],target=[183,426,0],fov=34),
      dict(name='南区运动场',eye=[160,-181,147],target=[-8,-1,4],fov=34),
      dict(name='北区教学楼',eye=[878,57,156],target=[669,245,6],fov=34),
      dict(name='湖心圆台',eye=[330,-78,4.1],target=[331,53,9],fov=39),
      dict(name='俯视图',eye=[344,203,1960],target=[344,203,0],fov=29)]
def orient(cam,eye,look):
    cam.location=eye
    cam.rotation_euler=(Vector(look)-Vector(eye)).to_track_quat('-Z','Y').to_euler()

def cameras(s):
    c=collection('13 · 取景机位')
    for i,v in enumerate(views()):
        name='%02d  '%(i+1)+v['name']
        data=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,data);c.objects.link(o)
        orient(o,v['eye'],v['target'])
        data.lens=36*9/16/(2*math.tan(math.radians(v['fov']/2)))
        data.clip_end=4999;data.clip_start=.18;data.display_size=6
        data.passepartout_alpha=1.0
        if i in (0,10):
            data.type='ORTHO';data.ortho_scale=1400 if i==0 else 1430
        if i==0:s.camera=o
    return c

def lighting(s):
    c=collection('14 · 日光与背景')
    g=G(c,'沙盘影底')
    g.box((350,100,-13.9),(12000,12000,4),'#DAE5E6')
    g.finish()
    sun=bpy.data.lights.new('金色日照','SUN');sun.energy=3.2;sun.angle=.061
    sun.color=(1,.886,.714)
    o=bpy.data.objects.new('午后日光',sun);c.objects.link(o)
    orient(o,(-480,-700,910),(0,0,0))
    w=bpy.data.worlds.new('晴日');s.world=w;w.use_nodes=True
    nt=w.node_tree;new=nt.nodes.new;link=nt.links.new
    bg=nt.nodes.get('Background')
    bg.inputs['Color'].default_value=(.59,.76,1,1)
    bg.inputs['Strength'].default_value=.68
    path=new('ShaderNodeLightPath');path.location=(-990,-70)
    coord=new('ShaderNodeTexCoord');coord.location=(-1000,450)
    sep=new('ShaderNodeSeparateXYZ');sep.location=(-800,450)
    link(coord.outputs['Normal'],sep.inputs[0])
    cr=new('ShaderNodeValToRGB');cr.location=(-590,440)
    cr.color_ramp.elements[0].color=(1.3,1.55,1.82,1)
    cr.color_ramp.elements[1].position=.46
    cr.color_ramp.elements[1].color=(.23,.62,1.32,1)
    inv=new('ShaderNodeMath'); inv.operation='MULTIPLY';inv.inputs[1].default_value=-1;inv.location=(-790,275)
    link(sep.outputs[2],inv.inputs[0]);link(inv.outputs[0],cr.inputs[0])
    mix=new('ShaderNodeMixRGB');mix.location=(-245,235)
    mix.inputs[1].default_value=(.59,.76,1,1)
    link(path.outputs['Is Camera Ray'],mix.inputs[0]);link(cr.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bg.inputs[0])

def setup(s):
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
    s.render.engine='CYCLES';s.cycles.samples=24
    s.cycles.use_denoising=True;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1
    s.cycles.glossy_bounces=2;s.cycles.transparent_max_bounces=2;s.cycles.sample_clamp_indirect=2
    s.cycles.use_adaptive_sampling=True
    s.render.resolution_percentage=100;s.render.resolution_x=1920;s.render.resolution_y=1080
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.fps=24
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.12
    s.render.filepath='//渲染/'
    s.render.film_transparent=False
    cameras(s);lighting(s)
    s['说明']='参考建模 · 比例与楼高均有估计 · 不作测绘用途'
    bpy.context.view_layer.update()
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                space=a.spaces.active
                space.overlay.show_overlays=False
                space.clip_start=.15;space.clip_end=9000
                space.shading.type='SOLID';space.shading.color_type='MATERIAL'
                space.shading.light='STUDIO';space.shading.studio_light='paint.sl'
                space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
                space.shading.curvature_ridge_factor=1.
                space.shading.show_specular_highlight=False
                v=space.region_3d;v.view_rotation=s.camera.matrix_world.to_quaternion()
                v.view_location=(290,74,2);v.view_distance=1050;v.view_perspective='ORTHO'
    for ob in bpy.data.objects:ob.select_set(False)
