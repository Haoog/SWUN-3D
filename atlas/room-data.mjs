import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { validateExport } from './data.mjs';
import { roomEntries, validateRoom } from './src/rooms.js';

export async function prepareRooms(directory) {
  const definitions = Object.entries(roomEntries);
  let bytes;
  let manifest;
  try {
    bytes = await readFile(resolve(directory,'rooms.json'));
    manifest = JSON.parse(bytes.toString('utf8'));
    if (!Array.isArray(manifest)) throw new Error('应为包含两处室内元数据的数组。');
  } catch (error) {
    const hint = error.code==='ENOENT' ? '缺少 rooms.json' : `无法读取 rooms.json（${error.message}）`;
    return { records:[], slots:'', notices:[`本次只打包室外漫游：${hint}。补齐 work/rooms/rooms.json、reading.gz 和 lecture.gz 后重新构建。`] };
  }

  const notices = [];
  const rooms = await Promise.all(definitions.map(async ([id,{title}]) => {
    try {
      const meta = validateRoom(manifest.find((item)=>item?.id===id),id);
      const packed = await readFile(resolve(directory,id+'.gz'));
      validateExport(JSON.parse(gunzipSync(packed).toString('utf8')));
      return {meta:{...meta,sha256:createHash('sha256').update(packed).digest('hex')},packed};
    } catch (error) {
      const hint = error.code==='ENOENT' ? `缺少 ${id}.gz` : error.message;
      return {warning:`${title}未打包：${hint}。请检查 work/rooms 后重新构建。`};
    }
  }));
  const records = [];
  const scripts = [];
  for (const room of rooms) {
    if (room.warning) notices.push(room.warning);
    else {
      records.push(room.meta);
      scripts.push(`<script id="room-${room.meta.id}-data" type="application/octet-stream">${room.packed.toString('base64')}</script>`);
    }
  }
  return {records,slots:scripts.join('\n  '),notices,
    digest:createHash('sha256').update(bytes).digest('hex')};
}
