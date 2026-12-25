# Vesper II

One continuous camera move through five carriages. Three.js draws the geometry and shaders. Python synthesizes the music, effects and stereo reverb. The render uses no external media.

## Render on macOS

The original render used Apple Silicon, Google Chrome, Node 24, Python 3.11 and FFmpeg. Install FFmpeg with libx264 and make sure ffprobe is on your path. Set CHROME_PATH if Chrome lives outside Applications.

Run these commands in the directory that contains this file.

```sh
npm ci
python3 -m venv .venv
.venv/bin/python -m pip install numpy==2.4.6 scipy==1.17.1 pillow==13.0.0
npm run render
.venv/bin/python music.py
sh finish.sh
.venv/bin/python review.py Vesper-II.mp4
```

The renderer writes picture.mp4. The score generator writes score.wav. The last two commands create Vesper-II.mp4 and a contact sheet named grid.jpg. Running the commands again replaces those outputs.

To check individual frames, pass an output prefix, the width in pixels, the number of samples and the times in seconds.

```sh
node render.mjs proof 960 4 0 4.5 7.5 15 22.5 26.5 30 37.5 45 56
```

## Shot timing

The array named keys in vesper.js sets position, yaw, pitch, roll and vertical field of view. The camera runs on a cubic curve through those keys. The clock advances by one thirtieth of a second per output frame. The first frame is zero. Each frame averages 16 samples over a 12.5 ms shutter interval.

| Frame | Seconds | Event |
| ---: | ---: | --- |
| 135 | 4.5 | The engine passes. |
| 225 | 7.5 | The camera enters the dining car window. |
| 450 | 15 | The camera enters the greenhouse. |
| 675 | 22.5 | The camera enters the underwater tunnel. |
| 795 | 26.5 | The shark passes overhead. |
| 900 | 30 | The camera enters the library. |
| 1125 | 37.5 | The camera enters the observatory. |
| 1350 | 45 | The camera backs through the rear door. |
| 1680 | 56 | The fade starts. |
| 1724 | 57.467 | The last frame is black. |

The train stays at the origin while the bridge and valley move beneath it. The rear doorway masks the oversized observatory as the camera pulls away. The score uses four bars of 6/8 for each interior, with one quaver every 0.3125 seconds.

## Rendering details

The camera follows the same path for proofs and final frames. Each output frame combines 16 subframes in a half float render target. A depth buffer controls the focus transitions, and a second camera draws reflections on the observatory floor. The shader code computes the aurora, marble colours on the planets, stained glass and light patterns under the sea.

The number 541 seeds the scene generator. The score uses its own seed of 864. The source archive includes code and dependency manifests. It does not contain rendered frames, recorded sounds or other media assets.

The clock and the wheel motion use the same timeline as the camera. The exterior train moves at 11 scene units per second relative to the rails. To change the shot, edit keys in vesper.js. The function optical controls focus and aperture. The functions that build the rooms are dining, garden, ocean, library and observatory.
