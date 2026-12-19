"""Export rigged characters to the film pack; separate from the web cache."""
import sys, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import bpy, numpy as np
from geo import G, collection, make_mesh
import students
from math import sin, cos, tau
bpy.ops.wm.read_factory_settings(use_empty=True)
col=collection('动作模板')

def umbrella(g,id):
    g.group('J14')
    color=['#2D5268','#B64A3D','#859C9A','#CEA75C'][id-8]
    edge=['#355F74','#D0755A','#A6BCB3','#D6B66A'][id-8]
    r=.62
    # Pole location meets the bent left forearm of the rainy-day gait.
    g.cyl((.206,.213,1.62),.009,.98,'#B9C0BE',n=6)
    g.cyl((.206,.213,1.165),.019,.17,'#333C3D',n=6)
    for u in range(8):
        def point(j,k):
            a=(u+j/4)*tau/8
            f=.9+.1*abs(j/2-1);h=2.083-.18*k*k-.042*k
            return (.206+r*f*k*cos(a)-.104*k,.213+r*f*k*sin(a)-.112*k,h-.043*k*sin(a)-.022*k*cos(a))
        for j in range(4):
            g.mesh([point(j,0),point(j,.49),point(j+1,.49)],[(0,1,2)],color if u%2 else edge)
            g.mesh([point(j,.49),point(j,1),point(j+1,1),point(j+1,.49)],[(0,1,2,3)],color if u%2 else edge)
        g.beam(point(0,.01),point(0,.49),.004,'#505A5B',4);g.beam(point(0,.49),point(0,1),.004,'#505A5B',4)
out={}
for v in range(8,16):
    g=G(col,'动模行人_'+str(v))
    students.people(g,v)
    if v<12:umbrella(g,v)
    xyz=[];rgb=[];tags=[]
    for key,(points,faces,tints) in g.parts.items():
        if not faces:continue
        m=make_mesh(key,points,faces,tints)
        m.calc_loop_triangles()
        verts=np.array([tuple(z.co) for z in m.vertices],dtype='f4')
        indices=np.array([tri.vertices[:] for tri in m.loop_triangles],dtype=int)
        cols=np.array([m.materials[tri.material_index].diffuse_color[:3] for tri in m.loop_triangles])
        colors=np.rint(255*np.where(cols<=.0031308,cols*12.92,1.055*cols**(1/2.4)-.055)).clip(0,255).astype('u1')
        xyz.append(verts[indices]);rgb.append(colors)
        tags.append(np.full(len(indices),int(key[1:]),dtype='u1'))
    out[f'p{v}']=np.concatenate(xyz)
    out[f'c{v}']=np.concatenate(rgb)
    out[f'j{v}']=np.concatenate(tags)
(root/'work/film').mkdir(exist_ok=True,parents=True)
np.savez_compressed(root/'work/film/people.npz',**out)
