# Kintsugi ronin: GPT-6.3 Astra character build

## The goal, above everything else
Make the most visually stunning character piece we've ever posted. The viewer is a porcelain samurai held together by gold, and every second of it should stop people scrolling X dead. This goal outranks every rule below. "Good" or "clean" counts as failure. Pack in as many striking elements and effects as the scene can hold, as long as each one makes the frame look better.

You have full creative control. Change, add or cut anything if it makes the piece more stunning.

## The character
An original ronin, not based on any game, film or existing character.
- **Armour.** Porcelain plates: glossy white glaze with cobalt-blue brush patterns, a soft sheen at the edges and fine crazing in the glaze.
- **Gold seams.** Every crack is filled with gold (kintsugi). The gold glows faintly from inside, as if molten light runs through him.
- **Face.** A porcelain mask with gold eyes that ignite.
- **Cloth.** A torn silk sash and cape that move in the wind.
- **Weapon.** A katana whose blade has a gold seam down its length.

## The setting
A ruined temple courtyard on a cliff edge at dawn, all of it original:
- a huge cherry tree shedding petals
- a shallow pool on the stone floor that reflects him
- broken stone lanterns, plus mist and light shafts through the branches
- mountains layered in haze below the cliff

## The film: 10 to 15 s, one continuous take
1. **Frame 0.** He's already in a hero pose, with petals swirling, the sun behind him and the gold seams pulsing. It must already stop the scroll.
2. **The draw.** He draws the katana in one fast slash, and the cut splits falling petals in half.
3. **The shatter.** The slash fractures him. Hundreds of porcelain shards burst outward and time slows almost to a stop. The camera orbits through the frozen shards in bullet time, while the gold pours out of the seams as liquid ribbons and drops that catch the light.
4. **The pull back.** The gold pulls every shard back into place. The seams blaze brighter than before.
5. **The ending.** His eyes ignite, a gust lifts a storm of petals, a shard hits the pool and sends out ripples, and the light flares. End on a final pose.

## Effects to pack in
Use every one that earns its place:
- **Light.** Bloom on the gold, volumetric light shafts and mist, reflections in the pool with ripples, a lens flare at the climax and subtle chromatic aberration.
- **Particles.** Thousands of instanced petals with real tumbling, gold drops and threads, embers and dust motes.
- **Camera.** Depth of field and motion blur, time ramps between full speed and slow motion, and a small camera shake on the strike.
- **Materials.** Porcelain that looks like real ceramic: clearcoat, thin-edge sheen and fine crazing.
- **Grade and grain.** A cinematic colour grade and film grain.

## The viewer, which is the second post
`index.html` is a live viewer with two modes, built to be screen-recorded:
- **Film.** Plays the 10 to 15 s animation, with play/pause, a scrubber and a speed control.
- **Explore.** Free orbit, pan and zoom around him, plus a "Shatter" button that runs the shatter and pull-back live.
- **View switches.** Beauty, Wireframe (every shard visible), Gold only (an x-ray of the seams glowing in the dark) and Clay. Add any other view that looks great.
- **The UI.** Minimal and designed, so it doesn't look generated. Use the `hallmark` and `impeccable` skills.

[...]

## Lessons from the last build
In the river run, generated images used as scenery looked like paintings, and the flat cutout people looked fake. Build the realism from 3D lighting and materials. Use generated images only for textures and patterns, such as the cobalt brushwork and stone, never as painted backdrops. The character and every moving thing must be real 3D.

[...]

Round 2. Now make it far better.

## 1. Motion, the biggest problem
The samurai moves like a robot. He doesn't feel alive or human. Fix that first.
- **Weight.** Every move shifts his weight from the hips: he plants a foot, the hips lead and the shoulders and arms follow, overlapping and settling.
- **Small life.** He breathes, makes small balance shifts, turns his head before his body, and the cloth and sash trail the body.
- **Nothing stiff.** No linear tweens and no stiff pose-to-pose snapping. Use anticipation, follow-through, arcs, easing and a moment of stillness before he strikes.
- **The katana swing is weak and must be rebuilt.** Give it a real wind-up and a coiled stance. The draw comes from the hips, and the blade travels a fast, clean arc with a smear or motion trail and a bright gold edge glint. It stops hard with a small recoil, then the blade settles. Study how a real iaido draw-and-cut moves: a short, explosive strike framed so the arc reads.
- Use the `motion` skill. Watch your previews at full speed and in slow motion, and keep fixing until he reads as a living warrior.

## 2. One round of improving everything else
Then do one round on everything that would make it more visually stunning: light, materials, the shatter, the gold, the viewer and the transition into it. Use your own judgment. Make the big, visible improvements. Don't loop on small tweaks nobody will notice. Stop when the next change would be minor.

## 3. Sound
Give the video sound that feels powerful, timed to the frame using `out/cues.md`:
- the steel of the draw
- the slash whoosh
- porcelain shattering with a deep impact boom
- gold tinkling and flowing
- petals and wind
- the eyes igniting
- clicks and the shatter in the viewer segment

[...]

Music is optional. Add a track only if it makes the piece stronger. If you add one, it must not sound AI-generated: no generic epic-trailer pads. Something with real character works, for example taiko hits and a shakuhachi-like breath tone you compose and mix yourself.

[...]
