// Render README animations: node assets/src/render.mjs [--still] [scene ...]
// Opens scenes.html in Chrome, steps seek(t) at FPS, writes assets/<scene>-<theme>.gif (or .png with --still).
import { chromium } from '/opt/homebrew/lib/node_modules/@playwright/cli/node_modules/playwright/index.mjs';
import { execFileSync } from 'child_process';
import fs from 'fs';
import path from 'path';

const here = path.dirname(new URL(import.meta.url).pathname);
const assets = path.dirname(here);
const args = process.argv.slice(2);
const still = args.includes('--still');
const names = args.filter(a => !a.startsWith('--'));
const SCENES = names.length ? names : ['hero', 'ledger', 'handover', 'orbit', 'recall'];
const FPS = 20, HOLD = 4.5;

const b = await chromium.launch({ channel: 'chrome' });
for (const scene of SCENES) for (const theme of ['light', 'dark']) {
  const p = await b.newPage({ viewport: { width: 1280, height: 700 }, deviceScaleFactor: 2 });
  await p.goto(`file://${here}/scenes.html?scene=${scene}&theme=${theme}&t=0`);
  await p.evaluate(() => document.fonts.ready);
  const { DUR, H } = await p.evaluate(() => ({ DUR: window.DUR, H: window.H }));
  const clip = { x: 0, y: 0, width: 1280, height: H };
  const out = `${assets}/${scene}-${theme}`;
  if (still) { await p.evaluate(d => seek(d), DUR); await p.screenshot({ path: out + '.png', clip }); await p.close(); continue; }
  const tmp = fs.mkdtempSync(`${here}/.frames-`);
  const n = Math.round(DUR * FPS);
  for (let i = 0; i <= n; i++) {
    await p.evaluate(t => seek(t), i / FPS);
    await p.screenshot({ path: `${tmp}/f${String(i).padStart(4, '0')}.png`, clip });
  }
  await p.close();
  // last frame holds; palette per clip; downscale 2x render to 1280 wide
  const vf = `tpad=stop_mode=clone:stop_duration=${HOLD},scale=1280:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle`;
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', `${tmp}/f%04d.png`, '-vf', vf, '-loop', '0', out + '.gif']);
  fs.rmSync(tmp, { recursive: true });
  console.log(scene, theme, (fs.statSync(out + '.gif').size / 1024).toFixed(0) + ' KB');
}
await b.close();
