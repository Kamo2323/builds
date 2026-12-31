*The film took several messages. This is all of them as one prompt.*

# The task

Make a cinematic 20 second film in three.js: a fighter jet flies from a red canyon, over the sea and through a storm, into a midnight fireworks show. It stays low the whole way.

**1. ULTRA REALISM.** Every frame must pass as real footage, shot from a real aircraft with a real camera. If anyone can tell it is a render, it is not finished. Real light, real materials, real scale, real motion.

**2. THE MOST GRIPPING 20 SECONDS YOU HAVE EVER MADE.** In the camera work most of all.

**It must be incredibly visually stunning and incredibly scroll stopping.** This goal stands above everything else except that it has to look real.

- Someone flicks past it on a phone, 400 px wide, without sound. The very first frame has to stop the thumb. Make that frame first and don't move on until it does.
- Pause the film anywhere and the frame should be good enough to print: strong light, deep colour, a clear shape, real depth. A second that is only fine is not good enough. Rebuild it.
- When you choose between safe and breathtaking, choose breathtaking.
- The fireworks at the end are the picture people remember and send to a friend. Give them the most time.

# The flight

The jet stays low the whole way, mostly under 100 m and never above about 500 m, so the ground, the water and the lights rush past. One evening, golden hour to midnight.

- 0 s, canyon: full speed between red walls, low over the river, golden sun.
- 4 s, sea: down to the wave tops. It breaks the sound barrier.
- 8 s, storm: under the clouds, not up through them. Rain, black sky, lightning hitting the sea around it.
- 12 s, coast: out of the rain at the last blue light. A wide bay with a lit city along the shore. The first fireworks go up ahead, and we see where it is going.
- 16 s, fireworks: midnight. It flies straight through the show, low over the water. Shells burst in front of it, beside it and behind it. Their light runs over the metal, the smoke and the bay. The film ends inside the biggest burst.

# The camera

This is where you win. Think of the best flying scenes in cinema, shot from real aircraft and from cameras bolted to a real jet.

- One unbroken shot is best. You may use up to two hard cuts, only where a new place starts, and only if the new angle is worth it. No fades, no white flashes, no hidden cuts.
- Every place gets its own camera idea. Not 20 seconds from behind. Come close enough to read the panels, let it thunder past, look back at its nose, ride on the airframe behind the pilot, drop to the water, fall back and show how small it is.
- The camera has weight. It drifts, lags a little and catches up. A move around the jet takes 3 seconds or more. It turns under about 35 degrees a second and hardly rolls. No game camera, no constant shake, only the small buffeting of real air.
- The jet acts too. In every place it does something: a hard bank, a roll, a pull, a drop.
- Something new arrives every 3 to 4 seconds. The first second is the strongest picture of the first half.

# What makes a fighter jet look real

- It is heavy and very fast, about 1,000 km/h near the ground. It rolls first, then pulls. It never slides, snaps or stops. The ground close to it is a blur, the far walls move slowly.
- Afterburner: a pale blue and orange flame with bright diamonds inside, hot metal around it, and air that shimmers behind it. It lights the haze, the rain and the clouds.
- Vapour appears and vanishes in an instant over the wings when it pulls hard, and thin lines trail from the wing tips.
- Painted metal with panels, seams, rivets, soot and streaks. A tinted canopy that reflects the sky, with a pilot in a helmet behind it.

# What makes the fireworks real

- A shell climbs, bursts, and its stars fly out fast, slow down in the air, fall and die. Shells are 100 to 250 m wide, and at this speed the jet crosses one in under a second.
- The smoke stays, drifts and is lit by the next burst. The jet tears a hole through it. Sparks stream past the lens.
- Every burst lights the jet, the smoke and the water with its own colour, from its own side. The camera's exposure reacts.
- No more than two big bright flashes in any one second, lightning included.

# What must match, so two films can play side by side

- 1920x1080, 60 fps, exactly 1200 frames. Places start at frames 0, 240, 480, 720 and 960.
- First frame: jet left of the centre, about 40 % of the width. The jet flies nose first and is in every frame. Keep it out of the outer 5 % left and right.
- Every second must read on a phone at 400 px wide, the dark ones too.

# How to work

- Decide everything yourself and work until the film is finished. Look up techniques, papers, three.js source code and real footage whenever that makes the film better.
- Find real photos and compare your frames with them, side by side, again and again. Look at your frames large and at 400 px.
- Build the jet yourself, in code. Twin engines, your own design. No downloaded aircraft, no badges, no flags, no weapons. Skies, scanned ground, rocks, height data and textures may be downloaded if the licence is CC0, CC BY or public domain. List each one in `CREDITS.md`. No image or video generators.
- First make a rough moving version of all 20 seconds, 640x360, 30 fps. Watch it, compare it with real footage and photos, fix the weakest three things, and do that again.
- Before the final render, read this brief again, line by line. Check your film against every single rule, by looking at large frames and by measuring. Fix every rule it breaks, then fix the weakest things you found.
- Capture frame by frame at a fixed time step, straight into FFmpeg, in parts that can resume. Spend the time on many samples per frame for motion blur, soft shadows and light.
- Step through the finished film frame by frame around every join between the parts. The camera, the jet, the light and the effects must run on as if the film had been rendered in one go. If anything jumps, disappears or restarts, find the reason in your code, fix it and render that part again.

# The sound

When the picture is finished, make its sound. **It should sound like an incredible movie in a cinema.** Someone scrolling on a phone turns the sound on because of the first second and keeps it on until the last frame. Build it as one piece that keeps growing and is biggest in the fireworks.

- **The jet is the main character.** A real fighter: turbine whine, the tearing low roar of the exhaust, the crackle of the afterburner, air over the airframe. It changes with the camera: distance, side, ahead or behind, hard banks, rolls. On a phone speaker you must still hear it, so the engine can't live only in the low bass.
- **Every place sounds different, and you hear the change at the moment you see it.** The canyon throws the roar back from both walls. The sea is open and wide, and the shock cone is one huge event. In the storm there is wind, and every lightning strike has its thunder. Over the bay it opens up, with the first shells far away. In the fireworks the shells burst all around the jet, near and far, with crackle and falling sparks.
- Follow what your film really shows. If something in this list isn't in your picture, don't put a one-time sound for it there.
- **The last burst is the biggest moment of the film.** It ends well at 20.0 s, without a cut-off tail. The video repeats, so the step from the last frame back to the first must not click.
- **Music, if it makes the film better.** Write it yourself, under the real sounds, never over them. No stock music.
- Take the event times from your film's code and check them against the frames of the finished film. Sound and picture agree within 2 frames.
- You make it yourself, with code. You may synthesise sounds, and you may cut, layer and process real recordings with a CC0 licence. Open every source page and read the licence before you use it. No AI sound or music generators, no voices or words, no siren.
- Master: 20.000 s, 48 kHz, stereo, 24 bit. -14 LUFS over the whole film. True peak at most -1.5 dBTP. It also has to work in mono.

# Deliver

- The film as H.264, yuv420p, very high quality, with the sound.
- `CREDITS.md` with every source, its author and its licence.
- An honest list of what still looks weak.
