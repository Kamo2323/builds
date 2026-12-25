THE GOAL
We've given you all these tools and resources, but the main goal is to pursue whatever is visually most incredible. And do that by any means necessary.

The film will be posted on X as "GPT-6.3 Astra made this in Blender". "Good" or "clean" counts as failure.

[...]

THE FILM: BLACK ICE
- You walk across a frozen lake at dusk. The ice is clear, and under your boots there's a drowned city with lit windows.
- The camera walks like a real body: weight, footsteps, small corrections. As it walks it looks left and right to show more of the scene, the lake, the shore, the city below spreading out in each direction. Then it comes back forward.
- The big moment: around 9 to 10 s the lights below go out block by block, something huge rises from the city, and the ice breaks around you.
- Frame 0 must already be stunning, with no fade in. The lit city under the ice should read in one glance.
- End on a frame that makes people rewatch.
- You have full creative control over everything else: what rises, the sky, the shore, the grade, the ending. Change anything in this concept if it makes the film more incredible.
- Original only. No real place, brand, game or film, and no recreation of a known character.

HOW TO BUILD IT
- Blender with Cycles path tracing on the RTX 3060 Ti, using OptiX hardware ray tracing and the OptiX denoiser.
- Use any ray-traced effect that makes it better: caustics through the ice, refraction, subsurface scattering in the ice, volumetric haze and light shafts, glare, depth of field, motion blur.
- Simulate the physics in Blender, never fake it: Cell Fracture on the ice sheet, rigid-body shards, water welling up through the cracks, a wave solver for the water surface (EYES DOWN used a 132-line numpy wave-equation solver), Mantaflow, particles, cloth, whatever fits.
- Known risk: glass shards make caustic noise. Test it early. Fixes that worked before: thin surfaces, glass bounces capped near 4, firefly clamping.
- Grade it like a film still, with real contrast, not like a default render.

[...]

OUTPUT
- 15.0 s at 30 fps, 450 frames. 2560x1440 if your timed test frames show it fits the render budget, otherwise 1920x1080.

[...]

SOUND
- Sound matches the picture to the frame and hits hard. Cracks travel from far to near and pan with the crack front. The break must be physically felt.

[...]

RULES
- No downloaded 3D models, HDRIs, textures or stock footage. Everything is code you write plus images you generate.

[...]

Change to the brief: the film can be anywhere from 13 to 20 seconds long, whatever you think is best. Pick the length the film needs, at 30 fps. Place the big moment where it works for that length. The whole render must still finish in under 8 hours, so set samples from your timed test frame and your chosen frame count.
