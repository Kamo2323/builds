# The library film

## The goal, above every other rule

Make this a thousand times better than anything ever made before. Go for absolute ultra-realism: the film must be as indistinguishable from reality as possible. It is the most visually stunning thing you have ever made. Someone scrolling on a phone must stop on the first frame and believe a person filmed this. Merely good for 3D counts as failure.

When you think a frame is done, put it next to a real photo and ask what still gives it away. Fix that, then ask again.

## You may break this prompt

This prompt is a strong starting point and not a cage. If you see a way to make something look significantly better or more real, do it, even when it goes against what is written here. That covers the room, the light, the camera, the book, the timing, the sound, the numbers and the methods. Trust your eye over the numbers. Write each change and its reason in `CHANGES.md`, and show it at the next stop.

Only these stay fixed: the rules under Working on this computer, the asset and sound licences, no image or video generators, no Harry Potter material or real crests, and my approval before the final render.

## The film

A person walks through a magnificent old library on a late afternoon. One book slides off its shelf, floats and opens. We see it through that person's eyes, in one unbroken shot.

24 s, 30 fps, 720 frames, 1920x1080, Blender Cycles. No cut, no blink, no fade, no text.

| Time | What we see |
|---|---|
| 0 to 2 s | We walk past tall old window panes at eye height, close enough to touch. Low sun comes through wavy glass in thin lead lines, a few panes amber and green. Dust hangs in the light. Coloured light lies on the stone sill. Frame 0 is already beautiful. |
| 2 to 5.5 s | We turn away from the window and the whole hall opens up: painted ceiling, huge carved beams, bookcases on both sides, sun on the floor, our own long shadow ahead of us. |
| 5.5 to 11 s | We walk down the middle. We look left into one bay, then right into another. Once, for about 1 s, we glance down at our own legs and shoes. |
| 11 to 17 s | We turn into a row between two bookcases and keep walking. Ahead of us a book slides out by itself and floats into the row. |
| 17 to 24 s | We slow down as the book turns to face us. The cover opens, pages run over and settle on a hand-coloured plant engraving. It stays open for half a second. The film ends. |

If the look down seems fake at stop 2, remove it.

## The room

- Dark oak bookcases stand across the hall on both sides of a wide aisle. They have carved cornices, end panels with small pediments, three tall shelves, and a sloping desk with an old wooden chair.
- Curved timber beams with painted scrollwork. Between them, square ceiling panels in old, faded paint. Every panel we can see is different.
- Cream plaster above the bookcases with dark old paintings. Waxed oak floorboards, worn pale along the walking line. Brass desk lamps, wicker baskets.
- At the end of the row, a tall narrow window with small diamond panes, a desk and a lamp.
- Nobody is there. No names, crests, shields, mottos or characters, and nothing from Harry Potter. Design your own ceiling.
- Not perfectly symmetrical. Bays differ, chairs stand crooked, one lamp is off, someone left a book open.

## What makes it look real

1. **Light.** One low sun at its true size, sky through the windows, warm lamps. No hidden fill lights. Sun patches are far brighter than the shade. Glass must let coloured sunlight through onto stone and wood.
2. **Not too dark.** The hall is bright, warm and inviting. Aim for a median brightness of 0.42 to 0.50 on a 0 to 1 scale, the darkest 1 % near 0.10, and mean saturation of 0.28 to 0.36. No orange wash over everything, no crushed black.
3. **Eyes adapt.** After the bright window the hall starts slightly dark and opens up within a second.
4. **Real shapes.** Everything within 3 m of the camera is modelled, not painted on: chipped shelf edges, nail heads, gaps between boards, sagging shelves, the lip of the lead around each pane.
5. **Books.** At least 60 different base books with rounded spines, raised bands, cracked leather, torn caps, uneven page edges and dust on top. They lean, sink and leave gaps. Two equal books never stand near each other. No readable invented text.
6. **Wear with a reason.** Hands polished the shelf edges, chairs scratched the floor, water stained the plaster below the window. No clean large surface anywhere.
7. **A human walk.** Use real walking data for the rhythm. Eyes move first and the head follows. Uneven steps, small corrections, slight overshoot on turns, breathing. Never a gliding drone and never shaky. About 1 m per second. One lens for the whole film.
8. **A camera's flaws, kept small.** Motion blur, soft glare around windows, fine grain, focus that follows the gaze.

## The book

- About 24 x 17 x 4 cm, worn brown calf, thinner than you expect. The gap it leaves fits it exactly.
- It drags against its neighbours, dust falls from its top edge, and the next book tips into the gap.
- It has weight. It drifts, dips a little and steadies. It never spins like an object in a game.
- Pages are thin. They bend, lift one after another and fall softly. Window light shines through them.
- The magic has no glow, sparkles or beams. The book is lit only by the room, and it throws a real shadow.

## Where computer-made walks fail, so win here

- The camera moves too evenly.
- Heavy denoising smears fine detail like paint. Keep clean detail in every leather spine.
- Walls are too clean.
- A flat, empty surface fills the picture for seconds, or the first bright view comes too late. Show something new every 3 s.
- Nothing happens. Give people one event to talk about.

## How you prove it is real

- **One square metre first.** Before you build the hall, finish one piece of shelf with ten books in window light at final quality. If it doesn't pass as a photo, the hall won't.
- **Real photos beside it.** Collect at least 20 real photos of old libraries, bindings, leaded glass and worn oak. Study only, never as textures unless the licence allows it. Compare each round.
- **Blind test.** Mix your stills with real photos at the same size and compression. A fresh helper who knows nothing about the project names the fakes and says why. Fix the reasons. Repeat until it can't tell reliably.
- **Fly close.** Move to the five things a viewer looks at first (the panes, the ceiling, the nearest spines, our shoes, the open pages) and fix the worst.
- **Denoising.** Compare a crop of leather and a crop of ceiling with a very high sample version. If detail is lost, raise the samples.
- **Movement.** Test 2 s at final quality at the glass, in the aisle and at the pages. Look for flicker, crawling grain, swimming detail and objects passing through each other.

## Assets

- Blender and Python. No image or video generators.
- Models, textures and paintings: CC0 or public domain only, for example Poly Haven and open museum collections. If something you need exists only under another licence, name it and ask me.
- List every asset with link, author and licence in `CREDITS.md`.

## Sound

Only real recordings, no music. Steps on old boards in time with the picture, the sound of a big quiet room, birds behind glass, creaking wood, leather dragging on wood, the soft knock of the falling neighbour, paper. Place each sound where it happens. CC0 and CC BY are allowed, take whichever sounds best. No licence that forbids commercial use.

## The team

- One lead builds. Until the shelf passes, the lead works alone with one helper at a time.
- After that, a team of specialists builds the library, each on one thing: books, floating book, windows, furniture, ceiling, floor and walls, lamps, light, movement, sound. Three or four work at the same time.
- A separate reviewer only judges and never fixes. The lead and the specialists make every fix.
- Keep `STATE.md` up to date at all times, so another agent can continue at once.

## Working on this computer

- Ask me before you rent anything or spend money.
- Run one Blender at a time.
- Work only in a new folder of your own.
- The final scene must fit in 24 GB of system memory.
- Never print keys. Post nothing, and delete nothing you did not make.

## Order of work, with stops

End your run at each stop with files and a short honest report. I look at everything and come back with notes or a go. At most three rounds of notes per stop.

1. **Stop 1.** The square metre at final quality. The whole 24 s in grey with the real camera walk. One rough lit frame of the hall.
2. **Stop 2.** Everything built. Eight finished stills along the walk, a small moving preview with sound, and the blind test result.
3. **Stop 3.** The three moving tests at final quality, with measured time and cost of the full render.
4. **Final render** only after my approval. Then grade, sound and a check of every frame.

Deliver `library.mp4` (H.264, yuv420p, AAC, best quality), a copy under 100 MB, six stills, `CREDITS.md` and `BUILD.md` with build time, render time, tokens, cost and what is still weak.
