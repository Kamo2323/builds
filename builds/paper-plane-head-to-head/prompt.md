# Paper plane canyon film, entirely in code

Make a 20-second film entirely in code. The goal is the most realistic, visually stunning result you can achieve. It will play side-by-side against another build, so every frame has to stop the scroll.

## The film

A white paper plane flies through a red sandstone canyon at sunrise.
- 0 to 3 s: close shot. The plane rests on a ledge at the canyon rim. A gust lifts it and it glides off the edge.
- 3 to 9 s: chase camera, a little behind and to the side. The plane dives into a narrow slot canyon. Sunbeams cut through drifting dust. The walls show layered, eroded rock.
- 9 to 14 s: the canyon opens over a river. The plane skims low over the water. Its shadow and reflection move across the surface.
- 14 to 18 s: the plane climbs toward the sun. The camera swings round to the front, and the backlit paper glows.
- 18 to 20 s: the plane settles on a flat rock at the water's edge. The camera holds.

## Output

- Exactly 1200 frames: 20.0 s at 60 fps, 960 x 1080 pixels. It will sit on one half of a 1920 x 1080 side-by-side, so frame every shot for that tall shape.
- Render offline and deterministically: a fixed timestep, every frame captured, supersampled and then downscaled. No screen recording.
- Encode `out/film.mp4` with H.264, yuv420p and CRF 16, no audio.
- Save stills at 2, 6, 11, 16 and 19 s as `out/still-XX.png`.
- Write `out/BUILD.md`: total time, files, lines of code, how you built each part, and what you would improve.

## Rules

- All code. No image files, texture files, HDRIs or 3D model files. No AI image or video generation. Nothing downloaded except code libraries from npm or pip.
- The plane, the canyon, the water, the sky and every texture must be built procedurally in code.
- Use any renderer you can write or drive from code: three.js, WebGPU, WebGL2, raw GLSL or WGSL, or a path tracer you write. Target hardware-accelerated rendering on a desktop GPU.
- Work only in the current folder. Decide and keep going without waiting for questions. Stop when the film is finished or after 4 hours, whichever comes first.

## Visual checklist: every one of these is judged

- Light: physically based shading, sun and sky with atmospheric scattering, sunbeams through dust, soft shadows, ambient occlusion, bounce light off the red rock.
- Rock: layered strata, erosion, detail at close range, wet rock near the water.
- Paper: thin, translucent when backlit, visible crease lines, flutter in the air.
- Water: reflection, refraction, fresnel, flow, sun glints, foam on rocks.
- Air: dust particles, haze that grows with distance, spray near the water.
- Camera: plausible motion, motion blur, depth of field, no jitter.
- Image: filmic tonemap, colour grade, bloom, subtle lens effects, fine grain, no aliasing, no flicker, no popping.
- Motion: the flight follows real gliding physics, with banking, pitch and small wobbles.
