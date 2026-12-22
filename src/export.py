"""Create the offline orbit-viewer input from the opened Blender scene."""
from pathlib import Path
import os, sys, base64, gzip, json, struct, collections, math
import bpy
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from studio import views

def rgb(val):
    v=max(0,min(1,val))
    return round(255*(v*12.92 if v<.0031308 else 1.055*v**(1/2.4)-.055))

def b64(a):return base64.b64encode(a.tobytes()).decode('ascii')

def encode(m,instances):
    m.calc_loop_triangles()
    p=np.empty(len(m.vertices)*3,dtype='<f4')
    m.vertices.foreach_get('co',p)
    assert np.isfinite(p).all()
    tri=np.empty(len(m.loop_triangles)*3,dtype=np.int32)
    m.loop_triangles.foreach_get('vertices',tri)
    col=np.array([[rgb(v) for v in mat.diffuse_color[:3]] for mat in m.materials],dtype=np.uint8)
    ci=np.empty(len(m.loop_triangles),dtype=np.int32)
    m.loop_triangles.foreach_get('material_index',ci)
    verts=p.reshape((-1,3))[tri].reshape((-1,3,3))
    assert np.isfinite(verts).all()
    return {'name':m.name,'p':b64(verts),'c':b64(col[ci]),'t':instances}

def run():
    meshes=collections.defaultdict(list)
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.name.startswith('沙盘影底'):continue
        assert ob.parent is None and max(abs(v) for v in ob.rotation_euler[:2])<1e-6
        meshes[ob.data].append([round(v,5) for v in (*ob.location,ob.rotation_euler.z,*ob.scale)])
    main={'views':views(),'meshes':[encode(m,t) for m,t in meshes.items()]}
    out=root/'work'/'scene.gz'
    with gzip.open(out.with_suffix('.tmp'),'wt',encoding='utf-8',compresslevel=5) as f:json.dump(main,f,separators=(',',':'),ensure_ascii=False)
    out.with_suffix('.tmp').replace(out)
    report_path=root/'work'/'report.json'
    if report_path.exists():
        report=json.loads(report_path.read_text(encoding='utf-8'))
        report['mesh_objects']=len(main['meshes'])
        report_path.write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf-8')
    print('Packed %d unique meshes, %d instances. %.2f MB'%(len(meshes),sum(map(len,meshes.values())),out.stat().st_size/1e6))
run()
