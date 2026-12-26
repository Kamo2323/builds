# The task

**Two things matter more than anything else.**

**1. ULTRA REALISM.** Every frame must look like real footage shot with a real camera. If anyone can tell it is a render, it is not finished. Real light, real materials, real scale, real motion.

**2. MAKE IT 1000x BETTER THAN THE REFERENCE.** Choose the best continuous driving film you can find as a benchmark. Beat it 1000x in realism, detail, light, scale and camera work, in every single frame.

Make a cinematic 20 second film in three.js: an orange classic 911 drives through a whole year in one continuous shot, without a single cut.

Place the camera like the chase camera in Forza Horizon: behind the car and a little above its roof, with a wide view of the road and the world ahead. That is the base. Get creative with it: swing around the car in a bend, drop low, rise up, let it lag and catch up. Every move should feel like a film.

- 0 s: spring. A mountain road under cherry trees in full bloom, morning sun.
- 4 s: summer. Out of the blossom onto a cliff road above a turquoise sea.
- 8 s: autumn. Through a waterfall into a forest of red and gold.
- 12 s: winter. The falling leaves turn to snow, blue dusk.
- 16 s: midnight. A frozen lake and a glowing town. The camera rises and pulls back until the car is tiny, and fireworks light up the whole road it came from.

We always see the next place ahead before the car gets there. Everything else is your choice.

Before you call it done, put your frames next to the reference and next to real photos. If yours isn't 1000x better than the reference, or looks rendered, keep going. **ULTRA REALISM. 1000x BETTER.**

# What must match, because two films will play side by side

- 1920x1080, 24 fps, exactly 480 frames, silent. The five places start at frames 0, 96, 192, 288 and 384.
- First frame: camera behind the car and to its right, so we see its back and its right side. The car is left of the centre and fills about 40 % of the width.
- At 4, 8, 12 and 16 s the camera is behind the car, and the car fills about 28 % of the width. In the last frame it fills about 5 %.
- One shot. No cut, no fade and no white flash that hides a change of place. The car really drives from one place into the next.

# How to work

- You get this once. Nobody will send notes or answer questions. Decide everything yourself and work until the film is finished. This is your chance to make the best thing you have ever made.
- Find real photos of all five places and compare your frames with them, side by side, again and again.
- Build the car yourself, in code. No downloaded car model, no badges, no brand names. Skies, scanned ground, rocks, plants and textures may be downloaded if the licence is CC0 or CC BY. List each one in `CREDITS.md`. No image or video generators and no other AI models or agents.
- It is watched about 400 px wide on a phone. The car and each place must read at that size. Look at your frames at 400 px too.
- Watch it as a moving film before the final capture: every change of place, flicker, jumps, floating wheels, repeating patterns, objects that pop in.

Capture frame by frame at a fixed time step into FFmpeg. Export high-quality H.264, yuv420p. Check all 480 frames and watch the film from start to finish.
