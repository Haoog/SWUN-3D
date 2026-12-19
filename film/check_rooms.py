"""Open each of the two delivered source rooms without loading scripts."""
import bpy
from pathlib import Path
from math import isfinite
s=bpy.context.scene
file=Path(bpy.data.filepath)
objects=[o for o in s.objects if o.type=='MESH']
assert objects and s.camera
assert len(objects)>=100 and all(isfinite(x) for o in objects for row in o.matrix_world for x in row)
assert not bpy.data.libraries[:] and not any(t.use_module for t in bpy.data.texts)
assert not any(f.users>0 for f in bpy.data.fonts if not f.is_builtin)
assert not any(i.source=='FILE' and not i.packed_file for i in bpy.data.images)
print('VERIFIED',file.name,len(objects),'mesh objects',len(bpy.data.cameras),'cameras',bpy.utils.blend_paths(absolute=False,packed=False))
