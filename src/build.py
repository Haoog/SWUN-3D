"""Run via Blender from the project directory. Does not perform network I/O."""
import os, sys, json, time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import bpy
from plan import Campus, inside
from studio import setup
start=time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.name='西南民族大学 · 航空港校区'
p=Campus()
p.core();p.teaching();p.homes()
p.ground()
import details
details.promenades(p)
import promenade
p.plazas()
p.facilities()
import courtyards
courtyards.build(p)
promenade.build(p)
p.landscape()
details.decorate(p)
import commons, district, groves
commons.enrich(p)
groves.enrich(p)
district.build(p)
courtyards.clear_obstructions(p)
import treelayout
treelayout.enforce_clearance(p)
for g in (p.street,p.pads,p.base,p.detail,p.garden):g.finish()
import surfaces
surfaces.install()
setup(s)
bpy.context.view_layer.update()
def write_stats():
    (root/'work').mkdir(exist_ok=True)
    result=dict(component_count=len(p.stats),mesh_objects=sum(o.type=='MESH' for o in s.objects),
                unique_polygons=sum(len(m.polygons) for m in bpy.data.meshes),
                total_polygons=sum(len(o.data.polygons) for o in s.objects if o.type=='MESH'),
                trees_and_shrubs=p.plants.n)
    print('CAMPUS',result,flush=True)
    result['components']=p.stats
    result['footprints']=p.rectangles
    result['paths']=p.paths
    result['road_surfaces']=[[list(a),list(b),w] for a,b,w,top_z,side,mark in p.road_surfaces]
    result['infrastructure_reserves']=[list(r) for r in p.reserved]
    result['right_of_way_reserves']=[[x-w/2,y-d/2,x+w/2,y+d/2] for x,y,w,d in p.infrastructure_reserves]
    result['corridors']=[[list(pt) for pt in poly] for poly in p.corridors]
    result['wall_segments']=[[list(a),list(b)] for a,b in p.wall_segments]
    (root/'work'/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=1))
write_stats()
path=os.environ.get('SITE_OUT','work/site.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(root/path),compress=True)
print('Built in %.2f seconds'%(time.monotonic()-start),flush=True)
