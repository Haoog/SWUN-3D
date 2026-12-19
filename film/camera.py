"""Transfer the approved film camera into an editable, portable Blender scene.

Use the Blender 4.5 executable on work/site.blend, not on an already-animated copy.
The cinema rasterizer and the Blender master read the same frame table in metres.
"""
from pathlib import Path
import sys,math,json
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from edition import ROOT, output_dir, qa_dir

WD=ROOT/'work/film'
RATE=60

def animate(owner,path,values,frames=None,name='',hold=False):
    """Bake linear, explicitly slotted curves. Frame 1 equals 0 seconds."""
    data=owner.animation_data_create()
    action=data.action or bpy.data.actions.new(name or owner.name+' · 循光')
    values=np.asarray(values)
    if values.ndim==1:values=values[:,None]
    assert values.ndim==2 and np.isfinite(values).all()
    if frames is None:frames=np.arange(1,len(values)+1)
    assert len(frames)==len(values)
    pairs=np.zeros((len(frames),2),dtype=np.float32)
    pairs[:,0]=frames
    for k,channel in enumerate(values.T):
        curve=action.fcurves.new(data_path=path,index=k)
        curve.keyframe_points.add(len(frames))
        pairs[:,1]=channel
        curve.keyframe_points.foreach_set('co',pairs.ravel())
        interp='CONSTANT' if hold else 'LINEAR'
        for pt in curve.keyframe_points:pt.interpolation=interp
        curve.update()
    data.action=action
    if hasattr(action,'slots') and action.slots:data.action_slot=action.slots[0]

def unit_quats(quats):
    out=[]
    last=None
    for q in quats:
        q.normalize()
        if last is not None and last.dot(q)<0:q.negate()
        out.append(q[:])
        last=q
    return np.array(out,dtype=np.float32)

def cinematic(s,F,chapters):
    data=bpy.data.cameras.new('循光归来 · 变焦')
    obj=bpy.data.objects.new('00  循光归来 · 全程飞行',data)
    bpy.data.collections['13 · 取景机位'].objects.link(obj)
    s.camera=obj
    data.passepartout_alpha=1.
    data.clip_start=.075
    data.clip_end=18000
    data.sensor_fit='HORIZONTAL'
    data.sensor_width=36
    data.display_size=2
    obj.rotation_mode='QUATERNION'
    # Columns are local camera X, Y, Z in site space. Blender looks down -Z.
    orientations=unit_quats(Matrix((row[4:7],row[8:11],-row[12:15])).transposed().to_quaternion() for row in F)
    animate(obj,'location',F[:,:3],name='01 · 航线与姿态')
    animate(obj,'rotation_quaternion',orientations)
    animate(data,'lens',36.*9/16/(2*F[:,7]),name='02 · 穿行焦距')
    for i,(start,title) in enumerate(chapters,1):
        s.timeline_markers.new('%02d  %s'%(i,title),frame=1+start*RATE)
    obj['航程']='180 秒，约 6.93 km。首尾航向、速度和镜头视角相接'
    obj['时间']='第 1 帧为 0 秒，第 10801 帧为循环闭合点，输出至第 10800 帧'
    return obj

def smooth(x,a,b):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)

def clockHands(s,N,TIMES):
    sample=np.arange(0,N+1,15)
    t=TIMES[sample]
    sunTime=smooth(t,19.,122.)-smooth(t,143.,170.)
    hands=[]
    for obj in list(s.objects):
        if '南馆钟塔' not in obj.name or not obj.name.endswith(('时针','分针')):continue
        south='南面' in obj.name
        pivot=Vector((17.62,-38.5,28.9))
        pivot.y-=2.095 if south else 0.
        pivot.x-=0. if south else 2.095
        old=obj.matrix_world.copy()
        obj.data.transform(Matrix.Translation(-pivot))
        obj.location=old@pivot
        obj.rotation_mode='XYZ'
        angle=sunTime*(4.1015 if obj.name.endswith('时针') else 49.218)
        rotation=np.zeros((len(t),3))
        rotation[:,1 if south else 0]=angle
        animate(obj,'rotation_euler',rotation,sample+1)
        hands.append(obj)
    assert len(hands)==4

def flag(s,N):
    # Sine/cosine decomposition gives reusable, native shape keys with
    # independent amplitude controls. No scripts or drivers run when opened.
    obj=next(o for o in s.objects if '旗面' in o.name)
    basis=obj.shape_key_add(name='原始旗面')
    verts=np.empty((len(basis.data),3),dtype='f')
    basis.data.foreach_get('co',verts.ravel())
    u=np.maximum(0.,(verts[:,0]-605.062)/3.63)
    z=verts[:,2]
    sample=np.arange(0,N+1,3)
    for j,(cycles,y,zform) in enumerate([
        (90, (.36,3.7*u),(.040,z*4)),
        (123,(.116,8.*u+.52*z),None),
        (77, None,(.085,9.88*u))]):
        for k in range(2):
            shape=obj.shape_key_add(name=('风浪','褶皱','翻边')[j]+(' · 甲',' · 乙')[k],from_mix=False)
            shape.slider_min=-1
            shape.slider_max=1
            a=verts.copy()
            if y is not None:a[:,1]+=y[0]*u*(np.sin(y[1]) if k==0 else -np.cos(y[1]))
            if zform is not None:
                if j==2:w=np.cos(zform[1]) if k==0 else np.sin(zform[1])
                else:w=np.sin(zform[1]) if k==0 else -np.cos(zform[1])
                a[:,2]+=u*w*zform[0]
            shape.data.foreach_set('co',a.ravel())
            arg=math.tau*cycles*sample/N
            values=np.cos(arg) if k==0 else np.sin(arg)
            animate(obj.data.shape_keys,shape.path_from_id('value'),values,sample+1,name='腾飞广场 · 风中的旗')
    obj.active_shape_key_index=0

def lighting(s,N,F):
    # Use world coordinates to match the sun in the Metal film.
    sample=np.arange(0,N+1,15)
    a=F[sample]
    lamp=bpy.data.objects['午后日光']
    lamp.rotation_mode='QUATERNION'
    animate(lamp,'rotation_quaternion',unit_quats(Vector(-row[16:19]).to_track_quat('-Z','Y') for row in a),sample+1,name='日照方位')
    animate(lamp.data,'energy',np.maximum(.086,2.5*a[:,19]),sample+1)
    d=np.array([1.,.908,.784])
    col=d+(np.array([1.,.502,.178])-d)*a[:,22:23]
    col+=a[:,23:24]*(np.array([.43,.61,1.])-col)
    animate(lamp.data,'color',col,sample+1)
    animate(lamp.data,'angle',.042+.105*a[:,26],sample+1)

def mixdown(s,N):
    s.render.ffmpeg.audio_mixrate=48000
    s.use_audio=True
    s.use_audio_scrub=False
    s.audio_volume=1.
    path=output_dir()/'音轨/01-循光归来.flac'
    strip=s.sequence_editor_create().strips.new_sound('循光归来 · 混音',str(path),channel=1,frame_start=1)
    strip.sound.pack()
    strip.sound.filepath=bpy.path.relpath(str(path))
    assert strip.frame_final_duration==N and strip.sound.packed_file.size==path.stat().st_size
    s.sync_mode='AUDIO_SYNC'

def workspace(s,cam):
    for obj in s.objects:
        if obj.select_get():obj.select_set(False)
    bpy.context.view_layer.objects.active=cam
    cam.select_set(True)
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.camera=cam
                space.clip_end=18000
                space.overlay.show_overlays=False
                space.shading.light='STUDIO'
                space.shading.color_type='MATERIAL'
                space.shading.show_specular_highlight=False
                space.shading.show_cavity=False
                space.shading.type='SOLID'
                region=space.region_3d
                region.view_perspective='CAMERA'
                region.view_camera_zoom=12.
                region.view_camera_offset=(0,0)
    s['帧率']='60 fps · 1 至 10800'
    s['放映']='小键盘 0 进出摄影机，空格播放，按时间轴标记切换章节。静态取景机位保留在第 13 组'
    s['成片']='本工程用于继续编辑。最终 MP4 来自同一模型及航线的 Metal 渲染，云雨、植物、动态人物和材质会有差异'
    s['地点']='成都 · 西南民族大学航空港校区。以南区运动场为原点，米制，+Y 指向北区'
    s['参考']='依据公开地图和影像做近似表达，非测绘成果。参考来源及素材署名见随附的制作参考'

def main():
    FLIGHT=json.loads((WD/'route.json').read_text())
    N=int(FLIGHT['duration'])*RATE
    F=np.fromfile(WD/'camera.bin',dtype='<f4').reshape(N+1,32)
    assert np.isfinite(F).all() and np.allclose(F[0],F[-1],atol=1e-4)
    TIMES=np.arange(N+1)/RATE
    opts=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    dst=Path(opts[0]).resolve() if opts else qa_dir()/'flight.blend'
    dst.parent.mkdir(parents=True,exist_ok=True)
    assert dst!=Path(bpy.data.filepath)
    s=bpy.context.scene
    s.render.fps=RATE
    s.render.fps_base=1.
    s.frame_start=1;s.frame_end=N;s.frame_step=1
    s.render.resolution_x=3840;s.render.resolution_y=2160
    s.render.resolution_percentage=100
    s.render.pixel_aspect_x=s.render.pixel_aspect_y=1.
    s.render.filepath='//渲染/循光归来_'
    s.render.use_motion_blur=True
    s.render.motion_blur_shutter=.43
    s.render.engine='CYCLES'
    s.cycles.samples=36
    s.cycles.max_bounces=4
    s.cycles.use_denoising=True
    # The film labels are already meshes. Do not embed any local font file.
    for f in list(bpy.data.fonts):
        if f.users==0:bpy.data.fonts.remove(f)
    cam=cinematic(s,F,FLIGHT['chapters'])
    clockHands(s,N,TIMES);flag(s,N);lighting(s,N,F)
    if '--sky' in opts:
        import blend_sky
        blend_sky.install(s,F,animate)
        import blend_weather
        blend_weather.install(s,animate)
    if '--people' in opts:
        import blend_people
        blend_people.install(s)
    if '--vehicles' in opts:
        import blend_motion
        blend_motion.install(s)
    mixdown(s,N)
    s.frame_set(1)
    workspace(s,cam)
    s.render.filepath='//渲染/循光归来_'
    bpy.context.preferences.filepaths.save_version=0
    assert np.linalg.norm(np.array(cam.matrix_world.translation)-F[0,:3])<.001
    print('MASTER',len(bpy.data.objects),'objects',len(bpy.data.actions),'actions',len(bpy.data.images),'images',len(bpy.data.sounds),'sounds',flush=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=True)
    print('Saved',dst,dst.stat().st_size)

if __name__=='__main__':main()
