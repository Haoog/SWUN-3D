// Face-local lighting. A window's two triangles share one bounding-box centre
// in any vertical plane, even on rotated dormitories. 32..255 are reserved
// for these stable window seeds, so no new geometry attribute is needed.
function paneTags(geometry){
  const tag=geometry.attributes.surfaceType.array;
  const p=geometry.attributes.position.array, n=geometry.attributes.normal.array;
  for(let i=0;i<tag.length;i+=3){
    if(tag[i]!==1) continue;
    const j=3*i;
    if(Math.abs(n[j+2])>92){
      tag[i]=tag[i+1]=tag[i+2]=0;
      continue;
    }
    let h=0;
    for(let dim=0;dim<3;dim++){
      const a=p[j+dim],b=p[j+dim+3],c=p[j+dim+6];
      const center=(Math.min(a,b,c)+Math.max(a,b,c))*.5;
      const cell=Math.floor(center/(dim===2?3.47:2.83)+.24);
      h=Math.imul(h^cell,0x5bd1e995);
    }
    h=Math.imul(h^(h>>>16),0x7feb352d);
    h=Math.imul(h^(h>>>15),0x846ca68b);
    const tagId=32+(((h^(h>>>16))>>>0)%224);
    tag[i]=tag[i+1]=tag[i+2]=tagId;
  }
}

// Bake once per shared nursery mesh. The crown envelope excludes the trunk.
// Occlusion uses only existing linear vertex colours, including on mobile.
const bakedCrowns=new WeakSet();
function smoothCrown(geometry,palm){
  if(bakedCrowns.has(geometry))return;
  bakedCrowns.add(geometry);
  const p=geometry.attributes.position.array, n=geometry.attributes.normal.array;
  const tag=geometry.attributes.surfaceType.array;
  const color=geometry.attributes.color;
  const byPoint=new Map();
  let low=Infinity,high=-Infinity,radius2=0;
  for(let i=0;i<tag.length;i++){
    if(tag[i]<2 || tag[i]>5)continue;
    const k=i*3;
    low=Math.min(low,p[k+2]);
    high=Math.max(high,p[k+2]);
    radius2=Math.max(radius2,p[k]*p[k]+p[k+1]*p[k+1]);
    const key=p[k]+','+p[k+1]+','+p[k+2];
    const ids=byPoint.get(key);
    if(ids) ids.push(k);
    else byPoint.set(key,[k]);
  }
  const invHeight=1/Math.max(.001,high-low), invRadius=1/Math.sqrt(Math.max(.000001,radius2));
  const smooth=palm?.82:1;
  for(const ids of byPoint.values()){
    if(ids.length<2)continue;
    let x=0,y=0,z=0;
    for(const k of ids){x+=n[k];y+=n[k+1];z+=n[k+2];}
    const mag=Math.hypot(x,y,z);
    // Opposing faces at a thin willow tip can sum almost to zero.
    // Keep their original normals instead of amplifying quantisation.
    if(mag<12)continue;
    const weight=127*smooth/mag;
    const j=ids[0];
    const height=(p[j+2]-low)*invHeight;
    const reach=Math.hypot(p[j],p[j+1])*invRadius;
    // Recessed, inward-facing lobes see less sky than the exposed rim.
    const open=((p[j]*x+p[j+1]*y)*invRadius+.55*z)/mag;
    const gain=Math.min(1.08,.74+.14*height+.18*reach+.105*open);
    for(const k of ids){
      const a=x*weight+n[k]*(1-smooth), b=y*weight+n[k+1]*(1-smooth), c=z*weight+n[k+2]*(1-smooth);
      const scale=127/Math.max(.01,Math.hypot(a,b,c));
      n[k]=Math.round(a*scale); n[k+1]=Math.round(b*scale); n[k+2]=Math.round(c*scale);
      if(color && !palm){
        const i=k/3;
        color.setXYZ(i,Math.min(1,color.getX(i)*gain),Math.min(1,color.getY(i)*gain),Math.min(1,color.getZ(i)*gain));
      }
    }
  }
}

export function prepareSurfaces(group){
  const seen=new Set();
  for(const {geometry,name} of group.children){
    if(!geometry?.attributes.surfaceType || geometry.index || seen.has(geometry))continue;
    seen.add(geometry);
    if(/^苗圃_/.test(name)) smoothCrown(geometry,name.includes('_palm_'));
    else paneTags(geometry);
  }
}
