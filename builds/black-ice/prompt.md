# Black Ice in Blender

## The goal

Pursue whatever is visually most incredible by any means necessary. Someone scrolling on a phone must stop dead on the first frame. Merely good or clean counts as failure.

## The film: Black Ice

- You walk across a frozen lake at dusk. The ice is clear, and under your boots there's a drowned city with lit windows.
- The camera walks like a real body: weight, footsteps, small corrections. As it walks it looks left and right to show more of the scene, the lake, the shore, the city below spreading out in each direction. Then it comes back forward.
- The big moment: roughly two-thirds in, the lights below go out block by block, something huge rises from the city, and the ice breaks around you.
- Frame 0 must already be stunning, with no fade in. The lit city under the ice should read in one glance.
- End on a frame that makes people rewatch.
- You have full creative control over everything else: what rises, the sky, the shore, the grade, the ending. Change anything in this concept if it makes the film more incredible.
- Original only. No real place, brand, game or film, and no recreation of a known character.

## How to build it

- Blender with Cycles path tracing on GPU, using hardware ray tracing and denoising.
- Use any ray-traced effect that makes it better: caustics through the ice, refraction, subsurface scattering in the ice, volumetric haze and light shafts, glare, depth of field, motion blur.
- Simulate the physics in Blender, never fake it: Cell Fracture on the ice sheet, rigid-body shards, water welling up through the cracks, a numpy wave-equation solver for the water surface, Mantaflow, particles, cloth, whatever fits.
- Known risk: glass shards make caustic noise. Test it early. Reliable fixes include thin surfaces, glass bounces capped near 4, and firefly clamping.
- Grade it like a film still, with real contrast, not like a default render.

## Output

- 13 to 20 seconds long at 30 fps — pick the exact length the film needs and place the big moment where it hits hardest. 2560x1440 if timed test frames show it fits the render budget, otherwise 1920x1080. Keep total render time under 8 hours by tuning samples from timed test frames and frame count.

## Sound

- Sound matches the picture to the frame and hits hard. Cracks travel from far to near and pan with the crack front. The break must be physically felt.

## Rules

- No downloaded 3D models, HDRIs, textures or stock footage. Everything is code you write plus images you generate.
