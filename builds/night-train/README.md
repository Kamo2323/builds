# Night Train

[![A still from Night Train](still.jpg)](https://x.com/SnooptyX/status/2135148967407263746)

A 57 second flight through a night train where every carriage opens into another world. The camera never cuts.

| | |
| --- | --- |
| Model | Opus 5.6 |
| Posted | 22 December 2026 |
| Made with | Three.js, Python, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2135148967407263746) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need Node, Google Chrome, FFmpeg and Python with NumPy and SciPy. Set `CHROME` if Chrome is not in its usual place.

```sh
cd code
npm install
python audio/mix.py
node gpu.mjs film out/final 1920 48 lossless
./join.sh out/final night-train.mp4
```

The picture and the soundtrack are all made in code. `node still.mjs` renders single frames, which is the fast way to look around.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [three.js 0.188.0](https://github.com/mrdoob/three.js) | three.js authors | MIT |
