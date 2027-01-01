# Who made what

The ride, the world, the shapes, the light and the sound were made for this game and are under the MIT licence (`LICENSE`). This page names everything that came from others or is made from their work. CC0 asks for no credit. The authors are named because they earned it.

## Code of others that runs in the game

| What | Where | Author | Licence |
|---|---|---|---|
| [three.js](https://github.com/mrdoob/three.js) r188, unchanged except for one word in three comments | `site/vendor/three.*.js`, `site/vendor/jsm` | three.js authors | MIT, `licenses/three.js-LICENSE.txt` |
| [Basis Universal](https://github.com/BinomialLLC/basis_universal) transcoder (unpacks the pictures for the graphics card) | `site/vendor/jsm/libs/basis` | Binomial LLC | Apache 2.0, `licenses/basis-universal-LICENSE.txt` |
| [KTX-Parse](https://github.com/donmccurdy/KTX-Parse) | `site/vendor/jsm/libs/ktx-parse.module.js` | Don McCurdy | MIT, `licenses/ktx-parse-LICENSE.txt` |
| [zstddec](https://github.com/donmccurdy/zstddec-wasm) with Zstandard inside | `site/vendor/jsm/libs/zstddec.module.js` | Don McCurdy, Zstandard: Meta | MIT and BSD, both in `licenses/zstddec-LICENSE.txt` |
| [meshoptimizer](https://github.com/zeux/meshoptimizer) decoder 1.3 (unpacks the rock) | `site/vendor/jsm/libs/meshopt_decoder.module.js` | Arseny Kapoulkine | MIT, `licenses/meshoptimizer-LICENSE.txt` |

The last four come with three.js, as it ships them.

## Code adapted from "Down the Wall"

[Down the Wall](https://anstap-ride.pages.dev) is a mountain bike ride by anstap, MIT licence, text in `licenses/down-the-wall-LICENSE.txt`. Compared word by word on 1 January 2027:

| Our file | What comes from it | Share of our file |
|---|---|---|
| `site/js/core.js` | tables for the colour of the air (from its `core.js`), random numbers and noise, noise volume for clouds (from its `sky.js`), helpers for normals and for pictures laid on from three sides, the frame of the materials, parts of the filters for glow, smoothing over time and soft shadows | about a quarter |
| `site/js/rider_pose.js` | the exact spring and the reach of arms and legs with two bones (from its `rider.js`), fitted to another skeleton | about a tenth |
| `start.mjs` | the small server, with more checks | most of it |
| `bigtree.js`, `bike.js`, `camera.js`, `chase.js`, `dust.js`, `far.js`, `flowers.js`, `isletrees.js`, `main.js`, `petals.js`, `plantgen.js`, `plants.js`, `ride.js`, `road.js`, `road_real.js`, `roadside.js`, `rumble.js`, `sky.js`, `skyisles.js`, `skyroad.js`, `sound_dsp.js`, `sound_engine.js`, `temple.js`, `temple_kit.js`, `track.js`, `ui.js`, `waterfall.js`, `ui.css` and the head of `index.html` | single lines of everyday tools only: adding and turning vectors, soft steps, a random number generator, the helper that turns a height into a bump | under 5 % of each, in the smallest files up to a tenth |

No picture, shape, sound, place, route, text or menu of that game is in this one. Mountains, bike, rider, trees, road, water, clouds and sound are new.

## Short formulas that many games share

- Hash functions in `core.js`: [Hash without Sine](https://www.shadertoy.com/view/4djSRW) by Dave Hoskins (MIT, `licenses/hash-without-sine-LICENSE.txt`), here by way of Down the Wall.
- Random numbers: mulberry32 by Tommy Ettinger (public domain), PCG by Melissa O'Neill.
- The colour of the air follows the method that Sébastien Hillaire published in 2020.

## Pictures of stone, bark and wood

From [Poly Haven](https://polyhaven.com) and one from [ambientCG](https://ambientcg.com), all CC0. Mixed, recoloured and packed again.

| Scan | Author | Becomes |
|---|---|---|
| [rock_boulder_dry](https://polyhaven.com/a/rock_boulder_dry) | Dimitrios Savva, Rico Cilliers | stone of the road, rock |
| [seaside_rock](https://polyhaven.com/a/seaside_rock) | Dimitrios Savva | stone of the road |
| [marble_cliff_01](https://polyhaven.com/a/marble_cliff_01), [marble_cliff_04](https://polyhaven.com/a/marble_cliff_04), [dark_rock](https://polyhaven.com/a/dark_rock) | Amal Kumar | cliff, pillars, islands |
| [forrest_ground_01](https://polyhaven.com/a/forrest_ground_01) | Rob Tuytel | ground between the plants |
| [wood_peeling_paint_weathered](https://polyhaven.com/a/wood_peeling_paint_weathered) | Dimitrios Savva, Rob Tuytel | red paint of the gates, wood of the halls |
| [rough_wood](https://polyhaven.com/a/rough_wood), [concrete_floor_painted](https://polyhaven.com/a/concrete_floor_painted) | Rob Tuytel | wood, roof tiles |
| [bark_brown_02](https://polyhaven.com/a/bark_brown_02) | Rob Tuytel | cherry trees |
| [sakura_bark](https://polyhaven.com/a/sakura_bark) | Charlotte Baglioni | cherry trees |
| [Bark001](https://ambientcg.com/view?id=Bark001) | ambientCG | bark of the giant tree |
| [pine_bark](https://polyhaven.com/a/pine_bark) | Poly Haven | bark of the giant tree |

Volcano, hills, snow, clouds, spray, blossoms, leaves, petals: calculated, no picture of others.

## Shapes

The body under the rider's clothes and the pattern of the clothes start from the base mesh of [MakeHuman](https://github.com/makehumancommunity/makehuman) (CC0: Data Collection AB, Joel Palmius, Jonas Hauquier, Manuel Bastioni). Clothes, their colours, helmet, boots, gloves, bike, gates, halls, trees and rock are our own.

## Sound

The engine is calculated while you ride, no recording of a motorcycle is in the game. Everything else is cut from free recordings into `site/assets/sound/bank.flac`:

- **[BigSoundBank](https://bigsoundbank.com), Joseph Sardin, CC0:** broken-plate-1 to 8, sweeping-broken-plates, stack-of-shaking-plates, fall-of-stone, wheelbarrow-of-limestone-reversed, tombstone-opening, jumping-on-wooden-pontoon-1, wind-and-tree-squeaks, whoosh-3, whoosh-6, medium-chain, feet-in-leaves-2, wake-birds-2, small-cascade, small-waterfall-2, forest-wind-in-the-trees.
- **SSE Library, recordings of USC Cinema and the Sunset Editorial Collection, on archive.org, CC0:** [ceramics](https://archive.org/details/SSE_Library_CERAMICS), [rocks](https://archive.org/details/SSE_Library_ROCKS), [wood](https://archive.org/details/SSE_Library_WOOD), [destruction](https://archive.org/details/SSE_Library_DESTRUCTION), [water](https://archive.org/details/SSE_Library_WATER), [wind](https://archive.org/details/SSE_Library_WIND).

## Letters

[Seshat](https://dotcolon.net/fonts/seshat/) 0.100 by Sora Sagano (dot colon), CC0, with fewer letters: `site/assets/font/seshat.woff2`.

## Real places and brands

The place is invented. The gates, halls and roofs follow old Japanese building, no real shrine or temple is shown and nothing is written on them. Rider and bike carry no brand, logo, letter or number.
