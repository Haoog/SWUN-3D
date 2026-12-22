import { createHash, randomUUID } from 'node:crypto';
import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { gunzipSync, gzipSync } from 'node:zlib';
import { build, transform } from 'esbuild';
import { prepareAtlas, validateExport } from './data.mjs';
import { prepareRooms } from './room-data.mjs';

const root = dirname(fileURLToPath(import.meta.url));
export const defaults = {
  scene: resolve(root, '../work/scene.gz'),
  report: resolve(root, '../work/report.json'),
  output: resolve(root, '../work/atlas/index.html'),
  rooms: resolve(root, '../work/rooms'),
};

const escapeScript = (value) => value.replace(/<\/script/gi, '<\\/script');
const normalizeAssetBase = (value) => value.endsWith('/') ? value : `${value}/`;
const cspOriginsFor = (base) => {
  try {
    const origin = new URL(base).origin;
    return origin && origin !== 'null' ? ` ${origin}` : '';
  } catch {
    return '';
  }
};

export async function assembleHtml(options = {}) {
  const { scene, report, output, rooms, movies = true, splitAssets = false,
    assetBase = './assets/', assetVersion } = { ...defaults, ...options };
  const publicAssetBase = normalizeAssetBase(assetBase);
  const [sceneBytes, reportBytes, plan] = await Promise.all([
    readFile(scene), readFile(report), readFile(resolve(root, '../src/plan.py'), 'utf8'),
  ]);
  const domeBytes=await readFile(resolve(dirname(scene),'atlas/sky.jpg'))
    .catch(e=>{ if(e.code!=='ENOENT')throw e; return null; });
  const computedVersion = splitAssets
    ? createHash('sha256').update(sceneBytes).update(reportBytes).update(domeBytes ?? Buffer.alloc(0)).digest('hex').slice(0, 12)
    : '';
  const effectiveVersion = assetVersion === undefined ? computedVersion : assetVersion;
  const assetQuery = effectiveVersion ? `?v=${encodeURIComponent(effectiveVersion)}` : '';
  const indoor = await prepareRooms(rooms, {splitAssets, assetBase:publicAssetBase, assetQuery});
  const sceneData = validateExport(JSON.parse(gunzipSync(sceneBytes).toString('utf8')));
  const atlasData = prepareAtlas(sceneData, JSON.parse(reportBytes.toString('utf8')), plan, {
    scene: createHash('sha256').update(sceneBytes).digest('hex'),
    report: createHash('sha256').update(reportBytes).digest('hex'),
    rooms: indoor.digest,
  });
  const lamps = await readFile(resolve(dirname(scene),'film/practicals.json'),'utf8')
    .then(JSON.parse).catch((e) => {
      if(e.code!=='ENOENT') throw e;
      return {points:[],rails:[]};
    });
  const flight = !movies ? null : await readFile(resolve(dirname(scene),'film/route.json'),'utf8')
    .then(JSON.parse).catch(e=>{ if(e.code!=='ENOENT')throw e; return null; });
  const life=await readFile(resolve(dirname(scene),'life/life.json'),'utf8')
    .then(JSON.parse).catch(e=>{ if(e.code!=='ENOENT')throw e; return null; });
  const traffic=await readFile(resolve(dirname(scene),'traffic-web/traffic.json'),'utf8')
    .then(JSON.parse).catch(e=>{ if(e.code!=='ENOENT')throw e; return null; });
  const dome=domeBytes?.toString('base64') ?? null;
  const [template, style, threeLicense, esbuildLicense, bundle] = await Promise.all([
    readFile(resolve(root, 'index.html'), 'utf8'),
    readFile(resolve(root, 'style.css'), 'utf8').then((data) => transform(data, { loader:'css', minify:true })),
    readFile(resolve(root, 'node_modules/three/LICENSE'), 'utf8'),
    readFile(resolve(root, 'node_modules/esbuild/LICENSE.md'), 'utf8'),
    build({
      absWorkingDir: root,
      plugins: [{
        name:'atlas-locked-three',
        setup(bundle) {
          bundle.onResolve({filter:/^three(?:\/|$)/},(request) => {
            if (request.pluginData?.lockedThree) return;
            return bundle.resolve(request.path,{
              resolveDir:root, kind:request.kind, pluginData:{lockedThree:true},
            });
          });
        },
      }],
      entryPoints: ['src/main.js'],
      define: { __ATLAS_MOVIES__: String(movies) },
      bundle: true,
      format: 'iife',
      platform: 'browser',
      target: 'es2022',
      minify: true,
      legalComments: 'eof',
      write: false,
    }),
  ]);
  const emblem = await readFile(resolve(root, 'assets/swun-emblem.png'));
  const metadata = { ...atlasData, lamps, flight, life, traffic, dome, rooms: indoor.records };
  let details = '';
  let detailsBytes = null;
  if (!movies || splitAssets) {
    // Keep the public index readable without inflating geometry or simulation data.
    const layers = {};
    for (const key of ['walkSurfaces','riverCrossings','gardenCrossings','gardenPaths','banks',
      'life','traffic','lamps','trees','paths','solids','occluders','features','waters']) {
      layers[key] = metadata[key];
      delete metadata[key];
    }
    detailsBytes = gzipSync(JSON.stringify(layers), { level: 9 });
    if (!splitAssets) {
      details = `<script id="atlas-details" type="application/octet-stream">${detailsBytes.toString('base64')}</script>`;
    }
  }

  const destination = resolve(output);
  const assets = {};
  if (splitAssets) {
    const assetDirectory = resolve(dirname(destination), 'assets');
    await mkdir(assetDirectory, { recursive:true });
    const writeAsset = async (name, bytes) => {
      if (!bytes) return null;
      const digest = createHash('sha256').update(bytes).digest('hex');
      await writeFile(resolve(assetDirectory, name), bytes);
      return {url:`${publicAssetBase}${name}${assetQuery}`, sha256:digest, bytes:bytes.length};
    };
    // Keep the gzip payload while using a JSON public MIME type. Some browser
    // clients block cross-origin binary downloads before fetch can read the
    // bytes. DecompressionStream still receives the original gzip data.
    assets.scene = await writeAsset('scene.json', sceneBytes);
    assets.details = await writeAsset('atlas-details.json', detailsBytes);
    assets.sky = await writeAsset('sky.jpg', domeBytes);
    assets.rooms = {};
    for (const asset of indoor.assets ?? []) {
      assets.rooms[asset.id] = await writeAsset(asset.name, asset.packed);
    }
    metadata.assets = assets;
    metadata.dome = assets.sky?.url ?? null;
  }
  const slots = {
    CSP_ORIGINS: cspOriginsFor(publicAssetBase),
    INLINE_STYLE: style.code,
    SCENE_DATA: splitAssets ? '' : sceneBytes.toString('base64'),
    ATLAS_DATA: escapeScript(JSON.stringify(metadata)),
    ATLAS_DETAILS: details,
    ROOM_DATA: splitAssets ? '' : indoor.slots,
    SCENE_URL: assets.scene?.url ?? '',
    DETAILS_URL: assets.details?.url ?? '',
    SKY_URL: assets.sky?.url ?? '',
    SWUN_EMBLEM: `data:image/png;base64,${emblem.toString('base64')}`,
    LICENSE_NOTICES: escapeScript(`Three.js\n\n${threeLicense.trim()}\n\nBuild tool: esbuild\n\n${esbuildLicense.trim()}`),
    INLINE_SCRIPT: escapeScript(bundle.outputFiles[0].text),
  };
  const html = template
    .replace(/<!-- MOVIES -->([\s\S]*?)<!-- END_MOVIES -->/g, movies ? '$1' : '')
    .replace(/<!-- ([A-Z_]+) -->/g, (slot, key) => slots[key] ?? slot);
  await mkdir(dirname(destination), { recursive:true });
  const temporary = resolve(dirname(destination), `.atlas-${randomUUID()}.tmp`);
  try {
    await writeFile(temporary, html, 'utf8');
    await rename(temporary, destination);
  } finally {
    await rm(temporary, {force:true});
  }
  return { output: destination, bytes: Buffer.byteLength(html), places: atlasData.places.length,
    rooms: indoor.records.length, notices: indoor.notices, digest: atlasData.digest, assets };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const { values } = parseArgs({ options: {
      'no-movies':{type:'boolean'},
      'split-assets':{type:'boolean'}, 'asset-base':{type:'string'}, 'asset-version':{type:'string'},
      output:{type:'string',short:'o'}, scene:{type:'string'}, report:{type:'string'}, rooms:{type:'string'}, help:{type:'boolean',short:'h'},
    } });
    if (values.help) {
      console.log('node atlas/build.mjs [--no-movies] [--split-assets] [--asset-base URL] [--asset-version VERSION] [--output 路径] [--scene work/scene.gz] [--report work/report.json] [--rooms work/rooms]');
    } else {
      const result = await assembleHtml({ ...values, movies: !values['no-movies'],
        splitAssets: Boolean(values['split-assets']), assetBase: values['asset-base'], assetVersion: values['asset-version'] });
      console.log(`已生成 ${result.output}（${(result.bytes/1048576).toFixed(2)} MiB，${result.places} 处地点，${result.rooms} 处室内）`);
      console.log(`场景 ${result.digest.scene.slice(0,12)}  平面数据 ${result.digest.report.slice(0,12)}`);
      if (result.digest.rooms) console.log(`室内元数据 ${result.digest.rooms.slice(0,12)}`);
      result.notices.forEach((notice) => console.warn(notice));
    }
  } catch (error) {
    console.error(`未能生成漫游网页。 ${error.message}`);
    process.exitCode = 1;
  }
}
