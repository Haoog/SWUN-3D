"""Quick Cycles previews from the portable edit. Changes are never saved."""
from pathlib import Path
import bpy,sys
s=bpy.context.scene
root=Path(__file__).resolve().parents[1]/'work/verify'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
s.render.resolution_x=800
s.render.resolution_y=450
s.render.resolution_percentage=100
s.render.use_motion_blur=False
s.render.engine='CYCLES'
s.cycles.samples=5
s.cycles.use_denoising=True
s.cycles.max_bounces=2
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.threads_mode='FIXED'
s.render.threads=2
for secs in args or ['3.1','24','128','141','151']:
    s.frame_set(1+round(float(secs)*60))
    s.render.filepath=str(root/('cycles-'+secs+'.png'))
    bpy.ops.render.render(write_still=True)
    print('Preview',s.frame_current,s.render.filepath,flush=True)
