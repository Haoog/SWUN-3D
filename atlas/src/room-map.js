const pretty = (value) => Number(value.toFixed(3));

export function createRoomMap(container) {
  let arrow;
  let marker;
  function layout({bounds,steps,blocks,spawn}) {
    const [left,front,right,back] = bounds;
    const margin = .55;
    const rect = ([x0,y0,x1,y1],fill,stroke='none') =>
      `<rect x="${x0}" y="${-y1}" width="${pretty(x1-x0)}" height="${pretty(y1-y0)}" fill="${fill}" stroke="${stroke}" stroke-width=".08"/>`;
    const stepsArt = steps.map((step) => rect(step,`hsl(38 24% ${pretty(89-step[4]*11)}%)`)).join('');
    const furnitureArt = blocks.map((box) => rect(box,'#718477','#536b5a')).join('');
    const [x,y] = spawn;

    container.innerHTML = `<svg viewBox="${left-margin} ${-back-margin} ${right-left+margin*2} ${back-front+margin*2}" aria-hidden="true">
      <rect x="${left}" y="${-back}" width="${right-left}" height="${back-front}" rx=".13" fill="#e6e8d5"/>
      ${stepsArt}${furnitureArt}
      <rect x="${left}" y="${-back}" width="${right-left}" height="${back-front}" rx=".13" fill="none" stroke="#46614d" stroke-width=".19"/>
      <g transform="translate(${x} ${-y})"><circle r=".45" stroke="#8f7644" stroke-width=".12" fill="#efdb9c"/><path d="M-.18 0H.18" stroke="#6b562c" stroke-width=".12"/></g>
      <g class="room-map-marker"><circle r=".61" fill="#244938" stroke="#ffffee" stroke-width=".15"/>
        <path d="M0-.9 .40 .17 0-.04-.40 .17Z" fill="#ffedb8" stroke="#244938" stroke-width=".09" class="room-map-arrow"/>
      </g>
    </svg>`;
    arrow = container.querySelector('.room-map-arrow');
    marker = container.querySelector('.room-map-marker');
  }

  function point(x,y,yaw) {
    marker?.setAttribute('transform',`translate(${pretty(x)} ${pretty(-y)})`);
    arrow?.setAttribute('transform',`rotate(${pretty(yaw*180/Math.PI)})`);
  }

  return {layout,point};
}
