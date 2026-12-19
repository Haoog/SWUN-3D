"""Read the saved Blender file in a new process; compare it to the movie camera."""
from pathlib import Path
import sys
import bpy, numpy as np
import json, hashlib, math
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from edition import ROOT, output_dir, qa_dir


def main():
    F=np.fromfile(ROOT/'work/film/camera.bin',dtype='<f4').reshape(10801,32)
    s=bpy.context.scene
    cam=s.camera
    snap=json.loads((ROOT/'work/film/route.json').read_text())
    assert len(s.timeline_markers)==9 and sorted(m.frame for m in s.timeline_markers)==[t*60+1 for t,title in snap['chapters']]
    assert len(bpy.data.cameras)==12 and cam.name.startswith('00')
    assert (s.render.fps,s.frame_start,s.frame_end)==(60,1,10800)
    assert s.render.resolution_x==3840 and s.render.resolution_y==2160
    snd=s.sequence_editor.strips[0]
    assert snd.frame_final_start==1 and snd.frame_final_duration==10800
    assert snd.sound.packed_file and snd.sound.samplerate==48000 and snd.sound.channels=='STEREO'
    audio=hashlib.sha256(snd.sound.packed_file.data).hexdigest()
    assert audio==hashlib.sha256((output_dir()/'音轨/01-循光归来.flac').read_bytes()).hexdigest()
    assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
    assert not any(f.users>0 for f in bpy.data.fonts if not f.is_builtin)
    assert not bpy.data.libraries[:]
    assert not any(t.use_module for t in bpy.data.texts)
    checks={}
    for ob in (cam,cam.data):
        anim=ob.animation_data
        assert anim.action and anim.action_slot
        for curve in anim.action.fcurves:
            tab=np.empty(21602,dtype='f')
            assert len(curve.keyframe_points)==10801
            curve.keyframe_points.foreach_get('co',tab)
            assert np.array_equal(tab[::2],np.arange(1,10802))
            checks[curve.data_path,curve.array_index]=tab[1::2].copy()
    at=np.stack([checks['location',i] for i in range(3)],1)
    qs=np.stack([checks['rotation_quaternion',i] for i in range(4)],1).astype('d')
    assert np.array_equal(at,F[:,:3])
    assert (qs[1:]*qs[:-1]).sum(1).min()>.99
    q0=qs[:,0,None];q=qs[:,1:]
    def rotate(basis):
        delta=np.cross(q,np.array(basis))
        return basis+2*(q0*delta+np.cross(q,delta))
    error=max(np.max(np.abs(rotate(basis)-F[:,i:i+3])) for basis,i in [([1.,0.,0.],4),([0.,1.,0.],8),([0.,0.,-1.],12)])
    lens=np.max(np.abs(36*9/16/(2*checks['lens',0])-F[:,7]))
    assert error<2e-6 and lens<3e-7,(error,lens)
    flag=next(o for o in s.objects if '旗面' in o.name)
    assert len(flag.data.shape_keys.key_blocks)==7
    positions=[]
    atmo=[]
    sun=bpy.data.objects['午后日光']
    for frame in (1,2,90,282,448,610,1120,1501,1760,2532,2867,3428,3951,4321,4680,5163,6210,6864,7321,7761,8265,8588,9091,9815,10799,10800,10801):
        s.frame_set(frame)
        d=F[frame-1]
        mat=cam.matrix_world
        positions.append(np.linalg.norm(np.array(mat.translation)-d[:3]))
        assert np.linalg.norm(np.array(mat.to_3x3()@Vector((0,0,-1)))-d[12:15])<2e-6
        assert abs(36*9/16/(2*cam.data.lens)-d[7])<2e-6
        atmo.append(np.linalg.norm(np.array(sun.matrix_world.to_3x3()@Vector((0,0,1)))-d[16:19]))
        if frame in (1,282,448,10801):
            u=flag.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh=u.to_mesh()
            verts=np.empty(3*len(mesh.vertices),dtype='f');mesh.vertices.foreach_get('co',verts)
            u.to_mesh_clear()
            if frame==1:flag0=verts.copy()
            elif frame==10801:assert np.max(np.abs(verts-flag0))<.0001
            else:assert np.max(np.abs(verts-flag0))>.05
    assert max(positions)<.0005 and max(atmo)<.008, (max(positions),max(atmo))
    assert all(o.animation_data.action_slot for o in s.objects if o.animation_data and o.animation_data.action)
    report=dict(file=Path(bpy.data.filepath).name,objects=len(s.objects),data_meshes=len(bpy.data.meshes),actions=len(bpy.data.actions),
            frame_keys=len(at),render_frames=10800,rate=60,markers=9,max_camera_delta_m=float(max(positions)),max_orientation_delta=float(error),
            max_vertical_tangent_delta=float(lens),max_sun_vector_delta=float(max(atmo)),packed_images=[i.name for i in bpy.data.images if i.packed_file],
            embedded_audio_sha256=audio,unpacked_paths=bpy.utils.blend_paths(absolute=False,packed=False))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    dst=qa_dir()/(Path(bpy.data.filepath).stem+'-verified.json')
    dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
