const marks = {
  fly: '<path d="m3 20 8.4-17a.7.7 0 0 1 1.2 0L21 20l-9-5-9 5ZM12 15v-5"/>',
  campus: '<path d="M2 19h20M4 17v-4.5c1-4 4-5 7-5m9 9.5v-4.5c-1-4-4-5-7-5M11 17V3h2v14M3 17h18"/>',
  orbit: '<path d="m2.5 12 9.5-5 9.5 5-9.5 5-9.5-5ZM7 15v3m10-3v3M12 4v3"/>',
  walk: '<circle cx="13.4" cy="4.5" r="1.7"/><path d="m7 10 4.8-2.2 2.7 4.1 3.2.8m-6-4.7-1.5 5 4.1 3.5 1.8 4m-6-7.5-1.4 4.2L5 21"/>',
  pin: '<path d="M19 10c0 5-7 10-7 10S5 15 5 10a7 7 0 0 1 14 0Z"/><circle cx="12" cy="10" r="2"/>',
  tag: '<path d="M3.5 13.5 13.6 3.4h6.8v6.8L10.3 20.3 3.5 13.5Z"/><circle cx="16.7" cy="7.1" r="1.1"/>',
  map: '<path d="m3 5 6-2 6 2 6-2v16l-6 2-6-2-6 2V5Zm6-2v16m6-14v16"/>',
  expand: '<path d="M13 4h7v7m0-7-6 6M4 13v7h7m-7 0 6-6"/>',
  rain: '<path d="M7 14H6a4 4 0 0 1 0-8 6 6 0 0 1 11 1 3.5 3.5 0 0 1 1 7h-1m-8-2L7 17m7-5-3 8m7-3-1 3"/>',
  wind: '<path d="M4 8h9c4 0 4-5 1-5-1.4 0-2.3.8-2.5 2M2 12h16c4.3 0 4.3-5 1.4-5m-14 9H13c3.6 0 3.6 5 .5 5-1.5 0-2.3-.8-2.6-1.5"/>',
  clear: '<path d="M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5M7 12h10M12 7v10"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M19 5l-1.4 1.4M6.4 17.6 5 19"/>',
  dusk: '<path d="M3 17h18M6 21h12M7 17a5 5 0 1 1 10 0M12 3v3M4 8l2 2m14-2-2 2"/>',
  moon: '<path d="M20 15A8.5 8.5 0 0 1 9 4a8.5 8.5 0 1 0 11 11Z"/><path d="M17 4v4m-2-2h4"/>',
  camera: '<path d="M3 7h4l2-2h6l2 2h4v12H3V7Z"/><circle cx="12" cy="13" r="3.2"/>',
  full: '<path d="M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5"/>',
  close: '<path d="m6 6 12 12M6 18 18 6"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  reset: '<path d="M3 11a9 9 0 1 1 2.5 7M3 5v6h6"/><circle cx="12" cy="12" r="1.2"/>',
  left: '<path d="m15 6-6 6 6 6"/>',
  right: '<path d="m9 6 6 6-6 6"/>',
  up: '<path d="m6 15 6-6 6 6"/>',
  down: '<path d="m6 9 6 6 6-6"/>',
  play: '<path d="M8 5.5v13l10-6.5-10-6.5Z" fill="currentColor" stroke="none"/>',
  pause: '<path d="M9 5v14m6-14v14" stroke-width="2.5"/>',
  tour: '<path d="M3 10a9 9 0 1 1 2 8M3 5v5h5m3-2 5 4-5 4V8Z"/>',
  info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11.5v5m0-8.5v.2"/>',
  eye: '<path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6Z"/><circle cx="12" cy="12" r="2.4"/>',
  more: '<path d="M5 12h.1m6.9 0h.1m6.9 0h.1" stroke-width="3"/>',
  search: '<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 5 5"/>',
  book: '<path d="M12 6v14m0-14C9 4 5.5 4 3 5v13c3-1 6-1 9 2 3-3 6-3 9-2V5c-2.5-1-6-1-9 1Z"/>',
  sport: '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5v17m-8.5-8.5h17M6 6c5 1 5 11 0 12M18 6c-5 1-5 11 0 12"/>',
  door: '<path d="M4 21h16M6 21V4h10v17M16 4l3 2v15m-6-8h.1"/>',
  exit: '<path d="M13 4H5v16h8m-3-8h11m-4-4 4 4-4 4"/>',
  buildings: '<path d="M3 20h18M5 20V9h6v11m0-14h7v14m-4-11v1m0 3v1m0 3v1M8 13v1m0 3v1"/>',
  bowl: '<path d="M3 12h18c-1.2 4.3-4 6.6-7 7h-4c-3-.4-5.8-2.7-7-7Zm6 7-.5 1.5h7L15 19m-6-9 8-5m-3 5 6-3"/>',
};

export function icon(name) {
  if (!marks[name]) throw new Error(`Unknown icon ${name}`);
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${marks[name]}</svg>`;
}

export function mountIcons(root) {
  root.querySelectorAll('[data-icon]').forEach((element) => {
    element.insertAdjacentHTML('afterbegin',icon(element.dataset.icon));
  });
}
