// Encode the PNG sequence into out/film.mp4 (H.264, yuv420p, CRF 16, no audio) and copy the stills.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dir = path.join(root, process.argv[2] || 'frames');
const out = path.join(root, 'out');
fs.mkdirSync(out, { recursive: true });
const n = fs.readdirSync(dir).filter((f) => /^f_\d{4}\.png$/.test(f)).length;
console.log('frames found:', n);
if (n !== 1200) { console.error('expected 1200 frames, found ' + n); if (!process.argv.includes('--force')) process.exit(1); }
const r = spawnSync('ffmpeg', ['-y', '-framerate', '60', '-i', path.join(dir, 'f_%04d.png'),
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p',
  '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos',
  '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
  '-an', '-movflags', '+faststart', path.join(out, 'film.mp4')], { stdio: 'inherit' });
if (r.status !== 0) process.exit(r.status);
for (const [sec, tag] of [[2, '02'], [6, '06'], [11, '11'], [16, '16'], [19, '19']]) {
  const f = String(sec * 60).padStart(4, '0');
  fs.copyFileSync(path.join(dir, `f_${f}.png`), path.join(out, `still-${tag}.png`));
}
const p = spawnSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries', 'stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_read_frames,duration', '-of', 'default=nw=1', path.join(out, 'film.mp4')], { encoding: 'utf8' });
console.log(p.stdout);
