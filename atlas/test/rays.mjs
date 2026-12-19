import { Box3, Ray, Vector3 } from 'three';

// The tests use the actual exported triangles with their local instance transforms.
export function makeRayProbe(meshes) {
  const a = new Vector3(), b = new Vector3(), c = new Vector3();
  const start = new Vector3(), finish = new Vector3(), result = new Vector3();
  const ray = new Ray();
  const compiled = meshes.filter(({p,t}) => p && t.length).map(({name,p,t}) => {
    const decoded = Buffer.from(p,'base64');
    const vertices = new Float32Array(decoded.buffer,decoded.byteOffset,decoded.length/4);
    const bounds = new Box3();
    for (let i=0;i<vertices.length;i+=3) bounds.expandByPoint(a.fromArray(vertices,i));
    return {name,vertices,bounds,t};
  });

  function localize(point, transform, into) {
    const [x,y,z,angle,sx,sy,sz] = transform;
    const dx = point.x-x, dy = point.y-y;
    const cos = Math.cos(angle), sin = Math.sin(angle);
    return into.set((dx*cos+dy*sin)/sx,(-dx*sin+dy*cos)/sy,(point.z-z)/sz);
  }

  return (from,to) => {
    let nearest = 1, picked = null;
    for (const {name,vertices,bounds,t} of compiled) {
      for (const transform of t) {
        if (transform.slice(4).some((scale)=>scale===0)) continue;
        localize(from,transform,start);
        localize(to,transform,finish);
        if (['x','y','z'].some((axis)=>Math.min(start[axis],finish[axis])>bounds.max[axis]
          || Math.max(start[axis],finish[axis])<bounds.min[axis])) continue;
        const length = finish.distanceTo(start);
        if (!(length>0)) continue;
        ray.origin.copy(start);
        ray.direction.copy(finish).sub(start).divideScalar(length);
        const box = ray.intersectBox(bounds,result);
        if (!bounds.containsPoint(start) && (!box || box.distanceTo(start)/length>=nearest)) continue;
        for (let i=0;i<vertices.length;i+=9) {
          const hit = ray.intersectTriangle(a.fromArray(vertices,i),b.fromArray(vertices,i+3),
            c.fromArray(vertices,i+6),false,result);
          if (!hit) continue;
          const fraction = result.distanceTo(start)/length;
          if (fraction>=nearest) continue;
          nearest = fraction;
          picked = name;
        }
      }
    }
    return picked ? {name:picked,point:from.clone().lerp(to,nearest)} : null;
  };
}
