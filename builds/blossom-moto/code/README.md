# Blossom Moto

Play it at https://snooptyx.dev/blossom-moto/

A motocross ride in the last golden light: out of a row of red gates, over a ridge above the clouds, past a waterfall, across temple roofs, down a road that builds itself in the air, round a ring and off the branch of a giant cherry tree. The rider wears worn orange gear and the bike is dusty. It runs in a browser. No engine, no build step, nothing to install: plain JavaScript modules and three.js.

## Start it

1. Get [Node.js](https://nodejs.org) 18 or newer.
2. Download [blossom-moto-assets.zip](https://github.com/Kamo2323/builds/releases/download/blossom-moto-assets/blossom-moto-assets.zip) (218 MB) into this folder. The pictures, shapes and sounds are in it, because they are too big for the repo.
3. Open a terminal in this folder, unzip and start:

```
unzip blossom-moto-assets.zip
node start.mjs
```

On Windows the first line is `tar -xf blossom-moto-assets.zip`. Afterwards `site/assets` lies next to `site/js`. A double click on the zip can make a folder `site 2` or `blossom-moto-assets` instead. Then move the folder `assets` from there into `site`.

Then open http://127.0.0.1:5230 in Chrome or Edge. If that port is taken: `node start.mjs 8080`. If the zip is missing, `start.mjs` says so. A double click on `index.html` does not work, a page with modules needs a server. This one is very small and answers only to your own computer.

**Browser and computer.** This version was tested with Chrome on a Mac with an M2. Edge is the same engine. An earlier version also ran in Chrome on Windows with an RTX 3060 Ti. Safari and Firefox were not tried. The game wants a computer with a real graphics card. It chooses its quality by itself and you can change it in the pause. At the start of the ride the M2 made about 54 pictures per second in a window of 1280x720, with the quality the game chose. A phone does not load the game. It shows a note and a link to the film. The first visit loads about 223 MB.

## Keys

| Key | What it does |
|---|---|
| W or ↑ | gas, in the air: nose up |
| S or ↓ | brake, in the air: nose down |
| A D or ← → | steer, in the air: throw the bike sideways |
| Space | hold before a jump, let go at the edge: jumps higher |
| Shift | wheelie, in the air: backflip |
| R | again from the start |
| P | watch the ride, the pilot drives |
| M | sound on and off |
| F | full screen |
| Esc | pause: riding help, sound, quality, save a picture. H there shows only the picture |

There is code for a gamepad, but nobody has tried it with a real one yet: left stick steers, right trigger is gas, left trigger brakes, hold A before a jump and let go at the edge, B is the wheelie and in the air the backflip, Y watches the ride, the menu button pauses. The pad vibrates with landings and slides.

## How it rides

You steer yourself. On the road nothing steers for you, takes your gas away or brakes for you. The camera stays behind you all the time, also in the ring. The film has its own camera.

The pause menu has a switch "Riding help". It is off at first. When it is on, it keeps you on the road, slows you down before bends, carries you over the jumps and forgives crooked landings.

Some small helps are always on:

- A jump is bent towards the road in its first 0.3 s, by about 6 m/s at most, a little more when you let go of space late. The last jump is turned to the middle. Who is still too short falls.
- In the air the bike turns itself halfway to the slope it lands on, and half of a crooked landing is straightened.
- A landing up to half a metre beside the road is put back onto it.
- The ring pushes you when you give gas and are slow. Without gas you fall.
- The last half metre of the road is loose and holds you a little against sliding off. You fall when you are more than 45 cm outside the edge.
- A backflip turns as fast as it must to be round before the ground. One that no longer fits is not started.
- Gears and balance are automatic.

Most of the numbers are in `MAN` in `site/js/ride.js` and in `site/js/ui_help.js`.

## Record the film

The film is the running game, recorded picture by picture. Every picture is the sum of many small steps of the game, so motion blur, soft shadows and clean edges come from the game itself. The pilot rides the same way every time.

You need Chrome, [ffmpeg](https://ffmpeg.org), Node.js 20.11 or newer and once `npm install`. Only the recorder needs these, the game does not.

```
node tools/film.mjs --out film/ride.mp4 --w 1920 --n 24 --sec 34.4 --sh .13 --crf 14 --q "look=b&gear=3"
```

`--w` is the width, `--n` the number of steps per picture, `--sec` the length, `--sh` how long the shutter is open. `--q "look=b&gear=3"` is the look of the game with the orange gear. Without it the recorder takes an earlier look. The sound is calculated at the end and put into the same file.

With these settings our film took 1 hour 52 minutes on a Mac M2: 2064 pictures, 3.25 s each. The single pictures need about 5 GB of free disk while it runs. The recorder is set up for Mac and Windows.

A quick look: `--w 640 --n 4`. One single picture at 300 m:

```
node tools/shot.mjs --at 300 --w 1920 --h 1080 --n 16 --q "look=b&gear=3" --out waterfall.jpg
```

## What runs where

Everything runs in the browser of the visitor. The server only hands out files. Nothing is sent anywhere and nothing is loaded from other addresses. Quality, sound, riding help, best time and how long loading took stay in the browser (localStorage).

| Where | What |
|---|---|
| Graphics card (WebGL 2) | picture, light, petals, clouds, water |
| Main thread | ride (480 steps per second), camera, interface |
| Audio thread | engine, wind, stones, water |
| Workers | unpack pictures and shapes and grow the small plants while loading |

To put it online, upload the folder `site` with its assets to any host for static files. Look at the price of traffic first, each new visitor takes about 223 MB.

## What each file does

| File in `site/js` | Job |
|---|---|
| `track.js` | the route, the only place that knows where things are |
| `ride.js`, `ride_bump.js`, `pilot.js` | the bike on the road, the height of the stones, the autopilot |
| `chase.js`, `camera.js` | the camera behind the player, the camera of the film |
| `main.js`, `look.js` | puts the parts together, chooses the look |
| `core.js`, `sky.js`, `tex.js` | the picture: light, shadow, air, clouds, colour; loading |
| `far.js`, `rock.js`, `bank.js`, `land.js`, `land_map.js` | volcano and hills, cliff and pillars, the clouds round the temple, ground |
| `road.js`, `road_real.js`, `roadside.js`, `gates.js` | the road with its edges, its worn stone, lanterns and grass beside it, the gates |
| `skyroad.js`, `skyisles.js`, `isletrees.js` | the road that builds itself, islands, trees on the rock pillars |
| `temple.js`, `temple_kit.js` | halls and roofs |
| `trees.js`, `flowers.js`, `bigtree.js`, `plants.js`, `plantgen.js` | cherry trees, blossoms, the giant tree, all other green |
| `petals.js`, `waterfall.js`, `dust.js` | petals, water, spray and dust |
| `bike.js`, `rider.js`, `rider_pose.js`, `rider_worn.js`, `gear.js` | bike and rider, dirt and colours of the gear |
| `sound.js`, `sound_dsp.js`, `sound_engine.js`, `rumble.js` | sound, vibration of the gamepad |
| `ui.js`, `ui_*.js` | loading, start, hints, riding help, pause, quality |
| `unpack.js`, `unpack_fetch.js` | open the packed shapes, see below |

World: metres, `+y` up, `-z` north, `+x` east. Useful addresses: `?level=low`, `medium`, `high` or `film` fixes the quality, `?m=road,gates,bike` loads only these parts.

Files in `site/assets` that end in `.z` are shapes, packed without any loss. `unpack.js` gives every byte back while the game loads, the other modules do not notice. To put in your own file, place it without `.z` and take its name out of the list in `unpack_fetch.js`. The scripts that made the shapes and packed the pictures are not in this package. Some comments name files in `docs` and `tools` that are not here either.

## Licence

MIT, see `LICENSE`. What came from others, with authors and licences: `CREDITS.md`.
