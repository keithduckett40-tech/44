import * as esbuild from 'esbuild';
import { cpSync, mkdirSync, rmSync } from 'node:fs';

const watch = process.argv.includes('--watch');
rmSync('dist', { recursive: true, force: true });
mkdirSync('dist/client', { recursive: true });
const copyStatic = () => {
  cpSync('src/client/index.html', 'dist/client/index.html');
  cpSync('src/client/style.css', 'dist/client/style.css');
};
copyStatic();

const client = {
  entryPoints: ['src/client/main.ts'],
  outfile: 'dist/client/main.js',
  bundle: true,
  format: 'esm',
  platform: 'browser',
  target: 'es2020',
  minify: !watch,
  conditions: ['browser'],
  logLevel: 'info',
};
const server = {
  entryPoints: ['src/server/index.ts'],
  outfile: 'dist/server/index.cjs',
  bundle: true,
  format: 'cjs',
  platform: 'node',
  target: 'node22',
  logLevel: 'info',
};

if (watch) {
  const c = await esbuild.context({ ...client, plugins: [{ name: 'static', setup(b) { b.onEnd(copyStatic); } }] });
  const s = await esbuild.context(server);
  await Promise.all([c.watch(), s.watch()]);
} else {
  await Promise.all([esbuild.build(client), esbuild.build(server)]);
}
