"""Sample both continuous flights and the architectural views for the map."""
import json
import numpy as np
import flight
import portrait
import captions
import walk

def route(track,cues,hz=4):
    ts=np.arange(hz*track.DURATION+1)/hz
    trace=track.poses(ts)[:,[0,1,3]]
    trace[:,2]%=360.
    trace=trace.round(2)
    trace[:,2]%=360.
    assert np.allclose(trace[0],trace[-1])
    return dict(hz=hz,chapters=track.CHAPTERS,path=trace.tolist(),duration=track.DURATION,captions=cues)

# These are separate tracking shots. Do not draw connecting flights or
# interpolate the world's clock across hard cuts.
def near_route(hz=4):
    targets=['gate','plaza','huizhi','mingde','zhiyuan','lake','north-lib',
             'shiliuzi','chunhui','auditorium','pond','dorm-1-3','canteen-6',
             'south-track','football','ginkgo','south-lib','island']
    assert len(targets)==len(walk.SHOTS)
    times=np.arange(walk.DURATION*hz+1)/hz
    eye,front,_,_,_,world=walk.frame(times)
    angle=np.rad2deg(np.arctan2(front[:,0],front[:,1]))
    trip=np.column_stack([eye[:,:2],angle%360]).round(2)
    trip[:,2]%=360
    return dict(hz=hz,duration=walk.DURATION,chapters=walk.CHAPTERS,path=trip.tolist(),
                captions=captions.walking_cues(walk.CHAPTERS),
                shots=[[start,targets[i],round(float(world[int(start*hz)]),4)]
                       for i,(start,_) in enumerate(walk.CHAPTERS)])

if __name__ == "__main__":
    data=route(flight,captions.WIDE)
    data['walk']=near_route()
    alt=data['portrait']=route(portrait,captions.TALL)
    alt['world']=portrait.room_time(np.arange(len(alt['path']))/alt['hz']).round(4).tolist()
    assert min(np.diff(alt['world']))>0. and np.isclose(alt['world'][-1],180.)
    flight.WD.mkdir(parents=True,exist_ok=True)
    # The Blender master uses exact frame centres, including the closure pose.
    flight.samples(np.arange(flight.DURATION*60+1,dtype=float)/60).tofile(flight.WD/'camera.bin')
    (flight.WD/'route.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
