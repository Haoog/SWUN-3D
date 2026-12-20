import {
  Box3, BoxGeometry, EdgesGeometry, LineBasicMaterial, LineSegments, Matrix4,
  Mesh, MeshBasicMaterial, Ray, Vector3,
} from 'three';

// Compile once. A named wing belongs to its explicit owner before any prefix match.
export function buildingIndex({places,occluders}) {
  const exact = new Map();
  const prefixes = places.filter(p=>p.match).sort((a,b)=>b.match.length-a.match.length);
  for (const place of places) for (const name of place.featureNames ?? []) exact.set(name,place.id);
  const parts = new Map();
  const volumes = occluders.map(row=>{
    const [x,y,w,d,angle,bottom,top,name] = row;
    const id = exact.get(name) ?? prefixes.find(p=>name===p.match || name.startsWith(p.match+' · '))?.id;
    if (id) {
      if (!parts.has(id)) parts.set(id,[]);
      parts.get(id).push(row);
    }
    // Campus Z is up. Only rotate the ray, so distances remain in metres.
    const inverse = new Matrix4().makeRotationZ(angle).setPosition(x,y,0).invert();
    const box = new Box3(new Vector3(-w/2,-d/2,bottom),new Vector3(w/2,d/2,top));
    return {id,inverse,box};
  });
  const local = new Ray(), hit = new Vector3();
  function pick(ray,limit=Infinity) {
    let closest;
    for (const {id,inverse,box} of volumes) {
      local.copy(ray).applyMatrix4(inverse);
      if (!local.intersectBox(box,hit)) continue;
      const distance = box.containsPoint(local.origin) ? 0 : hit.distanceTo(local.origin);
      // An unmapped foreground object still blocks everything behind it.
      if (distance<limit) { limit=distance; closest=id; }
    }
    return closest;
  }
  return {parts,pick};
}

// Reuse just enough depth-tested shells for the highlighted building's wings.
function makeHighlight(scene,parts) {
  const cube = new BoxGeometry(), edges = new EdgesGeometry(cube);
  const fill = new MeshBasicMaterial({color:0xffce74,transparent:true,depthWrite:false,toneMapped:false});
  const rim = new LineBasicMaterial({color:0xffe5a7,transparent:true,depthWrite:false,toneMapped:false});
  const pool = [];
  return (id,hover)=>{
    fill.opacity = hover ? .23 : .10;
    rim.opacity = hover ? .95 : .58;
    for (const mesh of pool) mesh.visible=false;
    parts.get(id)?.forEach(([x,y,w,d,angle,z0,z1],i)=>{
      if (!pool[i]) {
        const shell = new Mesh(cube,fill);
        shell.add(new LineSegments(edges,rim));
        scene.add(shell);
        pool.push(shell);
      }
      const mesh = pool[i];
      mesh.position.set(x,y,(z0+z1)/2);
      mesh.rotation.z=angle;
      mesh.scale.set(w+.6,d+.6,z1-z0+.8);
      mesh.visible=true;
    });
  };
}

export function bindBuildingPicking(canvas,atlas,scene,driver,{enabled,busy,select,invalidate}) {
  const {parts,pick} = buildingIndex(atlas);
  const highlight = makeHighlight(scene,parts);
  const ray = new Ray(), end = new Vector3();
  let press, hover, selected, pending, frame;
  function at({clientX,clientY}) {
    const rect = canvas.getBoundingClientRect();
    const x = (clientX-rect.left)*2/rect.width-1, y = 1-(clientY-rect.top)*2/rect.height;
    if (Math.abs(x)>1 || Math.abs(y)>1) return;
    const camera = driver.camera;
    ray.origin.set(x,y,-1).unproject(camera);
    end.set(x,y,1).unproject(camera);
    ray.direction.subVectors(end,ray.origin).normalize();
    return pick(ray,end.distanceTo(ray.origin));
  }
  function show(id) {
    if (hover===id) return;
    hover=id;
    if (id) canvas.dataset.hoverPlace=id;
    else delete canvas.dataset.hoverPlace;
    highlight(hover ?? selected,!!hover);
    invalidate();
  }
  function clear() {
    pending=undefined;
    show(undefined);
  }
  function cancel() {
    press=undefined;
    clear();
  }
  function moved(e) {
    return Math.hypot(e.clientX-press.x,e.clientY-press.y)>press.slop;
  }
  // Capture before OrbitControls. A second finger anywhere cancels the entire tap.
  window.addEventListener('pointerdown',e=>{
    const hadPress = !!press;
    cancel();
    if (hadPress || e.target!==canvas || !enabled() || !e.isPrimary || e.button!==0 ||
        e.ctrlKey || e.shiftKey || e.altKey || e.metaKey) return;
    const id = at(e);
    if (id) press={id,pointer:e.pointerId,x:e.clientX,y:e.clientY,slop:e.pointerType==='touch'?8:4};
  },true);
  canvas.addEventListener('pointermove',e=>{
    if (press && (press.pointer!==e.pointerId || moved(e))) cancel();
    if (e.buttons || e.pointerType==='touch' || !enabled() || busy()) return;
    pending=e;
    if (!frame) frame=requestAnimationFrame(()=>{
      frame=0;
      if (pending && enabled() && !busy()) show(at(pending));
      pending=undefined;
    });
  });
  canvas.addEventListener('pointerup',e=>{
    if (!press || press.pointer!==e.pointerId) return;
    const {id}=press;
    const valid = !moved(e) && enabled() && document.elementFromPoint(e.clientX,e.clientY)===canvas;
    cancel();
    if (valid && at(e)===id) select(id);
  });
  for (const type of ['pointercancel','lostpointercapture','wheel']) canvas.addEventListener(type,cancel);
  canvas.addEventListener('pointerleave',clear);
  driver.controls.addEventListener('change',clear);
  return {cancel,select(id) {
    cancel();
    selected=id;
    highlight(id,false);
  }};
}
