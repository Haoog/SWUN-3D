"""Small leaf sprays on the original broadleaf/ginkgo/hedge/willow surfaces.
The leaves are geometry, so they appear in both Cycles and solid viewport mode.
A single datablock per nursery variant is used by all of its trees.
"""
import bpy,numpy as np

def unit(v):return v/np.maximum(1e-8,np.linalg.norm(v,axis=-1,keepdims=True))

def install():
    rng=np.random.default_rng(2923)
    total,local,number=0,0,0
    for mesh in list(bpy.data.meshes):
        if not mesh.name.startswith('苗圃_') or '_palm_' in mesh.name:continue
        species=mesh.name.split('_')[1]
        bush,willow=species=='bush',species=='willow'
        mats=list(mesh.materials)
        foliage=[i for i,mat in enumerate(mats) if mat.name.startswith('叶色 ·')]
        if not foliage:continue
        mesh.calc_loop_triangles()
        verts=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',verts.ravel())
        tids=np.empty((len(mesh.loop_triangles),3),dtype='i4')
        mesh.loop_triangles.foreach_get('vertices',tids.ravel())
        mtl=np.array([t.material_index for t in mesh.loop_triangles])
        subset=np.isin(mtl,foliage)
        faces=verts[tids[subset]]
        cross=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
        area=np.linalg.norm(cross,axis=1).astype('d')
        count=92 if bush else 354 if willow else 415
        if not len(area) or area.sum()<1.e-7:continue
        select=rng.choice(len(area),count,p=area/area.sum())
        tri=faces[select]
        normal=unit(cross[select])
        m=mtl[subset][select]
        f=rng.random((count,2))
        f[f.sum(1)>1]=1.-f[f.sum(1)>1]
        base=tri[:,0]+f[:,0:1]*(tri[:,1]-tri[:,0])+f[:,1:2]*(tri[:,2]-tri[:,0])
        heading=unit(normal*.8+rng.normal(size=(count,3))*.38+np.array([0,0,-1.32 if willow else .17]))
        right=unit(np.cross(heading,rng.normal(size=(count,3))*.68+[0.,0.,.87]))
        raised=unit(np.cross(right,heading))
        span=(.36 if bush else 1.32 if willow else 1.0)*rng.uniform(.46,.97,(count,1))
        base-=normal*.14*span
        tip=base+heading*span
        parts=[]; shades=[]
        def leaf(root,p1,side):
            center=.56*root+.44*p1
            parts.append(np.stack((root,center+side,p1,center-side),axis=1))
            shades.append(m)
        leaf(base,tip,right*(.023*span))
        spread=.129 if willow else .38
        for k in range(3):
            for sign in (-1,1):
                frac=.11+.215*k+.071*sign
                root=base+heading*span*frac
                shift=unit(sign*right+raised*rng.uniform(-.63,.63,(count,1)))
                length=span*spread*rng.uniform(.65,1.2,(count,1))*(1.-.018*k)
                end=root+length*shift+heading*span*(.211+.024*k)
                axis=unit(heading*length-shift*.22*span+.16*span*raised)
                leaf(root,end,axis*(.045 if willow else .107)*span)
        leaf(base+.63*span*heading,tip,right*span*(.033 if willow else .105))
        additions=np.concatenate(parts,axis=0).reshape(-1,3)
        ind=np.arange(len(additions)).reshape(-1,4)+len(verts)
        fs=[p.vertices[:] for p in mesh.polygons]+ind.tolist()
        matIds=np.r_[[p.material_index for p in mesh.polygons],*shades].astype('i4')
        copy=bpy.data.meshes.new(mesh.name+' · 叶')
        copy.from_pydata(np.concatenate([verts,additions]).tolist(),[],fs)
        for mat in mats:copy.materials.append(mat)
        copy.polygons.foreach_set('material_index',matIds)
        copy.update()
        name=mesh.name
        total+=len(ind)*mesh.users*2;local+=len(ind)*2; number+=mesh.users
        mesh.user_remap(copy)
        bpy.data.meshes.remove(mesh)
        copy.name=name
    print('Foliage detail',number,'instances',total,'new instanced triangles, unique',local,flush=True)
