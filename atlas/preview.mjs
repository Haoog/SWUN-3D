// A local QA server for browsers that decline media or assets loaded from file URLs.
// Only the explicit page, its sibling videos, and files under ./assets/ are served.
import { filmFiles } from './src/film.js';
import { createServer } from 'node:http';
import { stat } from 'node:fs/promises';
import { createReadStream } from 'node:fs';
import { resolve, dirname, extname, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { pipeline } from 'node:stream';

const assetMimeTypes = {
  '.json': 'application/json; charset=utf-8',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.gz': 'application/gzip',
};

export function rangeOf(header,size) {
  if(!header) return {start:0,end:size-1,partial:false};
  const found=/^bytes=(\d*)-(\d*)$/i.exec(header.trim());
  if(!found || (!found[1]&&!found[2]))return null;
  const start=found[1]?Number(found[1]):Math.max(0,size-Number(found[2]));
  const end=found[1]&&found[2]?Math.min(size-1,Number(found[2])):size-1;
  if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start>=size||end<start)return null;
  return {start,end,partial:true};
}
export function serverFor(html) {
  const baseDir = dirname(resolve(html));
  const assetRoot = resolve(baseDir, 'assets');
  const files=new Map([['/',[resolve(html),'text/html; charset=utf-8']]]);
  for(const src of Object.values(filmFiles)){
    const name=src.slice(2);
    files.set('/'+encodeURIComponent(name),[resolve(baseDir,name),'video/mp4']);
  }
  const resolveEntry = (urlPath) => {
    const direct = files.get(urlPath);
    if (direct) return direct;
    if (!urlPath.startsWith('/assets/')) return null;
    let relative;
    try {
      relative = decodeURIComponent(urlPath.slice('/assets/'.length));
    } catch {
      return null;
    }
    if (!relative || relative.includes('\0') || relative.includes('\\')) return null;
    const target = resolve(assetRoot, relative);
    if (!target.startsWith(assetRoot + sep)) return null;
    const type = assetMimeTypes[extname(target).toLowerCase()];
    return type ? [target, type] : null;
  };
  return createServer(async (req,res)=>{
    const item=resolveEntry(req.url.split('?')[0]);
    if(!item || !['GET','HEAD'].includes(req.method))return res.writeHead(404).end();
    const [path,type]=item;
    const file=await stat(path).catch(()=>null);
    if(!file?.isFile())return res.writeHead(404).end();
    const selection=rangeOf(req.headers.range,file.size);
    if(!selection)return res.writeHead(416,{'Content-Range':'bytes */'+file.size}).end();
    const {start,end,partial}=selection;
    const headers={'Content-Type':type,'Cache-Control':'no-store','Accept-Ranges':'bytes',
      'Content-Length':end-start+1,'X-Content-Type-Options':'nosniff','Cross-Origin-Resource-Policy':'same-origin'};
    if(partial)headers['Content-Range']=`bytes ${start}-${end}/${file.size}`;
    res.writeHead(partial?206:200,headers);
    if(req.method==='HEAD')return res.end();
    pipeline(createReadStream(path,{start,end}),res,err=>{
      if(err && !['ERR_STREAM_PREMATURE_CLOSE','ECONNRESET','EPIPE'].includes(err.code))console.error(err.message);
    });
  });
}

if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const path=resolve(process.argv[2]??'outputs/实景校准版/漫游民大.html');
  if(!(await stat(path)).isFile() || !path.endsWith('.html'))throw Error('请选择已打包的漫游网页。');
  const port=Number(process.argv[3]??47431);
  const server=serverFor(path);
  server.listen(port,'127.0.0.1',()=>console.log('http://127.0.0.1:'+server.address().port+'/'));
}
