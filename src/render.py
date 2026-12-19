from pathlib import Path
import bpy,sys,os
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
if sys.platform=='darwin' and os.getenv('CPU')!='1':
    prefs.compute_device_type='METAL'
    prefs.get_devices()
    for device in prefs.devices:
        device.use=device.type=='METAL'
    if any(d.use for d in prefs.devices):
        s.cycles.device='GPU'
        print('GPU:',[d.name for d in prefs.devices if d.use],flush=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
idx=args[0].split(',') if args else ['1']
width=int(args[1]) if len(args)>1 else 1200
samples=int(args[2]) if len(args)>2 else 5
dr=root/(args[3] if len(args)>3 else 'work')
dr.mkdir(parents=True,exist_ok=True)
s.cycles.samples=samples;s.cycles.adaptive_threshold=.032
s.render.use_persistent_data=len(idx)>1
s.render.resolution_x=width
for n in idx:
    cam=next(c for c in s.objects if c.type=='CAMERA' and c.name.startswith('%02d '%int(n)))
    s.camera=cam
    s.render.resolution_y=round(width*(.72 if int(n) in (1,11) else .5625))
    s.render.filepath=str(dr/(cam.name.replace('  ','-')+'.png'))
    print('Rendering',s.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
