// Renders the data-driven template frame by frame and encodes with the narration.
// node render.js TEMPLATE VIDEO_JSON TIMELINE_JSON NARRATION_WAV OUT_MP4
// node render.js TEMPLATE VIDEO_JSON TIMELINE_JSON NARRATION_WAV OUT_PREFIX --stills t1,t2,...
let pw;
try { pw = require('playwright'); } catch (e) {
  for (const p of ['/usr/local/lib/node_modules/playwright', '/usr/lib/node_modules/playwright', '/opt/node22/lib/node_modules/playwright']) { try { pw = require(p); break; } catch (_) {} }
}
if (!pw) { console.error('playwright not found'); process.exit(1); }
const { spawn } = require('child_process'); const fs = require('fs'); const path = require('path');
(async () => {
  const [tpl, vjson, tjson, wav, out] = process.argv.slice(2, 7);
  const si = process.argv.indexOf('--stills');
  const video = JSON.parse(fs.readFileSync(vjson)); const tl = JSON.parse(fs.readFileSync(tjson));
  const total = tl.scenes.at(-1).end; const fps = 30;
  const b = await pw.chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  await p.goto('file://' + path.resolve(tpl)); await p.evaluate(([v, t]) => setup(v, t), [video, tl]);
  if (si > 0) {
    const ts = process.argv[si + 1].split(',');
    for (let i = 0; i < ts.length; i++) { await p.evaluate(t => render(t), +ts[i]); await p.screenshot({ path: `${path.dirname(out)}/still_${i}.png` }); }
    await b.close(); return;
  }
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '' + fps, '-c:v', 'mjpeg', '-i', '-', '-i', wav,
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '160k', '-shortest', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const N = Math.ceil(total * fps);
  for (let i = 0; i < N; i++) {
    await p.evaluate(t => render(t), i / fps);
    const buf = await p.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 600 === 0) console.log(`frame ${i}/${N}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
})();
