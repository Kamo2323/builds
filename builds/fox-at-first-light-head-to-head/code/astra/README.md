# White silence

A red fox hunts a vole in deep snow. The silent film lasts 629 frames at 60 frames per second.

## Play

Use Node.js 24 and a browser with WebGPU. Build the maps once with `node bake.mjs`. That takes about 45 seconds on an Apple M2. The page needs no package install or internet connection.

```sh
node bake.mjs
node serve.mjs
```

Open [the film](http://127.0.0.1:8274/) in the browser. The canvas renders at 1920 by 1080 and scales to fit the window. Click or press Space to pause. The arrow keys step one frame. Home starts over. F toggles full screen. Stop the server with Control C.

To inspect a particular pose, open a frame directly. The four shots start at [0](http://127.0.0.1:8274/?frame=0), [144](http://127.0.0.1:8274/?frame=144), [275](http://127.0.0.1:8274/?frame=275) and [445](http://127.0.0.1:8274/?frame=445). The last frame is [628](http://127.0.0.1:8274/?frame=628).

## Measure and record

Run these commands one at a time in this folder on a Mac with Google Chrome. On another system, change the path to Chrome in `chrome.mjs`. Stop the playback server first so the runner can use port 8274.

```sh
node chrome.mjs bench
node chrome.mjs record
node check-film.mjs
```

The first two commands each start their own server and a separate headless Google Chrome process. The runner creates a temporary profile in the project folder, closes Chrome after each job and removes the profile.

The benchmark reports GPU throughput and then counts the animation callbacks and unique frames in one live pass. Recording needs FFmpeg with libx264 on the server's path. The recorder steps the same renderer through all frames and pipes the canvas pixels into FFmpeg. It replaces `out/film.mp4` after a successful encode. It writes no frame sequence to disk.

The final command uses FFmpeg and ffprobe to check the file. It measures the camera against the ridge and trunk details, checks the cuts and checks each frame timestamp.

## How it works

The JavaScript engine builds the fox as a set of cross sections along the spine, limbs, brush, cranium and jaw. The shader attaches tapered hairs to the moving skin. A damped spring sets the bend of the coat in each region. Long guard hairs have a second segment that follows the first. A shadow map follows the pose.

Snow collects in patches on the hair. A few clumps slip down the flank after the dive. The rest follow their tufts through the turn and inherit their velocity when the shake throws them free. The WebGPU renderer accumulates airborne powder in four depth layers. It traces the light through the cloud and projects its shadow onto the drift. Individual grains follow the spray and fall back under gravity.

The snow underfoot comes from a height field. Each hollow has a depression and a lip of loose material. The engine moves loose snow down steep slopes and stores the depth and light reaching the surface as the walls settle. The live shader uses this depth to hide the fur behind the near rim. The belly, paws and dive leave separate marks. Fixed seeds and a table of motion for the coat keep the simulation consistent when you jump between frames.

The terrain, trees, bark and snow come from the JavaScript in this folder. Each view has six layers of scenery. The two clearing shots share a set. During playback the shader projects each layer from its own distance. Gaps between the branches reveal different parts of the forest as the camera moves.

## Lighting

The engine traces indirect light in two stages. When the maps are built, `light.mjs` traces diffuse paths between the snow, leaning trunks and sky. It saves the incident light by direction for each location. `ridge-light.mjs` traces paths across the mountain height fields so adjacent snowfields reflect the sunrise into shaded faces.

During playback, `bounce.wgsl` traces 32 paths at each of 7,168 points around the fox on every frame. Each path can hit two nearby surfaces and sample the precomputed light that reaches the scene from farther away. The grid moves with the spine and extends down to the snow even at the top of the jump. The coat and airborne powder sample this light. The snow, paw prints and dive hollow receive the change in light caused by the fox.

For speed, these rays intersect 14 rounded volumes attached to the skeleton. The detailed mesh casts the direct shadow. Each frame uses the same sampling directions, so seeking to a frame does not require the lighting from the previous frame.

To rebuild the maps, stop playback and run `node bake.mjs`. Use `node bake.mjs impressions` to rebuild just the depressions in the snow. To check the shot boundaries, camera motion, rig and snow calculations, run `node audit.mjs`. The audit also reports the projected bounds of the fur at selected frames.
