// The seat rows are too high for walking. The narrow aisle steps are
// represented by constant-slope walkable strips between their exact landings.
export function prepareGrounds(features) {
  const solids=[], surfaces=[], occluders=[];
  for (const {name,center:[cx,cy],angle} of features.filter(f=>f.name.endsWith('田径场'))) {
    const south=name==='南区田径场';
    const co=Math.cos(angle),si=Math.sin(angle);
    const xy=(u,v)=>[cx+co*u-si*v,cy+si*u+co*v];
    function wall(x0,x1,y0,y1,height=0,base=0) {
      const box=[...xy((x0+x1)/2,(y0+y1)/2),Math.abs(x1-x0),Math.abs(y1-y0),angle];
      solids.push(box);
      if(height) occluders.push([...box,base,height,name]);
    }
    function grade(x0,x1,y0,y1,z0,z1=z0){
      const a=[...xy(x0,y0),z0],b=[...xy(x1,y0),z0],c=[...xy(x1,y1),z1],d=[...xy(x0,y1),z1];
      surfaces.push([...a,...b,...c],[...c,...d,...a]);
    }
    for(const sign of [-1,1]){
      wall(sign*52.39,sign*54.66,-3.79,3.79);
      for(const side of [-1,1]){
        const x=74*sign,y=36.55*side;
        wall(x-.73,x+.73,y-.73,y+.73);
      }
    }
    if(south) {
      grade(-48.2,48.2,-51.18,-69.85,.24);
      grade(-47,47,54.05,64.7,.15);
      for (const side of [-1,1]){
        wall(22.8*side-3.26,22.8*side+3.26,-48.96,-51.2,2.32);
        for (const [a,b] of [[14.9,31.2],[32.9,44.9]]) {
          wall(side*(a+.1),side*(b-.1),-53.31,-62.02,4.6);
        }
        for (const [a,b] of [[13.15,14.9],[31.2,32.9]]){
          grade(side*a,side*b,-49.5,-50.04,.055,.24);
          grade(side*a,side*b,-50.04,-53.38,.24,2.14);
          grade(side*a,side*b,-53.38,-62.02,2.14,5.34);
          wall(side*(a+b)/2-.028,side*(a+b)/2+.028,-50.04,-61.93);
        }
      }
      wall(-13.06,13.06,-53.31,-62.02,5.4);
      grade(-44.9,44.9,-62.02,-64.25,5.34);
      wall(-44.9,44.9,-64.04,-64.27,6.17);
      for(let i=0;i<7;i++)wall(-45.97+i*15.2,-45.23+i*15.2,-73.09,-72.41);
      occluders.push([...xy(0,-62.8),91.2,20.7,angle,8.8,11.85,name]);
      for (const [a,b] of [[-43,-23.4],[-21.6,-.9],[.9,21.6],[23.4,43]])
        wall(a+.12,b-.12,54.84,61.91,2.4);
      for (const x of [-22.5,0,22.5]){
        grade(x-.9,x+.9,55.2,61.92,.15,2.58);
        wall(x-.03,x+.03,55.2,61.92);
      }
      grade(-43,43,61.92,63.25,2.58);
      wall(-43,43,63.08,63.16);
    }else{
      grade(-70.45,70.45,51.30,66,.23);
      for (const s of [-1,1]){
        for (const [a,b] of [[19.65,34.85],[36.45,53.31],[54.90,68.65]])
          wall(s*(a+.15),s*(b-.15),52.51,60.08,3.35);
        for(const [a,b] of [[18.01,19.65],[34.85,36.45],[53.31,54.90],[68.65,70.35]]){
          grade(s*a,s*b,52.76,60.11,.23,3.38);
          wall(s*(a+b)/2-.027,s*(a+b)/2+.027,52.76,60.11);
        }
        grade(s*19.65,s*68.65,60.11,62.8,3.38);
        wall(s*18.01,s*70.35,62.6,62.65);
      }
      grade(-16.26,16.26,58.79,60.83,.23,.8);
      wall(-18.01,18.01,60.77,69.5,6.41);
      occluders.push([...xy(0,63.1),38.9,13.75,angle,7.73,8.84,name]);
    }
  }
  return {solids,surfaces,occluders};
}
