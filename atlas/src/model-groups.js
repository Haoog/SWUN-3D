export function splitExport(meshes, renderedWaters) {
  const campus = [], city = [];
  const replaced = new Set(renderedWaters.filter(({retained})=>!retained).map(({mesh})=>mesh));
  for (const mesh of meshes) {
    if (replaced.has(mesh.name)) continue;
    (mesh.name.startsWith('远景') ? city : campus).push(mesh);
  }
  return {campus,city};
}
