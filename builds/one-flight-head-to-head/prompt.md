*Written after both films were finished, as one prompt for making a film like them.*

# The task

Make a cinematic 20 second film in three.js: an orange classic JetRanger helicopter flies through a whole year in one continuous shot, without a single cut.

**Two things matter more than anything else.**

**1. ULTRA REALISM.** Every frame must look like real footage, shot from a real aircraft with a real camera. If anyone can tell it is a render, it is not finished. Real light, real materials, real scale, real motion.

**2. STRAIGHT OUT OF AN INCREDIBLE MOVIE.** Every place needs one image that could be the film poster. Pause at any second and ask if that frame belongs in a cinema trailer. If not, change the light, the scale or the detail until it does.

# The flight

- 0 s: spring. Low over a river between cherry trees in full bloom, morning sun. The rotor wind tears petals into the air and ripples the water. The branches close overhead into a tunnel.
- 4 s: summer. The tunnel ends at the edge of a giant cliff, and the world opens onto a turquoise sea with small sailing boats. The helicopter dives along the waterfall where the river drops into the sea.
- 8 s: autumn. Through a huge rock arch into a river canyon of red and gold forest, warm low sun and mist.
- 12 s: winter. The flying leaves turn to snow at blue dusk. A red train with lit windows crosses a high stone railway bridge, and the helicopter flies under it onto a frozen lake.
- 16 s: midnight. A glowing town on the far shore, its lights in the black ice. The camera rises and pulls back until the helicopter is tiny, and fireworks light up the valley.

The change at the cliff is the biggest moment of the first half. Before it the world is close and shaded. After it the world is huge, open and bright. The picture just before and the picture just after must look like two different films, with no cut, no white flash and no cloud that hides the change.

You are the director. The light, the weather, the colours and the shape of the land are your own choice.

# The camera

Film it from a second helicopter that chases the first one: behind it and a little above, with a wide view of the world ahead. That is the base. Then let the flight move it, always with weight. It lags, swings out and catches up, and it never snaps.

- 0 to 4 s: start behind the right side, drift round to straight behind, and come down until the camera flies level with the helicopter through the blossom tunnel.
- 4 to 7 s: at the cliff the lens opens wide. The camera climbs and looks down on the dive, then swings round to the right side, about 60 degrees from straight behind, with the waterfall filling the picture behind the helicopter.
- 7 to 12 s: back behind it for the arch, low over the water, then one slow swing to the left and back through the autumn canyon.
- 12 to 16 s: low under the bridge while the train crosses above, then up for a moment to look down on the ice.
- 16 to 20 s: one long pull up and back until the helicopter is a small light over the lake.
- Camera roll stays under 8 degrees. The helicopter banks up to about 30 degrees in the turns.

# What must match, so two films can play side by side

- 1920x1080, 60 fps, exactly 1,200 frames. The five places start at frames 0, 240, 480, 720 and 960.
- First frame: camera behind the helicopter and to its right, so we see its tail and its right side. It is left of the centre and fills about 40 % of the width, rotor included.
- It fills about 28 % of the width where each new place starts, and about 5 % in the last frame.
- One shot. The helicopter really flies from one place into the next.

# What makes it look real

- The helicopter flies at about 200 km/h, nose a little down, and leans gently into turns. It has mass: it never slides, snaps or stops.
- The rotor turns about 400 times a minute and blurs the way it does on real footage. Check that it never flickers or seems to stand still.
- Its wind moves whatever is below: water, petals, spray, leaves, snow. Its shadow and its reflection travel with it.
- One strong sun direction in every place, deep soft shadows, bright shapes against dark ones. Even light looks like a game.
- Waterfalls fall in heavy clumps with torn edges and mist. Blossom has gaps, dark branches and light coming through. A town is dense and irregular, with dark houses between the lit ones.
- No boulder, tree or house shape may repeat where the eye can catch it.

# The sound

Make the sound for your own film: rotor, wind, water and places, mixed from the camera's position, so the helicopter gets louder, quieter and moves left or right with the picture. Use recordings with a CC0 licence or your own synthesis. Finish at -14 LUFS with a true peak under -1 dB.

# How to work

- Decide everything yourself and work until the film is finished.
- Find real photos of all five places and compare your frames with them, side by side, again and again. After your first complete version, name the weakest things in every place and fix them. Repeat until nothing stands out.
- Build the helicopter yourself, in code, with a cabin, seats and a pilot behind the glass. No downloaded helicopter, no badges, no brand names. Skies, scanned ground, rocks, plants, textures and terrain heights may be downloaded if the licence allows sharing. List each one in `CREDITS.md`. No image or video generators.
- The film is watched about 400 px wide on a phone. The helicopter and each place must read at that size. Look at your frames at 400 px too.
- Render many samples per frame for motion blur, soft shadows and light. Set invalid pixels to a safe value before blur or bloom.
- Watch it as a moving film before the final capture: every change of place, flicker, jumps, repeating patterns, objects that pop in.

Capture frame by frame at a fixed time step into FFmpeg, in parts that can resume. Export high-quality H.264, yuv420p, with the sound. Check all 1,200 frames and watch the film from start to finish.
