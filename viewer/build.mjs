import { randomUUID } from 'node:crypto';
import { readFile, rename, rm, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';
import { build } from 'esbuild';
import { validateScene } from './src/model.js';

const ROOT = dirname(fileURLToPath(import.meta.url));

export async function assembleHtml(sceneFile, outputFile) {
  const input = await readFile(sceneFile).catch((error) => {
    if (error.code === 'ENOENT') {
      throw new Error(`场景文件不存在。请先生成 ${sceneFile}`);
    }
    throw error;
  });
  try {
    validateScene(JSON.parse(gunzipSync(input).toString('utf8')));
  } catch (error) {
    throw new Error(`场景文件无法打包。 ${error.message}`, { cause: error });
  }

  const [template, style, threeLicense, buildLicense, bundle] = await Promise.all([
    readFile(resolve(ROOT, 'index.html'), 'utf8'),
    readFile(resolve(ROOT, 'style.css'), 'utf8'),
    readFile(resolve(ROOT, 'node_modules/three/LICENSE'), 'utf8'),
    readFile(resolve(ROOT, 'node_modules/esbuild/LICENSE.md'), 'utf8'),
    build({
      absWorkingDir: ROOT,
      entryPoints: ['src/viewer.js'],
      bundle: true,
      format: 'iife',
      platform: 'browser',
      target: 'es2022',
      minify: true,
      legalComments: 'eof',
      write: false,
    }),
  ]);
  const notices = `Three.js\n\n${threeLicense.trim()}\n\nBuild tool: esbuild\n\n${buildLicense.trim()}`;
  const slots = {
    INLINE_STYLE: style,
    SCENE_DATA: input.toString('base64'),
    LICENSE_NOTICES: notices.replace(/<\/script/gi, '<\\/script'),
    INLINE_SCRIPT: bundle.outputFiles[0].text,
  };
  const html = template.replace(/<!-- ([A-Z_]+) -->/g, (slot, key) => slots[key] ?? slot);

  const stageFile = resolve(ROOT, `.campus-${randomUUID()}.tmp`);
  try {
    await writeFile(stageFile, html, 'utf8');
    await rename(stageFile, outputFile);
  } finally {
    await rm(stageFile, { force: true });
  }
  return Buffer.byteLength(html, 'utf8');
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const source = resolve(ROOT, '../work/scene.gz');
  const destination = resolve(ROOT, '../outputs/民大校园漫游.html');
  try {
    const bytes = await assembleHtml(source, destination);
    console.log(`已生成 ${destination}（${(bytes / 1024 / 1024).toFixed(2)} MiB）`);
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
