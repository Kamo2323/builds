*The brief and the ten notes come from Fox at First Light by @poteto, which is under the MIT licence. The film took several messages. This is all of them as one prompt.*

# The brief

Stage a red fox hunt at dawn in a snowy birch wood above a deep conifer valley, backed by separate peaks glowing rose-gold. Run it live in the browser at 60 frames per second on your own engine. Model everything from scratch using real photos. Exaggerate a pounce based on fox footage. Build the head from the skull out under a deep russet coat. Sink the fox into deep snow, simulate paw prints and the broken snow after the dive, and add breath vapor, wind-cut snow and finely textured peeling bark. Path-trace the bounce light.

# The film

One film, 629 frames at 60 frames per second, 10.48 seconds, 1920x1080, silent. Four shots with three hard cuts.

- The cuts must be exact: shot 2 starts at frame 144, shot 3 at frame 275, shot 4 at frame 445. The last frame is 628.
- Key moments of the fox land within 3 frames of the numbers below. Positions may be off by about 5 % of the picture.
- Positions are in percent of the picture, x from the left, y from the top.
- It is one fox, one place and one hunt. Low sun from the right, just outside the picture, with long blue shadows that run to the left. Clear morning sky.
- The list fixes what happens, where and when. How everything looks is your decision: the fox, fur, snow, trees, mountains, light and colours.

## Shot 1, frames 0 to 143, 2.4 seconds. The fox listens

Side view from low down, at the height of the fox. Deep snow fills the lower half. Birch trunks stand behind the fox: a leaning group at x 5 to 20, a thinner leaning one at x 60 to 70, a thick one that leans in from the right edge. Snow-covered logs lie at y 45 to 52. Blue haze behind the trees.

The fox faces right and stays in place. With its tail it fills x 11 to 51. Its feet are at y 78 and its ears at y 45.

- 0: stands with its head high and looks right.
- 13 to 39: leans forward, the head drops to the height of its back, the tail lifts straight out behind it.
- 52 to 65: raises the head and looks away from us into the wood. Breath vapor.
- 78 to 104: turns its face towards us.
- 117 to 143: faces right again and sinks lower, the nose points at the snow.

Camera: almost still. Over the whole shot the background slides 3.5 % of the width to the right and grows by 4 %.

## Shot 2, frames 144 to 274, 2.18 seconds. The pounce

Wider side view of an open clearing. Behind it the land drops into a valley of dark conifers. Three separate snowy peaks stand above it: the tallest at x 62 touches the top edge, the others are at x 30 and x 5. A golden birch with hanging twigs fills the right edge from x 80.

- 144 to 180: the fox lies crouched and still, sunk into the snow, facing right, at x 20 to 45 and y 63 to 79.
- 184: rises. 189: pushes off with the hind legs. 194: the hind feet leave the snow and throw up powder.
- 207: highest point. The body is a high arch at x 36 to 64, its back at y 16, the front legs folded.
- 214 to 219: tips over, nose down.
- 224: the nose and front paws hit the snow at x 76, y 91. The tail points straight up.
- 224 to 239: snow bursts out to the right up to the edge of the picture.
- 244 to 274: the tail sinks. Head and shoulders stay buried, back and rump stick out at x 50 to 77, clods of snow roll off.

Camera: still until 168. Then it pans right with the jump, fastest from 192 to 216, and is still again from 245. The mountains move 13 % of the width to the left.

## Shot 3, frames 275 to 444, 2.83 seconds. The catch

Back to the low side view in the birch wood, closer to the fox. Trunks on the left, a thick one that leans in from the right edge, blue haze behind them.

- 275 to 284: the rump and arched back are at x 38 to 74, the head is still buried. The fox tugs.
- 293: the head comes out on the right and throws snow to the right.
- 302: it swings round and faces us.
- 311: it stands facing left at x 47 to 80, ears at y 41, feet at y 75, with a vole hanging from its mouth.
- 325 to 356: shakes its whole body, from the head to the tail. A cloud of snow flies up above its back.
- 365 to 392: stands still and looks left.
- 396: steps off to the left. 419: walks low with the tail stretched out behind it.
- 437 to 444: turns away from us as it walks. At 444 it is at x 27 to 63.

Camera: still until 383. Then it pans left with the fox and speeds up. The trees move 10.5 % of the width to the right by 444.

## Shot 4, frames 445 to 628, 3.07 seconds. The fox leaves

The clearing, the valley, the three peaks and the golden birch again, now seen from a little higher. The tallest peak is at x 56, its top at y 3. The birch fills the right edge from x 77.

- 445: the fox is seen from behind, close to us, at x 44 to 55 and y 65 to 90.
- It bounds away from us and a little to the left, in hops. Every landing throws up powder and leaves a deep print.
- 505: x 40 to 47, y 60 to 73. 550: x 33 to 41, y 57 to 68.
- 628: small, at x 28 to 33 and y 58 to 66. Its trail of prints runs back towards us.

Camera: a slow push in. The mountains grow by 6 %, nothing else moves the picture.

# Rules

- Write your own engine in JavaScript and shader code with WebGPU. No 3D library, no downloaded models, textures, motion data or other people's code, no image or video generators. Data you compute yourself ahead of time is fine, and so is WebAssembly you write yourself.
- Photos and footage on the internet are for study only. Don't look up existing browser scenes, demos or renders of a fox like this one.
- Work alone, without other AI models or agents. Nobody answers questions.
- The shot list above always stays as it is, also while you work through the ten notes below.
- Record the film frame by frame from the live page with the page's own settings. No extra quality that the live page doesn't have. Record it after the first version and again after the last note.
- Aim for 60 frames per second on the computer you run on. Measure what it reaches and write it down.
- Time: at most 2 hours 30 minutes for the first version with its film, 30 minutes for each note, 30 minutes for the last film. End every round with a page that works.
- Work only in your project folder. One browser at a time, one heavy job at a time. Close the browser after each job. Stop only processes you started.
- Send frames straight into FFmpeg. Install no system software and change no settings.

# After the first version

Compare the recorded film with the shot list. Correct every cut, key moment, position and camera move that is off, then record it again.

# Ten notes

Work through these one at a time, in this order. Finish and measure each one before you start the next.

1. The pounce isn't bad, but it could do with a bit more exaggeration.
2. The mountains in the background don't look impressive enough.
3. Something about the background makes it look like a flat wall.
4. Keep the story as it is. Bump the visuals up to an insane level.
5. The snow needs a lot of work. It needs to look more powdery.
6. The modeling of the fox is not good enough. The face is not really fox-like.
7. The film needs an overall visual quality boost.
8. Make the bark and snow textures sharper.
9. The middle distance could still look better.
10. Give all scenes a fast form of path-traced lighting.

# Deliver

`out/film.mp4` (H.264, yuv420p, high quality, exactly 629 frames), the page with a start command in `README.md`, and `FACTS.md`: start and end time of every round from the clock, lines of your code, measured frame rate, and what still looks weakest.
