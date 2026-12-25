# Night Train, head to head

[![A still from Night Train, head to head](still.jpg)](https://x.com/SnooptyX/status/2133938492904480860)

One unbroken camera move through a night train. The left film is Night Train, first run. The right film is Vesper II, made for this comparison.

| | |
| --- | --- |
| Model | Fable 5.2 (routed), unconfirmed, vs GPT-6.3 Astra |
| Posted | 18 December 2026 |
| Made with | Three.js, Python, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2133938492904480860) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Node, Google Chrome, FFmpeg and Python with NumPy, SciPy and Pillow.

```sh
cd code
npm ci
npm run render
python3 music.py
sh finish.sh
```

This folder has the right film. The left film is in [night-train-first](../night-train-first). The two prompts were not the same. The left film came out of a longer chat, and the right one got a tighter brief with the left film's timings. [code/README.md](code/README.md) explains the shot timing.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [three.js](https://github.com/mrdoob/three.js) | three.js authors | MIT |
